from __future__ import annotations

import json
import os
import sqlite3
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core import (
    DEFAULT_RUNBOOK_DIR,
    AnalyzeRequest,
    IncidentAnalysis,
    TraceStep,
    analyze_incident,
    load_runbooks,
)


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.getenv("DATABASE_PATH", ROOT / "instance" / "incidents.db"))
STATIC_DIR = ROOT / "app" / "static"


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS incidents (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                severity TEXT NOT NULL,
                created_at TEXT NOT NULL,
                payload TEXT NOT NULL
            )
            """
        )


def store_analysis(analysis: IncidentAnalysis) -> None:
    with connect() as connection:
        connection.execute(
            "INSERT INTO incidents (id, title, severity, created_at, payload) VALUES (?, ?, ?, ?, ?)",
            (
                analysis.id,
                analysis.title,
                analysis.severity,
                analysis.created_at,
                analysis.model_dump_json(),
            ),
        )


init_db()
app = FastAPI(
    title="Grounded Incident Copilot",
    description="Evidence-grounded incident triage with local retrieval, traceability, and evals.",
    version="1.0.0",
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; "
        "connect-src 'self'; frame-ancestors 'none'"
    )
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.exception_handler(ValueError)
async def invalid_input_handler(_request: Request, exc: ValueError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.get("/api/health")
def health() -> dict[str, object]:
    provider = os.getenv("AI_PROVIDER", "demo").lower()
    return {
        "status": "ok",
        "provider": provider if provider in {"demo", "openai"} else "demo",
        "runbooks": len(load_runbooks(DEFAULT_RUNBOOK_DIR)),
    }


@app.post("/api/analyze", response_model=IncidentAnalysis)
def analyze(request: AnalyzeRequest) -> IncidentAnalysis:
    analysis = analyze_incident(request)
    started = time.perf_counter()
    store_analysis(analysis)
    analysis.trace.append(
        TraceStep(
            name="persist",
            status="ok",
            latency_ms=round((time.perf_counter() - started) * 1000),
            detail="Saved the complete analysis as one SQLite record.",
        )
    )
    # Replace the first write so history includes the persistence trace returned by the API.
    with connect() as connection:
        connection.execute(
            "UPDATE incidents SET payload = ? WHERE id = ?",
            (analysis.model_dump_json(), analysis.id),
        )
    return analysis


@app.get("/api/incidents", response_model=list[IncidentAnalysis])
def list_incidents(limit: int = Query(default=10, ge=1, le=50)) -> list[IncidentAnalysis]:
    with connect() as connection:
        rows = connection.execute(
            "SELECT payload FROM incidents ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [IncidentAnalysis.model_validate(json.loads(row["payload"])) for row in rows]


@app.get("/api/incidents/{incident_id}", response_model=IncidentAnalysis)
def get_incident(incident_id: str) -> IncidentAnalysis:
    with connect() as connection:
        row = connection.execute(
            "SELECT payload FROM incidents WHERE id = ?", (incident_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return IncidentAnalysis.model_validate(json.loads(row["payload"]))


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
