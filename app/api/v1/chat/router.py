"""app/api/v1/chat/router.py — Chat endpoints with SQLite-compatible JSON serialisation."""
from __future__ import annotations
import json
import logging
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.v1.deps import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.rag.pipeline import run_rag_pipeline
from app.repositories.chat import ChatRepository
from app.repositories.document import DocumentRepository
from app.schemas.chat import AskRequest, AskResponse, ChatHistoryListResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["Chat / RAG"])


@router.post("/ask", response_model=AskResponse, summary="Ask a question about your documents")
async def ask_question(
    payload: AskRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Validate document ownership + ready status
    if payload.document_id:
        doc_repo = DocumentRepository(db)
        doc = await doc_repo.get_by_id_and_owner(payload.document_id, current_user.id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document {payload.document_id} not found or does not belong to you.",
            )
        if doc.status != "ready":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Document status is '{doc.status}' — must be 'ready' before querying.",
            )

    # Run RAG pipeline
    try:
        response = await run_rag_pipeline(
            question=payload.question,
            user_id=current_user.id,
            db=db,
            document_id=payload.document_id,
        )
    except Exception as exc:
        logger.error("RAG pipeline error: %s", str(exc), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RAG pipeline failed: {type(exc).__name__}: {str(exc)}",
        )

    # Persist to chat_history — store sources as JSON string (SQLite compatible)
    try:
        chat_repo = ChatRepository(db)
        await chat_repo.create({
            "question":         response.question,
            "answer":           response.answer,
            "sources":          json.dumps([s.model_dump() for s in response.sources]),
            "chunks_retrieved": response.chunks_retrieved,
            "llm_model":        response.llm_model,
            "user_id":          str(current_user.id),
            "document_id":      str(payload.document_id) if payload.document_id else None,
        })
        await db.commit()
    except Exception as exc:
        logger.error("Failed to save chat history: %s", str(exc), exc_info=True)
        await db.rollback()

    return response


@router.get("/history", response_model=ChatHistoryListResponse, summary="Get chat history")
async def get_chat_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    chat_repo = ChatRepository(db)
    skip      = (page - 1) * page_size
    history   = await chat_repo.get_by_user(current_user.id, skip=skip, limit=page_size)
    total     = await chat_repo.count_by_user(current_user.id)
    return ChatHistoryListResponse(history=history, total=total)
