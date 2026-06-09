"""tests/rag/test_retrieval.py — Unit tests for RAG context builder."""
import pytest
from app.rag.context_builder import build_context, build_prompt
from app.rag.retriever import RetrievedChunk


def _make_chunk(name: str, content: str, page: int = 1, score: float = 0.9) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id="abc-123",
        document_id="doc-1",
        document_name=name,
        content=content,
        page_number=page,
        chunk_index=0,
        similarity_score=score,
    )


def test_build_context_includes_source_header():
    chunks = [_make_chunk("Report.pdf", "Machine learning is powerful.", page=3)]
    context = build_context(chunks)
    assert "Report.pdf" in context
    assert "Page 3" in context
    assert "Machine learning" in context


def test_build_context_respects_max_chars():
    chunks = [_make_chunk("Big.pdf", "x" * 3000, page=1)]
    context = build_context(chunks, max_chars=500)
    assert len(context) <= 600  # small buffer for header


def test_build_prompt_contains_question_and_context():
    context = "Some relevant text."
    prompt = build_prompt("What is ML?", context)
    assert "What is ML?" in prompt
    assert "Some relevant text." in prompt
    assert "INSTRUCTIONS" in prompt


def test_build_context_multiple_chunks():
    chunks = [
        _make_chunk("A.pdf", "First chunk", page=1),
        _make_chunk("B.pdf", "Second chunk", page=2),
    ]
    context = build_context(chunks)
    assert "A.pdf" in context
    assert "B.pdf" in context
    assert "First chunk" in context
    assert "Second chunk" in context
