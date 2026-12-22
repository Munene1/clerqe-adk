# Clerqe Python SDK

Install `pip install clerqe-adk` with Python 3.11 or newer. Import `clerqe_adk`.
Existing `clerqe_sdk` imports remain supported.

## Quickstart

Set `CLERQE_API_KEY` and `CLERQE_BASE_URL` to your workspace key and API origin.

```python
from uuid import uuid4
from clerqe_adk import Client

with Client() as client:
    agent = client.create_agent("Assistant", "Be helpful.")
    result = client.invoke_agent(agent["id"], "Hello", str(uuid4()))
    print(result)
```

The client publishes new agents by default. Pass `publish=False` to create a draft. Use `AsyncClient` with `async with` and await resource methods for asyncio.

## Streaming

```python
from uuid import uuid4
from clerqe_adk import Client

with Client() as client:
    with client.stream_agent("AGENT_ID", "Hello", str(uuid4())) as events:
        for event in events:
            print(event)
```

Async streams use `async with` and `async for`. Agent WebSockets use `with client.websocket(agent_id)` or `async with client.websocket(agent_id)`. Send an object containing `type: invoke`, `message` and `key`. Receive events with `recv` and cancel with `cancel(key)`.

## Configuration

Set `CLERQE_API_KEY` and `CLERQE_BASE_URL`, or pass explicit client options. The default URL is `http://127.0.0.1:8080`. Remote origins require HTTPS.

GET and HEAD requests use bounded jittered retries for transient failures. Writes and invocations are never automatically retried. Supply a stable invocation key when manually recovering an uncertain result. Close streams and sockets when finished. Cancellation stops the client connection and does not guarantee an already-started external action was stopped.

HTTP errors expose status and a sanitized code. Network, timeout and protocol errors have distinct exception types. Credentials and raw error bodies are excluded from SDK error messages.

See [API reference](API.md), [examples](examples), and [changelog](CHANGELOG.md).

## Local tools

Register application functions with `@agent.tool` and consume `agent.stream()`.
See the [Support Agent example](examples/support_agent.py) and
[API reference](API.md) for configuration and limits.
