"""Tests for Model Context Protocol (MCP) tool discovery and invocation."""
import pytest
from agentmesh.mcp.client import MCPClient
from agentmesh.mcp.server_demo import register_standard_enterprise_tools


@pytest.mark.asyncio
async def test_mcp_tool_registration_and_discovery():
    client = MCPClient()
    register_standard_enterprise_tools(client)

    tools = client.list_tools()
    assert len(tools) == 2
    tool_names = [t.name for t in tools]
    assert "calculate_compound_metrics" in tool_names
    assert "inspect_database_schema" in tool_names


@pytest.mark.asyncio
async def test_mcp_tool_execution_success():
    client = MCPClient()
    register_standard_enterprise_tools(client)

    result = await client.call_tool(
        name="calculate_compound_metrics",
        arguments={"principal": 1000.0, "rate": 0.05, "periods": 2},
    )

    assert result.is_error is False
    assert "accumulated_interest" in result.output_text
    assert "102.5" in result.output_text


@pytest.mark.asyncio
async def test_mcp_tool_missing_required_parameter():
    client = MCPClient()
    register_standard_enterprise_tools(client)

    # Missing 'periods' and 'rate'
    result = await client.call_tool(
        name="calculate_compound_metrics",
        arguments={"principal": 1000.0},
    )

    assert result.is_error is True
    assert "Validation Error" in result.output_text


@pytest.mark.asyncio
async def test_mcp_tool_not_found():
    client = MCPClient()
    result = await client.call_tool(name="non_existent_tool", arguments={})
    assert result.is_error is True
    assert "not found" in result.output_text
