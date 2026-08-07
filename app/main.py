from fastapi import FastAPI

app = FastAPI(
    title="LogSentinel",
    description="Log ingestion and anomaly-detection pipeline",
    version="0.1.0",
)


@app.get("/health", tags=["infra"])
async def health_check() -> dict:
    """Liveness probe — returns 200 with a simple status payload."""
    return {"status": "ok"}
