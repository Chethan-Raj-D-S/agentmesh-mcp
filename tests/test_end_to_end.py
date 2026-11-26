"""End-to-end integration test validating multi-agent collaboration with MCP and sandboxing."""
import pytest
from agentmesh.graph import StateGraph
from agentmesh.mcp.server_demo import register_standard_enterprise_tools
from agentmesh.state import AgentState


@pytest.mark.asyncio
async def test_end_to_end_agentmesh_flow():
    graph = StateGraph()
    register_standard_enterprise_tools(graph.mcp_client)

    # 1. User task requiring research, SQL analysis, and computation
    state = AgentState(
        user_prompt="Retrieve system architecture context, plan a safe SQL query, and run statistical calculation."
    )

    # 2. Run graph to completion
    result_state = await graph.run(state)

    assert result_state.is_completed is True
    assert "retrieved_context" in result_state.scratchpad
    assert "sql_analysis" in result_state.scratchpad
    assert "code_execution" in result_state.scratchpad

    # Verify sandbox executed safely
    code_res = result_state.scratchpad["code_execution"]
    assert code_res["success"] is True
    assert "Mean" in code_res["stdout"]

    # Verify MCP tool integration
    mcp_tool_res = await graph.mcp_client.call_tool(
        name="inspect_database_schema",
        arguments={"table_name": "documents"},
    )
    assert mcp_tool_res.is_error is False
    assert "idx_documents_embedding (hnsw)" in mcp_tool_res.output_text
