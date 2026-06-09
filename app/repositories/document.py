"""app/repositories/document.py"""
from __future__ import annotations
from typing import List, Optional
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.document import Document, DocumentChunk
from app.repositories.base import BaseRepository


class DocumentRepository(BaseRepository[Document]):
    def __init__(self, db: AsyncSession):
        super().__init__(Document, db)

    async def get_by_owner(self, owner_id, skip: int = 0, limit: int = 20) -> List[Document]:
        result = await self.db.execute(
            select(Document)
            .where(Document.owner_id == str(owner_id))
            .order_by(Document.created_at.desc())
            .offset(skip).limit(limit)
        )
        return list(result.scalars().all())

    async def count_by_owner(self, owner_id) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(Document).where(Document.owner_id == str(owner_id))
        )
        return result.scalar_one()

    async def get_by_id_and_owner(self, doc_id, owner_id) -> Optional[Document]:
        result = await self.db.execute(
            select(Document).where(
                and_(Document.id == str(doc_id), Document.owner_id == str(owner_id))
            )
        )
        return result.scalar_one_or_none()


class ChunkRepository(BaseRepository[DocumentChunk]):
    def __init__(self, db: AsyncSession):
        super().__init__(DocumentChunk, db)

    async def get_by_document(self, document_id) -> List[DocumentChunk]:
        result = await self.db.execute(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == str(document_id))
            .order_by(DocumentChunk.chunk_index)
        )
        return list(result.scalars().all())

    async def get_by_ids(self, chunk_ids: list) -> List[DocumentChunk]:
        str_ids = [str(i) for i in chunk_ids]
        result  = await self.db.execute(
            select(DocumentChunk).where(DocumentChunk.id.in_(str_ids))
        )
        return list(result.scalars().all())

    async def delete_by_document(self, document_id) -> None:
        chunks = await self.get_by_document(document_id)
        for chunk in chunks:
            await self.db.delete(chunk)
        await self.db.flush()
