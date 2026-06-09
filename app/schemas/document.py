"""app/schemas/document.py — Pydantic schemas for Document endpoints."""
from __future__ import annotations
from datetime import datetime
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class DocumentUploadResponse(BaseModel):
    id: UUID
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    status: str
    owner_id: UUID
    created_at: datetime
    model_config = {"from_attributes": True}


class DocumentResponse(BaseModel):
    id: UUID
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    status: str
    page_count: Optional[int]
    chunk_count: Optional[int]
    title: Optional[str]
    description: Optional[str]
    owner_id: UUID
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int
    page: int
    page_size: int


class ChunkResponse(BaseModel):
    id: UUID
    content: str
    chunk_index: int
    page_number: Optional[int]
    document_id: UUID
    model_config = {"from_attributes": True}
