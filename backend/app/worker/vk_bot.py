import asyncio
import logging
import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Optional

from app.clients.vk_client import LongPollServer, VkClient, VkMessage
from app.database import DataBaseWorker
from app.models import User, VkLink

GREETING = (
    'Здравствуйте! Это бот сайта репетитора. Чтобы получать уведомления, '
    'откройте профиль на сайте, нажмите «Получить код» и пришлите код сюда.'
)
CODE_NOT_FOUND = 'Код не найден. Проверьте цифры или получите новый код в профиле на сайте.'
CODE_EXPIRED = 'Код устарел. Получите новый код в профиле на сайте.'
TOO_MANY_ATTEMPTS = 'Слишком много неверных кодов. Попробуйте через 15 минут.'

CODE_RE = re.compile(r'^\d{6}$')
MAX_FAILED_ATTEMPTS = 5
FAILED_WINDOW = timedelta(minutes=15)
RETRY_CONNECT_PAUSE = 60.0
IDLE_PAUSE = 3.0


class VkBot:
    """Цикл Bots Long Poll: принимает «Начать» и 6-значный код привязки из профиля."""

    def __init__(self, db: DataBaseWorker, vk: VkClient, group_id: int) -> None:
        self.log = logging.getLogger('VkBot')
        self._db = db
        self._vk = vk
        self._group_id = group_id
        self._failed_attempts: dict[int, list[datetime]] = defaultdict(list)
        self._blocked_until: dict[int, datetime] = {}

    async def run(self) -> None:
        self.log.info('VK bot started for group_id=%s', self._group_id)
        server: Optional[LongPollServer] = None
        while True:
            try:
                if server is None:
                    server = await self._vk.get_long_poll_server(group_id=self._group_id)
                    if server is None:
                        await asyncio.sleep(RETRY_CONNECT_PAUSE)
                        continue
                new_ts, messages, need_refresh = await self._vk.poll(server=server)
                if need_refresh:
                    server = None
                    continue
                if new_ts is not None:
                    server = LongPollServer(server=server.server, key=server.key, ts=new_ts)
                for message in messages:
                    await self._handle(message=message)
                if not messages and new_ts is None:
                    await asyncio.sleep(IDLE_PAUSE)
            except Exception as exc:  # noqa: BLE001
                self.log.exception('VK Long Poll failed: %s', exc)
                server = None
                await asyncio.sleep(RETRY_CONNECT_PAUSE)

    async def _handle(self, message: VkMessage) -> None:
        text = message.text.strip()
        if not text:
            return
        if text.lower() == 'начать':
            await self._vk.send_message(peer_id=message.peer_id, text=GREETING)
            return
        if not CODE_RE.fullmatch(text):
            return

        now = datetime.now(timezone.utc)
        blocked_until = self._blocked_until.get(message.peer_id)
        if blocked_until is not None:
            if now < blocked_until:
                return
            self._blocked_until.pop(message.peer_id, None)

        links = await self._db.filter(VkLink, VkLink.link_code == text, limit=1)
        if not links:
            await self._record_failed_attempt(peer_id=message.peer_id, now=now, reply=CODE_NOT_FOUND)
            return

        link = links[0]
        if link.code_expires_at is None or link.code_expires_at <= now:
            await self._db.update_where(
                VkLink,
                VkLink.user_id == link.user_id,
                VkLink.link_code == text,
                values={'link_code': None, 'code_expires_at': None},
            )
            await self._record_failed_attempt(peer_id=message.peer_id, now=now, reply=CODE_EXPIRED)
            return

        users = await self._db.filter(User, User.id == link.user_id, User.is_active.is_(True), limit=1)
        if not users:
            await self._record_failed_attempt(peer_id=message.peer_id, now=now, reply=CODE_NOT_FOUND)
            return

        user = users[0]
        await self._db.update_where(
            VkLink,
            VkLink.user_id == link.user_id,
            values={
                'peer_id': message.peer_id,
                'link_code': None,
                'code_expires_at': None,
                'linked_at': now,
                'unlinked_reason': None,
            },
        )
        self._failed_attempts.pop(message.peer_id, None)
        self._blocked_until.pop(message.peer_id, None)
        await self._vk.send_message(
            peer_id=message.peer_id,
            text=f'Готово! Уведомления с сайта репетитора для {user.full_name} будут приходить сюда.',
        )
        self.log.info('Linked user %s to VK peer %s', link.user_id, message.peer_id)

    async def _record_failed_attempt(self, peer_id: int, now: datetime, reply: str) -> None:
        cutoff = now - FAILED_WINDOW
        recent = [ts for ts in self._failed_attempts[peer_id] if ts > cutoff]
        recent.append(now)
        if len(recent) >= MAX_FAILED_ATTEMPTS:
            self._failed_attempts.pop(peer_id, None)
            self._blocked_until[peer_id] = now + FAILED_WINDOW
            await self._vk.send_message(peer_id=peer_id, text=TOO_MANY_ATTEMPTS)
            return
        self._failed_attempts[peer_id] = recent
        await self._vk.send_message(peer_id=peer_id, text=reply)
