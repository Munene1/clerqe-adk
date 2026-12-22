from typing import Any, Mapping, cast

from . import types as t
from ._shared import agent_payload, segment


class SyncResources:
    def request(self, method: str, path: str, body: Mapping[str, Any] | None = None, *,
                query: Mapping[str, Any] | None = None, actor: str | None = None,
                idempotency_key: str | None = None) -> dict[str, Any]:
        raise NotImplementedError

    def health(self, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", "/health", actor=actor))

    def get_openapi(self, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", "/openapi.json", actor=actor))

    def list_agents(self, *, query: Mapping[str, Any] | None = None, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", "/v1/agents", query=query, actor=actor))

    def create_agent(self, name: str | t.AgentCreate, instructions: str | None = None, **config: Any) -> t.Agent:
        return cast(t.Agent, self.request("POST", "/v1/agents", agent_payload(name, instructions, config)))

    def get_agent(self, resource_id: str, *, actor: str | None = None) -> t.Agent:
        return cast(t.Agent, self.request("GET", f"/v1/agents/{segment(resource_id)}", actor=actor))

    def update_agent(self, resource_id: str, body: t.Edit, *, actor: str | None = None) -> t.Agent:
        return cast(t.Agent, self.request("PATCH", f"/v1/agents/{segment(resource_id)}", body, actor=actor))

    def publish_agent(self, resource_id: str, body: t.Publish, *, actor: str | None = None) -> t.Agent:
        return cast(t.Agent, self.request("POST", f"/v1/agents/{segment(resource_id)}/publish", body, actor=actor))

    def archive_agent(self, resource_id: str, *, actor: str | None = None) -> t.Agent:
        return cast(t.Agent, self.request("POST", f"/v1/agents/{segment(resource_id)}/archive", actor=actor))

    def list_agent_revisions(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", f"/v1/agents/{segment(resource_id)}/revisions", actor=actor))

    def invoke_agent(self, agent_id: str, message: str, key: str) -> t.Invocation:
        return cast(t.Invocation, self.request("POST", f"/v1/agents/{segment(agent_id)}/invoke", {"message": message}, idempotency_key=key))

    def list_agent_invocations(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", f"/v1/agents/{segment(resource_id)}/invocations", actor=actor))

    def get_invocation(self, resource_id: str, *, actor: str | None = None) -> t.Invocation:
        return cast(t.Invocation, self.request("GET", f"/v1/invocations/{segment(resource_id)}", actor=actor))

    def list_tools(self, *, query: Mapping[str, Any] | None = None, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", "/v1/tools", query=query, actor=actor))

    def create_tool(self, body: t.ToolRegistration, *, actor: str | None = None) -> t.Tool:
        return cast(t.Tool, self.request("POST", "/v1/tools", body, actor=actor))

    def revoke_tool(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", f"/v1/tools/{segment(resource_id)}/revoke", actor=actor))

    def list_connections(self, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", "/v1/connections", actor=actor))

    def create_connection(self, body: t.MCPConnectionInput, *, actor: str | None = None) -> t.Connection:
        return cast(t.Connection, self.request("POST", "/v1/connections", body, actor=actor))

    def get_connection(self, resource_id: str, *, actor: str | None = None) -> t.Connection:
        return cast(t.Connection, self.request("GET", f"/v1/connections/{segment(resource_id)}", actor=actor))

    def discover_connection(self, resource_id: str, *, actor: str | None = None) -> t.Connection:
        return cast(t.Connection, self.request("POST", f"/v1/connections/{segment(resource_id)}/discover", actor=actor))

    def revoke_connection(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", f"/v1/connections/{segment(resource_id)}/revoke", actor=actor))

    def list_documents(self, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", "/v1/knowledge/documents", actor=actor))

    def create_document(self, body: t.DocumentInput, *, actor: str | None = None) -> t.Document:
        return cast(t.Document, self.request("POST", "/v1/knowledge/documents", body, actor=actor))

    def get_document(self, resource_id: str, *, actor: str | None = None) -> t.Document:
        return cast(t.Document, self.request("GET", f"/v1/knowledge/documents/{segment(resource_id)}", actor=actor))

    def delete_document(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("DELETE", f"/v1/knowledge/documents/{segment(resource_id)}", actor=actor))

    def search_knowledge(self, body: t.Search, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", "/v1/knowledge/search", body, actor=actor))

    def audit_log(self, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", "/v1/audit", actor=actor))

    def create_conversation(self, body: t.ConversationInput, *, actor: str | None = None) -> t.Conversation:
        return cast(t.Conversation, self.request("POST", "/v1/conversations", body, actor=actor))

    def get_conversation(self, resource_id: str, *, actor: str | None = None) -> t.Conversation:
        return cast(t.Conversation, self.request("GET", f"/v1/conversations/{segment(resource_id)}", actor=actor))

    def list_messages(self, resource_id: str, *, query: Mapping[str, Any] | None = None, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", f"/v1/conversations/{segment(resource_id)}/messages", query=query, actor=actor))

    def send_message(self, resource_id: str, body: t.ChannelInput, *, actor: str | None = None) -> t.ChannelTurn:
        return cast(t.ChannelTurn, self.request("POST", f"/v1/conversations/{segment(resource_id)}/messages", body, actor=actor))

    def interrupt_conversation(self, resource_id: str, body: t.Interrupt, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", f"/v1/conversations/{segment(resource_id)}/interrupt", body, actor=actor))

    def ready(self, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", "/ready", actor=actor))

    def diagnostics(self, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", "/v1/diagnostics", actor=actor))

    def create_workflow(self, body: t.WorkflowInput, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", "/v1/workflows", body, actor=actor))

    def get_workflow(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", f"/v1/workflows/{segment(resource_id)}", actor=actor))

    def start_run(self, body: t.RunInput, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", "/v1/runs", body, actor=actor))

    def get_run(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", f"/v1/runs/{segment(resource_id)}", actor=actor))

    def signal_run(self, resource_id: str, body: t.SignalInput, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", f"/v1/runs/{segment(resource_id)}/signals", body, actor=actor))

    def cancel_run(self, resource_id: str, body: t.EmptyCommand, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", f"/v1/runs/{segment(resource_id)}/cancel", body, actor=actor))

    def decide_effect(self, resource_id: str, body: t.EffectDecision, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", f"/v1/effects/{segment(resource_id)}/decision", body, actor=actor))

    def reconcile_effect(self, resource_id: str, body: t.EmptyCommand, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", f"/v1/effects/{segment(resource_id)}/reconcile", body, actor=actor))

    def grant_collaboration(self, body: t.CollaborationGrant, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", "/v1/collaborations/grants", body, actor=actor))

    def revoke_collaboration(self, body: t.GrantRevoke, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", "/v1/collaborations/grants/revoke", body, actor=actor))

    def create_collaboration(self, body: t.CollaborationInput, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", "/v1/collaborations", body, actor=actor))

    def get_collaboration(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", f"/v1/collaborations/{segment(resource_id)}", actor=actor))

    def decide_collaboration(self, resource_id: str, body: t.CollaborationDecision, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", f"/v1/collaborations/{segment(resource_id)}/decision", body, actor=actor))

    def report_collaboration(self, resource_id: str, body: t.ThreadMessage, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", f"/v1/collaborations/{segment(resource_id)}/report", body, actor=actor))

    def cancel_collaboration(self, resource_id: str, body: t.KeyCommand, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", f"/v1/collaborations/{segment(resource_id)}/cancel", body, actor=actor))

    def get_ownership(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", f"/v1/ownership/{segment(resource_id)}", actor=actor))

    def return_ownership(self, resource_id: str, body: t.OwnerReturn, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", f"/v1/ownership/{segment(resource_id)}/return", body, actor=actor))

    def reply_ownership(self, resource_id: str, body: t.HumanReply, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", f"/v1/ownership/{segment(resource_id)}/reply", body, actor=actor))

    def list_thread_messages(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", f"/v1/threads/{segment(resource_id)}/messages", actor=actor))

    def post_thread_message(self, resource_id: str, body: t.ThreadMessage, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("POST", f"/v1/threads/{segment(resource_id)}/messages", body, actor=actor))

    def list_model_connections(self, *, query: Mapping[str, Any] | None = None, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", "/v1/model-connections", query=query, actor=actor))

    def create_model_connection(self, body: t.ModelConnectionInput, *, actor: str | None = None) -> t.ModelConnection:
        return cast(t.ModelConnection, self.request("POST", "/v1/model-connections", body, actor=actor))

    def get_model_connection(self, resource_id: str, *, actor: str | None = None) -> t.ModelConnection:
        return cast(t.ModelConnection, self.request("GET", f"/v1/model-connections/{segment(resource_id)}", actor=actor))

    def rotate_model_connection(self, resource_id: str, body: t.ModelKeyRotation, *, actor: str | None = None) -> t.ModelConnection:
        return cast(t.ModelConnection, self.request("PATCH", f"/v1/model-connections/{segment(resource_id)}", body, actor=actor))

    def revoke_model_connection(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("DELETE", f"/v1/model-connections/{segment(resource_id)}", actor=actor))

    def usage(self, *, query: Mapping[str, Any] | None = None, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, self.request("GET", "/v1/usage", query=query, actor=actor))

class AsyncResources:
    async def request(self, method: str, path: str, body: Mapping[str, Any] | None = None, *,
                query: Mapping[str, Any] | None = None, actor: str | None = None,
                idempotency_key: str | None = None) -> dict[str, Any]:
        raise NotImplementedError

    async def health(self, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", "/health", actor=actor))

    async def get_openapi(self, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", "/openapi.json", actor=actor))

    async def list_agents(self, *, query: Mapping[str, Any] | None = None, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", "/v1/agents", query=query, actor=actor))

    async def create_agent(self, name: str | t.AgentCreate, instructions: str | None = None, **config: Any) -> t.Agent:
        return cast(t.Agent, await self.request("POST", "/v1/agents", agent_payload(name, instructions, config)))

    async def get_agent(self, resource_id: str, *, actor: str | None = None) -> t.Agent:
        return cast(t.Agent, await self.request("GET", f"/v1/agents/{segment(resource_id)}", actor=actor))

    async def update_agent(self, resource_id: str, body: t.Edit, *, actor: str | None = None) -> t.Agent:
        return cast(t.Agent, await self.request("PATCH", f"/v1/agents/{segment(resource_id)}", body, actor=actor))

    async def publish_agent(self, resource_id: str, body: t.Publish, *, actor: str | None = None) -> t.Agent:
        return cast(t.Agent, await self.request("POST", f"/v1/agents/{segment(resource_id)}/publish", body, actor=actor))

    async def archive_agent(self, resource_id: str, *, actor: str | None = None) -> t.Agent:
        return cast(t.Agent, await self.request("POST", f"/v1/agents/{segment(resource_id)}/archive", actor=actor))

    async def list_agent_revisions(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", f"/v1/agents/{segment(resource_id)}/revisions", actor=actor))

    async def invoke_agent(self, agent_id: str, message: str, key: str) -> t.Invocation:
        return cast(t.Invocation, await self.request("POST", f"/v1/agents/{segment(agent_id)}/invoke", {"message": message}, idempotency_key=key))

    async def list_agent_invocations(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", f"/v1/agents/{segment(resource_id)}/invocations", actor=actor))

    async def get_invocation(self, resource_id: str, *, actor: str | None = None) -> t.Invocation:
        return cast(t.Invocation, await self.request("GET", f"/v1/invocations/{segment(resource_id)}", actor=actor))

    async def list_tools(self, *, query: Mapping[str, Any] | None = None, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", "/v1/tools", query=query, actor=actor))

    async def create_tool(self, body: t.ToolRegistration, *, actor: str | None = None) -> t.Tool:
        return cast(t.Tool, await self.request("POST", "/v1/tools", body, actor=actor))

    async def revoke_tool(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", f"/v1/tools/{segment(resource_id)}/revoke", actor=actor))

    async def list_connections(self, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", "/v1/connections", actor=actor))

    async def create_connection(self, body: t.MCPConnectionInput, *, actor: str | None = None) -> t.Connection:
        return cast(t.Connection, await self.request("POST", "/v1/connections", body, actor=actor))

    async def get_connection(self, resource_id: str, *, actor: str | None = None) -> t.Connection:
        return cast(t.Connection, await self.request("GET", f"/v1/connections/{segment(resource_id)}", actor=actor))

    async def discover_connection(self, resource_id: str, *, actor: str | None = None) -> t.Connection:
        return cast(t.Connection, await self.request("POST", f"/v1/connections/{segment(resource_id)}/discover", actor=actor))

    async def revoke_connection(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", f"/v1/connections/{segment(resource_id)}/revoke", actor=actor))

    async def list_documents(self, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", "/v1/knowledge/documents", actor=actor))

    async def create_document(self, body: t.DocumentInput, *, actor: str | None = None) -> t.Document:
        return cast(t.Document, await self.request("POST", "/v1/knowledge/documents", body, actor=actor))

    async def get_document(self, resource_id: str, *, actor: str | None = None) -> t.Document:
        return cast(t.Document, await self.request("GET", f"/v1/knowledge/documents/{segment(resource_id)}", actor=actor))

    async def delete_document(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("DELETE", f"/v1/knowledge/documents/{segment(resource_id)}", actor=actor))

    async def search_knowledge(self, body: t.Search, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", "/v1/knowledge/search", body, actor=actor))

    async def audit_log(self, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", "/v1/audit", actor=actor))

    async def create_conversation(self, body: t.ConversationInput, *, actor: str | None = None) -> t.Conversation:
        return cast(t.Conversation, await self.request("POST", "/v1/conversations", body, actor=actor))

    async def get_conversation(self, resource_id: str, *, actor: str | None = None) -> t.Conversation:
        return cast(t.Conversation, await self.request("GET", f"/v1/conversations/{segment(resource_id)}", actor=actor))

    async def list_messages(self, resource_id: str, *, query: Mapping[str, Any] | None = None, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", f"/v1/conversations/{segment(resource_id)}/messages", query=query, actor=actor))

    async def send_message(self, resource_id: str, body: t.ChannelInput, *, actor: str | None = None) -> t.ChannelTurn:
        return cast(t.ChannelTurn, await self.request("POST", f"/v1/conversations/{segment(resource_id)}/messages", body, actor=actor))

    async def interrupt_conversation(self, resource_id: str, body: t.Interrupt, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", f"/v1/conversations/{segment(resource_id)}/interrupt", body, actor=actor))

    async def ready(self, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", "/ready", actor=actor))

    async def diagnostics(self, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", "/v1/diagnostics", actor=actor))

    async def create_workflow(self, body: t.WorkflowInput, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", "/v1/workflows", body, actor=actor))

    async def get_workflow(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", f"/v1/workflows/{segment(resource_id)}", actor=actor))

    async def start_run(self, body: t.RunInput, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", "/v1/runs", body, actor=actor))

    async def get_run(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", f"/v1/runs/{segment(resource_id)}", actor=actor))

    async def signal_run(self, resource_id: str, body: t.SignalInput, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", f"/v1/runs/{segment(resource_id)}/signals", body, actor=actor))

    async def cancel_run(self, resource_id: str, body: t.EmptyCommand, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", f"/v1/runs/{segment(resource_id)}/cancel", body, actor=actor))

    async def decide_effect(self, resource_id: str, body: t.EffectDecision, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", f"/v1/effects/{segment(resource_id)}/decision", body, actor=actor))

    async def reconcile_effect(self, resource_id: str, body: t.EmptyCommand, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", f"/v1/effects/{segment(resource_id)}/reconcile", body, actor=actor))

    async def grant_collaboration(self, body: t.CollaborationGrant, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", "/v1/collaborations/grants", body, actor=actor))

    async def revoke_collaboration(self, body: t.GrantRevoke, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", "/v1/collaborations/grants/revoke", body, actor=actor))

    async def create_collaboration(self, body: t.CollaborationInput, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", "/v1/collaborations", body, actor=actor))

    async def get_collaboration(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", f"/v1/collaborations/{segment(resource_id)}", actor=actor))

    async def decide_collaboration(self, resource_id: str, body: t.CollaborationDecision, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", f"/v1/collaborations/{segment(resource_id)}/decision", body, actor=actor))

    async def report_collaboration(self, resource_id: str, body: t.ThreadMessage, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", f"/v1/collaborations/{segment(resource_id)}/report", body, actor=actor))

    async def cancel_collaboration(self, resource_id: str, body: t.KeyCommand, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", f"/v1/collaborations/{segment(resource_id)}/cancel", body, actor=actor))

    async def get_ownership(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", f"/v1/ownership/{segment(resource_id)}", actor=actor))

    async def return_ownership(self, resource_id: str, body: t.OwnerReturn, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", f"/v1/ownership/{segment(resource_id)}/return", body, actor=actor))

    async def reply_ownership(self, resource_id: str, body: t.HumanReply, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", f"/v1/ownership/{segment(resource_id)}/reply", body, actor=actor))

    async def list_thread_messages(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", f"/v1/threads/{segment(resource_id)}/messages", actor=actor))

    async def post_thread_message(self, resource_id: str, body: t.ThreadMessage, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("POST", f"/v1/threads/{segment(resource_id)}/messages", body, actor=actor))

    async def list_model_connections(self, *, query: Mapping[str, Any] | None = None, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", "/v1/model-connections", query=query, actor=actor))

    async def create_model_connection(self, body: t.ModelConnectionInput, *, actor: str | None = None) -> t.ModelConnection:
        return cast(t.ModelConnection, await self.request("POST", "/v1/model-connections", body, actor=actor))

    async def get_model_connection(self, resource_id: str, *, actor: str | None = None) -> t.ModelConnection:
        return cast(t.ModelConnection, await self.request("GET", f"/v1/model-connections/{segment(resource_id)}", actor=actor))

    async def rotate_model_connection(self, resource_id: str, body: t.ModelKeyRotation, *, actor: str | None = None) -> t.ModelConnection:
        return cast(t.ModelConnection, await self.request("PATCH", f"/v1/model-connections/{segment(resource_id)}", body, actor=actor))

    async def revoke_model_connection(self, resource_id: str, *, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("DELETE", f"/v1/model-connections/{segment(resource_id)}", actor=actor))

    async def usage(self, *, query: Mapping[str, Any] | None = None, actor: str | None = None) -> t.JSONObject:
        return cast(t.JSONObject, await self.request("GET", "/v1/usage", query=query, actor=actor))

