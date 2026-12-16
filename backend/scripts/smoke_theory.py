"""Смоук-прогон чистой логики app.core.theory без БД. Запуск из backend/: python scripts/smoke_theory.py"""
import sys

sys.path.insert(0, '.')

from app.core.theory import (  # noqa: E402
    MAX_DEPTH, MaterialCount, TopicRow, breadcrumbs, build_tree, depth_of, flatten, next_position, path_title,
    prune_unpublished, swap_positions,
)

ROWS = [
    TopicRow(id=1, parent_id=None, title='Алгебра', position=1),
    TopicRow(id=2, parent_id=1, title='Дроби', position=0),
    TopicRow(id=3, parent_id=1, title='Уравнения', position=1),
    TopicRow(id=4, parent_id=3, title='Квадратные', position=0),
    TopicRow(id=5, parent_id=None, title='Геометрия', position=0),
    TopicRow(id=6, parent_id=5, title='Пустая', position=0),
]
COUNTS = [
    MaterialCount(topic_id=2, total=2, published=1, files=3),
    MaterialCount(topic_id=4, total=1, published=0, files=2),
]


def check(condition: bool, label: str) -> None:
    print(('ok    ' if condition else 'FAIL  ') + label)
    if not condition:
        sys.exit(1)


def main() -> None:
    check(MAX_DEPTH == 6, 'максимальная глубина 6')
    tree = build_tree(rows=ROWS, counts=COUNTS)
    check([node.title for node in tree] == ['Геометрия', 'Алгебра'], 'корень отсортирован по position')
    algebra = tree[1]
    check([node.title for node in algebra.children] == ['Дроби', 'Уравнения'], 'дети по position')
    check(
        algebra.total_count == 3 and algebra.published_count == 1 and algebra.files_count == 5,
        'счётчики материалов и файлов поддерева',
    )
    check(
        algebra.children[1].total_count == 1
        and algebra.children[1].published_count == 0
        and algebra.children[1].files_count == 2,
        'счётчики внука',
    )

    pruned = prune_unpublished(nodes=tree)
    check([node.title for node in pruned] == ['Алгебра'], 'пустая Геометрия обрезана')
    check([node.title for node in pruned[0].children] == ['Дроби'], 'Уравнения без публикаций обрезаны')
    check(
        pruned[0].total_count == 1 and pruned[0].published_count == 1 and pruned[0].files_count == 0,
        'в обрезанном дереве скрыто число черновиков и файлов',
    )
    check(len(tree[1].children) == 2 and tree[1].files_count == 5, 'исходное дерево не изменилось')

    index = flatten(nodes=tree)
    check(set(index) == {1, 2, 3, 4, 5, 6}, 'flatten собирает все узлы')

    crumbs = breadcrumbs(rows=ROWS, topic_id=4)
    check([item.title for item in crumbs] == ['Алгебра', 'Уравнения', 'Квадратные'], 'крошки от корня')
    check(breadcrumbs(rows=ROWS, topic_id=999) == [], 'крошки неизвестной темы пусты')
    check(depth_of(rows=ROWS, topic_id=4) == 3, 'глубина 3')
    check(depth_of(rows=ROWS, topic_id=1) == 1, 'глубина корня 1')
    check(path_title(rows=ROWS, topic_id=4) == 'Алгебра / Уравнения / Квадратные', 'путь для поиска')

    siblings = [(10, 0), (11, 1), (12, 2)]
    check(swap_positions(items=siblings, item_id=11, direction='up') == ((11, 0), (10, 1)), 'вверх меняет соседей')
    check(swap_positions(items=siblings, item_id=11, direction='down') == ((11, 2), (12, 1)), 'вниз меняет соседей')
    check(swap_positions(items=siblings, item_id=10, direction='up') is None, 'первый вверх — ничего')
    check(swap_positions(items=siblings, item_id=12, direction='down') is None, 'последний вниз — ничего')
    equal = [(10, 0), (11, 0)]
    check(swap_positions(items=equal, item_id=10, direction='down') == ((10, 1), (11, 0)), 'равные позиции вниз')
    check(swap_positions(items=equal, item_id=11, direction='up') == ((11, 0), (10, 1)), 'равные позиции вверх')
    check(next_position(positions=[0, 3, 1]) == 4, 'следующая позиция')
    check(next_position(positions=[]) == 0, 'первая позиция')
    print('\nALL OK')


if __name__ == '__main__':
    main()
