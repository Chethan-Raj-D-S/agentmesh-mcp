"""Tests for StateGraph routing, recursion limits, and step execution."""
import pytest
from agentmesh.graph import StateGraph
from agentmesh.state import AgentState


@pytest.mark.asyncio
async def test_graph_step_planning():
    graph = StateGraph()
    state = AgentState(user_prompt="Research our vector database and generate an SQL report")

    assert len(state.plan) == 0

    # Step 1: Planning
    await graph.step(state)
    assert len(state.plan) > 0
    assert "researcher" in state.plan
    assert "sql_analyst" in state.plan


@pytest.mark.asyncio
async def test_graph_full_run_completes():
    graph = StateGraph()
    state = AgentState(user_prompt="Search database records and compute summary statistics in python")

    final_state = await graph.run(state)

    assert final_state.is_completed is True
    assert final_state.final_output is not None
    assert "Execution Summary" in final_state.final_output
    assert len(final_state.messages) > 3


@pytest.mark.asyncio
async def test_graph_enforces_max_iteration_limit():
    graph = StateGraph()
    state = AgentState(user_prompt="Loop forever", max_iterations=3)
    state.is_planned = True

    # Force endless plan
    state.plan = ["researcher", "researcher", "researcher", "researcher", "researcher"]

    final_state = await graph.run(state)
    assert final_state.is_completed is True
    assert "Reached max iterations limit" in final_state.final_output
