"""Сквозной смоук-прогон API раздела «Теория» (ТТ-01 – ТТ-11).

Запуск из backend/ при поднятом стенде:
    python scripts/smoke_theory_api.py

Переменные окружения (необязательно):
    API_BASE (по умолчанию http://localhost/api), APP_ORIGIN (http://localhost),
    TUTOR_LOGIN, TUTOR_PASSWORD, PARENT_LOGIN, PARENT_PASSWORD, STUDENT_LOGIN, STUDENT_PASSWORD,
    UPLOAD_DIR (если задан — дополнительно проверяет удаление файлов с диска).
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from http.cookiejar import CookieJar
from typing import Optional

BASE = os.environ.get('API_BASE', 'http://localhost/api').rstrip('/')
ORIGIN = os.environ.get('APP_ORIGIN', 'http://localhost')
TUTOR = (os.environ.get('TUTOR_LOGIN', 'teacher'), os.environ.get('TUTOR_PASSWORD', 'change-me-too'))
PARENT = (os.environ.get('PARENT_LOGIN', 'ivanova'), os.environ.get('PARENT_PASSWORD', 'parent123'))
STUDENT = (os.environ.get('STUDENT_LOGIN', 'masha'), os.environ.get('STUDENT_PASSWORD', 'student123'))
UPLOAD_DIR = os.environ.get('UPLOAD_DIR', '')


def client() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))


def call(opener: urllib.request.OpenerDirector, method: str, path: str, data: Optional[dict] = None) -> dict:
    body = json.dumps(data).encode('utf-8') if data is not None else None
    request = urllib.request.Request(f'{BASE}{path}', data=body, method=method)
    request.add_header('Content-Type', 'application/json')
    request.add_header('Origin', ORIGIN)
    with opener.open(request) as response:
        return json.loads(response.read().decode('utf-8'))


def upload(opener: urllib.request.OpenerDirector, path: str, name: str, content: bytes, mime: str) -> dict:
    boundary = uuid.uuid4().hex
    body = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
        f'Content-Type: {mime}\r\n\r\n'
    ).encode('utf-8') + content + f'\r\n--{boundary}--\r\n'.encode('utf-8')
    request = urllib.request.Request(f'{BASE}{path}', data=body, method='POST')
    request.add_header('Content-Type', f'multipart/form-data; boundary={boundary}')
    request.add_header('Origin', ORIGIN)
    with opener.open(request) as response:
        return json.loads(response.read().decode('utf-8'))


def status_of(opener: urllib.request.OpenerDirector, path: str) -> tuple[int, str]:
    request = urllib.request.Request(f'{BASE}{path}', method='GET')
    request.add_header('Origin', ORIGIN)
    try:
        with opener.open(request) as response:
            return response.status, ''
    except urllib.error.HTTPError as error:
        raw = error.read().decode('utf-8', errors='replace')
        return error.code, raw


def status_of_post(opener: urllib.request.OpenerDirector, path: str, data: dict) -> int:
    request = urllib.request.Request(f'{BASE}{path}', data=json.dumps(data).encode('utf-8'), method='POST')
    request.add_header('Content-Type', 'application/json')
    request.add_header('Origin', ORIGIN)
    try:
        with opener.open(request) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def check(condition: bool, label: str) -> None:
    print(('ok    ' if condition else 'FAIL  ') + label)
    if not condition:
        sys.exit(1)


def login(who: tuple[str, str]) -> urllib.request.OpenerDirector:
    opener = client()
    result = call(opener, 'POST', '/auth/login', {'login': who[0], 'password': who[1]})
    check(not result['error'], f'вход {who[0]}: {result["message"]}')
    return opener


def find(nodes: list, topic_id: int) -> Optional[dict]:
    for node in nodes:
        if node['id'] == topic_id:
            return node
        inner = find(node['children'], topic_id)
        if inner is not None:
            return inner
    return None


def main() -> None:
    tutor = login(TUTOR)
    root = call(tutor, 'POST', '/theory/topics', {'parent_id': None, 'title': 'Смоук раздел'})['payload']
    child = call(tutor, 'POST', '/theory/topics', {'parent_id': root['id'], 'title': 'Дроби'})['payload']
    grandchild = call(tutor, 'POST', '/theory/topics', {'parent_id': child['id'], 'title': 'Сложение дробей'})['payload']
    empty = call(tutor, 'POST', '/theory/topics', {'parent_id': root['id'], 'title': 'Пустая ветка'})['payload']
    check(bool(root['id'] and child['id'] and grandchild['id'] and empty['id']), 'дерево в три уровня создано')

    check(status_of_post(tutor, '/theory/topics', {'parent_id': None, 'title': '   '}) == 422, 'пустое название отклонено')

    draft = call(tutor, 'POST', '/theory/materials', {'topic_id': grandchild['id'], 'title': 'Черновик'})['payload']
    public = call(tutor, 'POST', '/theory/materials', {'topic_id': grandchild['id'], 'title': 'Правило сложения'})['payload']
    check(not draft['is_published'] and not public['is_published'], 'материалы созданы черновиками')

    updated = call(
        tutor,
        'PATCH',
        f'/theory/materials/{public["id"]}',
        {'body_md': '# Сложение\n\nПриводим к общему знаменателю.', 'is_published': True},
    )['payload']
    check(updated['is_published'] and updated['body_md'].startswith('# Сложение'), 'материал опубликован с текстом')

    file_public = upload(tutor, f'/theory/materials/{public["id"]}/files', 'a.txt', b'hello', 'text/plain')['payload']
    file_draft = upload(tutor, f'/theory/materials/{draft["id"]}/files', 'b.txt', b'secret', 'text/plain')['payload']
    check(bool(file_public['id'] and file_draft['id']), 'файлы загружены')

    tree = call(tutor, 'GET', '/theory/tree')['payload']['topics']
    node = find(tree, root['id'])
    check(
        node is not None and node['total_count'] == 2 and node['published_count'] == 1 and node['files_count'] == 2,
        'счётчики материалов и файлов у репетитора',
    )
    check(find(tree, empty['id']) is not None, 'репетитор видит пустую ветку')

    for who in (STUDENT, PARENT):
        viewer = login(who)
        tree = call(viewer, 'GET', '/theory/tree')['payload']['topics']
        check(find(tree, empty['id']) is None, f'{who[0]}: пустая ветка скрыта')
        check(find(tree, grandchild['id']) is not None, f'{who[0]}: ветка с публикацией видна')
        topic = call(viewer, 'GET', f'/theory/topics/{grandchild["id"]}')['payload']
        check([item['id'] for item in topic['materials']] == [public['id']], f'{who[0]}: только опубликованное')
        check(
            [crumb['title'] for crumb in topic['crumbs']] == ['Смоук раздел', 'Дроби', 'Сложение дробей'],
            f'{who[0]}: крошки',
        )
        hidden = call(viewer, 'GET', f'/theory/materials/{draft["id"]}')
        check(hidden['error'] and hidden['message'] == 'Материал не найден', f'{who[0]}: черновик не найден')
        gone = call(viewer, 'GET', f'/theory/topics/{empty["id"]}')
        check(gone['error'] and gone['message'] == 'Тема не найдена', f'{who[0]}: пустая тема не найдена')
        ok_code, _ = status_of(viewer, f'/files/{file_public["id"]}')
        check(ok_code == 200, f'{who[0]}: файл публикации скачивается')
        draft_code, draft_body = status_of(viewer, f'/files/{file_draft["id"]}')
        check(draft_code == 404 and 'Файл не найден' in draft_body, f'{who[0]}: файл черновика отдаёт 404')
        found = call(viewer, 'GET', '/theory/search?q=' + urllib.parse.quote('СЛОЖ'))['payload']
        check([hit['id'] for hit in found['materials']] == [public['id']], f'{who[0]}: поиск материалов')
        check(any(hit['id'] == grandchild['id'] for hit in found['topics']), f'{who[0]}: поиск тем')
        check(found['materials'][0]['path'] == 'Смоук раздел / Дроби / Сложение дробей', f'{who[0]}: путь в поиске')
        draft_search = call(viewer, 'GET', '/theory/search?q=' + urllib.parse.quote('Чернов'))['payload']
        check(draft_search['materials'] == [], f'{who[0]}: черновик не находится поиском')
        check(
            status_of_post(viewer, '/theory/topics', {'parent_id': None, 'title': 'x'}) == 403,
            f'{who[0]}: правка запрещена',
        )

    call(tutor, 'POST', f'/theory/topics/{empty["id"]}/move', {'direction': 'up'})
    topic = call(tutor, 'GET', f'/theory/topics/{root["id"]}')['payload']
    check([item['id'] for item in topic['children']] == [empty['id'], child['id']], 'перемещение темы вверх')
    call(tutor, 'POST', f'/theory/topics/{empty["id"]}/move', {'direction': 'up'})
    topic = call(tutor, 'GET', f'/theory/topics/{root["id"]}')['payload']
    check([item['id'] for item in topic['children']] == [empty['id'], child['id']], 'крайний элемент не двигается')
    call(tutor, 'POST', f'/theory/materials/{public["id"]}/move', {'direction': 'up'})
    topic = call(tutor, 'GET', f'/theory/topics/{grandchild["id"]}')['payload']
    check([item['id'] for item in topic['materials']] == [public['id'], draft['id']], 'перемещение материала вверх')

    short = call(tutor, 'GET', '/theory/search?q=' + urllib.parse.quote('с'))
    check(short['error'] and short['message'] == 'Введите не меньше двух символов', 'поиск короче двух символов отклонён')

    deep_parent = grandchild['id']
    for level in range(3):
        deep_parent = call(
            tutor, 'POST', '/theory/topics', {'parent_id': deep_parent, 'title': f'Уровень {level + 4}'}
        )['payload']['id']
    too_deep = call(tutor, 'POST', '/theory/topics', {'parent_id': deep_parent, 'title': 'Уровень 7'})
    check(
        too_deep['error'] and too_deep['message'] == 'Нельзя создать тему глубже шести уровней',
        'седьмой уровень запрещён',
    )

    stored_before = set(os.listdir(UPLOAD_DIR)) if UPLOAD_DIR and os.path.isdir(UPLOAD_DIR) else None
    result = call(tutor, 'DELETE', f'/theory/topics/{root["id"]}')
    check(not result['error'], 'корень удалён')
    gone = call(tutor, 'GET', f'/theory/materials/{public["id"]}')
    check(gone['error'], 'материал исчез вместе с темой')
    gone_topic = call(tutor, 'GET', f'/theory/topics/{deep_parent}')
    check(gone_topic['error'], 'глубокая подтема исчезла вместе с корнем')
    if stored_before is not None:
        stored_after = set(os.listdir(UPLOAD_DIR))
        check(len(stored_before - stored_after) == 2, f'два файла стёрты с диска ({UPLOAD_DIR})')
    print('\nALL OK')


if __name__ == '__main__':
    main()
