"""Code Runner specialist executing Python computations inside the Ephemeral Sandbox."""
from __future__ import annotations

from typing import Any, Dict
from agentmesh.sandbox.executor import EphemeralSandbox
from agentmesh.specialists.base import BaseSpecialist
from agentmesh.state import AgentState


class CodeRunnerSpecialist(BaseSpecialist):
    def __init__(self, sandbox: EphemeralSandbox):
        super().__init__(
            name="code_runner",
            description="Generates and executes Python algorithms safely inside the ephemeral sandbox."
        )
        self.sandbox = sandbox

    async def execute(self, state: AgentState) -> Dict[str, Any]:
        # Generate targeted code based on user prompt or previous scratchpad state
        code = state.scratchpad.get("pending_code") or (
            "import math\n"
            "data = [12.5, 45.2, 78.1, 99.4, 15.0]\n"
            "mean = sum(data) / len(data)\n"
            "variance = sum((x - mean) ** 2 for x in data) / len(data)\n"
            "std_dev = math.sqrt(variance)\n"
            "print(f'Count: {len(data)}, Mean: {mean:.2f}, StdDev: {std_dev:.2f}')\n"
        )

        exec_res = await self.sandbox.execute_code(code)

        result_payload = {
            "code": code,
            "success": exec_res.success,
            "stdout": exec_res.stdout.strip(),
            "stderr": exec_res.stderr.strip(),
            "execution_time_ms": exec_res.execution_time_ms,
        }

        state.scratchpad["code_execution"] = result_payload
        state.add_message(
            role="assistant",
            content=f"Code Runner executed script in {exec_res.execution_time_ms}ms:\nOutput:\n{exec_res.stdout.strip()}",
            name=self.name,
        )
        return result_payload
