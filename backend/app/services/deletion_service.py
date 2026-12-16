from pathlib import Path

import aiofiles.os
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.errors import AppError
from app.models import Student
from app.repositories.file_repository import FileRepository
from app.repositories.lesson_repository import LessonRepository
from app.repositories.parent_repository import ParentRepository
from app.repositories.series_repository import SeriesRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.user_repository import UserRepository


class DeletionService:
    """Полное удаление ученика или родителя вместе со всеми данными, которые принадлежат только им.

    Вынесен отдельно от StudentService и ParentService, чтобы избежать циклической зависимости:
    удаление родителя каскадно удаляет его детей, а StudentService уже импортирует мапперы родителя.
    """

    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._students = StudentRepository(db=db)
        self._parents = ParentRepository(db=db)
        self._users = UserRepository(db=db)
        self._lessons = LessonRepository(db=db)
        self._series = SeriesRepository(db=db)
        self._files = FileRepository(db=db)
        self._root = Path(settings.upload_dir)

    async def delete_student(self, student_id: int) -> None:
        student = await self._students.get(student_id=student_id)
        if student is None:
            raise AppError('Ученик не найден')
        stored_names = await self._remove_student(student=student)
        await self._db.commit()
        await self._remove_from_disk(stored_names=stored_names)

    async def delete_parent(self, parent_id: int) -> None:
        parent = await self._parents.get(parent_id=parent_id)
        if parent is None:
            raise AppError('Родитель не найден')
        stored_names: list[str] = []
        for child in list(parent.children):
            stored_names += await self._remove_student(student=child)
        user = await self._users.get_by_id(user_id=parent.user_id)
        await self._parents.delete(parent=parent)
        if user is not None:
            await self._users.delete(user=user)
        await self._db.commit()
        await self._remove_from_disk(stored_names=stored_names)

    async def _remove_student(self, student: Student) -> list[str]:
        """Удаляет ученика и осиротевшие сущности; возвращает имена файлов для удаления с диска.

        Каскады БД удаляют lesson_students, series_students, sessions, notifications и привязку ВК;
        занятия и серии, потерявшие последнего участника, и их файлы удаляются здесь.
        """
        lesson_ids = await self._lessons.ids_for_student(student_id=student.id)
        series_ids = await self._series.ids_for_student(student_id=student.id)
        user = await self._users.get_by_id(user_id=student.user_id)
        await self._students.delete(student=student)
        orphan_lessons = await self._lessons.ids_without_participants(lesson_ids=lesson_ids)
        files = list(await self._files.list_for_lessons(lesson_ids=orphan_lessons))
        await self._lessons.delete_by_ids(lesson_ids=orphan_lessons)
        for item in files:
            await self._files.delete(file=item)
        await self._series.delete_without_students(series_ids=series_ids)
        if user is not None:
            await self._users.delete(user=user)
        return [item.stored_name for item in files]

    async def _remove_from_disk(self, stored_names: list[str]) -> None:
        """Вызывается после commit; отсутствующие на диске файлы игнорируются."""
        for name in stored_names:
            path = self._root / name
            if path.exists():
                await aiofiles.os.remove(path)
