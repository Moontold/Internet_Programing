from datetime import datetime
from typing import Optional

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Notification, VkLink, VkState


class VkRepository:
    """Backend-часть привязки ВКонтакте: выдача кода и отвязка. Привязку по коду делает worker."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get(self, user_id: int) -> Optional[VkLink]:
        return await self._db.get(VkLink, user_id)

    async def code_exists(self, code: str) -> bool:
        result = await self._db.execute(select(VkLink.user_id).where(VkLink.link_code == code).limit(1))
        return result.scalar_one_or_none() is not None

    async def upsert_code(self, user_id: int, code: str, expires_at: datetime) -> VkLink:
        link = await self.get(user_id=user_id)
        if link is None:
            link = VkLink(user_id=user_id)
            self._db.add(link)
        link.link_code = code
        link.code_expires_at = expires_at
        link.unlinked_reason = None
        await self._db.commit()
        return link

    async def unlink(self, user_id: int) -> None:
        await self._db.execute(delete(VkLink).where(VkLink.user_id == user_id))
        await self._db.execute(
            update(Notification)
            .where(Notification.user_id == user_id, Notification.vk_state == VkState.PENDING)
            .values(vk_state=VkState.SKIPPED, vk_next_attempt_at=None)
        )
        await self._db.commit()
