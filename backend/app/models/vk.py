from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class VkLink(Base):
    """Привязка аккаунта сайта к диалогу ВКонтакте (peer_id).

    Несколько пользователей сайта могут привязать один и тот же диалог (В-9),
    поэтому peer_id индексируется, но не уникален.
    """

    __tablename__ = 'vk_links'

    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    peer_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True, index=True)
    link_code: Mapped[Optional[str]] = mapped_column(String(8), unique=True, nullable=True)
    code_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    linked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    unlinked_reason: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
