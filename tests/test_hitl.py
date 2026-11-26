"""Tests for Human-in-the-Loop (HITL) risk evaluation and graph pausing."""
import pytest
from agentmesh.hitl.gatekeeper import HITLGatekeeper
from agentmesh.state import AgentState


def test_hitl_classifies_risk_tiers():
    gatekeeper = HITLGatekeeper()

    # Tier 1 (Read)
    tier, reason = gatekeeper.classify_risk("search_documents", {"query": "vector"})
    assert tier == 1

    # Tier 2 (Mutate)
    tier, reason = gatekeeper.classify_risk("create_invoice_draft", {"amount": 500})
    assert tier == 2

    # Tier 3 (Destructive)
    tier, reason = gatekeeper.classify_risk("drop_table_records", {"table": "users"})
    assert tier == 3


def test_hitl_pauses_execution_on_tier_3():
    gatekeeper = HITLGatekeeper()
    state = AgentState(user_prompt="Delete all customer audit logs")

    allowed = gatekeeper.evaluate(state, "delete_records", {"target": "audit_logs"})

    assert allowed is False
    assert state.is_interrupted is True
    assert state.pending_approval is not None
    assert state.pending_approval.risk_tier == 3
    assert state.pending_approval.tool_name == "delete_records"


def test_hitl_resumes_on_approval():
    gatekeeper = HITLGatekeeper()
    state = AgentState(user_prompt="Delete all customer audit logs")
    gatekeeper.evaluate(state, "delete_records", {"target": "audit_logs"})

    assert state.is_interrupted is True

    # Human provides approval
    gatekeeper.resolve_approval(state, approved=True)

    assert state.is_interrupted is False
    assert state.pending_approval.approved is True
    assert any("[HUMAN DECISION]" in msg.content for msg in state.messages)
