"""Supervisor Coordinator Node responsible for task decomposition, routing, and synthesis."""
from __future__ import annotations

from typing import List
from agentmesh.state import AgentState


class SupervisorCoordinator:
    def __init__(self):
        self.name = "supervisor"

    def plan_task(self, state: AgentState) -> List[str]:
        """Decompose prompt into execution sequence."""
        prompt_lower = state.user_prompt.lower()
        plan = []

        if any(w in prompt_lower for w in ["research", "search", "find", "context", "history"]):
            plan.append("researcher")

        if any(w in prompt_lower for w in ["sql", "data", "table", "database", "query", "schema"]):
            plan.append("sql_analyst")

        if any(w in prompt_lower for w in ["code", "run", "python", "calculate", "compute", "script"]):
            plan.append("code_runner")

        # Fallback default workflow if no specific keywords match
        if not plan:
            plan = ["researcher", "sql_analyst", "code_runner"]

        state.plan = plan
        state.add_message(
            role="assistant",
            content=f"Supervisor established execution plan: {' -> '.join(plan)}",
            name=self.name,
        )
        return plan

    def synthesize_output(self, state: AgentState) -> str:
        """Synthesize scratchpad state into final coherent response."""
        parts = ["### AgentMesh Execution Summary:"]

        if "retrieved_context" in state.scratchpad:
            rc = state.scratchpad["retrieved_context"]
            parts.append(f"• **Knowledge Retrieved:** Found {rc['count']} relevant context records.")

        if "sql_analysis" in state.scratchpad:
            sa = state.scratchpad["sql_analysis"]
            parts.append(f"• **Database Plan:** Generated query `{sa['query']}` (Safe: {sa['is_safe_read_only']}).")

        if "code_execution" in state.scratchpad:
            ce = state.scratchpad["code_execution"]
            parts.append(f"• **Computation Results:** Execution output:\n```\n{ce['stdout']}\n```")

        final_text = "\n".join(parts)
        state.final_output = final_text
        state.is_completed = True
        state.add_message(
            role="assistant",
            content=final_text,
            name=self.name,
        )
        return final_text
