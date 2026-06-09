"""app/models/chat.py — ChatHistory ORM model (SQLite compatible — uses Text instead of JSONB)."""
from __future__ import annotations
from typing import TYPE_CHECKING, Optional
from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.document import Document
    from app.models.user import User


class ChatHistory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "chat_history"

    question:          Mapped[str]           = mapped_column(Text,    nullable=False)
    answer:            Mapped[str]           = mapped_column(Text,    nullable=False)
    sources:           Mapped[Optional[str]] = mapped_column(Text,    nullable=True)   # JSON string
    chunks_retrieved:  Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    answer_confidence: Mapped[Optional[float]]=mapped_column(Float,   nullable=True)
    llm_model:         Mapped[Optional[str]] = mapped_column(Text,    nullable=True)
    user_id:           Mapped[str]           = mapped_column(String(36), ForeignKey("users.id",     ondelete="CASCADE"),  nullable=False, index=True)
    document_id:       Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("documents.id", ondelete="SET NULL"), nullable=True,  index=True)

    user:     Mapped["User"]               = relationship(back_populates="chat_histories")
    document: Mapped[Optional["Document"]] = relationship(back_populates="chat_histories")

    def __repr__(self) -> str:
        return f"<ChatHistory id={self.id} user_id={self.user_id}>"
