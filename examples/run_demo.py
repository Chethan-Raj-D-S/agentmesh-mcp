"""Live interactive demonstration of AgentMesh-MCP multi-agent execution."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

# Ensure package root is in python path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agentmesh.graph import StateGraph
from agentmesh.mcp.server_demo import register_standard_enterprise_tools
from agentmesh.state import AgentState


async def main():
    print("=" * 80)
    print("🤖 AgentMesh-MCP: Enterprise Multi-Agent Runtime Live Demonstration")
    print("=" * 80)

    graph = StateGraph()
    register_standard_enterprise_tools(graph.mcp_client)

    prompt = (
        "Retrieve our vector memory architecture, inspect the database schema for documents, "
        "and calculate statistical metrics on system latency."
    )
    print(f"\n[USER PROMPT]: {prompt}\n")

    state = AgentState(user_prompt=prompt)

    print("--- Starting State Graph Execution ---")
    step_num = 1
    while not state.is_completed and not state.is_interrupted:
        print(f"\n[SUPERSTEP {step_num}]: Plan Queue -> {state.plan or 'Initial Planning'}")
        await graph.step(state)
        latest_msg = state.messages[-1]
        print(f"  ├─ Active Node: {latest_msg.name or 'graph'}")
        print(f"  └─ Event: {latest_msg.content[:140]}...")
        step_num += 1

    print("\n" + "=" * 80)
    print("🎯 EXECUTION COMPLETE — FINAL SYNTHESIS")
    print("=" * 80)
    print(state.final_output)

    # Demonstrate MCP Tool Discovery
    print("\n" + "=" * 80)
    print("🔌 MODEL CONTEXT PROTOCOL (MCP) REGISTERED TOOLS")
    print("=" * 80)
    for tool in graph.mcp_client.list_tools():
        print(f"• Tool: {tool.name}")
        print(f"  Description: {tool.description}")
        print(f"  Parameters: {list(tool.inputSchema.properties.keys())}")

    # Invoke MCP tool directly
    print("\n[MCP INVOCATION DEMO]: Calling 'inspect_database_schema'...")
    res = await graph.mcp_client.call_tool("inspect_database_schema", {"table_name": "documents"})
    print(f"  └─ Result: {res.output_text}")
    print("\n✅ Verification finished successfully.")


if __name__ == "__main__":
    asyncio.run(main())
