"""Чистая логика дерева раздела «Теория»: сборка, обрезка черновиков, крошки, порядок. Без БД."""
from dataclasses import dataclass, field
from typing import Optional, Sequence

MAX_DEPTH = 6


@dataclass(frozen=True)
class TopicRow:
    id: int
    parent_id: Optional[int]
    title: str
    position: int


@dataclass(frozen=True)
class MaterialCount:
    topic_id: int
    total: int
    published: int
    files: int = 0


@dataclass
class TopicNode:
    id: int
    parent_id: Optional[int]
    title: str
    position: int
    total_count: int = 0
    published_count: int = 0
    files_count: int = 0
    children: list['TopicNode'] = field(default_factory=list)


def build_tree(rows: Sequence[TopicRow], counts: Sequence[MaterialCount]) -> list[TopicNode]:
    own = {item.topic_id: item for item in counts}
    nodes = {
        row.id: TopicNode(
            id=row.id,
            parent_id=row.parent_id,
            title=row.title,
            position=row.position,
            total_count=own[row.id].total if row.id in own else 0,
            published_count=own[row.id].published if row.id in own else 0,
            files_count=own[row.id].files if row.id in own else 0,
        )
        for row in rows
    }
    roots: list[TopicNode] = []
    for node in nodes.values():
        parent = nodes.get(node.parent_id) if node.parent_id is not None else None
        if parent is None:
            roots.append(node)
        else:
            parent.children.append(node)

    def finish(node: TopicNode) -> None:
        node.children.sort(key=lambda child: (child.position, child.id))
        for child in node.children:
            finish(child)
            node.total_count += child.total_count
            node.published_count += child.published_count
            node.files_count += child.files_count

    roots.sort(key=lambda item: (item.position, item.id))
    for root in roots:
        finish(root)
    return roots


def prune_unpublished(nodes: list[TopicNode]) -> list[TopicNode]:
    """Копия дерева без поддеревьев, в которых нет ни одного опубликованного материала."""
    result: list[TopicNode] = []
    for node in nodes:
        if node.published_count == 0:
            continue
        result.append(TopicNode(
            id=node.id,
            parent_id=node.parent_id,
            title=node.title,
            position=node.position,
            total_count=node.published_count,
            published_count=node.published_count,
            files_count=0,
            children=prune_unpublished(nodes=node.children),
        ))
    return result


def flatten(nodes: list[TopicNode]) -> dict[int, TopicNode]:
    index: dict[int, TopicNode] = {}
    stack = list(nodes)
    while stack:
        node = stack.pop()
        index[node.id] = node
        stack.extend(node.children)
    return index


def breadcrumbs(rows: Sequence[TopicRow], topic_id: int) -> list[TopicRow]:
    """Цепочка от корня до самой темы включительно. Пусто, если тема неизвестна."""
    by_id = {row.id: row for row in rows}
    chain: list[TopicRow] = []
    current = by_id.get(topic_id)
    seen: set[int] = set()
    while current is not None and current.id not in seen:
        seen.add(current.id)
        chain.append(current)
        current = by_id.get(current.parent_id) if current.parent_id is not None else None
    chain.reverse()
    return chain


def depth_of(rows: Sequence[TopicRow], topic_id: int) -> int:
    return len(breadcrumbs(rows=rows, topic_id=topic_id))


def path_title(rows: Sequence[TopicRow], topic_id: int) -> str:
    return ' / '.join(item.title for item in breadcrumbs(rows=rows, topic_id=topic_id))


def next_position(positions: Sequence[int]) -> int:
    return max(positions) + 1 if positions else 0


def swap_positions(
    items: Sequence[tuple[int, int]],
    item_id: int,
    direction: str,
) -> Optional[tuple[tuple[int, int], tuple[int, int]]]:
    """Возвращает ((item_id, new_pos), (neighbour_id, new_pos)) или None на краю списка.

    `items` — пары (id, position) в текущем порядке отображения.
    """
    ids = [item[0] for item in items]
    if item_id not in ids:
        return None
    index = ids.index(item_id)
    neighbour_index = index - 1 if direction == 'up' else index + 1
    if neighbour_index < 0 or neighbour_index >= len(items):
        return None
    _, own_pos = items[index]
    neighbour_id, neighbour_pos = items[neighbour_index]
    if own_pos == neighbour_pos:
        if direction == 'down':
            return (item_id, neighbour_pos + 1), (neighbour_id, neighbour_pos)
        return (item_id, neighbour_pos), (neighbour_id, neighbour_pos + 1)
    return (item_id, neighbour_pos), (neighbour_id, own_pos)
