"""Unit and API tests for Week 2 normalization and log upload endpoints."""

from fastapi.testclient import TestClient

from app.ingestion.normalizer import normalize_message
from app.main import app

client = TestClient(app)


def test_normalize_message_replaces_runtime_tokens() -> None:
    raw = (
        "Receiving block blk_-5623176793330377570 src: /10.251.75.228:53725 "
        "dest: /10.251.75.228:50010 size 67108864"
    )
    normalized = normalize_message(raw)
    assert normalized == (
        "Receiving block <BLK> src: /<IP> dest: /<IP> size <NUM>"
    )


def test_normalize_message_replaces_paths_and_hex() -> None:
    raw = "workerEnv.init() ok /etc/httpd/conf/workers2.properties addr 0x7fff12ab"
    assert normalize_message(raw) == "workerEnv.init() ok <PATH> addr <HEX>"


def test_list_supported_sources() -> None:
    response = client.get("/logs/sources")
    assert response.status_code == 200
    payload = response.json()
    assert payload["sources"] == ["apache", "hdfs"]
    assert payload["severities"] == ["DEBUG", "INFO", "WARN", "ERROR", "FATAL"]


def test_upload_apache_logs_success() -> None:
    content = (
        "[Sun Dec 04 04:47:44 2005] [notice] workerEnv.init() ok /etc/httpd/conf/workers2.properties\n"
        "[Sun Dec 04 04:47:44 2005] [error] mod_jk child workerEnv in error state 6\n"
    )
    response = client.post(
        "/logs/upload",
        data={"source": "apache"},
        files={"file": ("apache.log", content.encode("utf-8"), "text/plain")},
    )
    assert response.status_code == 200
    payload = response.json()

    assert payload["summary"] == {
        "filename": "apache.log",
        "source": "apache",
        "total_lines": 2,
        "parsed_count": 2,
        "failed_count": 0,
        "severity_counts": {"INFO": 1, "ERROR": 1},
    }
    assert payload["errors"] == []
    assert len(payload["records"]) == 2
    assert payload["records"][0]["line_number"] == 1
    assert payload["records"][0]["normalized_message"] == "workerEnv.init() ok <PATH>"
    assert payload["records"][1]["normalized_message"] == (
        "mod_jk child workerEnv in error state <NUM>"
    )


def test_upload_hdfs_logs_with_malformed_line() -> None:
    content = (
        "081109 203615 148 INFO dfs.DataNode$PacketResponder: "
        "PacketResponder 1 for block blk_38865049064139660 terminating\n"
        "not a valid hdfs line\n"
        "081109 204005 35 WARN dfs.FSNamesystem: "
        "BLOCK* NameSystem.addStoredBlock: 10.251.73.220:50010 added blk_712837\n"
    )
    response = client.post(
        "/logs/upload",
        data={"source": "hdfs"},
        files={"file": ("hdfs.log", content.encode("utf-8"), "text/plain")},
    )
    assert response.status_code == 200
    payload = response.json()

    assert payload["summary"] == {
        "filename": "hdfs.log",
        "source": "hdfs",
        "total_lines": 3,
        "parsed_count": 2,
        "failed_count": 1,
        "severity_counts": {"INFO": 1, "WARN": 1},
    }
    assert len(payload["records"]) == 2
    assert payload["records"][0]["service"] == "dfs.DataNode$PacketResponder"
    assert payload["records"][1]["normalized_message"] == (
        "BLOCK* NameSystem.addStoredBlock: <IP> added <BLK>"
    )
    assert len(payload["errors"]) == 1
    assert payload["errors"][0]["line_number"] == 2
    assert payload["errors"][0]["raw_line"] == "not a valid hdfs line"


def test_upload_respects_record_limit() -> None:
    content = "\n".join(
        [
            "[Sun Dec 04 04:47:44 2005] [notice] msg 1",
            "[Sun Dec 04 04:47:45 2005] [notice] msg 2",
            "[Sun Dec 04 04:47:46 2005] [error] msg 3",
        ]
    )
    response = client.post(
        "/logs/upload?limit=2",
        data={"source": "apache"},
        files={"file": ("limited.log", content.encode("utf-8"), "text/plain")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["summary"]["parsed_count"] == 3
    assert len(payload["records"]) == 2


def test_upload_rejects_empty_file() -> None:
    response = client.post(
        "/logs/upload",
        data={"source": "apache"},
        files={"file": ("empty.log", b"   \n\n", "text/plain")},
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Uploaded log file is empty."


def test_upload_rejects_unsupported_source() -> None:
    response = client.post(
        "/logs/upload",
        data={"source": "syslog"},
        files={"file": ("sys.log", b"some line\n", "text/plain")},
    )
    assert response.status_code == 422

