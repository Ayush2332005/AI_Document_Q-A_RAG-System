"""app/schemas/chat.py — Pydantic schemas for Chat endpoints."""
from __future__ import annotations
from datetime import datetime
from typing import Any, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000, example="What is clustering?")
    document_id: Optional[UUID] = Field(None, description="Scope search to one document; None = all user docs")


class SourceCitation(BaseModel):
    chunk_id: str
    document_name: str
    page_number: Optional[int]
    chunk_index: int
    similarity_score: float
    excerpt: str


class AskResponse(BaseModel):
    question: str
    answer: str
    sources: List[SourceCitation]
    chunks_retrieved: int
    llm_model: str


class ChatHistoryResponse(BaseModel):
    id: UUID
    question: str
    answer: str
    sources: Optional[Any]
    chunks_retrieved: Optional[int]
    llm_model: Optional[str]
    document_id: Optional[UUID]
    created_at: datetime
    model_config = {"from_attributes": True}


class ChatHistoryListResponse(BaseModel):
    history: List[ChatHistoryResponse]
    total: int
