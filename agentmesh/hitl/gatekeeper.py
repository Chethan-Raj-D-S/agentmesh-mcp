"""Human-in-the-Loop (HITL) Gatekeeper managing risk classification and execution pauses."""
from __future__ import annotations

from typing import Any, Dict, Set, Tuple
from agentmesh.state import AgentState, PendingApproval

HIGH_RISK_KEYWORDS: Set[str] = {
    "delete",
    "drop",
    "truncate",
    "shutdown",
    "transfer",
    "execute_code",
    "modify_permissions",
}

MEDIUM_RISK_KEYWORDS: Set[str] = {
    "insert",
    "update",
    "create",
    "send_email",
    "draft",
}


class HITLGatekeeper:
    """Evaluates proposed tool operations and halts execution for Tier 3 risk actions."""

    def classify_risk(self, tool_name: str, arguments: Dict[str, Any]) -> Tuple[int, str]:
        """Classify operation into Tier 1 (Low), Tier 2 (Medium), or Tier 3 (High/Destructive)."""
        lower_name = tool_name.lower()
        args_str = str(arguments).lower()

        # Check for high risk keywords
        for kw in HIGH_RISK_KEYWORDS:
            if kw in lower_name or kw in args_str:
                return 3, f"Operation contains sensitive/destructive keyword '{kw}'."

        # Check for medium risk keywords
        for kw in MEDIUM_RISK_KEYWORDS:
            if kw in lower_name or kw in args_str:
                return 2, f"Operation modifies state with keyword '{kw}'."

        return 1, "Read-only or low-impact computational operation."

    def evaluate(self, state: AgentState, tool_name: str, arguments: Dict[str, Any]) -> bool:
        """
        Returns True if tool call is allowed to proceed immediately.
        If Tier 3, sets state.is_interrupted = True, records pending_approval, and returns False.
        """
        tier, reason = self.classify_risk(tool_name, arguments)
        if tier == 3:
            state.pending_approval = PendingApproval(
                tool_name=tool_name,
                arguments=arguments,
                risk_tier=tier,
                reason=reason,
            )
            state.is_interrupted = True
            state.add_message(
                role="system",
                content=f"[GATEKEEPER INTERRUPT]: Execution paused for Tier 3 action '{tool_name}'. Awaiting human authorization.",
                name="hitl_gatekeeper",
            )
            return False

        return True

    def resolve_approval(self, state: AgentState, approved: bool) -> None:
        """Processes human response to a pending approval."""
        if not state.pending_approval:
            return

        state.pending_approval.approved = approved
        state.is_interrupted = False
        decision = "APPROVED" if approved else "REJECTED"
        state.add_message(
            role="user",
            content=f"[HUMAN DECISION]: Operation '{state.pending_approval.tool_name}' was {decision}.",
            name="human_operator",
        )
