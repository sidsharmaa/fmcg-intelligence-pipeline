# api/main.py
"""FastAPI application exposing the frontend contract."""
from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from api.schemas import fail, ok
from api import services

app = FastAPI(
    title="FMCG Deal Intelligence API",
    version="0.1.0",
    description="REST API contract for the frontend.",
)

# Local dev origins are always allowed; a deployed frontend origin is added via
# ALLOWED_ORIGINS (comma-separated), e.g. "https://fmcg-deal-intelligence.vercel.app".
_DEFAULT_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
_extra_origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_DEFAULT_ORIGINS + _extra_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_START_TIME = datetime.now(timezone.utc)


class SettingsUpdate(BaseModel):
    days: int | None = None
    topN: int | None = None
    skipNewsApi: bool | None = None
    mockLlm: bool | None = None
    llmModel: str | None = None
    similarityThreshold: float | None = None
    outputDir: str | None = None
    newsletterDir: str | None = None


class ExecutionStartRequest(BaseModel):
    days: int | None = None
    top_n: int | None = Field(default=None, alias="topN")
    skip_newsapi: bool | None = Field(default=None, alias="skipNewsApi")
    mock_llm: bool | None = Field(default=None, alias="mockLlm")

    model_config = {"populate_by_name": True}


# Runtime settings overlay (stub persistence for prerequisites)
_runtime_settings: dict = {}


@app.get("/api/health")
def health():
    uptime = int((datetime.now(timezone.utc) - _START_TIME).total_seconds())
    state = services.get_execution_state()
    return ok(
        {
            "backendStatus": "online",
            "applicationVersion": "0.1.0",
            "backendVersion": "0.1.0",
            "pipelineStatus": state["status"],
            "uptimeSeconds": uptime,
        }
    )


@app.get("/api/dashboard")
def dashboard():
    return ok(services.build_dashboard())


@app.get("/api/pipeline")
def pipeline():
    return ok(services.build_pipeline_summary())


@app.get("/api/pipeline/{stage}")
def pipeline_stage(stage: str):
    data = services.build_stage_data(stage)
    if data is None:
        return JSONResponse(
            status_code=404,
            content=fail(
                "FILE_NOT_FOUND",
                f"Unknown pipeline stage: {stage}",
                "Valid stages: raw, cleaned, keyword, llm, scored, newsletter",
            ),
        )
    return ok(data)


@app.get("/api/deals")
def deals():
    scored = services.load_scored_deals()
    deal_list = [services.deal_from_scored(d) for d in scored]
    publishers = [d["publisher"] for d in deal_list if d["publisher"]]
    top_publisher = max(set(publishers), key=publishers.count) if publishers else ""
    avg_cred = (
        round(sum(d["credibilityTier"] for d in deal_list) / len(deal_list), 2)
        if deal_list
        else 0
    )
    return ok(
        {
            "deals": deal_list,
            "summary": {
                "totalDeals": len(deal_list),
                "averageCredibility": avg_cred,
                "topPublisher": top_publisher,
                "pipelineDate": datetime.now(timezone.utc).date().isoformat(),
            },
            "pagination": {
                "page": 1,
                "pageSize": max(len(deal_list), 1),
                "total": len(deal_list),
            },
        }
    )


@app.get("/api/analytics")
def analytics():
    return ok(services.build_analytics())


@app.get("/api/settings")
def get_settings():
    base = services.build_settings()
    base.update(_runtime_settings)
    return ok(base)


@app.put("/api/settings")
def put_settings(update: SettingsUpdate):
    payload = update.model_dump(exclude_none=True)
    if "days" in payload and payload["days"] < 1:
        return JSONResponse(
            status_code=422,
            content=fail("INVALID_CONFIGURATION", "days must be at least 1"),
        )
    if "similarityThreshold" in payload:
        value = payload["similarityThreshold"]
        if value < 0 or value > 1:
            return JSONResponse(
                status_code=422,
                content=fail(
                    "INVALID_CONFIGURATION",
                    "similarityThreshold must be between 0 and 1",
                ),
            )
    _runtime_settings.update(payload)
    base = services.build_settings()
    base.update(_runtime_settings)
    return ok(base)


@app.post("/api/execution/start")
def start_execution(body: ExecutionStartRequest | None = None):
    state = services.get_execution_state()
    if state["status"] == "Running":
        return JSONResponse(
            status_code=409,
            content=fail(
                "PIPELINE_RUNNING",
                "A pipeline execution is already running.",
            ),
        )

    cooldown_remaining = services.seconds_until_next_run_allowed()
    if cooldown_remaining > 0:
        return JSONResponse(
            status_code=429,
            content=fail(
                "COOLDOWN_ACTIVE",
                f"Please wait {cooldown_remaining}s before starting another run.",
                "This demo shares a rate-limited API key; runs are throttled to protect it.",
            ),
        )

    body = body or ExecutionStartRequest()
    overlay = _runtime_settings
    result = services.start_pipeline_subprocess(
        days=body.days if body.days is not None else overlay.get("days"),
        top_n=body.top_n if body.top_n is not None else overlay.get("topN"),
        skip_newsapi=body.skip_newsapi
        if body.skip_newsapi is not None
        else overlay.get("skipNewsApi", False),
        mock_llm=body.mock_llm if body.mock_llm is not None else overlay.get("mockLlm", False),
    )
    return ok(result)


@app.get("/api/execution/status")
def execution_status():
    return ok(services.get_execution_state())


@app.get("/api/downloads")
def downloads():
    return ok(services.build_downloads())


@app.get("/api/download/{filename}")
def download_file(filename: str):
    path = services.resolve_download_path(filename)
    if path is None:
        return JSONResponse(
            status_code=404,
            content=fail("FILE_NOT_FOUND", f"File not found: {filename}"),
        )
    return FileResponse(path=path, filename=path.name)


@app.get("/api/logs")
def logs():
    return ok({"entries": services.get_log_entries()})


@app.get("/")
def root():
    return {
        "name": "FMCG Deal Intelligence API",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/api/health",
    }


def run() -> None:
    import uvicorn

    uvicorn.run("api.main:app", host="127.0.0.1", port=8000, reload=True)


if __name__ == "__main__":
    run()
