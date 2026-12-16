import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.errors import AppError
from app.models import User
from app.repositories.vk_repository import VkRepository
from app.schemas import vk as schemas

CODE_DIGITS = 6
MAX_CODE_GENERATION_ATTEMPTS = 20


class VkService:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._links = VkRepository(db=db)

    async def status(self, user: User) -> schemas.VkStatus:
        enabled = settings.vk_enabled
        link = await self._links.get(user_id=user.id)
        linked = link is not None and link.peer_id is not None
        unlinked_reason = (
            link.unlinked_reason
            if link is not None and not linked and link.unlinked_reason == 'messages_forbidden'
            else None
        )
        return schemas.VkStatus(
            enabled=enabled,
            linked=linked,
            community_url=settings.vk_community_url if enabled else None,
            code=link.link_code if link is not None and link.link_code else None,
            code_expires_at=link.code_expires_at if link is not None and link.link_code else None,
            unlinked_reason=unlinked_reason,
        )

    async def issue_code(self, user: User) -> schemas.VkStatus:
        if not settings.vk_enabled:
            raise AppError('Бот ВКонтакте не настроен. Уведомления приходят только на сайт.')
        code = await self._generate_unique_code()
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.vk_link_code_ttl_minutes)
        await self._links.upsert_code(user_id=user.id, code=code, expires_at=expires_at)
        return await self.status(user=user)

    async def unlink(self, user: User) -> None:
        await self._links.unlink(user_id=user.id)

    async def _generate_unique_code(self) -> str:
        for _ in range(MAX_CODE_GENERATION_ATTEMPTS):
            candidate = f'{secrets.randbelow(10 ** CODE_DIGITS):0{CODE_DIGITS}d}'
            if not await self._links.code_exists(code=candidate):
                return candidate
        raise AppError('Не удалось выдать код привязки, попробуйте ещё раз')
