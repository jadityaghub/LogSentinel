"""Unit tests for log normalization schema, parsers, and ingestion pipeline."""

import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.ingestion.parsers import parse_apache_log, parse_hdfs_log
from app.ingestion.pipeline import ingest_file
from app.schemas.log_record import LogRecord

RAW_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


@pytest.fixture
def apache_notice_line() -> str:
    return (
        "[Sun Dec 04 04:47:44 2005] [notice] "
        "workerEnv.init() ok /etc/httpd/conf/workers2.properties"
    )


@pytest.fixture
def apache_error_line() -> str:
    return "[Sun Dec 04 04:47:44 2005] [error] mod_jk child workerEnv in error state 6"


@pytest.fixture
def apache_combined_line() -> str:
    return (
        '127.0.0.1 - frank [10/Oct/2000:13:55:36 -0700] '
        '"GET /apache_pb.gif HTTP/1.0" 200 2326 '
        '"http://www.example.com/start.html" "Mozilla/4.08 [en] (Win98; I ;Nav)"'
    )


@pytest.fixture
def hdfs_info_line() -> str:
    return (
        "081109 203615 148 INFO dfs.DataNode$PacketResponder: "
        "PacketResponder 1 for block blk_38865049064139660 terminating"
    )


@pytest.fixture
def hdfs_warn_line() -> str:
    return (
        "081109 204655 556 WARN dfs.FSNamesystem: "
        "BLOCK* NameSystem.delete: blk_12345 is added to invalidSet"
    )


def test_parse_apache_error_log_notice(apache_notice_line: str) -> None:
    record = parse_apache_log(apache_notice_line)
    assert record.timestamp == datetime(2005, 12, 4, 4, 47, 44)
    assert record.severity == "INFO"
    assert record.service == "apache"
    assert record.source == "apache"
    assert (
        record.raw_message
        == "workerEnv.init() ok /etc/httpd/conf/workers2.properties"
    )


def test_parse_apache_error_log_error(apache_error_line: str) -> None:
    record = parse_apache_log(apache_error_line)
    assert record.timestamp == datetime(2005, 12, 4, 4, 47, 44)
    assert record.severity == "ERROR"
    assert record.raw_message == "mod_jk child workerEnv in error state 6"


def test_parse_apache_combined_log(apache_combined_line: str) -> None:
    record = parse_apache_log(apache_combined_line)
    assert record.timestamp == datetime(
        2000, 10, 10, 13, 55, 36, tzinfo=timezone(timedelta(hours=-7))
    )
    assert record.severity == "INFO"
    assert record.source == "apache"
    assert "GET /apache_pb.gif HTTP/1.0" in record.raw_message


def test_parse_apache_log_malformed_raises() -> None:
    bad_line = "this is not a valid apache log line"
    with pytest.raises(ValueError, match="this is not a valid apache log line"):
        parse_apache_log(bad_line)


def test_parse_hdfs_log_info(hdfs_info_line: str) -> None:
    record = parse_hdfs_log(hdfs_info_line)
    assert record.timestamp == datetime(2008, 11, 9, 20, 36, 15)
    assert record.severity == "INFO"
    assert record.service == "dfs.DataNode$PacketResponder"
    assert record.source == "hdfs"
    assert (
        record.raw_message
        == "PacketResponder 1 for block blk_38865049064139660 terminating"
    )


def test_parse_hdfs_log_warn(hdfs_warn_line: str) -> None:
    record = parse_hdfs_log(hdfs_warn_line)
    assert record.timestamp == datetime(2008, 11, 9, 20, 46, 55)
    assert record.severity == "WARN"
    assert record.service == "dfs.FSNamesystem"


def test_parse_hdfs_log_malformed_raises() -> None:
    bad_line = "corrupted hdfs entry without timestamp"
    with pytest.raises(ValueError, match="corrupted hdfs entry without timestamp"):
        parse_hdfs_log(bad_line)


def test_ingest_file_logs_failures_and_returns_valid_records(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
    apache_notice_line: str,
    apache_error_line: str,
) -> None:
    log_file = tmp_path / "sample_apache.log"
    log_file.write_text(
        "\n".join(
            [
                apache_notice_line,
                apache_error_line,
                "malformed line that should fail",
                apache_notice_line,
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    with caplog.at_level(logging.INFO):
        records = ingest_file(log_file, source="apache")

    assert len(records) == 3
    warning_logs = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warning_logs) == 1
    assert "malformed line that should fail" in warning_logs[0].message
    assert any("3 parsed, 1 failed" in r.message for r in caplog.records)


def test_ingest_file_rejects_unknown_source(tmp_path: Path) -> None:
    log_file = tmp_path / "any.log"
    log_file.write_text("anything\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported log source"):
        ingest_file(log_file, source="syslog")


@pytest.mark.parametrize("bad_severity", ["TRACE", "WARNING", "CRITICAL", "unknown", ""])
def test_log_record_rejects_invalid_severity(bad_severity: str) -> None:
    with pytest.raises(ValidationError, match="Invalid severity"):
        LogRecord(
            timestamp=datetime(2025, 1, 1, 0, 0, 0),
            service="apache",
            severity=bad_severity,
            raw_message="sample",
            source="apache",
        )


def test_ingest_real_loghub_samples() -> None:
    apache_path = RAW_DATA_DIR / "Apache_2k.log"
    hdfs_path = RAW_DATA_DIR / "HDFS_2k.log"
    if not apache_path.exists() or not hdfs_path.exists():
        pytest.skip("Loghub raw sample files not present")

    apache_records = ingest_file(apache_path, source="apache")
    hdfs_records = ingest_file(hdfs_path, source="hdfs")

    assert len(apache_records) == 2000
    assert len(hdfs_records) == 2000
