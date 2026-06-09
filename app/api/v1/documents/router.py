"""app/api/v1/documents/router.py — Document management endpoints."""
from __future__ import annotations
import logging
from uuid import UUID
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.v1.deps import get_current_user
from app.api.v1.documents.debug import debug_router
from app.db.database import get_db
from app.models.user import User
from app.repositories.document import DocumentRepository
from app.schemas.common import MessageResponse
from app.schemas.document import DocumentListResponse, DocumentResponse, DocumentUploadResponse
from app.services.document import delete_document_and_vectors, process_and_index_document
from app.utils.validators import validate_file_size, validate_upload_file

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/documents", tags=["Documents"])
router.include_router(debug_router)   # Mount debug routes under /documents


@router.post("/upload", response_model=DocumentUploadResponse,
             status_code=status.HTTP_201_CREATED, summary="Upload a document")
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    validate_upload_file(file)
    file_bytes = await validate_file_size(file)

    try:
        doc = await process_and_index_document(
            file_bytes=file_bytes,
            original_filename=file.filename,
            owner_id=current_user.id,
            db=db,
        )
    except Exception as exc:
        logger.error("Document processing failed: %s", str(exc), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Document processing failed: {type(exc).__name__}: {str(exc)}",
        )
    return doc


@router.get("", response_model=DocumentListResponse, summary="List documents")
async def list_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo  = DocumentRepository(db)
    skip  = (page - 1) * page_size
    docs  = await repo.get_by_owner(current_user.id, skip=skip, limit=page_size)
    total = await repo.count_by_owner(current_user.id)
    return DocumentListResponse(documents=docs, total=total, page=page, page_size=page_size)


@router.get("/{document_id}", response_model=DocumentResponse, summary="Get document by ID")
async def get_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = DocumentRepository(db)
    doc  = await repo.get_by_id_and_owner(document_id, current_user.id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return doc


@router.delete("/{document_id}", response_model=MessageResponse, summary="Delete a document")
async def delete_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = DocumentRepository(db)
    doc  = await repo.get_by_id_and_owner(document_id, current_user.id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    await delete_document_and_vectors(doc, current_user.id, db)
    return MessageResponse(message=f"Document '{doc.original_filename}' deleted successfully.")
