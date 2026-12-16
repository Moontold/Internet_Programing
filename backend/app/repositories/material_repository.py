from typing import Optional, Sequence

from sqlalchemy import delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import File, Material, material_files


def _ilike_pattern(query: str) -> str:
    escaped = query.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
    return f'%{escaped}%'


class MaterialRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get(self, material_id: int) -> Optional[Material]:
        stmt = select(Material).options(selectinload(Material.files)).where(Material.id == material_id)
        result = await self._db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_topic(self, topic_id: int, published_only: bool) -> Sequence[Material]:
        stmt = select(Material).options(selectinload(Material.files)).where(Material.topic_id == topic_id)
        if published_only:
            stmt = stmt.where(Material.is_published.is_(True))
        result = await self._db.execute(stmt.order_by(Material.position, Material.id))
        return result.scalars().all()

    async def siblings(self, topic_id: int) -> Sequence[Material]:
        return await self.list_for_topic(topic_id=topic_id, published_only=False)

    async def add(self, material: Material) -> Material:
        self._db.add(material)
        await self._db.flush()
        return material

    async def delete(self, material: Material) -> None:
        await self._db.delete(material)
        await self._db.flush()

    async def search(
        self,
        query: str,
        visible_topic_ids: Sequence[int],
        published_only: bool,
        limit: int,
    ) -> Sequence[Material]:
        if not visible_topic_ids or limit <= 0:
            return []
        pattern = _ilike_pattern(query=query)
        stmt = select(Material).where(
            Material.topic_id.in_(visible_topic_ids),
            Material.title.ilike(pattern, escape='\\'),
        )
        if published_only:
            stmt = stmt.where(Material.is_published.is_(True))
        result = await self._db.execute(stmt.order_by(func.lower(Material.title), Material.id).limit(limit))
        return result.scalars().all()

    async def files_in_topics(self, topic_ids: Sequence[int]) -> Sequence[File]:
        if not topic_ids:
            return []
        stmt = (
            select(File)
            .join(material_files, material_files.c.file_id == File.id)
            .join(Material, Material.id == material_files.c.material_id)
            .where(Material.topic_id.in_(topic_ids))
        )
        result = await self._db.execute(stmt)
        return result.scalars().all()

    async def attach(self, material_id: int, file_id: int) -> None:
        await self._db.execute(insert(material_files).values(material_id=material_id, file_id=file_id))

    async def detach(self, material_id: int, file_id: int) -> None:
        await self._db.execute(
            delete(material_files).where(
                material_files.c.material_id == material_id, material_files.c.file_id == file_id
            )
        )

    async def get_by_file_id(self, file_id: int) -> Optional[Material]:
        stmt = (
            select(Material)
            .join(material_files, material_files.c.material_id == Material.id)
            .where(material_files.c.file_id == file_id)
        )
        result = await self._db.execute(stmt)
        return result.scalars().first()
