"""app/schemas/common.py — Shared response envelopes."""
from __future__ import annotations
from typing import Any, Optional
from pydantic import BaseModel


class MessageResponse(BaseModel):
    message: str
    success: bool = True


class ErrorResponse(BaseModel):
    detail: str
    code: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    version: str
    database: str
    vector_store: str
