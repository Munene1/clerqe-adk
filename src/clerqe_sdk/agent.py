from __future__ import annotations

import asyncio
from contextlib import aclosing, closing
import inspect
import json
import queue
import threading
import types
import typing
import uuid
from dataclasses import dataclass
from typing import Any, Callable, get_args, get_origin

from .async_client import AsyncClient
from .client import Client
from .errors import ClerqeError, ProtocolError


class AgentExecutionError(ClerqeError):
    def __init__(self, code: str):
        self.code = code
        super().__init__("Clerqe agent execution failed: " + code)


def _schema(annotation):
    origin, args = get_origin(annotation), get_args(annotation)
    primitives = {str: "string", int: "integer", float: "number", bool: "boolean", type(None): "null"}
    if annotation in primitives:
        return {"type": primitives[annotation]}
    if annotation is inspect.Parameter.empty:
        return {"type": "string"}
    if origin in (typing.Union, types.UnionType):
        return {"anyOf": [_schema(arg) for arg in args]}
    if origin is typing.Literal:
        return {"enum": list(args)}
    if origin is list or annotation is list:
        return {"type": "array", "items": _schema(args[0]) if args else {}}
    if origin is dict or annotation is dict:
        if args and args[0] is not str:
            raise TypeError("Tool dictionaries require string keys")
        return {"type": "object", "additionalProperties": _schema(args[1]) if args else {}}
    if annotation is Any:
        return {}
    raise TypeError("Unsupported tool parameter annotation")


def _valid(value, schema):
    if "anyOf" in schema:
        return any(_valid(value, item) for item in schema["anyOf"])
    if "enum" in schema:
        return any(type(value) is type(item) and value == item for item in schema["enum"])
    kind = schema.get("type")
    checks = {"string": isinstance(value, str), "integer": type(value) is int,
              "number": type(value) in (int, float), "boolean": type(value) is bool,
              "null": value is None, "array": isinstance(value, list), "object": isinstance(value, dict)}
    if kind and not checks.get(kind, False):
        return False
    if kind == "array":
        return all(_valid(item, schema.get("items", {})) for item in value)
    if kind == "object" and isinstance(schema.get("additionalProperties"), dict):
        return all(isinstance(key, str) and _valid(item, schema["additionalProperties"]) for key, item in value.items())
    return True


@dataclass
class _Tool:
    function: Callable
    declaration: dict

    def arguments(self, values):
        if not isinstance(values, dict):
            raise ValueError()
        schema = self.declaration["parameters"]
        props = schema["properties"]
        if set(values) - set(props) or set(schema["required"]) - set(values):
            raise ValueError()
        if any(not _valid(value, props[name]) for name, value in values.items()):
            raise ValueError()
        return values


class _AgentTools:
    def __init__(self, name: str, instructions: str, *, agent_id: str | None = None, **config: Any):
        self.name, self.instructions, self.agent_id = name, instructions, agent_id
        self._revision = None
        self.config = config
        self._tools: dict[str, _Tool] = {}
        self._frozen = False
        self._slots = threading.BoundedSemaphore(8)

    def tool(self, function=None, *, name=None, description=None, timeout=15):
        def register(fn):
            if self._frozen:
                raise ValueError("Register tools before starting the agent")
            tool_name = name or fn.__name__
            if not tool_name or len(tool_name) > 64 or not all(c.isascii() and (c.isalnum() or c in "_-") for c in tool_name) or tool_name in self._tools:
                raise ValueError("Invalid or duplicate tool name")
            if type(timeout) is not int or not 1 <= timeout <= 120:
                raise ValueError("Tool timeout must be between 1 and 120 seconds")
            hints = typing.get_type_hints(fn)
            properties, required = {}, []
            for p in inspect.signature(fn).parameters.values():
                if p.kind not in (p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY):
                    raise TypeError("Tools require named parameters")
                properties[p.name] = _schema(hints.get(p.name, p.annotation))
                if p.default is p.empty:
                    required.append(p.name)
            schema = {"type": "object", "properties": properties, "required": required, "additionalProperties": False}
            desc = description or inspect.getdoc(fn) or tool_name
            self._tools[tool_name] = _Tool(fn, {"name": tool_name, "description": desc,
                                               "parameters": schema, "timeout_seconds": timeout})
            return fn
        return register(function) if function is not None else register

    def _payload(self):
        self._frozen = True
        return {**self.config, "client_tools": [t.declaration for t in self._tools.values()]}

    def _prepare(self, record, published=None):
        config = published if published is not None else record["draft"]
        if record["published_revision"] is None or config.get("client_tools", []) != self._payload()["client_tools"]:
            raise ProtocolError("Hosted agent tool declarations differ")
        self.agent_id = record["id"]
        self._revision = record["published_revision"]
        return self.agent_id

    def _call(self, event):
        tool = self._tools.get(event.get("name"))
        if not tool:
            return {"error": "invalid_arguments"}
        try:
            args = tool.arguments(event.get("arguments"))
        except ValueError:
            return {"error": "invalid_arguments"}
        try:
            result = tool.function(**args)
            if inspect.isawaitable(result):
                async def wait():
                    return await asyncio.wait_for(result, tool.declaration["timeout_seconds"])
                result = asyncio.run(wait())
            json.dumps(result, allow_nan=False)
            return {"result": result}
        except TimeoutError:
            return {"error": "tool_timeout"}
        except Exception:
            return {"error": "tool_failed"}

    def _execute(self, event, cancel):
        if not self._slots.acquire(blocking=False):
            return {"error": "tool_failed"}
        results = queue.Queue(maxsize=1)
        def run():
            try:
                results.put(self._call(event))
            finally:
                self._slots.release()
        threading.Thread(target=run, daemon=True).start()
        import time
        deadline = time.monotonic() + min(120, max(1, event.get("timeout_seconds", 15)))
        while time.monotonic() < deadline:
            if cancel and cancel.is_set():
                return {"error": "tool_cancelled"}
            try:
                return results.get(timeout=min(.05, max(.001, deadline - time.monotonic())))
            except queue.Empty:
                pass
        return {"error": "tool_timeout"}

    def _response(self, event, payload, key):
        frame = {"type": "tool.result", "key": key, "call_id": event["call_id"], **payload}
        if len(json.dumps(frame, allow_nan=False).encode()) > 60000:
            return {"type": "tool.result", "key": key, "call_id": event["call_id"], "error": "tool_failed"}
        return frame


class Agent(_AgentTools):
    def __init__(self, name: str, instructions: str, *, client: Client | None = None, **config: Any):
        super().__init__(name, instructions, **config)
        self.client = client or Client()
        self._owns_client = client is None
        self._lock = threading.Lock()

    def close(self):
        if self._owns_client:
            self.client.close()

    def _id(self):
        with self._lock:
            if not self._frozen:
                payload = self._payload()
                record = (self.client.get_agent(self.agent_id) if self.agent_id else
                          self.client.create_agent(self.name, self.instructions, **payload))
                published = None
                if self.agent_id:
                    revisions = self.client.list_agent_revisions(self.agent_id)["data"]
                    published = next((r["config"] for r in revisions if r["revision"] == record["published_revision"]), None)
                    if published is None:
                        raise ProtocolError("Hosted agent has no published revision")
                return self._prepare(record, published)
            if not self.agent_id or self._revision is None:
                raise AgentExecutionError("agent_creation_failed")
            return self.agent_id

    def _events(self, message, key, cancel):
        agent_id = self._id()
        key = key or uuid.uuid4().hex
        done = False
        seen = set()
        with self.client.websocket(agent_id) as socket:
            socket.send({"type": "invoke", "message": message, "key": key, "revision": self._revision})
            try:
                while True:
                    if cancel and cancel.is_set():
                        raise AgentExecutionError("cancelled")
                    from .errors import SDKTimeoutError
                    try:
                        event = socket.recv(timeout=.1)
                    except SDKTimeoutError:
                        continue
                    if event.get("key") != key:
                        raise ProtocolError("Unexpected agent event")
                    if event.get("type") == "tool.request":
                        call_id = event.get("call_id")
                        if not isinstance(call_id, str) or call_id in seen:
                            raise ProtocolError("Invalid or duplicate tool request")
                        seen.add(call_id)
                        result = self._execute(event, cancel)
                        if cancel and cancel.is_set():
                            raise AgentExecutionError("cancelled")
                        socket.send(self._response(event, result, key))
                    elif event.get("type") == "output.delta":
                        yield event
                    elif event.get("type") == "output.done":
                        done = True
                        yield event
                        return
                    elif event.get("type") in ("output.error", "output.cancelled"):
                        done = True
                        raise AgentExecutionError(event.get("error", "cancelled"))
                    else:
                        raise ProtocolError("Unexpected agent event")
            finally:
                if not done:
                    try:
                        socket.cancel(key)
                    except ClerqeError:
                        pass

    def stream(self, message: str, *, key: str | None = None, cancel: threading.Event | None = None):
        events = self._events(message, key, cancel)
        try:
            for event in events:
                if event["type"] == "output.delta":
                    yield event["text"]
                else:
                    self._final(event["invocation"])
        finally:
            events.close()

    @staticmethod
    def _final(invocation):
        if invocation.get("status") != "final":
            raise AgentExecutionError(invocation.get("error") or invocation.get("status", "execution_failed"))
        return invocation.get("message") or ""

    def run(self, message: str, *, key: str | None = None, cancel: threading.Event | None = None) -> str:
        with closing(self._events(message, key, cancel)) as events:
            for event in events:
                if event["type"] == "output.done":
                    return self._final(event["invocation"])
        raise ProtocolError("Missing final response")


class AsyncAgent(_AgentTools):
    def __init__(self, name: str, instructions: str, *, client: AsyncClient | None = None, **config: Any):
        super().__init__(name, instructions, **config)
        self.client = client or AsyncClient()
        self._owns_client = client is None
        self._lock = asyncio.Lock()

    async def close(self):
        if self._owns_client:
            await self.client.close()

    async def _id(self):
        async with self._lock:
            if not self._frozen:
                payload = self._payload()
                record = (await self.client.get_agent(self.agent_id) if self.agent_id else
                          await self.client.create_agent(self.name, self.instructions, **payload))
                published = None
                if self.agent_id:
                    revisions = (await self.client.list_agent_revisions(self.agent_id))["data"]
                    published = next((r["config"] for r in revisions if r["revision"] == record["published_revision"]), None)
                    if published is None:
                        raise ProtocolError("Hosted agent has no published revision")
                return self._prepare(record, published)
            if not self.agent_id or self._revision is None:
                raise AgentExecutionError("agent_creation_failed")
            return self.agent_id

    async def _execute_async(self, event):
        tool = self._tools.get(event.get("name"))
        if not tool:
            return {"error": "invalid_arguments"}
        if not inspect.iscoroutinefunction(tool.function):
            return await asyncio.to_thread(self._execute, event, None)
        try:
            args = tool.arguments(event.get("arguments"))
        except ValueError:
            return {"error": "invalid_arguments"}
        try:
            result = await asyncio.wait_for(tool.function(**args), event["timeout_seconds"])
            json.dumps(result, allow_nan=False)
            return {"result": result}
        except TimeoutError:
            return {"error": "tool_timeout"}
        except Exception:
            return {"error": "tool_failed"}

    async def _events(self, message, key):
        agent_id = await self._id()
        key = key or uuid.uuid4().hex
        done = False
        seen = set()
        async with self.client.websocket(agent_id) as socket:
            await socket.send({"type": "invoke", "message": message, "key": key, "revision": self._revision})
            try:
                while True:
                    event = await socket.recv()
                    if event.get("key") != key:
                        raise ProtocolError("Unexpected agent event")
                    if event.get("type") == "tool.request":
                        call_id = event.get("call_id")
                        if not isinstance(call_id, str) or call_id in seen:
                            raise ProtocolError("Invalid or duplicate tool request")
                        seen.add(call_id)
                        await socket.send(self._response(event, await self._execute_async(event), key))
                    elif event.get("type") == "output.delta":
                        yield event
                    elif event.get("type") == "output.done":
                        done = True
                        yield event
                        return
                    elif event.get("type") in ("output.error", "output.cancelled"):
                        done = True
                        raise AgentExecutionError(event.get("error", "cancelled"))
                    else:
                        raise ProtocolError("Unexpected agent event")
            finally:
                if not done:
                    try:
                        await socket.cancel(key)
                    except ClerqeError:
                        pass

    async def stream(self, message: str, *, key: str | None = None):
        events = self._events(message, key)
        try:
            async for event in events:
                if event["type"] == "output.delta":
                    yield event["text"]
                else:
                    Agent._final(event["invocation"])
        finally:
            await events.aclose()

    async def run(self, message: str, *, key: str | None = None) -> str:
        async with aclosing(self._events(message, key)) as events:
            async for event in events:
                if event["type"] == "output.done":
                    return Agent._final(event["invocation"])
        raise ProtocolError("Missing final response")
