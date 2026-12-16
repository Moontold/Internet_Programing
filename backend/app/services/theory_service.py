from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

import aiofiles.os
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.errors import AppError
from app.core.projection import to_file_info
from app.core.theory import (
    MAX_DEPTH, TopicNode, TopicRow, breadcrumbs, build_tree, depth_of, flatten, next_position, path_title,
    prune_unpublished, swap_positions,
)
from app.models import File, Material, Role, Topic, User
from app.repositories.file_repository import FileRepository
from app.repositories.material_repository import MaterialRepository
from app.repositories.topic_repository import TopicRepository
from app.schemas import theory as schemas

SEARCH_LIMIT = 50
SEARCH_MIN_CHARS = 2


def to_rows(topics: Sequence[Topic]) -> list[TopicRow]:
    return [TopicRow(id=item.id, parent_id=item.parent_id, title=item.title, position=item.position) for item in topics]


def to_node_out(node: TopicNode) -> schemas.TopicNodeOut:
    return schemas.TopicNodeOut(
        id=node.id,
        title=node.title,
        position=node.position,
        total_count=node.total_count,
        published_count=node.published_count,
        files_count=node.files_count,
        children=[to_node_out(node=child) for child in node.children],
    )


def to_crumbs(rows: Sequence[TopicRow], topic_id: int) -> list[schemas.Crumb]:
    return [schemas.Crumb(id=item.id, title=item.title) for item in breadcrumbs(rows=rows, topic_id=topic_id)]


def to_material_short(material: Material) -> schemas.MaterialShort:
    return schemas.MaterialShort(
        id=material.id,
        title=material.title,
        is_published=material.is_published,
        position=material.position,
        updated_at=material.updated_at,
        files_count=len(material.files),
    )


def to_material_detail(material: Material, rows: Sequence[TopicRow]) -> schemas.MaterialDetail:
    return schemas.MaterialDetail(
        id=material.id,
        topic_id=material.topic_id,
        title=material.title,
        body_md=material.body_md,
        is_published=material.is_published,
        position=material.position,
        created_at=material.created_at,
        updated_at=material.updated_at,
        crumbs=to_crumbs(rows=rows, topic_id=material.topic_id),
        files=[to_file_info(file=item) for item in material.files],
    )


def to_topic_detail(node: TopicNode, rows: Sequence[TopicRow], materials: Sequence[Material]) -> schemas.TopicDetail:
    return schemas.TopicDetail(
        id=node.id,
        title=node.title,
        parent_id=node.parent_id,
        crumbs=to_crumbs(rows=rows, topic_id=node.id),
        children=[to_node_out(node=child) for child in node.children],
        materials=[to_material_short(material=item) for item in materials],
    )


class TheoryService:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._topics = TopicRepository(db=db)
        self._materials = MaterialRepository(db=db)
        self._files = FileRepository(db=db)
        self._root = Path(settings.upload_dir)

    # ---- helpers ----------------------------------------------------------

    @staticmethod
    def _is_tutor(user: User) -> bool:
        return user.role == Role.TUTOR

    async def _forest(self, tutor: bool) -> tuple[list[TopicNode], list[TopicRow]]:
        rows = to_rows(topics=await self._topics.list_all())
        tree = build_tree(rows=rows, counts=await self._topics.material_counts())
        if not tutor:
            tree = prune_unpublished(nodes=tree)
        return tree, rows

    async def _topic_or_raise(self, topic_id: int) -> Topic:
        topic = await self._topics.get(topic_id=topic_id)
        if topic is None:
            raise AppError('Тема не найдена')
        return topic

    async def _material_or_raise(self, material_id: int) -> Material:
        material = await self._materials.get(material_id=material_id)
        if material is None:
            raise AppError('Материал не найден')
        return material

    async def _detail(self, topic_id: int, tutor: bool) -> schemas.TopicDetail:
        forest, rows = await self._forest(tutor=tutor)
        node = flatten(nodes=forest).get(topic_id)
        if node is None:
            raise AppError('Тема не найдена')
        materials = await self._materials.list_for_topic(topic_id=topic_id, published_only=not tutor)
        return to_topic_detail(node=node, rows=rows, materials=materials)

    async def _material_detail(self, material: Material) -> schemas.MaterialDetail:
        rows = to_rows(topics=await self._topics.list_all())
        return to_material_detail(material=material, rows=rows)

    async def _purge_files(self, files: Sequence[File]) -> None:
        """Удалить записи файлов из БД, зафиксировать транзакцию и стереть байты с диска."""
        names = [item.stored_name for item in files]
        for item in files:
            await self._files.delete(file=item)
        await self._db.commit()
        for name in names:
            path = self._root / name
            if path.exists():
                await aiofiles.os.remove(path)

    async def _apply_swap(self, siblings: Sequence[Topic | Material], item_id: int, direction: str) -> None:
        swap = swap_positions(items=[(item.id, item.position) for item in siblings], item_id=item_id, direction=direction)
        if swap is None:
            return
        by_id = {item.id: item for item in siblings}
        for swapped_id, position in swap:
            by_id[swapped_id].position = position
        await self._db.commit()

    # ---- чтение -----------------------------------------------------------

    async def tree(self, user: User) -> schemas.TopicTree:
        forest, _ = await self._forest(tutor=self._is_tutor(user))
        return schemas.TopicTree(topics=[to_node_out(node=item) for item in forest])

    async def topic(self, user: User, topic_id: int) -> schemas.TopicDetail:
        return await self._detail(topic_id=topic_id, tutor=self._is_tutor(user))

    async def material(self, user: User, material_id: int) -> schemas.MaterialDetail:
        material = await self._material_or_raise(material_id=material_id)
        if not material.is_published and not self._is_tutor(user):
            raise AppError('Материал не найден')
        return await self._material_detail(material=material)

    async def search(self, user: User, query: str) -> schemas.SearchResults:
        cleaned = query.strip()
        if len(cleaned) < SEARCH_MIN_CHARS:
            raise AppError('Введите не меньше двух символов')
        tutor = self._is_tutor(user)
        forest, rows = await self._forest(tutor=tutor)
        visible_ids = list(flatten(nodes=forest).keys())
        matched_topics = await self._topics.search(query=cleaned, visible_ids=visible_ids, limit=SEARCH_LIMIT)
        topics = [
            schemas.SearchHit(id=item.id, title=item.title, path=path_title(rows=rows, topic_id=item.id))
            for item in matched_topics
        ]
        remaining = max(0, SEARCH_LIMIT - len(topics))
        matched_materials = await self._materials.search(
            query=cleaned,
            visible_topic_ids=visible_ids,
            published_only=not tutor,
            limit=remaining,
        )
        materials = [
            schemas.SearchHit(id=item.id, title=item.title, path=path_title(rows=rows, topic_id=item.topic_id))
            for item in matched_materials
        ]
        return schemas.SearchResults(topics=topics, materials=materials)

    # ---- темы -------------------------------------------------------------

    async def create_topic(self, data: schemas.TopicCreate) -> schemas.TopicDetail:
        if data.parent_id is not None:
            await self._topic_or_raise(topic_id=data.parent_id)
            rows = to_rows(topics=await self._topics.list_all())
            if depth_of(rows=rows, topic_id=data.parent_id) >= MAX_DEPTH:
                raise AppError('Нельзя создать тему глубже шести уровней')
        siblings = await self._topics.siblings(parent_id=data.parent_id)
        topic = await self._topics.add(Topic(
            parent_id=data.parent_id,
            title=data.title,
            position=next_position(positions=[item.position for item in siblings]),
        ))
        await self._db.commit()
        return await self._detail(topic_id=topic.id, tutor=True)

    async def rename_topic(self, topic_id: int, data: schemas.TopicPatch) -> schemas.TopicDetail:
        topic = await self._topic_or_raise(topic_id=topic_id)
        topic.title = data.title
        await self._db.commit()
        return await self._detail(topic_id=topic_id, tutor=True)

    async def delete_topic(self, topic_id: int) -> None:
        topic = await self._topic_or_raise(topic_id=topic_id)
        ids = await self._topics.subtree_ids(topic_id=topic_id)
        files = list(await self._materials.files_in_topics(topic_ids=ids))
        await self._topics.delete(topic=topic)
        await self._purge_files(files=files)

    async def move_topic(self, topic_id: int, direction: str) -> None:
        topic = await self._topic_or_raise(topic_id=topic_id)
        siblings = await self._topics.siblings(parent_id=topic.parent_id)
        await self._apply_swap(siblings=siblings, item_id=topic_id, direction=direction)

    # ---- материалы --------------------------------------------------------

    async def create_material(self, data: schemas.MaterialCreate) -> schemas.MaterialDetail:
        await self._topic_or_raise(topic_id=data.topic_id)
        siblings = await self._materials.siblings(topic_id=data.topic_id)
        material = await self._materials.add(Material(
            topic_id=data.topic_id,
            title=data.title,
            body_md='',
            is_published=False,
            position=next_position(positions=[item.position for item in siblings]),
        ))
        await self._db.commit()
        created = await self._material_or_raise(material_id=material.id)
        return await self._material_detail(material=created)

    async def update_material(self, material_id: int, data: schemas.MaterialPatch) -> schemas.MaterialDetail:
        material = await self._material_or_raise(material_id=material_id)
        if data.title is not None:
            material.title = data.title
        if data.body_md is not None:
            material.body_md = data.body_md
        if data.is_published is not None:
            material.is_published = data.is_published
        material.updated_at = datetime.now(timezone.utc)
        await self._db.commit()
        return await self._material_detail(material=material)

    async def delete_material(self, material_id: int) -> None:
        material = await self._material_or_raise(material_id=material_id)
        files = list(material.files)
        await self._materials.delete(material=material)
        await self._purge_files(files=files)

    async def move_material(self, material_id: int, direction: str) -> None:
        material = await self._material_or_raise(material_id=material_id)
        siblings = await self._materials.siblings(topic_id=material.topic_id)
        await self._apply_swap(siblings=siblings, item_id=material_id, direction=direction)
