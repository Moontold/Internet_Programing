import logging
import secrets
from dataclasses import dataclass
from typing import Optional

import httpx

VK_API_BASE = 'https://api.vk.com/method'
VK_API_VERSION = '5.199'
VK_ERROR_MESSAGES_FORBIDDEN = 901


@dataclass(frozen=True)
class LongPollServer:
    server: str
    key: str
    ts: str


@dataclass(frozen=True)
class VkMessage:
    peer_id: int
    text: str


@dataclass(frozen=True)
class SendResult:
    ok: bool
    error_code: int = 0
    description: str = ''

    @property
    def forbidden(self) -> bool:
        """Ошибка 901: пользователь запретил сообщения от сообщества."""
        return self.error_code == VK_ERROR_MESSAGES_FORBIDDEN


class VkClient:
    """Тонкий клиент VK API: отправка сообщений и Bots Long Poll API."""

    def __init__(self, token: str) -> None:
        self.log = logging.getLogger('VkClient')
        self._token = token
        self._client = httpx.AsyncClient(timeout=40.0)

    async def close(self) -> None:
        await self._client.aclose()

    async def _call(self, method: str, data: dict) -> Optional[dict]:
        params = {**data, 'access_token': self._token, 'v': VK_API_VERSION}
        try:
            response = await self._client.post(f'{VK_API_BASE}/{method}', data=params)
        except httpx.HTTPError as exc:
            self.log.warning('VK %s failed: %s', method, exc)
            return None
        if response.status_code != httpx.codes.OK:
            self.log.warning('VK %s HTTP %s: %s', method, response.status_code, response.text[:200])
            return None
        try:
            return response.json()
        except ValueError:
            self.log.warning('VK %s invalid JSON: %s', method, response.text[:200])
            return None

    async def send_message(self, peer_id: int, text: str) -> SendResult:
        payload = await self._call(
            'messages.send',
            {
                'peer_id': peer_id,
                'message': text,
                'random_id': secrets.randbits(31),
            },
        )
        if payload is None:
            return SendResult(ok=False, error_code=0, description='network error')
        if 'error' in payload:
            error = payload['error'] or {}
            code = int(error.get('error_code', 0))
            msg = str(error.get('error_msg', ''))
            self.log.warning('VK messages.send error %s: %s', code, msg)
            return SendResult(ok=False, error_code=code, description=msg)
        return SendResult(ok=True)

    async def get_long_poll_server(self, group_id: int) -> Optional[LongPollServer]:
        payload = await self._call('groups.getLongPollServer', {'group_id': group_id})
        if payload is None:
            return None
        if 'error' in payload:
            error = payload['error'] or {}
            self.log.warning(
                'VK groups.getLongPollServer error %s: %s',
                error.get('error_code'),
                error.get('error_msg'),
            )
            return None
        body = payload.get('response') or {}
        server = body.get('server')
        key = body.get('key')
        ts = body.get('ts')
        if not server or not key or ts is None:
            self.log.warning('VK groups.getLongPollServer unexpected payload: %s', payload)
            return None
        return LongPollServer(server=str(server), key=str(key), ts=str(ts))

    async def poll(
        self,
        server: LongPollServer,
        wait: int = 25,
    ) -> tuple[Optional[str], list[VkMessage], bool]:
        """Один запрос Bots Long Poll. Возвращает (new_ts, messages, need_refresh)."""
        try:
            response = await self._client.get(
                server.server,
                params={'act': 'a_check', 'key': server.key, 'ts': server.ts, 'wait': wait},
                timeout=wait + 15.0,
            )
        except httpx.HTTPError as exc:
            self.log.warning('VK Long Poll request failed: %s', exc)
            return None, [], False
        if response.status_code != httpx.codes.OK:
            self.log.warning('VK Long Poll HTTP %s: %s', response.status_code, response.text[:200])
            return None, [], True
        try:
            payload = response.json()
        except ValueError:
            self.log.warning('VK Long Poll invalid JSON: %s', response.text[:200])
            return None, [], True

        failed = payload.get('failed')
        if failed == 1:
            return str(payload.get('ts', server.ts)), [], False
        if failed in (2, 3):
            return None, [], True

        new_ts = str(payload.get('ts', server.ts))
        messages: list[VkMessage] = []
        for item in payload.get('updates', []):
            if item.get('type') != 'message_new':
                continue
            obj = item.get('object') or {}
            msg = obj.get('message') or obj
            peer_id = msg.get('peer_id')
            if peer_id is None:
                continue
            messages.append(VkMessage(peer_id=int(peer_id), text=str(msg.get('text', ''))))
        return new_ts, messages, False
