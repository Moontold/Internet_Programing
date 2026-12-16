from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

from app.schemas.base import BaseResponse
from app.schemas.file import FileInfo


def _clean_title(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError('Название не может быть пустым')
    return cleaned


class Crumb(BaseModel):
    id: int = Field(..., description='ID темы')
    title: str = Field(..., description='Название темы')


class TopicNodeOut(BaseModel):
    id: int = Field(..., description='ID темы')
    title: str = Field(..., description='Название темы')
    position: int = Field(..., description='Порядок среди соседей')
    total_count: int = Field(..., description='Всего материалов в поддереве')
    published_count: int = Field(..., description='Опубликованных материалов в поддереве')
    files_count: int = Field(default=0, description='Файлов в материалах поддерева')
    children: list['TopicNodeOut'] = Field(default_factory=list, description='Подтемы')


class TopicTree(BaseModel):
    topics: list[TopicNodeOut] = Field(default_factory=list, description='Корневые темы')


class MaterialShort(BaseModel):
    id: int = Field(..., description='ID материала')
    title: str = Field(..., description='Название')
    is_published: bool = Field(..., description='Виден ученикам и родителям')
    position: int = Field(..., description='Порядок среди материалов темы')
    updated_at: datetime = Field(..., description='Время последнего изменения')
    files_count: int = Field(default=0, description='Число прикреплённых файлов')


class TopicDetail(BaseModel):
    id: int = Field(..., description='ID темы')
    title: str = Field(..., description='Название')
    parent_id: Optional[int] = Field(default=None, description='ID родительской темы')
    crumbs: list[Crumb] = Field(default_factory=list, description='Путь от корня, включая эту тему')
    children: list[TopicNodeOut] = Field(default_factory=list, description='Подтемы')
    materials: list[MaterialShort] = Field(default_factory=list, description='Материалы в этой теме')


class MaterialDetail(BaseModel):
    id: int = Field(..., description='ID материала')
    topic_id: int = Field(..., description='ID темы')
    title: str = Field(..., description='Название')
    body_md: str = Field(default='', description='Текст в Markdown')
    is_published: bool = Field(..., description='Виден ученикам и родителям')
    position: int = Field(..., description='Порядок среди материалов темы')
    created_at: datetime = Field(..., description='Создан')
    updated_at: datetime = Field(..., description='Изменён')
    crumbs: list[Crumb] = Field(default_factory=list, description='Путь темы от корня')
    files: list[FileInfo] = Field(default_factory=list, description='Прикреплённые файлы')


class SearchHit(BaseModel):
    id: int = Field(..., description='ID темы или материала')
    title: str = Field(..., description='Название')
    path: str = Field(default='', description='Путь по темам, например «Алгебра / Дроби»')


class SearchResults(BaseModel):
    topics: list[SearchHit] = Field(default_factory=list, description='Найденные темы')
    materials: list[SearchHit] = Field(default_factory=list, description='Найденные материалы')


class TopicCreate(BaseModel):
    parent_id: Optional[int] = Field(default=None, description='Родительская тема, null для корневой')
    title: str = Field(..., max_length=200, description='Название')

    @field_validator('title')
    @classmethod
    def _title(cls, value: str) -> str:
        return _clean_title(value)


class TopicPatch(BaseModel):
    title: str = Field(..., max_length=200, description='Новое название')

    @field_validator('title')
    @classmethod
    def _title(cls, value: str) -> str:
        return _clean_title(value)


class MaterialCreate(BaseModel):
    topic_id: int = Field(..., description='ID темы')
    title: str = Field(..., max_length=200, description='Название')

    @field_validator('title')
    @classmethod
    def _title(cls, value: str) -> str:
        return _clean_title(value)


class MaterialPatch(BaseModel):
    title: Optional[str] = Field(default=None, max_length=200, description='Новое название')
    body_md: Optional[str] = Field(default=None, description='Текст в Markdown')
    is_published: Optional[bool] = Field(default=None, description='Опубликовать или вернуть в черновик')

    @field_validator('title')
    @classmethod
    def _title(cls, value: Optional[str]) -> Optional[str]:
        return None if value is None else _clean_title(value)


class MoveRequest(BaseModel):
    direction: Literal['up', 'down'] = Field(..., description='Сдвиг среди соседей')


class TopicTreeResponse(BaseResponse):
    payload: TopicTree = Field(default_factory=TopicTree, description='Дерево тем')


class TopicResponse(BaseResponse):
    payload: TopicDetail | None = Field(default=None, description='Тема')


class MaterialResponse(BaseResponse):
    payload: MaterialDetail | None = Field(default=None, description='Материал')


class SearchResponse(BaseResponse):
    payload: SearchResults = Field(default_factory=SearchResults, description='Результаты поиска')
