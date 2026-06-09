"""
app/services/document.py
─────────────────────────
Document processing pipeline service.

Orchestrates:
  1. Save file to disk
  2. Create Document DB record
  3. Extract text
  4. Chunk text
  5. Generate embeddings
  6. Insert DocumentChunk records
  7. Index vectors in FAISS
  8. Update Document status → "ready"
"""
from __future__ import annotations
import logging
from pathlib import Path
from typing import List
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.document import Document, DocumentChunk
from app.repositories.document import ChunkRepository, DocumentRepository
from app.services.embedding import get_embedding_service
from app.services.text_processing import extract_text
from app.utils.file_utils import get_file_extension, get_upload_path
from app.utils.text_utils import clean_text, split_into_chunks
from app.vector_store.faiss_store import get_user_index, invalidate_user_index
from app.core.config import settings

logger = logging.getLogger(__name__)


async def process_and_index_document(
    file_bytes: bytes,
    original_filename: str,
    owner_id: UUID,
    db: AsyncSession,
) -> Document:
    """
    Full pipeline: save → extract → chunk → embed → index → persist.

    Returns the created Document ORM object.
    """
    doc_repo = DocumentRepository(db)
    chunk_repo = ChunkRepository(db)

    file_type = get_file_extension(original_filename)

    # ── 1. Save file ──────────────────────────────────────────────────────
    save_path = get_upload_path(str(owner_id), original_filename)
    save_path.write_bytes(file_bytes)
    logger.info("File saved", extra={"path": str(save_path)})

    # ── 2. Create Document record (status=processing) ────────────────────
    doc = await doc_repo.create({
        "filename": save_path.name,
        "original_filename": original_filename,
        "file_type": file_type,
        "file_size": len(file_bytes),
        "file_path": str(save_path),
        "status": "processing",
        "owner_id": owner_id,
    })
    await db.commit()

    try:
        # ── 3. Extract text ───────────────────────────────────────────────
        paged_text = extract_text(save_path, file_type)
        page_count = len(paged_text)

        # ── 4. Chunk text ─────────────────────────────────────────────────
        all_chunk_data: List[dict] = []
        chunk_index = 0
        for page_num, page_text in paged_text:
            cleaned = clean_text(page_text)
            raw_chunks = split_into_chunks(
                cleaned,
                chunk_size=settings.CHUNK_SIZE,
                overlap=settings.CHUNK_OVERLAP,
            )
            for raw_chunk in raw_chunks:
                all_chunk_data.append({
                    "content": raw_chunk,
                    "chunk_index": chunk_index,
                    "page_number": page_num,
                    "document_id": doc.id,
                    "embedding_model": settings.EMBEDDING_MODEL,
                })
                chunk_index += 1

        if not all_chunk_data:
            raise ValueError("No text could be extracted from the document.")

        # ── 5. Generate embeddings in batch ───────────────────────────────
        embedding_svc = get_embedding_service()
        texts = [c["content"] for c in all_chunk_data]
        embeddings = embedding_svc.embed_batch(texts)

        # ── 6. Insert DocumentChunk rows ──────────────────────────────────
        created_chunks: List[DocumentChunk] = []
        for chunk_data in all_chunk_data:
            chunk = await chunk_repo.create(chunk_data)
            created_chunks.append(chunk)
        await db.flush()

        # ── 7. Index in FAISS ─────────────────────────────────────────────
        import numpy as np
        chunk_ids = [str(c.id) for c in created_chunks]
        user_index = get_user_index(str(owner_id))
        user_index.add_vectors(chunk_ids, embeddings.astype(np.float32))

        # ── 8. Update Document → ready ────────────────────────────────────
        await doc_repo.update(doc, {
            "status": "ready",
            "page_count": page_count,
            "chunk_count": len(created_chunks),
        })
        await db.commit()
        logger.info("Document indexed", extra={
            "doc_id": str(doc.id), "chunks": len(created_chunks), "pages": page_count
        })

    except Exception as exc:
        logger.error("Document processing failed", extra={"doc_id": str(doc.id), "error": str(exc)})
        await doc_repo.update(doc, {"status": "failed", "error_message": str(exc)})
        await db.commit()
        raise

    return doc


async def delete_document_and_vectors(
    doc: Document,
    owner_id: UUID,
    db: AsyncSession,
) -> None:
    """Delete DB records, FAISS vectors, and the file on disk."""
    chunk_repo = ChunkRepository(db)
    doc_repo = DocumentRepository(db)

    # Collect chunk IDs before deleting DB rows
    chunks = await chunk_repo.get_by_document(doc.id)
    chunk_ids = [str(c.id) for c in chunks]

    # Remove from FAISS
    if chunk_ids:
        user_index = get_user_index(str(owner_id))
        user_index.remove_by_chunk_ids(chunk_ids)
        invalidate_user_index(str(owner_id))

    # Remove file from disk
    file_path = Path(doc.file_path)
    if file_path.exists():
        file_path.unlink()

    # Delete DB records (cascade handles chunks)
    await doc_repo.delete(doc)
    await db.commit()
    logger.info("Document deleted", extra={"doc_id": str(doc.id)})
