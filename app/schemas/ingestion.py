"""Request and response schemas for log upload and ingestion endpoints."""

from pydantic import BaseModel

from app.schemas.log_record import LogRecord


class ParseErrorDetail(BaseModel):
    """Details for a single log line that failed parsing."""

    line_number: int
    raw_line: str
    error: str


class IngestionSummary(BaseModel):
    """Aggregate statistics produced by an ingestion run."""

    filename: str
    source: str
    total_lines: int
    parsed_count: int
    failed_count: int
    severity_counts: dict[str, int]


class UploadLogsResponse(BaseModel):
    """Response payload returned by the log upload endpoint."""

    summary: IngestionSummary
    records: list[LogRecord]
    errors: list[ParseErrorDetail]


class SupportedSourcesResponse(BaseModel):
    """Response payload listing supported log sources and canonical severities."""

    sources: list[str]
    severities: list[str]

