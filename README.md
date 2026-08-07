# LogSentinel

> **Week 1 — Foundations & Data Pipeline**

An offline-first log ingestion and anomaly-detection pipeline. Ingests raw log files, normalises them into structured records, and (in later weeks) clusters and explains anomalies using a local SLM.

---

## Project Structure

```
logsentinel/
├── app/
│   ├── __init__.py
│   ├── main.py            # FastAPI entrypoint
│   ├── ingestion/         # Parsers, normalizers, loaders
│   │   └── __init__.py
│   └── schemas/           # Pydantic models
│       └── __init__.py
├── tests/
│   └── __init__.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .gitignore
```

---

## Quick Start

### Option A — Docker (recommended)

```bash
docker compose up --build
```

The API is now live at <http://localhost:8000>.  
Interactive docs: <http://localhost:8000/docs>

### Option B — Local (virtualenv)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

---

## Endpoints

| Method | Path      | Description              |
|--------|-----------|--------------------------|
| GET    | `/health` | Liveness probe           |
| GET    | `/docs`   | Swagger UI (auto-generated) |

---

## Running Tests

```bash
pytest -v
```

---

## Roadmap

| Week | Focus |
|------|-------|
| ✅ 1  | Foundations — FastAPI skeleton, Docker, ingestion pipeline |
| 2    | Normalisation schemas + upload endpoint |
| 3    | Embeddings + vector store |
| 4    | Clustering & anomaly detection |
| 5    | Local SLM integration |
| 6    | UI + end-to-end demo |
