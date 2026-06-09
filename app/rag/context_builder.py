"""app/rag/context_builder.py — Assemble retrieved chunks into an LLM context."""
from __future__ import annotations
from typing import List
from app.core.config import settings
from app.rag.retriever import RetrievedChunk


def build_context(chunks: List[RetrievedChunk], max_chars: int = None) -> str:
    """
    Concatenate chunks into a numbered context block.

    Each chunk is labelled with its source and page so the LLM can
    reference it in its answer.
    """
    max_chars = max_chars or settings.MAX_CONTEXT_LENGTH
    parts: List[str] = []
    total = 0

    for i, chunk in enumerate(chunks, start=1):
        page_info = f", Page {chunk.page_number}" if chunk.page_number else ""
        header = f"[Source {i}: {chunk.document_name}{page_info}]"
        entry = f"{header}\n{chunk.content}\n"
        if total + len(entry) > max_chars:
            break
        parts.append(entry)
        total += len(entry)

    return "\n".join(parts)


def build_prompt(question: str, context: str) -> str:
    """
    Build the full prompt sent to the LLM.

    Instructions enforce document-grounded answers and explicit "I don't know"
    when the context doesn't contain the answer.
    """
    return f"""You are an AI assistant that answers questions strictly based on the provided document excerpts.

CONTEXT FROM DOCUMENTS:
{context}

INSTRUCTIONS:
- Answer ONLY using the information in the context above.
- If the context does not contain enough information, say: "I don't have enough information in the uploaded documents to answer this question."
- Be concise and factual.
- Do NOT hallucinate or add information not present in the context.

QUESTION: {question}

ANSWER:"""
