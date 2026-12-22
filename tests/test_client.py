import asyncio
import json
import os
from pathlib import Path
from unittest import TestCase, main, skipUnless
from unittest.mock import patch

import httpx
from clerqe_sdk import APIError, AsyncClient, Client, NetworkError, ProtocolError, SDKTimeoutError

CONTRACT_PATH = Path(__file__).resolve().parents[1] / "contract.json"
CONTRACT = json.loads(CONTRACT_PATH.read_text()) if CONTRACT_PATH.exists() else {"operations": []}
SPECIAL = {"agent_websocket", "stream_conversation", "conversation_events"}


def args_for(op):
    if op["name"] == "create_agent":
        return [{"name": "test", "instructions": "test"}]
    if op["name"] == "invoke_agent":
        return ["sample", "hello", "stable-key"]
    return (["sample"] if "{id}" in op["path"] else []) + ([{"test": True}] if op["body"] else [])


class ClientTests(TestCase):
    @skipUnless(CONTRACT_PATH.exists(), "Source contract manifest is unavailable")
    def test_contract_sync_and_async(self):
        async def check():
            seen = []
            def handler(request):
                seen.append(request)
                return httpx.Response(200, json={"ok": True})
            with Client("http://localhost:8080", "secret", transport=httpx.MockTransport(handler)) as sync:
                async with AsyncClient("http://localhost:8080", "secret", transport=httpx.MockTransport(handler)) as async_client:
                    for op in CONTRACT["operations"]:
                        if op["name"] in SPECIAL:
                            continue
                        for client in (sync, async_client):
                            result = getattr(client, op["name"])(*args_for(op))
                            if client is async_client:
                                result = await result
                            self.assertTrue(result["ok"], op["name"])
                            req = seen[-1]
                            self.assertEqual(req.method, op["method"], op["name"])
                            self.assertEqual(req.url.path, op["path"].replace("{id}", "sample"), op["name"])
                            self.assertEqual(req.headers["authorization"], "Bearer secret")
                            self.assertEqual(req.headers["x-clerqe-sdk"], "clerqe-adk/0.1.0")
        asyncio.run(check())

    def test_safe_retry_and_idempotency(self):
        seen = []
        def handler(req):
            seen.append(req)
            return httpx.Response(503 if len(seen) == 1 else 200, json={"ok": True})
        with patch("clerqe_sdk.client.time.sleep"), Client("http://localhost", "secret", transport=httpx.MockTransport(handler)) as c:
            c.request("GET", "/v1/agents", idempotency_key="stable-key")
            self.assertEqual([r.headers["idempotency-key"] for r in seen], ["stable-key"] * 2)
        seen.clear()
        with Client("http://localhost", "secret", transport=httpx.MockTransport(handler)) as c:
            with self.assertRaises(APIError):
                c.invoke_agent("sample", "hello", "stable-key")
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0].headers["idempotency-key"], "stable-key")

    def test_rate_limit_retries_are_bounded(self):
        calls = []
        def limited(req):
            calls.append(req)
            return httpx.Response(429, json={"error": "rate_limited"})
        with patch("clerqe_sdk.client.time.sleep"), Client("http://localhost", "secret", retries=2,
                transport=httpx.MockTransport(limited)) as c:
            with self.assertRaises(APIError) as caught:
                c.list_agents()
            self.assertEqual(caught.exception.status, 429)
            self.assertEqual(len(calls), 3)
            calls.clear()
            with self.assertRaises(APIError):
                c.invoke_agent("sample", "hello", "key")
            self.assertEqual(len(calls), 1)

    def test_credentials_are_absent_from_http_logs(self):
        with self.assertLogs("httpx", level="INFO") as logs:
            with Client("http://localhost", "secret-token", transport=httpx.MockTransport(
                    lambda r: httpx.Response(200, json={"data": []}))) as client:
                client.list_agents()
        self.assertNotIn("secret-token", "\n".join(logs.output))

    def test_errors_and_secrets(self):
        for status in (401, 403, 429, 500):
            with Client("http://localhost", "secret", retries=0, transport=httpx.MockTransport(
                    lambda r: httpx.Response(status, json={"error": "secret", "detail": "secret"}))) as c:
                with self.assertRaises(APIError) as caught:
                    c.list_agents()
                self.assertEqual(caught.exception.status, status)
                self.assertNotIn("secret", str(caught.exception))
                self.assertNotIn("secret", repr(c))
        def fail(req):
            raise httpx.ReadTimeout("secret", request=req)
        with Client("http://localhost", "secret", retries=0, transport=httpx.MockTransport(fail)) as c:
            with self.assertRaises(SDKTimeoutError) as caught:
                c.list_agents()
            self.assertNotIn("secret", str(caught.exception))
            self.assertIsNone(caught.exception.__cause__)

    def test_stream_closes_on_early_exit_and_invalid_event(self):
        class Bytes(httpx.SyncByteStream):
            closed = False
            def __iter__(self):
                yield b'data: {"text":"hello"}\n\n'
                yield b'data: invalid\n\n'
            def close(self):
                self.closed = True
        streams = []
        def handler(req):
            stream = Bytes()
            streams.append(stream)
            return httpx.Response(200, headers={"content-type": "text/event-stream"}, stream=stream)
        with Client("http://localhost", "secret", transport=httpx.MockTransport(handler)) as c:
            with c.stream_agent("sample", "hello", "key") as stream:
                self.assertEqual(next(stream)["text"], "hello")
            self.assertTrue(streams[-1].closed)
            with self.assertRaises(ProtocolError):
                with c.stream_agent("sample", "hello", "key") as stream:
                    list(stream)
            self.assertTrue(streams[-1].closed)

    def test_async_cancellation(self):
        async def check():
            started = asyncio.Event()
            stopped = asyncio.Event()
            async def handler(req):
                started.set()
                try:
                    await asyncio.sleep(30)
                finally:
                    stopped.set()
            async with AsyncClient("http://localhost", "secret", transport=httpx.MockTransport(handler)) as c:
                task = asyncio.create_task(c.invoke_agent("sample", "hello", "key"))
                await started.wait()
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task
                self.assertTrue(stopped.is_set())
        asyncio.run(check())

    def test_interrupted_and_async_streams(self):
        class Broken(httpx.SyncByteStream):
            closed = False
            def __iter__(self):
                yield b'data: {"type":"output.delta"}\n\n'
                raise httpx.ReadError("secret")
            def close(self):
                self.closed = True
        broken = Broken()
        with Client("http://localhost", "secret", transport=httpx.MockTransport(
                lambda r: httpx.Response(200, headers={"content-type": "text/event-stream"}, stream=broken))) as c:
            with self.assertRaises(NetworkError) as caught:
                with c.stream_agent("sample", "hello", "key") as stream:
                    list(stream)
            self.assertNotIn("secret", str(caught.exception))
            self.assertTrue(broken.closed)

        class AsyncBytes(httpx.AsyncByteStream):
            closed = False
            async def __aiter__(self):
                yield b'data: {"type":"output.delta"}\n\n'
                await asyncio.sleep(30)
            async def aclose(self):
                self.closed = True
        async def check():
            data = AsyncBytes()
            async with AsyncClient("http://localhost", "secret", transport=httpx.MockTransport(
                    lambda r: httpx.Response(200, headers={"content-type": "text/event-stream"}, stream=data))) as c:
                async with c.stream_agent("sample", "hello", "key") as stream:
                    self.assertEqual((await anext(stream))["type"], "output.delta")
                self.assertTrue(data.closed)
        asyncio.run(check())

    def test_configuration_and_validation(self):
        with patch.dict(os.environ, {"CLERQE_API_KEY": "env-key", "CLERQE_BASE_URL": "http://localhost:1234"}):
            with Client() as c:
                self.assertEqual(c.base, "http://localhost:1234")
            with Client("http://localhost:9999", "override") as c:
                with self.assertRaises(ValueError):
                    c.request("GET", "//evil.example")
        for url in ("http://example.com", "https://user:pass@example.com", "https://example.com/path"):
            with self.assertRaises(ValueError):
                Client(url, "secret")
        for timeout in (0, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                Client("http://localhost", "secret", timeout=timeout)


if __name__ == "__main__":
    main()
