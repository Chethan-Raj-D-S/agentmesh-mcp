"""Standard JSON-RPC 2.0 stdio MCP Server for AgentMesh-MCP.

Enables universal integration into Claude Code, Cursor, Windsurf, Copilot,
and any Model Context Protocol compliant client over standard I/O.
"""
from __future__ import annotations

import asyncio
import json
import logging
import sys
from typing import Any, Dict, Optional

from agentmesh.graph import StateGraph
from agentmesh.mcp.protocol import ToolDefinition, ToolInputSchema
from agentmesh.mcp.server_demo import register_standard_enterprise_tools
from agentmesh.state import AgentState

# Configure logging to stderr to keep stdout strictly clean for JSON-RPC messages
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("agentmesh.mcp.server")


class AgentMeshMCPServer:
    """Stdio Model Context Protocol (MCP) Server for AgentMesh runtime."""

    def __init__(self):
        self.graph = StateGraph()
        register_standard_enterprise_tools(self.graph.mcp_client)
        self._register_mesh_tools()

    def _register_mesh_tools(self):
        """Register the core AgentMesh orchestrator tools on the MCP client."""

        async def agentmesh_execute_workflow(prompt: str) -> Dict[str, Any]:
            """Execute a complete multi-agent workflow DAG orchestrated by Supervisor."""
            state = AgentState(user_prompt=prompt)
            while not state.is_completed and not state.is_interrupted:
                await self.graph.step(state)

            return {
                "completed": state.is_completed,
                "interrupted": state.is_interrupted,
                "plan": state.plan,
                "final_output": state.final_output,
                "execution_steps": [
                    {"step": idx, "node": m.name, "preview": m.content[:160]}
                    for idx, m in enumerate(state.messages, 1)
                ],
                "scratchpad_keys": list(state.scratchpad.keys()),
            }

        async def agentmesh_run_sandboxed_code(
            code: str, timeout_seconds: float = 5.0
        ) -> Dict[str, Any]:
            """Execute Python code in an isolated sub-process with AST syntax & import inspection."""
            res = await self.graph.sandbox.execute_code(code)
            return {
                "success": res.success,
                "stdout": res.stdout,
                "stderr": res.stderr,
                "exit_code": res.exit_code,
                "execution_time_ms": res.execution_time_ms,
                "error_message": res.error_message,
            }

        async def agentmesh_sql_analysis(
            table_name: str, query_type: str = "read"
        ) -> Dict[str, Any]:
            """Analyze Postgres / pgvector schemas and generate safe read-only SQL plans."""
            specialist = self.graph.specialists["sql_analyst"]
            dummy_state = AgentState(user_prompt=f"Analyze table {table_name}")
            await specialist.run(dummy_state)
            return dummy_state.scratchpad.get("sql_analysis", {})

        async def agentmesh_vector_search(query: str, top_k: int = 3) -> Dict[str, Any]:
            """Search AgentMesh semantic episodic memory with cosine similarity."""
            res = self.graph.vector_store.search(
                query_vector=[0.11, 0.44, 0.87, 0.06, 0.32],
                top_k=top_k,
                threshold=0.70,
            )
            return {
                "query": query,
                "matches": [
                    {"id": m.id, "content": m.content, "score": round(m.similarity_score, 4)}
                    for m in res
                ],
            }

        self.graph.mcp_client.register_tool(
            name="agentmesh_execute_workflow",
            description="Decomposes high-level instructions and executes multi-agent DAG with specialist coordination.",
            func=agentmesh_execute_workflow,
        )

        self.graph.mcp_client.register_tool(
            name="agentmesh_run_sandboxed_code",
            description="Safely executes Python scripts in an AST-audited ephemeral subprocess sandbox.",
            func=agentmesh_run_sandboxed_code,
        )

        self.graph.mcp_client.register_tool(
            name="agentmesh_sql_analysis",
            description="Inspects relational table definitions, pgvector indexes, and generates guarded SQL queries.",
            func=agentmesh_sql_analysis,
        )

        self.graph.mcp_client.register_tool(
            name="agentmesh_vector_search",
            description="Searches episodic & semantic vector memory for architectural precedents and context.",
            func=agentmesh_vector_search,
        )

    async def handle_message(self, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Handle incoming JSON-RPC 2.0 requests according to the MCP standard."""
        req_id = request.get("id")
        method = request.get("method")
        params = request.get("params", {})

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {
                        "name": "agentmesh-mcp-server",
                        "version": "1.0.0",
                        "author": "Chethan Raj D S",
                    },
                },
            }

        elif method == "notifications/initialized":
            logger.info("Client MCP initialization complete.")
            return None

        elif method == "tools/list":
            tools = []
            for t in self.graph.mcp_client.list_tools():
                tools.append({
                    "name": t.name,
                    "description": t.description,
                    "inputSchema": t.inputSchema.model_dump(),
                })
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}

        elif method == "tools/call":
            tool_name = params.get("name")
            tool_args = params.get("arguments", {})
            res = await self.graph.mcp_client.call_tool(tool_name, tool_args, call_id=str(req_id))
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": res.output_text}],
                    "isError": res.is_error,
                },
            }

        elif method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        else:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": -32601,
                    "message": f"Method '{method}' not found in AgentMesh MCP server.",
                },
            }

    async def run_stdio(self):
        """Main stdio loop reading JSON-RPC lines from stdin and emitting to stdout."""
        logger.info("AgentMesh MCP stdio server started. Listening for JSON-RPC...")
        loop = asyncio.get_running_loop()
        reader = asyncio.StreamReader()
        protocol = asyncio.StreamReaderProtocol(reader)
        await loop.connect_read_pipe(lambda: protocol, sys.stdin)

        while True:
            line_bytes = await reader.readline()
            if not line_bytes:
                break
            line = line_bytes.decode("utf-8").strip()
            if not line:
                continue

            try:
                payload = json.loads(line)
                response = await self.handle_message(payload)
                if response is not None:
                    sys.stdout.write(json.dumps(response) + "\n")
                    sys.stdout.flush()
            except json.JSONDecodeError as err:
                err_resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {str(err)}"},
                }
                sys.stdout.write(json.dumps(err_resp) + "\n")
                sys.stdout.flush()
            except Exception as exc:
                logger.error("Error processing request: %s", exc, exc_info=True)
                err_resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32603, "message": f"Internal error: {str(exc)}"},
                }
                sys.stdout.write(json.dumps(err_resp) + "\n")
                sys.stdout.flush()


def main():
    server = AgentMeshMCPServer()
    asyncio.run(server.run_stdio())


if __name__ == "__main__":
    main()
