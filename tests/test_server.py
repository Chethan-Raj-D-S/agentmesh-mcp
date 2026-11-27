"""Tests for AgentMesh stdio MCP Server and JSON-RPC dispatch."""
import asyncio
import pytest

from agentmesh.server import AgentMeshMCPServer


@pytest.mark.asyncio
async def test_server_initialize():
    server = AgentMeshMCPServer()
    req = {
        "jsonrpc": "2.0",
        "id": "init-1",
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "test-client", "version": "1.0"},
        },
    }
    resp = await server.handle_message(req)
    assert resp["id"] == "init-1"
    assert resp["result"]["serverInfo"]["name"] == "agentmesh-mcp-server"
    assert "tools" in resp["result"]["capabilities"]


@pytest.mark.asyncio
async def test_server_tools_list():
    server = AgentMeshMCPServer()
    req = {"jsonrpc": "2.0", "id": "list-1", "method": "tools/list"}
    resp = await server.handle_message(req)
    assert resp["id"] == "list-1"
    tools = resp["result"]["tools"]
    tool_names = [t["name"] for t in tools]
    assert "agentmesh_execute_workflow" in tool_names
    assert "agentmesh_run_sandboxed_code" in tool_names
    assert "agentmesh_sql_analysis" in tool_names
    assert "agentmesh_vector_search" in tool_names


@pytest.mark.asyncio
async def test_server_tools_call_sandboxed_code():
    server = AgentMeshMCPServer()
    req = {
        "jsonrpc": "2.0",
        "id": "call-1",
        "method": "tools/call",
        "params": {
            "name": "agentmesh_run_sandboxed_code",
            "arguments": {"code": "x = 40 + 2\nprint(f'Computed {x}')"},
        },
    }
    resp = await server.handle_message(req)
    assert resp["id"] == "call-1"
    assert resp["result"]["isError"] is False
    content_text = resp["result"]["content"][0]["text"]
    assert "Computed 42" in content_text


@pytest.mark.asyncio
async def test_server_tools_call_blocked_forbidden_module():
    server = AgentMeshMCPServer()
    req = {
        "jsonrpc": "2.0",
        "id": "call-2",
        "method": "tools/call",
        "params": {
            "name": "agentmesh_run_sandboxed_code",
            "arguments": {"code": "import os\nos.system('dir')"},
        },
    }
    resp = await server.handle_message(req)
    assert resp["id"] == "call-2"
    content_text = resp["result"]["content"][0]["text"]
    assert "Security Violation" in content_text or "forbidden module" in content_text


@pytest.mark.asyncio
async def test_server_tools_call_execute_workflow():
    server = AgentMeshMCPServer()
    req = {
        "jsonrpc": "2.0",
        "id": "call-3",
        "method": "tools/call",
        "params": {
            "name": "agentmesh_execute_workflow",
            "arguments": {
                "prompt": "Inspect database schema for documents and compute compound growth"
            },
        },
    }
    resp = await server.handle_message(req)
    assert resp["id"] == "call-3"
    assert resp["result"]["isError"] is False
    content_text = resp["result"]["content"][0]["text"]
    assert "completed" in content_text
