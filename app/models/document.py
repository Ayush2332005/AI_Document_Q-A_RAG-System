"""app/models/document.py — Document and DocumentChunk ORM models (SQLite compatible)."""
from __future__ import annotations
from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import BigInteger, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.chat import ChatHistory
    from app.models.user import User


class Document(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "documents"

    filename:          Mapped[str]       = mapped_column(String(500), nullable=False)
    original_filename: Mapped[str]       = mapped_column(String(500), nullable=False)
    file_type:         Mapped[str]       = mapped_column(String(10),  nullable=False)
    file_size:         Mapped[int]       = mapped_column(BigInteger,  nullable=False)
    file_path:         Mapped[str]       = mapped_column(Text,        nullable=False)
    status:            Mapped[str]       = mapped_column(String(20),  default="pending", nullable=False, index=True)
    page_count:        Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    chunk_count:       Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    error_message:     Mapped[Optional[str]] = mapped_column(Text,    nullable=True)
    title:             Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    description:       Mapped[Optional[str]] = mapped_column(Text,    nullable=True)
    owner_id:          Mapped[str]       = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    owner:         Mapped["User"]              = relationship(back_populates="documents")
    chunks:        Mapped[List["DocumentChunk"]]= relationship(back_populates="document", cascade="all, delete-orphan", order_by="DocumentChunk.chunk_index", lazy="selectin")
    chat_histories:Mapped[List["ChatHistory"]] = relationship(back_populates="document", cascade="all, delete-orphan", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Document id={self.id} filename={self.filename!r} status={self.status!r}>"


class DocumentChunk(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "document_chunks"

    content:         Mapped[str]          = mapped_column(Text,    nullable=False)
    chunk_index:     Mapped[int]          = mapped_column(Integer, nullable=False)
    page_number:     Mapped[Optional[int]]= mapped_column(Integer, nullable=True)
    start_char:      Mapped[Optional[int]]= mapped_column(Integer, nullable=True)
    end_char:        Mapped[Optional[int]]= mapped_column(Integer, nullable=True)
    embedding_model: Mapped[Optional[str]]= mapped_column(String(200), nullable=True)
    document_id:     Mapped[str]          = mapped_column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)

    document: Mapped["Document"] = relationship(back_populates="chunks")

    def __repr__(self) -> str:
        return f"<DocumentChunk id={self.id} index={self.chunk_index} page={self.page_number}>"
