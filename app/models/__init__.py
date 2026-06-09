"""
app/models/__init__.py
Re-export all ORM models so Alembic can discover them in one import.
"""
from app.models.chat import ChatHistory
from app.models.document import Document, DocumentChunk
from app.models.user import User

__all__ = ["User", "Document", "DocumentChunk", "ChatHistory"]
