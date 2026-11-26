"""Base class interface for specialized domain worker agents."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict
from agentmesh.state import AgentState


class BaseSpecialist(ABC):
    """Abstract base class for all specialized domain workers in the mesh."""

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    @abstractmethod
    async def execute(self, state: AgentState) -> Dict[str, Any]:
        """Execute domain-specific logic on the current state, returning structured output."""
        pass
