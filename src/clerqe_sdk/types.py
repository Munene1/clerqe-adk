from typing import Any, Literal, Required, TypedDict, Union

JSONObject = dict[str, Any]

class ClientTool(TypedDict):
    name: str
    description: str
    parameters: JSONObject
    timeout_seconds: int

AgentConfig = TypedDict("AgentConfig", {
    "name": Required[str],
    "instructions": Required[str],
    "provider": Literal["demo", "managed", "openai", "openai-compatible", "anthropic", "gemini"],
    "model_connection_id": Union[str, None],
    "model": Union[str, None],
    "tools": list[str],
    "client_tools": list[ClientTool],
    "limits": dict[str, Any],
}, total=False)

AgentCreate = TypedDict("AgentCreate", {
    "name": Required[str],
    "instructions": Required[str],
    "provider": Literal["demo", "managed", "openai", "openai-compatible", "anthropic", "gemini"],
    "model_connection_id": Union[str, None],
    "model": Union[str, None],
    "tools": list[str],
    "client_tools": list[ClientTool],
    "limits": dict[str, Any],
    "publish": bool,
}, total=False)

AgentChanges = TypedDict("AgentChanges", {
    "name": str,
    "instructions": str,
    "provider": Literal["demo", "managed", "openai", "openai-compatible", "anthropic", "gemini"],
    "model_connection_id": Union[str, None],
    "model": Union[str, None],
    "tools": list[str],
    "client_tools": list[ClientTool],
    "limits": dict[str, Any],
}, total=False)

Agent = TypedDict("Agent", {
    "id": Required[str],
    "workspace_id": Required[str],
    "draft": Required["AgentConfig"],
    "draft_revision": Required[int],
    "published_revision": Required[Union[int, None]],
    "status": Required[Literal["active", "archived"]],
}, total=False)

Edit = TypedDict("Edit", {
    "draft_revision": Required[int],
    "changes": Required["AgentChanges"],
}, total=False)

Publish = TypedDict("Publish", {
    "draft_revision": Required[int],
    "from_revision": int,
}, total=False)

Revision = TypedDict("Revision", {
    "revision": Required[int],
    "config": Required["AgentConfig"],
    "created_at": Required[float],
}, total=False)

Invoke = TypedDict("Invoke", {
    "message": Required[str],
}, total=False)

Invocation = TypedDict("Invocation", {
    "id": Required[str],
    "agent_id": Required[str],
    "revision": Required[int],
    "status": Required[str],
    "message": Union[str, None],
    "model_turns": int,
    "tool_calls": int,
    "usage": dict[str, int],
    "error": Union[str, None],
}, total=False)

Error = TypedDict("Error", {
    "error": Required[str],
}, total=False)

Tool = TypedDict("Tool", {
    "id": Required[str],
    "name": Required[str],
    "version": Required[int],
    "revoked": Required[bool],
    "kind": Required[Literal["native", "mcp", "knowledge"]],
    "description": str,
    "parameters": Required[dict[str, Any]],
    "source_version": str,
    "handler": str,
    "connection_id": str,
    "remote_name": str,
}, total=False)

ToolRegistration = Union[dict[str, Any], dict[str, Any]]

Connection = TypedDict("Connection", {
    "id": Required[str],
    "name": Required[str],
    "transport": Required[Literal["stdio", "http"]],
    "revoked": Required[bool],
    "tools": Required[dict[str, Any]],
}, total=False)

DocumentInput = TypedDict("DocumentInput", {
    "title": Required[str],
    "content": Required[str],
}, total=False)

Document = TypedDict("Document", {
    "id": str,
    "workspace": str,
    "title": str,
    "content": str,
    "created_at": float,
}, total=False)

Search = TypedDict("Search", {
    "query": Required[str],
    "limit": int,
}, total=False)

SearchHit = TypedDict("SearchHit", {
    "id": str,
    "document_id": str,
    "title": str,
    "ordinal": int,
    "content": str,
    "score": float,
}, total=False)

Audit = TypedDict("Audit", {
    "id": str,
    "action": str,
    "resource": str,
    "status": str,
    "invocation_id": Union[str, None],
    "created_at": float,
}, total=False)

ConversationInput = TypedDict("ConversationInput", {
    "agent_id": Required[str],
    "channel": Required[Literal["chat"]],
    "endpoint": Required[str],
    "provider": Required[str],
    "thread_id": Required[str],
}, total=False)

Conversation = TypedDict("Conversation", {
    "id": str,
    "workspace": str,
    "agent_id": str,
    "channel": str,
    "endpoint": str,
    "provider": str,
    "thread_id": str,
    "created_at": float,
}, total=False)

ChannelInput = TypedDict("ChannelInput", {
    "source_id": Required[str],
    "text": Required[str],
}, total=False)

ChannelTurn = TypedDict("ChannelTurn", {
    "turn_id": Required[str],
    "status": Required[str],
    "replayed": Required[bool],
}, total=False)

ChannelMessage = TypedDict("ChannelMessage", {
    "conversation_id": str,
    "turn_id": str,
    "seq": int,
    "role": Literal["user", "assistant"],
    "content": str,
    "created_at": float,
}, total=False)

Interrupt = TypedDict("Interrupt", {
    "turn_id": Required[str],
}, total=False)

EmptyCommand = TypedDict("EmptyCommand", {

}, total=False)

WorkflowInput = TypedDict("WorkflowInput", {
    "name": Required[str],
    "steps": Required[list[Union[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]]],
}, total=False)

RunInput = TypedDict("RunInput", {
    "workflow_id": Required[str],
    "request_key": Required[str],
    "input": Required[dict[str, Any]],
}, total=False)

SignalInput = TypedDict("SignalInput", {
    "request_key": Required[str],
    "name": Required[str],
    "payload": Required[Any],
}, total=False)

EffectDecision = TypedDict("EffectDecision", {
    "fingerprint": Required[str],
    "approve": Required[bool],
}, total=False)

CollaborationGrant = TypedDict("CollaborationGrant", {
    "source": Required[str],
    "target": Required[str],
    "modes": Required[list[Literal["consult", "delegate", "handoff"]]],
}, total=False)

GrantRevoke = TypedDict("GrantRevoke", {
    "source": Required[str],
    "target": Required[str],
}, total=False)

CollaborationInput = TypedDict("CollaborationInput", {
    "conversation_id": Required[str],
    "parent_task_id": Required[Union[str, None]],
    "mode": Required[Literal["consult", "delegate", "handoff", "request_help"]],
    "target_type": Required[Literal["agent", "human"]],
    "target_id": Required[str],
    "objective": Required[str],
    "request_key": Required[str],
}, total=False)

CollaborationDecision = TypedDict("CollaborationDecision", {
    "accept": Required[bool],
    "request_key": Required[str],
}, total=False)

KeyCommand = TypedDict("KeyCommand", {
    "request_key": Required[str],
}, total=False)

OwnerReturn = TypedDict("OwnerReturn", {
    "revision": Required[int],
    "request_key": Required[str],
}, total=False)

HumanReply = TypedDict("HumanReply", {
    "turn_id": Required[str],
    "text": Required[str],
    "request_key": Required[str],
}, total=False)

ThreadMessage = TypedDict("ThreadMessage", {
    "text": Required[str],
    "request_key": Required[str],
}, total=False)

ModelConnectionInput = TypedDict("ModelConnectionInput", {
    "name": Required[str],
    "provider": Required[Literal["openai", "openai-compatible", "anthropic", "gemini"]],
    "base_url": str,
    "api_key": str,
}, total=False)

ModelConnection = TypedDict("ModelConnection", {
    "id": Required[str],
    "name": Required[str],
    "provider": Required[Literal["openai", "openai-compatible", "anthropic", "gemini"]],
    "base_url": Required[str],
    "created_at": float,
    "revoked": Required[bool],
}, total=False)

ModelKeyRotation = TypedDict("ModelKeyRotation", {
    "api_key": Required[str],
}, total=False)

MCPConnectionInput = TypedDict("MCPConnectionInput", {
    "name": Required[str],
    "url": Required[str],
    "allowed_tools": Required[list[str]],
    "token": str,
}, total=False)

