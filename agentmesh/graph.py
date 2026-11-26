"""State Graph Engine with deterministic execution, cycle detection, and pause/resume."""
from __future__ import annotations

import logging
from typing import Callable, Dict, Optional

from agentmesh.coordinator import SupervisorCoordinator
from agentmesh.hitl.gatekeeper import HITLGatekeeper
from agentmesh.mcp.client import MCPClient
from agentmesh.memory.vector_store import PgVectorStore
from agentmesh.sandbox.executor import EphemeralSandbox
from agentmesh.specialists.code_runner import CodeRunnerSpecialist
from agentmesh.specialists.researcher import ResearcherSpecialist
from agentmesh.specialists.sql_analyst import SQLAnalystSpecialist
from agentmesh.state import AgentState

logger = logging.getLogger("agentmesh.graph")


class StateGraph:
    """Directed state graph executing multi-agent workflows."""

    def __init__(self):
        self.supervisor = SupervisorCoordinator()
        self.sandbox = EphemeralSandbox(timeout_seconds=5.0)
        self.vector_store = PgVectorStore()
        self.mcp_client = MCPClient()
        self.gatekeeper = HITLGatekeeper()

        # Initialize specialists
        self.specialists = {
            "researcher": ResearcherSpecialist(self.vector_store),
            "sql_analyst": SQLAnalystSpecialist(),
            "code_runner": CodeRunnerSpecialist(self.sandbox),
        }

        # Seed mock vector memory
        self._seed_memory()

    def _seed_memory(self):
        self.vector_store.insert(
            id="doc_1",
            content="AgentMesh uses LangGraph-style state graphs for deterministic multi-agent execution.",
            embedding=[0.12, 0.45, 0.88, 0.05, 0.33],
            metadata={"domain": "architecture", "version": "1.0"},
        )
        self.vector_store.insert(
            id="doc_2",
            content="pgvector HNSW index provides 95%+ recall on dynamic updates inside PostgreSQL 16.",
            embedding=[0.10, 0.42, 0.85, 0.08, 0.31],
            metadata={"domain": "database", "version": "1.0"},
        )

    async def step(self, state: AgentState) -> AgentState:
        """Execute a single superstep in the graph."""
        if state.is_completed:
            return state

        if state.is_interrupted:
            logger.info("Graph execution is paused awaiting human approval.")
            return state

        state.iteration += 1
        if state.iteration > state.max_iterations:
            state.is_completed = True
            state.final_output = f"Execution halted: Reached max iterations limit ({state.max_iterations})."
            state.add_message("system", state.final_output, name="graph_runtime")
            return state

        # Step 1: Initial planning if plan is empty and planning hasn't run yet
        if not state.is_planned:
            self.supervisor.plan_task(state)
            state.is_planned = True
            return state

        # Step 2: Route to next pending specialist in plan
        if state.plan:
            specialist_name = state.plan.pop(0)
            if specialist_name in self.specialists:
                # Pre-execution gatekeeper evaluation if action is potentially destructive
                if specialist_name == "code_runner" and "dangerous_action" in state.scratchpad:
                    allowed = self.gatekeeper.evaluate(state, "execute_code", state.scratchpad)
                    if not allowed:
                        # Put back on plan to retry after approval
                        state.plan.insert(0, specialist_name)
                        return state  # Paused for HITL approval

                worker = self.specialists[specialist_name]
                await worker.execute(state)
                return state

        # Step 3: Synthesis when all planned steps are complete
        if not state.plan and not state.is_completed:
            self.supervisor.synthesize_output(state)
            return state

        return state

    async def run(self, state: AgentState) -> AgentState:
        """Execute graph continuously until completion or pause."""
        while not state.is_completed and not state.is_interrupted:
            await self.step(state)
        return state

    def resume_with_approval(self, state: AgentState, approved: bool) -> None:
        """Resolve pending approval and unpause the graph."""
        self.gatekeeper.resolve_approval(state, approved)
