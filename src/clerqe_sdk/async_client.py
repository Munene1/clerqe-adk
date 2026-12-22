from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator, AsyncIterator, Mapping

import httpx

from ._shared import RETRY_STATUSES, SSEParser, configuration, delay, headers, segment, validate_path
from .client import SOCKET_LOG, http_error, network_error
from .errors import APIError, NetworkError, ProtocolError, SDKTimeoutError
from .resources import AsyncResources


class AsyncClient(AsyncResources):
    def __init__(self, base_url: str | None = None, api_key: str | None = None, *,
                 timeout: float = 30, retries: int = 2, transport: httpx.AsyncBaseTransport | None = None):
        self.base, self._key = configuration(base_url, api_key, timeout, retries)
        self.timeout, self.retries = timeout, retries
        self._http = httpx.AsyncClient(base_url=self.base, timeout=timeout, follow_redirects=False, transport=transport)

    async def __aenter__(self) -> AsyncClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    async def close(self) -> None:
        await self._http.aclose()

    async def request(self, method: str, path: str, body: Mapping[str, Any] | None = None, *,
                      query: Mapping[str, Any] | None = None, actor: str | None = None,
                      idempotency_key: str | None = None) -> dict[str, Any]:
        validate_path(path)
        method = method.upper()
        hdr = headers(self._key, actor, idempotency_key)
        attempts = self.retries if method in ("GET", "HEAD") else 0
        for attempt in range(attempts + 1):
            try:
                response = await self._http.request(method, path, json=body, params=query, headers=hdr)
            except (httpx.TimeoutException, httpx.RequestError) as exc:
                if attempt < attempts:
                    await asyncio.sleep(delay(attempt))
                    continue
                raise network_error(exc) from None
            if response.status_code in RETRY_STATUSES and attempt < attempts:
                await response.aclose()
                await asyncio.sleep(delay(attempt))
                continue
            if not response.is_success:
                raise http_error(response)
            try:
                return response.json()
            except ValueError:
                raise ProtocolError("Invalid API JSON") from None
        raise NetworkError()

    async def _events(self, method: str, path: str, body: Mapping[str, Any] | None, query: Mapping[str, Any] | None,
                      actor: str | None, key: str | None) -> AsyncGenerator[dict[str, Any], None]:
        validate_path(path)
        hdr = headers(self._key, actor, key) | {"Accept": "text/event-stream"}
        try:
            async with self._http.stream(method, path, json=body, params=query, headers=hdr) as response:
                if not response.is_success:
                    await response.aread()
                    raise http_error(response)
                if "text/event-stream" not in response.headers.get("content-type", ""):
                    raise ProtocolError("Expected an SSE response")
                parser = SSEParser()
                async for line in response.aiter_lines():
                    event = parser.line(line)
                    if event is not None:
                        yield event
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            raise network_error(exc) from None

    def stream(self, method: str, path: str, body: Mapping[str, Any] | None = None, *,
               query: Mapping[str, Any] | None = None, actor: str | None = None,
               idempotency_key: str | None = None) -> AsyncEventStream:
        return AsyncEventStream(self._events(method, path, body, query, actor, idempotency_key))

    def stream_agent(self, agent_id: str, message: str, key: str) -> AsyncEventStream:
        return self.stream("POST", f"/v1/agents/{segment(agent_id)}/invoke", {"message": message},
                           idempotency_key=key)

    def stream_conversation(self, conversation_id: str, body: Mapping[str, Any]) -> AsyncEventStream:
        return self.stream("POST", f"/v1/conversations/{segment(conversation_id)}/stream", body)

    def conversation_events(self, conversation_id: str, after: int = 0) -> AsyncEventStream:
        return self.stream("GET", f"/v1/conversations/{segment(conversation_id)}/events", query={"after": after})

    @asynccontextmanager
    async def websocket(self, agent_id: str) -> AsyncIterator[AsyncSocket]:
        async with self._socket(f"/v1/agents/{segment(agent_id)}/invoke", self._key) as socket:
            yield socket

    @asynccontextmanager
    async def voice_websocket(self, voice_key: str) -> AsyncIterator[AsyncSocket]:
        async with self._socket("/v1/voice/control", voice_key) as socket:
            yield socket

    @asynccontextmanager
    async def _socket(self, path: str, key: str) -> AsyncIterator[AsyncSocket]:
        from websockets.asyncio.client import connect
        from websockets.exceptions import InvalidStatus, WebSocketException

        url = self.base.replace("https://", "wss://", 1).replace("http://", "ws://", 1) + path
        try:
            async with connect(url, additional_headers=headers(key), open_timeout=self.timeout, user_agent_header=None,
                               max_size=65536, logger=SOCKET_LOG) as socket:
                yield AsyncSocket(socket)
        except InvalidStatus as exc:
            raise APIError(exc.response.status_code, "http_error") from None
        except TimeoutError:
            raise SDKTimeoutError() from None
        except (OSError, WebSocketException):
            raise NetworkError() from None


class AsyncEventStream:
    def __init__(self, iterator: AsyncGenerator[dict[str, Any], None]) -> None:
        self._iterator = iterator

    async def __aenter__(self) -> AsyncEventStream:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.aclose()

    def __aiter__(self) -> AsyncEventStream:
        return self

    async def __anext__(self) -> dict[str, Any]:
        return await anext(self._iterator)

    async def aclose(self) -> None:
        await self._iterator.aclose()


class AsyncSocket:
    def __init__(self, socket):
        self._socket = socket

    async def send(self, value: Mapping[str, Any]) -> None:
        from websockets.exceptions import WebSocketException
        try:
            await self._socket.send(json.dumps(value))
        except (OSError, WebSocketException):
            raise NetworkError() from None

    async def recv(self, timeout: float | None = None) -> dict[str, Any]:
        from websockets.exceptions import WebSocketException
        try:
            raw = await asyncio.wait_for(self._socket.recv(), timeout)
            value = json.loads(raw)
            if not isinstance(value, dict):
                raise ProtocolError("Invalid WebSocket event")
            return value
        except TimeoutError:
            raise SDKTimeoutError() from None
        except (OSError, WebSocketException):
            raise NetworkError() from None
        except ValueError:
            raise ProtocolError("Invalid WebSocket JSON") from None

    async def cancel(self, key: str):
        await self.send({"type": "cancel", "key": key})
