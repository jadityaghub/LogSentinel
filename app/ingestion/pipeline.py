"""File and stream log ingestion pipeline."""

import logging
from collections import Counter
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Final

from app.ingestion.parsers import parse_apache_log, parse_hdfs_log
from app.schemas.ingestion import IngestionSummary, ParseErrorDetail, UploadLogsResponse
from app.schemas.log_record import LogRecord

logger = logging.getLogger(__name__)

_PARSERS: Final[dict[str, Callable[[str], LogRecord]]] = {
    "apache": parse_apache_log,
    "hdfs": parse_hdfs_log,
}


def get_parser(source: str) -> tuple[str, Callable[[str], LogRecord]]:
    """Resolve a canonical source key and parser function, raising ValueError if unknown."""
    source_key = source.strip().lower()
    parser = _PARSERS.get(source_key)
    if parser is None:
        supported = ", ".join(sorted(_PARSERS))
        raise ValueError(
            f"Unsupported log source {source!r}; expected one of: {supported}"
        )
    return source_key, parser


def ingest_lines(
    lines: Iterable[str],
    source: str,
    filename: str = "<stream>",
) -> UploadLogsResponse:
    """Parse an iterable of raw log lines into normalized records and structured stats."""
    source_key, parser = get_parser(source)
    records: list[LogRecord] = []
    errors: list[ParseErrorDetail] = []
    severity_counter: Counter[str] = Counter()

    for line_no, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            record = parser(line)
            record.line_number = line_no
            records.append(record)
            severity_counter[record.severity] += 1
        except ValueError as exc:
            logger.warning(
                "Failed to parse %s line %d: %s",
                source_key,
                line_no,
                exc,
            )
            errors.append(
                ParseErrorDetail(
                    line_number=line_no,
                    raw_line=line.rstrip("\r\n"),
                    error=str(exc),
                )
            )

    parsed_count = len(records)
    failed_count = len(errors)
    logger.info(
        "Ingested %s (source=%s): %d parsed, %d failed",
        filename,
        source_key,
        parsed_count,
        failed_count,
    )

    summary = IngestionSummary(
        filename=filename,
        source=source_key,
        total_lines=parsed_count + failed_count,
        parsed_count=parsed_count,
        failed_count=failed_count,
        severity_counts=dict(severity_counter),
    )
    return UploadLogsResponse(summary=summary, records=records, errors=errors)


def ingest_file(path: str | Path, source: str) -> list[LogRecord]:
    """Read a raw log file line by line and return normalized LogRecord objects."""
    get_parser(source)
    file_path = Path(path)
    with file_path.open("r", encoding="utf-8", errors="replace") as handle:
        result = ingest_lines(handle, source=source, filename=str(file_path))
    return result.records
