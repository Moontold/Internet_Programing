from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.material import Material


class Topic(Base):
    """Узел дерева раздела «Теория»: может содержать подтемы и материалы (глубина до 6 уровней)."""

    __tablename__ = 'topics'
    __table_args__ = (Index('ix_topics_parent_position', 'parent_id', 'position'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey('topics.id', ondelete='CASCADE'), nullable=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    children: Mapped[list['Topic']] = relationship(
        order_by='Topic.position', cascade='all, delete-orphan', passive_deletes=True
    )
    materials: Mapped[list['Material']] = relationship(
        back_populates='topic', order_by='Material.position', cascade='all, delete-orphan', passive_deletes=True
    )
