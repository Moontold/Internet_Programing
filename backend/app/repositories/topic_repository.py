from typing import Optional, Sequence

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.theory import MaterialCount
from app.models import Material, Topic, material_files


def _ilike_pattern(query: str) -> str:
    escaped = query.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
    return f'%{escaped}%'


class TopicRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def list_all(self) -> Sequence[Topic]:
        result = await self._db.execute(select(Topic).order_by(Topic.position, Topic.id))
        return result.scalars().all()

    async def get(self, topic_id: int) -> Optional[Topic]:
        return await self._db.get(Topic, topic_id)

    async def add(self, topic: Topic) -> Topic:
        self._db.add(topic)
        await self._db.flush()
        return topic

    async def delete(self, topic: Topic) -> None:
        await self._db.delete(topic)
        await self._db.flush()

    async def siblings(self, parent_id: Optional[int]) -> Sequence[Topic]:
        stmt = select(Topic).where(Topic.parent_id.is_(None) if parent_id is None else Topic.parent_id == parent_id)
        result = await self._db.execute(stmt.order_by(Topic.position, Topic.id))
        return result.scalars().all()

    async def search(self, query: str, visible_ids: Sequence[int], limit: int) -> Sequence[Topic]:
        if not visible_ids or limit <= 0:
            return []
        pattern = _ilike_pattern(query=query)
        stmt = (
            select(Topic)
            .where(Topic.id.in_(visible_ids), Topic.title.ilike(pattern, escape='\\'))
            .order_by(func.lower(Topic.title), Topic.id)
            .limit(limit)
        )
        result = await self._db.execute(stmt)
        return result.scalars().all()

    async def material_counts(self) -> list[MaterialCount]:
        materials_stmt = select(
            Material.topic_id,
            func.count().label('total'),
            func.count().filter(Material.is_published.is_(True)).label('published'),
        ).group_by(Material.topic_id)
        files_stmt = (
            select(Material.topic_id, func.count(material_files.c.file_id).label('files'))
            .join(material_files, material_files.c.material_id == Material.id)
            .group_by(Material.topic_id)
        )
        materials_rows = (await self._db.execute(materials_stmt)).all()
        files_by_topic = {row.topic_id: row.files for row in (await self._db.execute(files_stmt)).all()}
        return [
            MaterialCount(
                topic_id=row.topic_id,
                total=row.total,
                published=row.published,
                files=files_by_topic.get(row.topic_id, 0),
            )
            for row in materials_rows
        ]

    async def subtree_ids(self, topic_id: int) -> list[int]:
        stmt = text(
            'WITH RECURSIVE sub AS ('
            '  SELECT id FROM topics WHERE id = :root'
            '  UNION ALL'
            '  SELECT t.id FROM topics t JOIN sub ON t.parent_id = sub.id'
            ') SELECT id FROM sub'
        )
        result = await self._db.execute(stmt, {'root': topic_id})
        return [row.id for row in result]
