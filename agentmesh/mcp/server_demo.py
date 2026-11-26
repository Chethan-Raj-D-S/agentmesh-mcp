"""Sample MCP Tool Server exposing enterprise tools over the standard protocol."""
from __future__ import annotations

import math
from typing import Any, Dict
from agentmesh.mcp.client import MCPClient


def register_standard_enterprise_tools(client: MCPClient) -> None:
    """Register standard enterprise tools on an MCP client instance."""

    def calculate_compound_metrics(principal: float, rate: float, periods: int) -> Dict[str, Any]:
        """Calculates financial growth projections using compound formula."""
        total = principal * math.pow((1 + rate), periods)
        interest = total - principal
        return {
            "principal": principal,
            "rate_percent": rate * 100,
            "periods": periods,
            "accumulated_interest": round(interest, 2),
            "final_value": round(total, 2),
        }

    def inspect_database_schema(table_name: str) -> Dict[str, Any]:
        """Inspects Postgres table definition, constraints, and index types."""
        schemas = {
            "users": {
                "columns": ["id (uuid)", "email (varchar)", "created_at (timestamptz)", "tenant_id (uuid)"],
                "indexes": ["users_pkey", "idx_users_tenant_id (btree)"],
            },
            "documents": {
                "columns": ["id (uuid)", "content (text)", "embedding (vector(1536))", "metadata (jsonb)"],
                "indexes": ["documents_pkey", "idx_documents_embedding (hnsw)"],
            },
        }
        return schemas.get(table_name, {"columns": ["id (uuid)"], "indexes": ["primary_key"]})

    client.register_tool(
        name="calculate_compound_metrics",
        description="Calculates compound growth and interest over periodic intervals.",
        func=calculate_compound_metrics,
    )

    client.register_tool(
        name="inspect_database_schema",
        description="Retrieves relational table schema and pgvector index configurations.",
        func=inspect_database_schema,
    )
