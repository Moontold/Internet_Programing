from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.file import material_files

if TYPE_CHECKING:
    from app.models.file import File
    from app.models.topic import Topic


class Material(Base):
    """Материал в теме раздела «Теория»: текст в Markdown, файлы и флаг публикации."""

    __tablename__ = 'materials'
    __table_args__ = (Index('ix_materials_topic_position', 'topic_id', 'position'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey('topics.id', ondelete='CASCADE'), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body_md: Mapped[str] = mapped_column(Text, nullable=False, default='')
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    topic: Mapped['Topic'] = relationship(back_populates='materials')
    files: Mapped[list['File']] = relationship(secondary=material_files, lazy='selectin')
