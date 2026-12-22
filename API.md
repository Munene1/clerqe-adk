# Python API reference

## Local agent tools

`Agent(name, instructions, client=None, agent_id=None, **config)` and `AsyncAgent`
register functions using `@agent.tool` or `@agent.tool(timeout=15)`. Use
`run(message, key=...)` for final text and `stream(message, key=...)` for text
chunks. `AsyncAgent.run()` is awaited and `AsyncAgent.stream()` is an async
iterator. Close owned clients with `close()` or `await close()`.

See the [Support Agent example](examples/support_agent.py) for tool registration
and streaming. Client tools require an authenticated invocation WebSocket.

## Client

`Client(base_url=None, api_key=None, timeout=30, retries=2)` and `AsyncClient` share resource methods. Use context managers to close connections. Timeouts are in seconds.

Resource methods accept `actor` and, for list queries, `query` as keyword arguments. Use `request` for custom requests and idempotency headers.

The client uses workspace bearer authentication. An actor key can be passed for endpoints that require actor authorization. Response objects retain API field names.

## Resources

The methods below follow the Clerqe API contract. Async methods have the same names and are awaited.

| Method | HTTP | Path |
| --- | --- | --- |
| `health` | GET | `/health` |
| `get_openapi` | GET | `/openapi.json` |
| `list_agents` | GET | `/v1/agents` |
| `create_agent` | POST | `/v1/agents` |
| `get_agent` | GET | `/v1/agents/{id}` |
| `update_agent` | PATCH | `/v1/agents/{id}` |
| `publish_agent` | POST | `/v1/agents/{id}/publish` |
| `archive_agent` | POST | `/v1/agents/{id}/archive` |
| `list_agent_revisions` | GET | `/v1/agents/{id}/revisions` |
| `invoke_agent` | POST | `/v1/agents/{id}/invoke` |
| `list_agent_invocations` | GET | `/v1/agents/{id}/invocations` |
| `get_invocation` | GET | `/v1/invocations/{id}` |
| `list_tools` | GET | `/v1/tools` |
| `create_tool` | POST | `/v1/tools` |
| `revoke_tool` | POST | `/v1/tools/{id}/revoke` |
| `list_connections` | GET | `/v1/connections` |
| `create_connection` | POST | `/v1/connections` |
| `get_connection` | GET | `/v1/connections/{id}` |
| `discover_connection` | POST | `/v1/connections/{id}/discover` |
| `revoke_connection` | POST | `/v1/connections/{id}/revoke` |
| `list_documents` | GET | `/v1/knowledge/documents` |
| `create_document` | POST | `/v1/knowledge/documents` |
| `get_document` | GET | `/v1/knowledge/documents/{id}` |
| `delete_document` | DELETE | `/v1/knowledge/documents/{id}` |
| `search_knowledge` | POST | `/v1/knowledge/search` |
| `audit_log` | GET | `/v1/audit` |
| `create_conversation` | POST | `/v1/conversations` |
| `get_conversation` | GET | `/v1/conversations/{id}` |
| `list_messages` | GET | `/v1/conversations/{id}/messages` |
| `send_message` | POST | `/v1/conversations/{id}/messages` |
| `stream_conversation` | POST | `/v1/conversations/{id}/stream` |
| `conversation_events` | GET | `/v1/conversations/{id}/events` |
| `interrupt_conversation` | POST | `/v1/conversations/{id}/interrupt` |
| `ready` | GET | `/ready` |
| `diagnostics` | GET | `/v1/diagnostics` |
| `create_workflow` | POST | `/v1/workflows` |
| `get_workflow` | GET | `/v1/workflows/{id}` |
| `start_run` | POST | `/v1/runs` |
| `get_run` | GET | `/v1/runs/{id}` |
| `signal_run` | POST | `/v1/runs/{id}/signals` |
| `cancel_run` | POST | `/v1/runs/{id}/cancel` |
| `decide_effect` | POST | `/v1/effects/{id}/decision` |
| `reconcile_effect` | POST | `/v1/effects/{id}/reconcile` |
| `grant_collaboration` | POST | `/v1/collaborations/grants` |
| `revoke_collaboration` | POST | `/v1/collaborations/grants/revoke` |
| `create_collaboration` | POST | `/v1/collaborations` |
| `get_collaboration` | GET | `/v1/collaborations/{id}` |
| `decide_collaboration` | POST | `/v1/collaborations/{id}/decision` |
| `report_collaboration` | POST | `/v1/collaborations/{id}/report` |
| `cancel_collaboration` | POST | `/v1/collaborations/{id}/cancel` |
| `get_ownership` | GET | `/v1/ownership/{id}` |
| `return_ownership` | POST | `/v1/ownership/{id}/return` |
| `reply_ownership` | POST | `/v1/ownership/{id}/reply` |
| `list_thread_messages` | GET | `/v1/threads/{id}/messages` |
| `post_thread_message` | POST | `/v1/threads/{id}/messages` |
| `list_model_connections` | GET | `/v1/model-connections` |
| `create_model_connection` | POST | `/v1/model-connections` |
| `get_model_connection` | GET | `/v1/model-connections/{id}` |
| `rotate_model_connection` | PATCH | `/v1/model-connections/{id}` |
| `revoke_model_connection` | DELETE | `/v1/model-connections/{id}` |
| `usage` | GET | `/v1/usage` |

## Streaming and sockets

`stream_agent(agent_id, message, key)`, `stream_conversation(conversation_id, body)` and `conversation_events(conversation_id, after=0)` return context-managed SSE iterators. `websocket(agent_id)` and `voice_websocket(voice_key)` return context-managed sockets. Async variants support `async with`.

Invocation keys are required and limited by the server to 128 characters. Reuse a key only for the same invocation and message. Voice control requires a deployed voice listener and routing for `/v1/voice/control`.

## Errors

`APIError` exposes `status` and `code`. `NetworkError`, `SDKTimeoutError` and `ProtocolError` cover transport and protocol failures. Async cancellation propagates `asyncio.CancelledError`. Raw server error bodies are excluded from exceptions.
