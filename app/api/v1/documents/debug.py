"""
app/api/v1/documents/debug.py
──────────────────────────────
Debug endpoint: GET /api/v1/documents/{id}/debug

Shows the exact state of a document's chunks and FAISS index
so you can diagnose why /ask returns 500 or no results.

Remove this file (or add auth guard) before going to production.
"""
from __future__ import annotations
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.v1.deps import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.repositories.document import ChunkRepository, DocumentRepository
from app.vector_store.faiss_store import get_user_index

debug_router = APIRouter(prefix="/documents", tags=["Debug"])


@debug_router.get("/{document_id}/debug", summary="Debug document indexing state")
async def debug_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Returns a full diagnostic report for a document:
    - DB metadata and status
    - Number of chunks in PostgreSQL
    - Number of vectors in FAISS
    - Sample chunk content
    - Recommended fix if something is wrong
    """
    doc_repo   = DocumentRepository(db)
    chunk_repo = ChunkRepository(db)

    doc = await doc_repo.get_by_id_and_owner(document_id, current_user.id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    chunks     = await chunk_repo.get_by_document(document_id)
    user_index = get_user_index(str(current_user.id))

    sample_chunks = [
        {
            "id": str(c.id),
            "index": c.chunk_index,
            "page": c.page_number,
            "preview": c.content[:120] + "…" if len(c.content) > 120 else c.content,
        }
        for c in chunks[:3]
    ]

    issues = []
    if doc.status != "ready":
        issues.append(f"Document status is '{doc.status}' — must be 'ready' to query.")
    if len(chunks) == 0:
        issues.append("No chunks in PostgreSQL — text extraction or chunking failed.")
    if user_index.total_vectors == 0:
        issues.append("FAISS index is empty — embedding step failed or app was restarted without re-indexing.")
    if len(chunks) > 0 and user_index.total_vectors == 0:
        issues.append("Chunks exist in DB but not in FAISS — re-upload the document to re-index.")

    return {
        "document": {
            "id": str(doc.id),
            "filename": doc.original_filename,
            "status": doc.status,
            "file_type": doc.file_type,
            "file_size_bytes": doc.file_size,
            "page_count": doc.page_count,
            "chunk_count_db": doc.chunk_count,
            "error_message": doc.error_message,
        },
        "indexing": {
            "chunks_in_postgres": len(chunks),
            "vectors_in_faiss": user_index.total_vectors,
            "index_healthy": len(chunks) > 0 and user_index.total_vectors > 0,
        },
        "sample_chunks": sample_chunks,
        "issues": issues,
        "recommendation": (
            "Everything looks good — try /ask again." if not issues
            else " | ".join(issues)
        ),
    }
