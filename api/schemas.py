# api/schemas.py
"""Response envelopes and shared models matching docs/frontend/05.md."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")

API_VERSION = "0.1.0"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class ErrorBody(BaseModel):
    code: str
    message: str
    details: str | None = None


class SuccessEnvelope(BaseModel, Generic[T]):
    success: bool = True
    timestamp: str = Field(default_factory=utc_now)
    version: str = API_VERSION
    data: T


class ErrorEnvelope(BaseModel):
    success: bool = False
    error: ErrorBody


def ok(data: Any) -> dict[str, Any]:
    return SuccessEnvelope(data=data).model_dump()


def fail(code: str, message: str, details: str | None = None) -> dict[str, Any]:
    return ErrorEnvelope(error=ErrorBody(code=code, message=message, details=details)).model_dump()
