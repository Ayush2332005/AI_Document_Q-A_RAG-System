"""app/rag/pipeline.py — End-to-end RAG pipeline."""
from __future__ import annotations
import logging
from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.rag.context_builder import build_context, build_prompt
from app.rag.generator import get_generator
from app.rag.retriever import RetrievedChunk, retrieve_relevant_chunks
from app.schemas.chat import AskResponse, SourceCitation
from app.utils.text_utils import truncate_text

logger = logging.getLogger(__name__)

NO_CONTEXT_ANSWER = (
    "I could not find relevant information in your uploaded documents to answer this question. "
    "Please make sure the document is uploaded and in 'ready' status, "
    "or try rephrasing your question."
)


async def run_rag_pipeline(
    question: str,
    user_id: UUID,
    db: AsyncSession,
    document_id: Optional[UUID] = None,
) -> AskResponse:

    # ── Step 1: Retrieve relevant chunks ──────────────────────────────────
    logger.info("RAG pipeline start", extra={"question": question[:80], "doc_id": str(document_id)})

    chunks: List[RetrievedChunk] = await retrieve_relevant_chunks(
        query=question,
        user_id=user_id,
        db=db,
        document_id=document_id,
    )

    if not chunks:
        logger.info("No relevant chunks found — returning no-context answer")
        return AskResponse(
            question=question,
            answer=NO_CONTEXT_ANSWER,
            sources=[],
            chunks_retrieved=0,
            llm_model="none",
        )

    logger.info("Chunks retrieved", extra={"count": len(chunks)})

    # ── Step 2: Build context and prompt ──────────────────────────────────
    context = build_context(chunks)
    prompt  = build_prompt(question, context)
    logger.debug("Prompt built", extra={"prompt_len": len(prompt)})

    # ── Step 3: Call LLM ──────────────────────────────────────────────────
    try:
        generator = get_generator()
        raw_answer = generator.generate(prompt)
        logger.info("LLM answered", extra={"model": generator.model_name, "answer_len": len(raw_answer)})
    except Exception as exc:
        logger.error("LLM generation failed: %s", str(exc), exc_info=True)
        # Re-raise so the router can return a proper 500 with the real error
        raise RuntimeError(f"LLM generation failed ({type(exc).__name__}): {str(exc)}") from exc

    # ── Step 4: Build citations ───────────────────────────────────────────
    sources = [
        SourceCitation(
            chunk_id=c.chunk_id,
            document_name=c.document_name,
            page_number=c.page_number,
            chunk_index=c.chunk_index,
            similarity_score=round(c.similarity_score, 4),
            excerpt=truncate_text(c.content, max_chars=200),
        )
        for c in chunks
    ]

    return AskResponse(
        question=question,
        answer=raw_answer,
        sources=sources,
        chunks_retrieved=len(chunks),
        llm_model=generator.model_name,
    )
