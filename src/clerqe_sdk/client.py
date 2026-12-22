from __future__ import annotations

import json
import logging
import time
from contextlib import contextmanager
from typing import Any, Generator, Iterator, Mapping

import httpx

from ._shared import RETRY_STATUSES, SSEParser, configuration, delay, headers, segment, validate_path
from .errors import APIError, NetworkError, ProtocolError, SDKTimeoutError, error_code
from .resources import AsyncResources, SyncResources

SOCKET_LOG = logging.getLogger("clerqe_sdk.silent_websocket")
SOCKET_LOG.disabled = True
SOCKET_LOG.propagate = False


def http_error(response):
    code = "http_error"
    if len(response.content) <= 65536:
        try:
            value = response.json()
            if isinstance(value, dict):
                code = error_code(value.get("error"))
        except ValueError:
            pass
    return APIError(response.status_code, code)


def network_error(exc):
    return SDKTimeoutError() if isinstance(exc, (httpx.TimeoutException, TimeoutError)) else NetworkError()


class Client(SyncResources):
    def __init__(self, base_url: str | None = None, api_key: str | None = None, *,
                 timeout: float = 30, retries: int = 2, transport: httpx.BaseTransport | None = None):
        self.base, self._key = configuration(base_url, api_key, timeout, retries)
        self.timeout, self.retries = timeout, retries
        self._http = httpx.Client(base_url=self.base, timeout=timeout, follow_redirects=False, transport=transport)

    def __enter__(self) -> Client:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def close(self) -> None:
        self._http.close()

    def request(self, method: str, path: str, body: Mapping[str, Any] | None = None, *,
                query: Mapping[str, Any] | None = None, actor: str | None = None,
                idempotency_key: str | None = None) -> dict[str, Any]:
        validate_path(path)
        method = method.upper()
        hdr = headers(self._key, actor, idempotency_key)
        attempts = self.retries if method in ("GET", "HEAD") else 0
        for attempt in range(attempts + 1):
            try:
                response = self._http.request(method, path, json=body, params=query, headers=hdr)
            except (httpx.TimeoutException, httpx.RequestError) as exc:
                if attempt < attempts:
                    time.sleep(delay(attempt))
                    continue
                raise network_error(exc) from None
            if response.status_code in RETRY_STATUSES and attempt < attempts:
                response.close()
                time.sleep(delay(attempt))
                continue
            if not response.is_success:
                raise http_error(response)
            try:
                return response.json()
            except ValueError:
                raise ProtocolError("Invalid API JSON") from None
        raise NetworkError()

    def _events(self, method: str, path: str, body: Mapping[str, Any] | None, query: Mapping[str, Any] | None,
                actor: str | None, key: str | None) -> Generator[dict[str, Any], None, None]:
        validate_path(path)
        hdr = headers(self._key, actor, key) | {"Accept": "text/event-stream"}
        try:
            with self._http.stream(method, path, json=body, params=query, headers=hdr) as response:
                if not response.is_success:
                    response.read()
                    raise http_error(response)
                if "text/event-stream" not in response.headers.get("content-type", ""):
                    raise ProtocolError("Expected an SSE response")
                parser = SSEParser()
                for line in response.iter_lines():
                    event = parser.line(line)
                    if event is not None:
                        yield event
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            raise network_error(exc) from None

    def stream(self, method: str, path: str, body: Mapping[str, Any] | None = None, *,
               query: Mapping[str, Any] | None = None, actor: str | None = None,
               idempotency_key: str | None = None) -> EventStream:
        return EventStream(self._events(method, path, body, query, actor, idempotency_key))

    def stream_agent(self, agent_id: str, message: str, key: str) -> EventStream:
        return self.stream("POST", f"/v1/agents/{segment(agent_id)}/invoke", {"message": message},
                           idempotency_key=key)

    def stream_conversation(self, conversation_id: str, body: Mapping[str, Any]) -> EventStream:
        return self.stream("POST", f"/v1/conversations/{segment(conversation_id)}/stream", body)

    def conversation_events(self, conversation_id: str, after: int = 0) -> EventStream:
        return self.stream("GET", f"/v1/conversations/{segment(conversation_id)}/events", query={"after": after})

    @contextmanager
    def websocket(self, agent_id: str) -> Iterator[SyncSocket]:
        with self._socket(f"/v1/agents/{segment(agent_id)}/invoke", self._key) as socket:
            yield socket

    @contextmanager
    def voice_websocket(self, voice_key: str) -> Iterator[SyncSocket]:
        with self._socket("/v1/voice/control", voice_key) as socket:
            yield socket

    @contextmanager
    def _socket(self, path: str, key: str) -> Iterator[SyncSocket]:
        from websockets.exceptions import InvalidStatus, WebSocketException
        from websockets.sync.client import connect

        url = self.base.replace("https://", "wss://", 1).replace("http://", "ws://", 1) + path
        try:
            with connect(url, additional_headers=headers(key), open_timeout=self.timeout, user_agent_header=None,
                         max_size=65536, logger=SOCKET_LOG) as socket:
                yield SyncSocket(socket)
        except InvalidStatus as exc:
            raise APIError(exc.response.status_code, "http_error") from None
        except TimeoutError:
            raise SDKTimeoutError() from None
        except (OSError, WebSocketException):
            raise NetworkError() from None


class EventStream:
    def __init__(self, iterator: Generator[dict[str, Any], None, None]) -> None:
        self._iterator = iterator

    def __enter__(self) -> EventStream:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def __iter__(self) -> EventStream:
        return self

    def __next__(self) -> dict[str, Any]:
        return next(self._iterator)

    def close(self) -> None:
        self._iterator.close()


class SyncSocket:
    def __init__(self, socket):
        self._socket = socket

    def send(self, value: Mapping[str, Any]) -> None:
        from websockets.exceptions import WebSocketException
        try:
            self._socket.send(json.dumps(value))
        except (OSError, WebSocketException):
            raise NetworkError() from None

    def recv(self, timeout: float | None = None) -> dict[str, Any]:
        from websockets.exceptions import WebSocketException
        try:
            value = json.loads(self._socket.recv(timeout=timeout))
            if not isinstance(value, dict):
                raise ProtocolError("Invalid WebSocket event")
            return value
        except TimeoutError:
            raise SDKTimeoutError() from None
        except (OSError, WebSocketException):
            raise NetworkError() from None
        except ValueError:
            raise ProtocolError("Invalid WebSocket JSON") from None

    def cancel(self, key: str):
        self.send({"type": "cancel", "key": key})
