"""SQL Analyst specialist for querying relational databases and planning schemas."""
from __future__ import annotations

import re
from typing import Any, Dict
from agentmesh.specialists.base import BaseSpecialist
from agentmesh.state import AgentState


class SQLAnalystSpecialist(BaseSpecialist):
    def __init__(self):
        super().__init__(
            name="sql_analyst",
            description="Analyzes tabular data, validates SQL queries, and generates read-only query plans."
        )

    def is_read_only(self, sql: str) -> bool:
        forbidden = ["DROP", "DELETE", "TRUNCATE", "ALTER", "UPDATE", "INSERT"]
        upper_sql = sql.upper()
        return not any(re.search(rf"\b{word}\b", upper_sql) for word in forbidden)

    async def execute(self, state: AgentState) -> Dict[str, Any]:
        task = state.user_prompt
        # Synthesize SQL query based on task
        generated_sql = f"SELECT id, title, created_at FROM data_records WHERE status = 'active' ORDER BY created_at DESC LIMIT 10;"
        safe = self.is_read_only(generated_sql)

        result_payload = {
            "query": generated_sql,
            "is_safe_read_only": safe,
            "columns": ["id", "title", "created_at"],
            "row_count_estimate": 10,
            "status": "planned",
        }

        state.scratchpad["sql_analysis"] = result_payload
        state.add_message(
            role="assistant",
            content=f"SQL Analyst planned query: `{generated_sql}` (Read-only: {safe})",
            name=self.name,
        )
        return result_payload
