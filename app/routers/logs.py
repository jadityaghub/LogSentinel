"""FastAPI routes for uploading and inspecting normalized logs."""

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile, status

from app.ingestion.pipeline import ingest_lines
from app.schemas.ingestion import SupportedSourcesResponse, UploadLogsResponse
from app.schemas.log_record import ALLOWED_SEVERITIES, LogSource

router = APIRouter(prefix="/logs", tags=["logs"])


@router.get("/sources", response_model=SupportedSourcesResponse)
async def list_supported_sources() -> SupportedSourcesResponse:
    """Return supported log source formats and canonical severity levels."""
    return SupportedSourcesResponse(
        sources=[source.value for source in LogSource],
        severities=list(ALLOWED_SEVERITIES),
    )


@router.post("/upload", response_model=UploadLogsResponse)
async def upload_logs(
    file: UploadFile = File(..., description="Raw log file to ingest and normalize"),
    source: LogSource = Form(..., description="Log format source (apache or hdfs)"),
    limit: int | None = Query(
        default=None,
        ge=1,
        le=10000,
        description="Optional cap on normalized records returned in the response body",
    ),
) -> UploadLogsResponse:
    """Ingest an uploaded raw log file and return normalized records and parse stats."""
    filename = file.filename or "<upload>"
    line_stream = (raw_line.decode("utf-8", errors="replace") for raw_line in file.file)
    result = ingest_lines(line_stream, source=source.value, filename=filename)

    if result.summary.total_lines == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded log file is empty.",
        )

    if limit is not None:
        result = UploadLogsResponse(
            summary=result.summary,
            records=result.records[:limit],
            errors=result.errors,
        )

    return result
