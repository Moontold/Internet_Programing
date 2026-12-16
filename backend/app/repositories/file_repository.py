from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import File, lesson_files


class FileRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get(self, file_id: int) -> Optional[File]:
        return await self._db.get(File, file_id)

    async def add(self, file: File) -> File:
        self._db.add(file)
        await self._db.flush()
        return file

    async def delete(self, file: File) -> None:
        await self._db.delete(file)
        await self._db.flush()

    async def list_for_lessons(self, lesson_ids: list[int]) -> Sequence[File]:
        if not lesson_ids:
            return []
        stmt = (
            select(File)
            .join(lesson_files, lesson_files.c.file_id == File.id)
            .where(lesson_files.c.lesson_id.in_(lesson_ids))
        )
        result = await self._db.execute(stmt)
        return result.scalars().unique().all()
