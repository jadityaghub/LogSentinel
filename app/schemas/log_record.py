"""Normalized log record schema and canonical source/severity definitions."""

from datetime import datetime
from enum import Enum
from typing import Final

from pydantic import BaseModel, field_validator

ALLOWED_SEVERITIES: Final[tuple[str, ...]] = (
    "DEBUG",
    "INFO",
    "WARN",
    "ERROR",
    "FATAL",
)


class LogSource(str, Enum):
    """Supported raw log formats."""

    APACHE = "apache"
    HDFS = "hdfs"


class LogRecord(BaseModel):
    """Canonical representation of a parsed log line across log sources."""

    timestamp: datetime
    service: str
    severity: str
    raw_message: str
    source: str
    normalized_message: str | None = None
    line_number: int | None = None

    @field_validator("severity")
    @classmethod
    def validate_severity(cls, value: str) -> str:
        """Ensure severity conforms to the canonical set of log levels."""
        if value not in ALLOWED_SEVERITIES:
            allowed = ", ".join(ALLOWED_SEVERITIES)
            raise ValueError(
                f"Invalid severity {value!r}; expected one of: {allowed}"
            )
        return value
