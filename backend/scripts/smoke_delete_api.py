"""Сквозной смоук-прогон API удаления учеников и родителей (Issue #33).

Запуск из backend/ при поднятом стенде:
    python scripts/smoke_delete_api.py

Переменные окружения (необязательно):
    API_BASE (по умолчанию http://localhost/api), APP_ORIGIN (http://localhost),
    TUTOR_LOGIN, TUTOR_PASSWORD, UPLOAD_DIR (если задан — проверяет удаление файлов с диска).
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from http.cookiejar import CookieJar
from pathlib import Path
from typing import Optional

BASE = os.environ.get('API_BASE', 'http://localhost/api').rstrip('/')
TUTOR = (os.environ.get('TUTOR_LOGIN', 'teacher'), os.environ.get('TUTOR_PASSWORD', 'change-me-too'))
UPLOAD_DIR = Path(os.environ['UPLOAD_DIR']) if os.environ.get('UPLOAD_DIR') else None
ORIGIN = os.environ.get('APP_ORIGIN', 'http://localhost')
SUFFIX = uuid.uuid4().hex[:6]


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


def check(condition: bool, label: str) -> None:
    print(('ok    ' if condition else 'FAIL  ') + label)
    if not condition:
        sys.exit(1)


def login(who: tuple[str, str]) -> urllib.request.OpenerDirector:
    opener = client()
    result = call(opener, 'POST', '/auth/login', {'login': who[0], 'password': who[1]})
    check(not result['error'], f'вход {who[0]}: {result["message"]}')
    return opener


def new_parent(tutor: urllib.request.OpenerDirector, name: str, login_name: str) -> dict:
    result = call(tutor, 'POST', '/parents', {
        'full_name': name,
        'login': f'{login_name}_{SUFFIX}',
        'password': 'smoke-pass-1',
        'phone': '+70000000000',
    })
    check(not result['error'], f'родитель {name} создан: {result["message"]}')
    return result['payload']['parent']


def new_student(tutor: urllib.request.OpenerDirector, name: str, login_name: str, parent_id: int) -> dict:
    result = call(tutor, 'POST', '/students', {
        'full_name': name,
        'login': f'{login_name}_{SUFFIX}',
        'password': 'smoke-pass-1',
        'parent_id': parent_id,
        'grade': 7,
        'format': 'online',
        'price_per_lesson': 1000,
    })
    check(not result['error'], f'ученик {name} создан: {result["message"]}')
    return result['payload']['student']


def lessons_of(tutor: urllib.request.OpenerDirector, student_id: Optional[int] = None) -> list[dict]:
    now = datetime.now(timezone.utc)
    params: dict = {
        'start': (now - timedelta(days=30)).isoformat(),
        'end': (now + timedelta(days=200)).isoformat(),
    }
    if student_id is not None:
        params['student_id'] = student_id
    result = call(tutor, 'GET', f'/lessons?{urllib.parse.urlencode(params)}')
    check(not result['error'], f'список занятий: {result["message"]}')
    return result['payload']['lessons']


def error_of(opener: urllib.request.OpenerDirector, method: str, path: str) -> str:
    try:
        return call(opener, method, path)['message']
    except urllib.error.HTTPError as error:
        return f'HTTP {error.code}'


def files_on_disk() -> Optional[set[str]]:
    if UPLOAD_DIR is None or not UPLOAD_DIR.exists():
        return None
    return {item.name for item in UPLOAD_DIR.iterdir() if item.is_file()}


def main() -> None:
    tutor = login(TUTOR)
    now = datetime.now(timezone.utc)
    start = (now + timedelta(days=1)).replace(microsecond=0)

    # --- одиночный ученик: его занятия, серия и файлы уходят вместе с ним ----
    solo_parent = new_parent(tutor, 'Смоукин', 'smokin')
    solo = new_student(tutor, 'Соло', 'solo', solo_parent['id'])

    series = call(tutor, 'POST', '/series', {
        'first_start': start.isoformat(),
        'duration_minutes': 60,
        'interval_weeks': 1,
        'student_ids': [solo['id']],
    })
    check(not series['error'], f'серия создана: {series["message"]}')
    single = call(tutor, 'POST', '/lessons', {
        'scheduled_start': (start + timedelta(days=2)).isoformat(),
        'duration_minutes': 60,
        'student_ids': [solo['id']],
    })['payload']
    attached = upload(tutor, f'/lessons/{single["id"]}/files', 'solo.txt', b'smoke', 'text/plain')['payload']
    payment = call(tutor, 'POST', f'/parents/{solo_parent["id"]}/payments', {
        'amount': 5000,
        'paid_on': now.date().isoformat(),
        'comment': 'смоук',
    })['payload']
    check(len(lessons_of(tutor, solo['id'])) > 1, 'у ученика есть занятия (серия + разовое)')
    check(bool(payment['id']) and bool(attached['id']), 'платёж и файл созданы')

    stored_before = files_on_disk()

    deleted = call(tutor, 'DELETE', f'/students/{solo["id"]}')
    check(not deleted['error'], f'ученик удалён: {deleted["message"]}')
    check(error_of(tutor, 'GET', f'/students/{solo["id"]}') == 'Ученик не найден', 'карточка ученика не открывается')
    left = lessons_of(tutor, None)
    check(
        all(solo['id'] not in [item['student_id'] for item in one['participants']] for one in left),
        'занятий удалённого ученика не осталось',
    )
    if stored_before is not None:
        stored_after = files_on_disk()
        check(stored_after is not None and len(stored_before - stored_after) == 1, 'файл занятия стёрт с диска')

    parent_card = call(tutor, 'GET', f'/parents/{solo_parent["id"]}')['payload']
    check(parent_card['children'] == [], 'родитель остался, детей у него нет')
    finance = call(tutor, 'GET', f'/parents/{solo_parent["id"]}/finance')['payload']
    check([item['id'] for item in finance['payments']] == [payment['id']], 'платёж родителя на месте')

    # --- групповое занятие и серия выживают, пока есть другой участник --------
    family = new_parent(tutor, 'Групповы', 'groupov')
    first = new_student(tutor, 'Первый', 'first', family['id'])
    second = new_student(tutor, 'Второй', 'second', family['id'])
    group = call(tutor, 'POST', '/lessons', {
        'scheduled_start': (start + timedelta(days=3)).isoformat(),
        'duration_minutes': 60,
        'student_ids': [first['id'], second['id']],
    })['payload']
    call(tutor, 'POST', '/series', {
        'first_start': (start + timedelta(days=4)).isoformat(),
        'duration_minutes': 60,
        'interval_weeks': 1,
        'student_ids': [first['id'], second['id']],
    })

    call(tutor, 'DELETE', f'/students/{first["id"]}')
    survived = call(tutor, 'GET', f'/lessons/{group["id"]}')
    check(not survived['error'], 'групповое занятие уцелело после удаления одного ученика')
    check(
        [item['student_id'] for item in survived['payload']['participants']] == [second['id']],
        'в групповом занятии остался второй ученик',
    )
    check(
        len(call(tutor, 'GET', f'/students/{second["id"]}')['payload']['series']) == 1,
        'общая серия уцелела у второго ученика',
    )

    # --- удаление родителя забирает оставшегося ребёнка и его занятия ---------
    dropped = call(tutor, 'DELETE', f'/parents/{family["id"]}')
    check(not dropped['error'], f'родитель удалён: {dropped["message"]}')
    check(error_of(tutor, 'GET', f'/parents/{family["id"]}') == 'Родитель не найден', 'карточка родителя не открывается')
    check(error_of(tutor, 'GET', f'/students/{second["id"]}') == 'Ученик не найден', 'ребёнок удалён вместе с родителем')
    check(error_of(tutor, 'GET', f'/lessons/{group["id"]}') == 'Занятие не найдено', 'групповое занятие удалено')

    # --- остальное приложение работает без сбоев ------------------------------
    check(not call(tutor, 'GET', '/finance/summary')['error'], 'сводка по финансам считается')
    check(not call(tutor, 'GET', '/students')['error'], 'список учеников открывается')
    check(not call(tutor, 'GET', '/parents')['error'], 'список родителей открывается')
    check(lessons_of(tutor, None) is not None, 'календарь открывается')
    check(error_of(tutor, 'DELETE', '/students/999999') == 'Ученик не найден', 'удаление несуществующего ученика')
    check(error_of(tutor, 'DELETE', '/parents/999999') == 'Родитель не найден', 'удаление несуществующего родителя')

    call(tutor, 'DELETE', f'/parents/{solo_parent["id"]}')
    print('\nALL OK')


if __name__ == '__main__':
    main()
