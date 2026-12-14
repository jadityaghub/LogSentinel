from fastapi import FastAPI

from app.routers.logs import router as logs_router

app = FastAPI(
    title="LogSentinel",
    description="Log ingestion and anomaly-detection pipeline",
    version="0.2.0",
)

app.include_router(logs_router)


@app.get("/health", tags=["infra"])
async def health_check() -> dict:
    """Liveness probe — returns 200 with a simple status payload."""
    return {"status": "ok"}
