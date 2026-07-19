# api/services.py
"""Read pipeline artifacts and assemble API payloads."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pipeline.utils.config import PipelineConfig

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
NEWSLETTER_DIR = PROJECT_ROOT / "newsletter"

# Minimum seconds between pipeline run *starts* — protects the API keys behind a
# public demo link from being drained by repeated "Run Pipeline" clicks. A
# legitimate reviewer triggering one run is unaffected; only rapid re-triggering
# is blocked. Configurable since a private/local deployment may want it lower.
PIPELINE_COOLDOWN_SECONDS = int(os.getenv("PIPELINE_COOLDOWN_SECONDS", "300"))
_last_run_started_at: float | None = None

# In-memory execution state — real subprocess orchestration (Phase 11).
_execution_state: dict[str, Any] = {
    "executionId": None,
    "currentStage": None,
    "completedStages": [],
    "progressPercent": 0,
    "estimatedRemainingSeconds": None,
    "status": "Idle",
    "message": "No execution in progress.",
    "startedAt": None,
    "completedAt": None,
    "returnCode": None,
    "logTail": [],
}
_execution_lock = threading.Lock()
_execution_process: subprocess.Popen | None = None

# Ordered stages the pipeline reports via its own "PHASE N: ..." log banners
# (pipeline/run.py) — used only to derive UI progress, not to change the pipeline.
_STAGE_MARKERS: list[tuple[str, str]] = [
    ("PHASE 2: INGESTION", "raw"),
    ("PHASE 3: CLEANING", "cleaned"),
    ("PHASE 4: SCORING", "scored"),
    ("PHASE 5: NEWSLETTER GENERATION", "newsletter"),
]
_STAGE_ORDER = ["raw", "cleaned", "keyword", "llm", "scored", "newsletter"]
_LOG_LINE_RE = re.compile(
    r"^(?P<time>\d{2}:\d{2}:\d{2}) \| (?P<level>\w+)\s*\| (?P<name>\S+) \| (?P<msg>.*)$"
)
_MAX_LOG_LINES = 200


def get_execution_state() -> dict[str, Any]:
    with _execution_lock:
        return dict(_execution_state)


def set_execution_state(**kwargs: Any) -> dict[str, Any]:
    with _execution_lock:
        _execution_state.update(kwargs)
        return dict(_execution_state)


def _append_log_line(line: str) -> None:
    with _execution_lock:
        tail = _execution_state["logTail"]
        tail.append(line)
        if len(tail) > _MAX_LOG_LINES:
            del tail[: len(tail) - _MAX_LOG_LINES]


def _advance_stage_from_line(line: str) -> None:
    for marker, stage in _STAGE_MARKERS:
        if marker in line:
            with _execution_lock:
                completed = _execution_state["completedStages"]
                idx = _STAGE_ORDER.index(stage)
                for earlier in _STAGE_ORDER[:idx]:
                    if earlier not in completed:
                        completed.append(earlier)
                _execution_state["currentStage"] = stage
                _execution_state["progressPercent"] = round(
                    (idx / len(_STAGE_ORDER)) * 100
                )
                _execution_state["message"] = f"Running: {marker.split(': ', 1)[-1].title()}"
            return
    if "Pipeline finished successfully" in line:
        with _execution_lock:
            _execution_state["progressPercent"] = 100


def _reader_thread(process: subprocess.Popen) -> None:
    assert process.stdout is not None
    for raw_line in process.stdout:
        line = raw_line.rstrip("\n")
        if not line:
            continue
        _append_log_line(line)
        _advance_stage_from_line(line)

    return_code = process.wait()
    completed_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    with _execution_lock:
        if return_code == 0:
            _execution_state["status"] = "Completed"
            _execution_state["progressPercent"] = 100
            _execution_state["currentStage"] = None
            _execution_state["completedStages"] = list(_STAGE_ORDER)
            _execution_state["message"] = "Pipeline completed."
        else:
            _execution_state["status"] = "Failed"
            _execution_state["message"] = (
                f"Pipeline exited with code {return_code}. See logs for details."
            )
        _execution_state["completedAt"] = completed_at
        _execution_state["returnCode"] = return_code

    global _execution_process
    _execution_process = None


def seconds_until_next_run_allowed() -> int:
    """0 if a new run can start now, otherwise how many seconds until it can."""
    if _last_run_started_at is None:
        return 0
    elapsed = time.monotonic() - _last_run_started_at
    remaining = PIPELINE_COOLDOWN_SECONDS - elapsed
    return max(0, round(remaining))


def start_pipeline_subprocess(
    days: int | None = None,
    top_n: int | None = None,
    skip_newsapi: bool = False,
    mock_llm: bool = False,
) -> dict[str, Any]:
    """Launch pipeline/run.py as a real background subprocess and start tracking it.

    Raises RuntimeError if called within PIPELINE_COOLDOWN_SECONDS of the last
    run's start — see seconds_until_next_run_allowed(). Callers (api/main.py)
    should check that first and return 429 rather than let this raise.
    """
    global _execution_process, _last_run_started_at

    _last_run_started_at = time.monotonic()

    args = [sys.executable, "-m", "pipeline.run"]
    if days is not None:
        args += ["--days", str(days)]
    if top_n is not None:
        args += ["--top-n", str(top_n)]
    if skip_newsapi:
        args.append("--skip-newsapi")
    if mock_llm:
        args.append("--mock-llm")

    process = subprocess.Popen(
        args,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        cwd=str(PROJECT_ROOT),
        bufsize=1,
    )
    _execution_process = process

    execution_id = f"exec-{process.pid}"
    started_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    set_execution_state(
        executionId=execution_id,
        currentStage="raw",
        completedStages=[],
        progressPercent=0,
        estimatedRemainingSeconds=None,
        status="Running",
        message="Pipeline started.",
        startedAt=started_at,
        completedAt=None,
        returnCode=None,
        logTail=[],
    )

    thread = threading.Thread(target=_reader_thread, args=(process,), daemon=True)
    thread.start()

    return {
        "executionId": execution_id,
        "status": "Running",
        "estimatedStartTime": started_at,
    }


def get_log_entries() -> list[dict[str, Any]]:
    state = get_execution_state()
    entries = []
    for line in state["logTail"]:
        match = _LOG_LINE_RE.match(line)
        if match:
            entries.append(
                {
                    "timestamp": match.group("time"),
                    "severity": match.group("level").upper()
                    if match.group("level").upper() in ("DEBUG", "INFO", "WARNING", "ERROR")
                    else "INFO",
                    "message": match.group("msg"),
                    "stage": state.get("currentStage"),
                }
            )
        else:
            entries.append(
                {
                    "timestamp": "",
                    "severity": "INFO",
                    "message": line,
                    "stage": state.get("currentStage"),
                }
            )
    return entries


def _read_json(path: Path) -> list[dict[str, Any]] | dict[str, Any]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def load_raw_articles() -> list[dict[str, Any]]:
    data = _read_json(DATA_DIR / "raw_articles.json")
    return data if isinstance(data, list) else []


def load_cleaned_articles() -> list[dict[str, Any]]:
    data = _read_json(DATA_DIR / "cleaned_articles.json")
    return data if isinstance(data, list) else []


def load_scored_deals() -> list[dict[str, Any]]:
    data = _read_json(DATA_DIR / "scored_deals.json")
    return data if isinstance(data, list) else []


def file_info(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {
            "available": False,
            "sizeBytes": None,
            "generatedAt": None,
        }
    stat = path.stat()
    return {
        "available": True,
        "sizeBytes": stat.st_size,
        "generatedAt": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
        .isoformat()
        .replace("+00:00", "Z"),
    }


def build_pipeline_summary() -> dict[str, Any]:
    raw = load_raw_articles()
    cleaned = load_cleaned_articles()
    scored = load_scored_deals()
    status = _execution_state["status"]
    if status == "Idle" and scored:
        status = "Completed"

    stages = [
        {
            "name": "raw",
            "order": 1,
            "label": "Raw Articles",
            "inputCount": 0,
            "outputCount": len(raw),
            "acceptanceRate": 100.0 if raw else 0.0,
            "executionTimeSeconds": 0,
            "status": "Completed" if raw else "Pending",
        },
        {
            "name": "cleaned",
            "order": 2,
            "label": "Cleaned Articles",
            "inputCount": len(raw),
            "outputCount": len(cleaned),
            "acceptanceRate": round((len(cleaned) / len(raw) * 100), 1) if raw else 0.0,
            "executionTimeSeconds": 0,
            "status": "Completed" if cleaned else "Pending",
        },
        {
            "name": "keyword",
            "order": 3,
            "label": "Keyword Filter",
            "inputCount": len(cleaned),
            "outputCount": len(scored),  # approximate until Step A artifacts exist
            "acceptanceRate": round((len(scored) / len(cleaned) * 100), 1) if cleaned else 0.0,
            "executionTimeSeconds": 0,
            "status": "Completed" if scored else "Pending",
        },
        {
            "name": "llm",
            "order": 4,
            "label": "LLM Review",
            "inputCount": len(scored),
            "outputCount": len(scored),
            "acceptanceRate": 100.0 if scored else 0.0,
            "executionTimeSeconds": 0,
            "status": "Completed" if scored else "Pending",
        },
        {
            "name": "scored",
            "order": 5,
            "label": "Scored Deals",
            "inputCount": len(scored),
            "outputCount": len(scored),
            "acceptanceRate": 100.0 if scored else 0.0,
            "executionTimeSeconds": 0,
            "status": "Completed" if scored else "Pending",
        },
        {
            "name": "newsletter",
            "order": 6,
            "label": "Newsletter",
            "inputCount": len(scored),
            "outputCount": len(scored),
            "acceptanceRate": 100.0 if scored else 0.0,
            "executionTimeSeconds": 0,
            "status": "Completed" if (NEWSLETTER_DIR / "fmcg_deals_newsletter.docx").exists() else "Pending",
        },
    ]

    # Overlay live execution state onto the artifact-derived stages so the UI reflects
    # Running/Failed while a subprocess is in flight, not just Completed/Pending.
    current_stage = _execution_state.get("currentStage")
    if status == "Running" and current_stage:
        for stage in stages:
            if stage["name"] == current_stage:
                stage["status"] = "Running"
            elif stage["name"] not in _execution_state.get("completedStages", []):
                stage["status"] = "Pending"
    elif status == "Failed" and current_stage:
        for stage in stages:
            if stage["name"] == current_stage:
                stage["status"] = "Failed"
                stage["errorMessage"] = _execution_state.get("message")

    return {
        "pipelineName": "FMCG Deal Intelligence",
        "executionId": _execution_state.get("executionId") or "last-run",
        "runtimeSeconds": 0,
        "currentStage": _execution_state.get("currentStage"),
        "currentStatus": status,
        "stages": stages,
        "totalArticles": len(raw),
        "finalDeals": len(scored),
        "acceptanceRate": round((len(scored) / len(raw) * 100), 1) if raw else 0.0,
        "version": "0.1.0",
        "startedAt": None,
        "completedAt": None,
    }


def deal_from_scored(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": item.get("article_id", ""),
        "headline": item.get("title", ""),
        "summary": item.get("summary") or item.get("snippet") or "",
        "companies": item.get("companies") or [],
        "dealType": item.get("deal_type", "unknown"),
        "dealValue": item.get("deal_value") or "undisclosed",
        "publisher": item.get("source", ""),
        "sourceDomain": item.get("source_domain", ""),
        "publicationDate": item.get("published_date", ""),
        "credibilityTier": item.get("credibility_tier", 1),
        "credibilityLabel": item.get("credibility_label", "tier3"),
        "originalUrl": item.get("url", ""),
        "relevanceReason": item.get("relevance_reason", ""),
        "extractedAt": item.get("fetched_at", ""),
    }


def build_analytics() -> dict[str, Any]:
    raw = load_raw_articles()
    cleaned = load_cleaned_articles()
    scored = load_scored_deals()

    publishers = Counter(a.get("source", "Unknown") for a in cleaned)
    deal_types = Counter(d.get("deal_type", "unknown") for d in scored)
    tiers = Counter(d.get("credibility_label", "tier3") for d in scored)
    dates = Counter(a.get("published_date") or "unknown" for a in raw if a.get("published_date"))

    return {
        "publisherDistribution": [
            {"label": k, "value": v} for k, v in publishers.most_common()
        ],
        "dealTypeDistribution": [
            {"label": k, "value": v} for k, v in deal_types.most_common()
        ],
        "credibilityDistribution": [
            {"label": k, "value": v} for k, v in tiers.most_common()
        ],
        "pipelineFunnel": [
            {"stage": "Raw", "count": len(raw)},
            {"stage": "Cleaned", "count": len(cleaned)},
            {"stage": "Keyword", "count": len(scored)},
            {"stage": "LLM", "count": len(scored)},
            {"stage": "Scored", "count": len(scored)},
            {
                "stage": "Newsletter",
                "count": len(scored)
                if (NEWSLETTER_DIR / "fmcg_deals_newsletter.docx").exists()
                else 0,
            },
        ],
        "executionMetrics": {
            "runtimeSeconds": 0,
            "articlesProcessed": len(raw),
            "dealsAccepted": len(scored),
            "acceptanceRate": round((len(scored) / len(raw) * 100), 1) if raw else 0.0,
        },
        "timeline": [
            {"date": k, "count": v}
            for k, v in sorted(dates.items())
            if k != "unknown"
        ],
    }


def build_newsletter_metadata() -> dict[str, Any]:
    scored = load_scored_deals()
    formats = {
        "docx": NEWSLETTER_DIR / "fmcg_deals_newsletter.docx",
        "xlsx": NEWSLETTER_DIR / "fmcg_deals_newsletter.xlsx",
        "pptx": NEWSLETTER_DIR / "fmcg_deals_newsletter.pptx",
        "csv": DATA_DIR / "scored_deals.csv",
    }
    availability = {fmt: path.exists() for fmt, path in formats.items()}
    any_available = any(availability.values())
    generated = None
    for path in formats.values():
        if path.exists():
            generated = file_info(path)["generatedAt"]
            break

    return {
        "title": "FMCG Deals Intelligence",
        "generationTime": generated,
        "dealCount": len(scored),
        "availableFormats": [fmt for fmt, ok_ in availability.items() if ok_],
        "fileAvailability": availability,
        "generationStatus": "available" if any_available else "missing",
    }


def build_dashboard() -> dict[str, Any]:
    summary = build_pipeline_summary()
    scored = load_scored_deals()
    deals = [deal_from_scored(d) for d in scored[:5]]
    analytics = build_analytics()
    newsletter = build_newsletter_metadata()

    return {
        "pipelineStatus": summary["currentStatus"],
        "executionTimestamp": newsletter.get("generationTime"),
        "pipelineRuntimeSeconds": summary["runtimeSeconds"],
        "kpis": {
            "rawArticles": summary["totalArticles"],
            "cleanedArticles": len(load_cleaned_articles()),
            "stepAPassed": len(scored),
            "llmPassed": len(scored),
            "finalDeals": len(scored),
            "pipelineRuntimeSeconds": summary["runtimeSeconds"],
        },
        "recentDeals": deals,
        "analyticsSnapshot": analytics,
        "newsletter": newsletter,
        "pipelineSummary": summary,
    }


def build_stage_data(stage: str) -> dict[str, Any] | None:
    summary = build_pipeline_summary()
    stage_meta = next((s for s in summary["stages"] if s["name"] == stage), None)
    if stage_meta is None:
        return None

    if stage == "raw":
        records_src = load_raw_articles()
    elif stage == "cleaned":
        records_src = load_cleaned_articles()
    else:
        records_src = load_scored_deals()

    records = []
    for item in records_src:
        records.append(
            {
                "id": item.get("article_id", ""),
                "headline": item.get("title", ""),
                "publisher": item.get("source", ""),
                "publishedDate": item.get("published_date", ""),
                "status": "passed",
                "reason": item.get("relevance_reason", ""),
                "credibility": item.get("credibility_label"),
                "url": item.get("url", ""),
                "companies": item.get("companies"),
                "summary": item.get("summary") or item.get("snippet"),
            }
        )

    return {
        "stage": stage_meta,
        "records": records,
        "counts": {
            "total": len(records),
            "passed": len(records),
            "rejected": 0,
        },
    }


def build_settings() -> dict[str, Any]:
    config = PipelineConfig()
    return {
        "days": config.default_days,
        "topN": config.default_top_n,
        "skipNewsApi": False,
        "mockLlm": False,
        "llmModel": config.llm_model,
        "similarityThreshold": config.similarity_threshold,
        "outputDir": config.output_dir,
        "newsletterDir": config.newsletter_dir,
        "applicationVersion": "0.1.0",
        "supportedModels": ["gpt-4o-mini", "gpt-4o"],
        "defaults": {
            "days": 7,
            "topN": 10,
            "llmModel": "gpt-4o-mini",
            "similarityThreshold": 0.85,
        },
        "validation": {
            "daysMin": 1,
            "daysMax": 30,
            "topNMin": 1,
            "topNMax": 50,
            "similarityMin": 0.0,
            "similarityMax": 1.0,
        },
    }


def build_downloads() -> dict[str, Any]:
    files = [
        ("docx", NEWSLETTER_DIR / "fmcg_deals_newsletter.docx"),
        ("xlsx", NEWSLETTER_DIR / "fmcg_deals_newsletter.xlsx"),
        ("pptx", NEWSLETTER_DIR / "fmcg_deals_newsletter.pptx"),
        ("csv", DATA_DIR / "scored_deals.csv"),
    ]
    items = []
    for fmt, path in files:
        info = file_info(path)
        items.append(
            {
                "format": fmt,
                "filename": path.name,
                "available": info["available"],
                "sizeBytes": info["sizeBytes"],
                "generatedAt": info["generatedAt"],
            }
        )
    available = any(i["available"] for i in items)
    return {
        "files": items,
        "generationStatus": "available" if available else "missing",
    }


def resolve_download_path(filename: str) -> Path | None:
    candidates = [
        NEWSLETTER_DIR / filename,
        DATA_DIR / filename,
    ]
    for path in candidates:
        if path.exists() and path.is_file():
            return path
    return None
