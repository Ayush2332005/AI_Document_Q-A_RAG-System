"""app/repositories/chat.py"""
from __future__ import annotations
from typing import List
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.chat import ChatHistory
from app.repositories.base import BaseRepository


class ChatRepository(BaseRepository[ChatHistory]):
    def __init__(self, db: AsyncSession):
        super().__init__(ChatHistory, db)

    async def get_by_user(self, user_id, skip: int = 0, limit: int = 50) -> List[ChatHistory]:
        result = await self.db.execute(
            select(ChatHistory)
            .where(ChatHistory.user_id == str(user_id))
            .order_by(ChatHistory.created_at.desc())
            .offset(skip).limit(limit)
        )
        return list(result.scalars().all())

    async def count_by_user(self, user_id) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(ChatHistory)
            .where(ChatHistory.user_id == str(user_id))
        )
        return result.scalar_one()

    async def get_by_document(self, document_id, user_id) -> List[ChatHistory]:
        result = await self.db.execute(
            select(ChatHistory).where(
                and_(
                    ChatHistory.document_id == str(document_id),
                    ChatHistory.user_id     == str(user_id),
                )
            ).order_by(ChatHistory.created_at.desc())
        )
        return list(result.scalars().all())
