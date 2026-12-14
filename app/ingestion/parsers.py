"""Format-specific parsers that normalize raw log lines into LogRecord instances."""

import re
from datetime import datetime
from typing import Final

from app.ingestion.normalizer import normalize_message
from app.schemas.log_record import LogRecord

# Apache Error Log format (e.g. Loghub Apache dataset):
# [Sun Dec 04 04:47:44 2005] [notice] workerEnv.init() ok /etc/httpd/conf/workers2.properties
_APACHE_ERROR_RE: Final[re.Pattern[str]] = re.compile(
    r"^\[([A-Za-z]{3}\s+[A-Za-z]{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}\s+\d{4})\]\s+"
    r"\[([A-Za-z]+)\]\s+"
    r"(?:\[client\s+[^\]]+\]\s+)?"
    r"(.+)$"
)

# Apache Combined Log Format:
# 127.0.0.1 - frank [10/Oct/2000:13:55:36 -0700] "GET /apache_pb.gif HTTP/1.0" 200 2326 "http://..." "Mozilla/..."
_APACHE_COMBINED_RE: Final[re.Pattern[str]] = re.compile(
    r'^(\S+)\s+(\S+)\s+(\S+)\s+\[([^\]]+)\]\s+"([^"]*)"\s+(\d{3})\s+(\S+)\s+"([^"]*)"\s+"([^"]*)"$'
)

# Standard HDFS log format (e.g. Loghub HDFS dataset):
# 081109 203615 148 INFO dfs.DataNode$PacketResponder: PacketResponder 1 for block blk_... terminating
_HDFS_LOG_RE: Final[re.Pattern[str]] = re.compile(
    r"^(\d{6})\s+(\d{6})\s+(\d+)\s+([A-Z]+)\s+([^:\s]+):\s+(.+)$"
)

_APACHE_SEVERITY_MAP: Final[dict[str, str]] = {
    "trace": "DEBUG",
    "debug": "DEBUG",
    "info": "INFO",
    "notice": "INFO",
    "warn": "WARN",
    "warning": "WARN",
    "error": "ERROR",
    "err": "ERROR",
    "crit": "FATAL",
    "alert": "FATAL",
    "emerg": "FATAL",
    "fatal": "FATAL",
}

_HDFS_SEVERITY_MAP: Final[dict[str, str]] = {
    "TRACE": "DEBUG",
    "DEBUG": "DEBUG",
    "INFO": "INFO",
    "WARN": "WARN",
    "WARNING": "WARN",
    "ERROR": "ERROR",
    "FATAL": "FATAL",
}


def _severity_from_http_status(status_code: int) -> str:
    if status_code >= 500:
        return "ERROR"
    if status_code >= 400:
        return "WARN"
    return "INFO"


def parse_apache_log(line: str) -> LogRecord:
    """Parse a single Apache error or combined access log line into a LogRecord."""
    cleaned = line.rstrip("\r\n")

    if match := _APACHE_ERROR_RE.match(cleaned):
        ts_raw, level_raw, message = match.groups()
        try:
            timestamp = datetime.strptime(ts_raw, "%a %b %d %H:%M:%S %Y")
        except ValueError as exc:
            raise ValueError(
                f"Invalid Apache timestamp in log line: {cleaned!r}"
            ) from exc

        severity = _APACHE_SEVERITY_MAP.get(level_raw.lower())
        if severity is None:
            raise ValueError(
                f"Unknown Apache severity {level_raw!r} in log line: {cleaned!r}"
            )

        return LogRecord(
            timestamp=timestamp,
            service="apache",
            severity=severity,
            raw_message=message,
            normalized_message=normalize_message(message),
            source="apache",
        )

    if match := _APACHE_COMBINED_RE.match(cleaned):
        _host, _ident, _user, ts_raw, request, status_raw, _size, _ref, _ua = (
            match.groups()
        )
        try:
            timestamp = datetime.strptime(ts_raw, "%d/%b/%Y:%H:%M:%S %z")
        except ValueError as exc:
            raise ValueError(
                f"Invalid Apache Combined timestamp in log line: {cleaned!r}"
            ) from exc

        status_code = int(status_raw)
        raw_message = f"{request} -> {status_code}"
        return LogRecord(
            timestamp=timestamp,
            service="apache",
            severity=_severity_from_http_status(status_code),
            raw_message=raw_message,
            normalized_message=normalize_message(raw_message),
            source="apache",
        )

    raise ValueError(f"Malformed Apache log line: {cleaned!r}")


def parse_hdfs_log(line: str) -> LogRecord:
    """Parse a single HDFS log line into a LogRecord."""
    cleaned = line.rstrip("\r\n")
    match = _HDFS_LOG_RE.match(cleaned)
    if not match:
        raise ValueError(f"Malformed HDFS log line: {cleaned!r}")

    date_raw, time_raw, _pid, level_raw, component, message = match.groups()
    try:
        timestamp = datetime.strptime(f"{date_raw} {time_raw}", "%y%m%d %H%M%S")
    except ValueError as exc:
        raise ValueError(
            f"Invalid HDFS timestamp in log line: {cleaned!r}"
        ) from exc

    severity = _HDFS_SEVERITY_MAP.get(level_raw)
    if severity is None:
        raise ValueError(
            f"Unknown HDFS severity {level_raw!r} in log line: {cleaned!r}"
        )

    return LogRecord(
        timestamp=timestamp,
        service=component,
        severity=severity,
        raw_message=message,
        normalized_message=normalize_message(message),
        source="hdfs",
    )

