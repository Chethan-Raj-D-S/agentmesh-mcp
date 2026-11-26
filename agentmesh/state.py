"""Agent state definitions supporting immutable transitions and time-travel snapshots."""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class Message(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role: str  # user, assistant, system, tool
    content: str
    name: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class PendingApproval(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tool_name: str
    arguments: Dict[str, Any]
    risk_tier: int  # 1 (low/auto), 2 (medium/idempotent), 3 (destructive/halt)
    reason: str
    approved: Optional[bool] = None


class AgentState(BaseModel):
    task_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_prompt: str
    messages: List[Message] = Field(default_factory=list)
    plan: List[str] = Field(default_factory=list)
    active_agent: str = "coordinator"
    scratchpad: Dict[str, Any] = Field(default_factory=dict)
    pending_approval: Optional[PendingApproval] = None
    is_interrupted: bool = False
    is_planned: bool = False
    is_completed: bool = False
    final_output: Optional[str] = None
    iteration: int = 0
    max_iterations: int = 15

    def add_message(self, role: str, content: str, name: Optional[str] = None, **kwargs) -> Message:
        msg = Message(role=role, content=content, name=name, metadata=kwargs)
        self.messages.append(msg)
        return msg

    def copy_state(self) -> AgentState:
        """Create a deep snapshot for checkpointing and time-travel replay."""
        return self.model_copy(deep=True)
