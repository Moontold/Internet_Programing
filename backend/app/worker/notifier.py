import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional, Sequence

from sqlalchemy import or_
from sqlalchemy.orm import selectinload

from app.clients.vk_client import VkClient
from app.config import settings
from app.core import notifications as builders
from app.database import DataBaseWorker
from app.models import (
    Lesson, LessonSeries, LessonStatus, LessonStudent, Notification, NotificationKind, Role, Student, User, VkLink,
    VkState,
)

MAX_ATTEMPTS = 5
RETRY_DELAYS_MINUTES = (1, 5, 15, 60)
BATCH = 50
SEND_PAUSE = 0.05

LESSON_OPTIONS = [
    selectinload(Lesson.participants).selectinload(LessonStudent.student).selectinload(Student.parent),
]


def _target_path(item: Notification, role: Optional[str]) -> Optional[str]:
    """Путь на сайте для перехода из уведомления (совпадает с NotificationBell.tsx)."""
    if item.kind == NotificationKind.SCHEDULE_CHANGED:
        if role == Role.PARENT:
            return '/children'
        if role == Role.STUDENT:
            return '/my/schedule'
        return None
    if item.kind in (NotificationKind.DEBT, NotificationKind.PAYMENT_REMINDER):
        return '/children' if role == Role.PARENT else None
    return f'/lessons/{item.lesson_id}' if item.lesson_id else None


def _render_vk_message(item: Notification, role: Optional[str]) -> str:
    parts = [item.title]
    if item.body:
        parts.append(item.body)
    path = _target_path(item=item, role=role)
    if path:
        parts.append(f'{settings.app_origin.rstrip("/")}{path}')
    return '\n'.join(parts)


class Notifier:
    """Напоминания по времени, очистка старых уведомлений и доставка во ВКонтакте."""

    def __init__(self, db: DataBaseWorker, vk: Optional[VkClient] = None) -> None:
        self.log = logging.getLogger('Notifier')
        self._db = db
        self._vk = vk

    # --- вспомогательное ----------------------------------------------------------------

    async def _tutor_user_id(self) -> Optional[int]:
        tutors = await self._db.filter(User, User.role == Role.TUTOR, User.is_active.is_(True), limit=1)
        return tutors[0].id if tutors else None

    async def _series_titles(self, lessons: Sequence[Lesson]) -> dict[int, str]:
        ids = {item.series_id for item in lessons if item.series_id is not None}
        if not ids:
            return {}
        return {item.id: item.title for item in await self._db.filter(LessonSeries, LessonSeries.id.in_(ids))}

    @staticmethod
    def _rows(lesson: Lesson) -> list[builders.StudentRow]:
        return [
            builders.StudentRow(
                student_id=item.student.id,
                student_user_id=item.student.user_id,
                student_name=item.student.user.full_name,
                student_active=item.student.user.is_active,
                parent_user_id=item.student.parent.user_id,
                parent_active=item.student.parent.user.is_active,
            )
            for item in lesson.participants
        ]

    @staticmethod
    def _info(lesson: Lesson, rows: Sequence[builders.StudentRow], titles: dict[int, str]) -> builders.LessonInfo:
        return builders.LessonInfo(
            lesson_id=lesson.id,
            start=lesson.scheduled_start,
            series_title=titles.get(lesson.series_id or -1, ''),
            topic=lesson.topic,
            student_names=tuple(row.student_name for row in rows),
        )

    async def _emit(self, drafts: list[builders.Draft]) -> None:
        created = await self._db.new_rows_ignore_conflicts(
            model=Notification,
            rows=[{**row, 'vk_state': 'pending', 'vk_attempts': 0} for row in builders.drafts_to_rows(drafts=drafts)],
            index_elements=['dedupe_key'],
        )
        if created:
            self.log.info('Created %s notifications', created)

    # --- задачи --------------------------------------------------------------------------

    async def notify_upcoming(self) -> None:
        """Только не начавшиеся занятия: после простоя за прошедшие ничего не создаётся."""
        now = datetime.now(timezone.utc)
        lead = timedelta(hours=settings.notify_lead_hours)
        tutor_lead = timedelta(minutes=settings.notify_tutor_lead_minutes)
        lessons = await self._db.filter(
            Lesson,
            Lesson.status == LessonStatus.PLANNED,
            Lesson.deleted_at.is_(None),
            Lesson.scheduled_start > now,
            Lesson.scheduled_start <= now + lead,
            options=LESSON_OPTIONS,
        )
        if not lessons:
            return
        tutor_id = await self._tutor_user_id()
        titles = await self._series_titles(lessons=lessons)
        drafts: list[builders.Draft] = []
        for lesson in lessons:
            rows = self._rows(lesson=lesson)
            info = self._info(lesson=lesson, rows=rows, titles=titles)
            drafts += builders.lesson_soon_drafts(lesson=info, rows=rows, tz=settings.tz)
            if tutor_id is not None and builders.is_due_soon(start=lesson.scheduled_start, now=now, lead=tutor_lead):
                drafts.append(builders.lesson_soon_tutor_draft(lesson=info, tutor_user_id=tutor_id, tz=settings.tz))
        await self._emit(drafts=drafts)

    async def notify_missing_homework(self) -> None:
        """Через час после конца проведённого занятия текст домашки пуст; окно — сутки назад."""
        tutor_id = await self._tutor_user_id()
        if tutor_id is None:
            return
        now = datetime.now(timezone.utc)
        window = timedelta(hours=settings.notify_homework_window_hours)
        delay = timedelta(minutes=settings.notify_homework_delay_minutes)
        lessons = await self._db.filter(
            Lesson,
            Lesson.status == LessonStatus.HELD,
            Lesson.deleted_at.is_(None),
            Lesson.homework_text == '',
            # Окно отсчитывается от конца занятия, включая его длительность.
            Lesson.scheduled_start + Lesson.duration_minutes * timedelta(minutes=1) >= now - window,
            options=LESSON_OPTIONS,
        )
        due = [
            lesson
            for lesson in lessons
            if builders.needs_homework_reminder(
                start=lesson.scheduled_start,
                duration_minutes=lesson.duration_minutes,
                now=now,
                delay=delay,
                window=window,
            )
        ]
        if not due:
            return
        titles = await self._series_titles(lessons=due)
        await self._emit(drafts=[
            builders.homework_missing_draft(
                lesson=self._info(lesson=lesson, rows=self._rows(lesson=lesson), titles=titles),
                tutor_user_id=tutor_id,
                tz=settings.tz,
            )
            for lesson in due
        ])

    async def deliver_pending(self) -> None:
        """Доставляет накопившиеся уведомления привязанным пользователям во ВКонтакте."""
        if self._vk is None:
            return
        now = datetime.now(timezone.utc)
        pending = await self._db.filter(
            Notification,
            Notification.vk_state == VkState.PENDING,
            or_(Notification.vk_next_attempt_at.is_(None), Notification.vk_next_attempt_at <= now),
            order_by=Notification.created_at,
            limit=BATCH,
        )
        if not pending:
            return
        user_ids = {item.user_id for item in pending}
        links = await self._db.filter(VkLink, VkLink.user_id.in_(user_ids))
        users = await self._db.filter(User, User.id.in_(user_ids))
        links_by_user = {link.user_id: link for link in links if link.peer_id is not None and link.linked_at is not None}
        roles_by_user = {user.id: user.role for user in users}

        for item in pending:
            link = links_by_user.get(item.user_id)
            if link is None or link.peer_id is None or link.linked_at is None or item.created_at < link.linked_at:
                await self._db.update_where(
                    Notification,
                    Notification.id == item.id,
                    values={'vk_state': VkState.SKIPPED, 'vk_next_attempt_at': None},
                )
                continue

            text = _render_vk_message(item=item, role=roles_by_user.get(item.user_id))
            result = await self._vk.send_message(peer_id=link.peer_id, text=text)
            attempt_now = datetime.now(timezone.utc)
            if result.ok:
                await self._db.update_where(
                    Notification,
                    Notification.id == item.id,
                    values={'vk_state': VkState.SENT, 'vk_sent_at': attempt_now, 'vk_next_attempt_at': None},
                )
            elif result.forbidden:
                forbidden_peer = link.peer_id
                await self._db.update_where(
                    VkLink,
                    VkLink.peer_id == forbidden_peer,
                    values={'peer_id': None, 'linked_at': None, 'unlinked_reason': 'messages_forbidden'},
                )
                links_by_user = {uid: lnk for uid, lnk in links_by_user.items() if lnk.peer_id != forbidden_peer}
                await self._db.update_where(
                    Notification,
                    Notification.id == item.id,
                    values={'vk_state': VkState.SKIPPED, 'vk_next_attempt_at': None},
                )
                self.log.info('VK peer %s forbade messages (901), link cleared', forbidden_peer)
            else:
                attempts = item.vk_attempts + 1
                if attempts >= MAX_ATTEMPTS:
                    await self._db.update_where(
                        Notification,
                        Notification.id == item.id,
                        values={'vk_attempts': attempts, 'vk_state': VkState.FAILED, 'vk_next_attempt_at': None},
                    )
                else:
                    delay_min = RETRY_DELAYS_MINUTES[min(attempts - 1, len(RETRY_DELAYS_MINUTES) - 1)]
                    await self._db.update_where(
                        Notification,
                        Notification.id == item.id,
                        values={
                            'vk_attempts': attempts,
                            'vk_next_attempt_at': attempt_now + timedelta(minutes=delay_min),
                        },
                    )
            await asyncio.sleep(SEND_PAUSE)

    async def purge_old(self) -> None:
        cutoff = datetime.now(timezone.utc) - timedelta(days=settings.notifications_keep_days)
        removed = await self._db.delete_where(Notification, Notification.created_at < cutoff)
        if removed:
            self.log.info('Purged %s old notifications', removed)
