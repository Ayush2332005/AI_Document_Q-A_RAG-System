"""app/models/user.py — User ORM model (SQLite + PostgreSQL compatible)."""
from __future__ import annotations
from typing import TYPE_CHECKING, List
from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.chat import ChatHistory
    from app.models.document import Document


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"

    email:           Mapped[str]       = mapped_column(String(255), unique=True, index=True, nullable=False)
    username:        Mapped[str]       = mapped_column(String(100), unique=True, index=True, nullable=False)
    full_name:       Mapped[str|None]  = mapped_column(String(255), nullable=True)
    hashed_password: Mapped[str]       = mapped_column(Text, nullable=False)
    is_active:       Mapped[bool]      = mapped_column(Boolean, default=True,  nullable=False)
    is_verified:     Mapped[bool]      = mapped_column(Boolean, default=False, nullable=False)
    role:            Mapped[str]       = mapped_column(String(50), default="user", nullable=False)

    documents:      Mapped[List["Document"]]    = relationship(back_populates="owner",  cascade="all, delete-orphan", lazy="selectin")
    chat_histories: Mapped[List["ChatHistory"]] = relationship(back_populates="user",   cascade="all, delete-orphan", lazy="selectin")

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r}>"
