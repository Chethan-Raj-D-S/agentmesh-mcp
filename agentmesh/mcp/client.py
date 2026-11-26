"""MCP Client implementation enabling tool discovery, argument validation, and invocation."""
from __future__ import annotations

import inspect
import json
import uuid
from typing import Any, Callable, Dict, List, Optional
from pydantic import ValidationError

from agentmesh.mcp.protocol import ToolCall, ToolContentItem, ToolDefinition, ToolInputSchema, ToolResult


class MCPClient:
    """Enterprise client managing Model Context Protocol tool servers."""

    def __init__(self, name: str = "agentmesh-mcp-client"):
        self.name = name
        self._tools: Dict[str, Callable[..., Any]] = {}
        self._definitions: Dict[str, ToolDefinition] = {}

    def register_tool(
        self,
        name: str,
        description: str,
        func: Callable[..., Any],
        schema: Optional[ToolInputSchema] = None,
    ) -> None:
        """Register a local or remote tool with the MCP registry."""
        if schema is None:
            # Auto-infer schema from function signature
            sig = inspect.signature(func)
            props = {}
            required = []
            for param_name, param in sig.parameters.items():
                if param_name in ("self", "cls"):
                    continue
                type_name = "string"
                if param.annotation == int:
                    type_name = "integer"
                elif param.annotation == float:
                    type_name = "number"
                elif param.annotation == bool:
                    type_name = "boolean"
                elif param.annotation in (dict, Dict):
                    type_name = "object"
                elif param.annotation in (list, List):
                    type_name = "array"

                props[param_name] = {"type": type_name}
                if param.default is inspect.Parameter.empty:
                    required.append(param_name)

            schema = ToolInputSchema(properties=props, required=required)

        self._tools[name] = func
        self._definitions[name] = ToolDefinition(
            name=name,
            description=description,
            inputSchema=schema,
        )

    def list_tools(self) -> List[ToolDefinition]:
        """Return all available MCP tool definitions."""
        return list(self._definitions.values())

    def get_tool_definition(self, name: str) -> Optional[ToolDefinition]:
        return self._definitions.get(name)

    async def call_tool(self, name: str, arguments: Dict[str, Any], call_id: Optional[str] = None) -> ToolResult:
        """Invoke a tool with validation, returning a standardized ToolResult."""
        cid = call_id or str(uuid.uuid4())
        if name not in self._tools:
            return ToolResult(
                tool_call_id=cid,
                content=[ToolContentItem(text=f"Error: Tool '{name}' not found in MCP registry.")],
                is_error=True,
            )

        func = self._tools[name]
        defn = self._definitions[name]

        # Check required properties
        for req in defn.inputSchema.required:
            if req not in arguments:
                return ToolResult(
                    tool_call_id=cid,
                    content=[ToolContentItem(text=f"Validation Error: Missing required parameter '{req}'.")],
                    is_error=True,
                )

        try:
            if inspect.iscoroutinefunction(func):
                result = await func(**arguments)
            else:
                result = func(**arguments)

            text_output = result if isinstance(result, str) else json.dumps(result, default=str)
            return ToolResult(
                tool_call_id=cid,
                content=[ToolContentItem(text=text_output)],
                is_error=False,
            )
        except Exception as e:
            return ToolResult(
                tool_call_id=cid,
                content=[ToolContentItem(text=f"Tool Execution Error: {type(e).__name__}: {str(e)}")],
                is_error=True,
            )
