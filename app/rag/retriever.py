"""app/rag/retriever.py — Semantic chunk retrieval with full error handling."""
from __future__ import annotations
import logging
from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.repositories.document import ChunkRepository, DocumentRepository
from app.services.embedding import get_embedding_service
from app.vector_store.faiss_store import get_user_index

logger = logging.getLogger(__name__)


class RetrievedChunk:
    __slots__ = ("chunk_id", "document_id", "document_name", "content",
                 "page_number", "chunk_index", "similarity_score")

    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


async def retrieve_relevant_chunks(
    query: str,
    user_id: UUID,
    db: AsyncSession,
    top_k: int = None,
    document_id: Optional[UUID] = None,
    similarity_threshold: float = None,
) -> List[RetrievedChunk]:

    top_k     = top_k or settings.TOP_K_RESULTS
    threshold = similarity_threshold if similarity_threshold is not None else settings.SIMILARITY_THRESHOLD

    # ── Embed query ───────────────────────────────────────────────────────
    try:
        embedding_svc = get_embedding_service()
        query_vector  = embedding_svc.embed_query(query)
    except Exception as exc:
        raise RuntimeError(f"Embedding failed: {exc}") from exc

    # ── Search FAISS ──────────────────────────────────────────────────────
    user_index = get_user_index(str(user_id))

    if user_index.total_vectors == 0:
        logger.info("FAISS index is empty for user %s — no documents indexed yet", user_id)
        return []

    raw_results = user_index.search(query_vector, top_k=top_k * 3)

    if not raw_results:
        logger.info("FAISS returned no results for user %s", user_id)
        return []

    logger.debug("FAISS raw results: %d candidates, threshold=%.3f", len(raw_results), threshold)

    # ── Threshold filter ──────────────────────────────────────────────────
    raw_results = [(cid, score) for cid, score in raw_results if score >= threshold]
    if not raw_results:
        logger.info(
            "All %d candidates below similarity threshold %.3f — "
            "try lowering SIMILARITY_THRESHOLD in .env (current: %.3f)",
            len(raw_results), threshold, settings.SIMILARITY_THRESHOLD,
        )
        return []

    # ── Load chunk + document metadata ───────────────────────────────────
    try:
        chunk_ids = [UUID(cid) for cid, _ in raw_results]
    except (ValueError, AttributeError) as exc:
        logger.error("Invalid chunk UUID in FAISS metadata: %s", exc)
        return []

    chunk_repo = ChunkRepository(db)
    doc_repo   = DocumentRepository(db)
    chunks     = await chunk_repo.get_by_ids(chunk_ids)

    if not chunks:
        logger.warning("FAISS returned chunk IDs that no longer exist in DB — index may be stale")
        return []

    chunk_map      = {str(c.id): c for c in chunks}
    doc_cache: dict = {}
    filter_doc_id  = str(document_id) if document_id else None  # str comparison avoids UUID type mismatch

    results: List[RetrievedChunk] = []
    for chunk_id_str, score in raw_results:
        chunk = chunk_map.get(chunk_id_str)
        if not chunk:
            continue

        # Filter by document scope
        if filter_doc_id and str(chunk.document_id) != filter_doc_id:
            continue

        # Load document metadata (cached)
        doc_id_str = str(chunk.document_id)
        if doc_id_str not in doc_cache:
            doc_cache[doc_id_str] = await doc_repo.get(chunk.document_id)
        doc = doc_cache[doc_id_str]
        if not doc:
            continue

        results.append(RetrievedChunk(
            chunk_id=str(chunk.id),
            document_id=str(chunk.document_id),
            document_name=doc.original_filename,
            content=chunk.content,
            page_number=chunk.page_number,
            chunk_index=chunk.chunk_index,
            similarity_score=score,
        ))
        if len(results) >= top_k:
            break

    logger.info(
        "Retrieval done: %d chunks returned (user=%s, doc_filter=%s)",
        len(results), user_id, filter_doc_id,
    )
    return results
