"""Isolated ephemeral Python execution sandbox with timeout quotas and stdout capture."""
from __future__ import annotations

import asyncio
import sys
import tempfile
import time
from pathlib import Path
from typing import Optional
from pydantic import BaseModel

from agentmesh.sandbox.security import validate_python_code


class ExecutionResult(BaseModel):
    success: bool
    stdout: str
    stderr: str
    exit_code: int
    execution_time_ms: float
    error_message: Optional[str] = None


class EphemeralSandbox:
    """Executes validated Python scripts in an isolated process with strict timeouts."""

    def __init__(self, timeout_seconds: float = 5.0):
        self.timeout_seconds = timeout_seconds

    async def execute_code(self, code: str) -> ExecutionResult:
        # Pre-execution static AST security check
        is_safe, violations = validate_python_code(code)
        if not is_safe:
            return ExecutionResult(
                success=False,
                stdout="",
                stderr="\n".join(violations),
                exit_code=1,
                execution_time_ms=0.0,
                error_message="Security Policy Violation: AST blocked forbidden modules/calls.",
            )

        start_time = time.perf_counter()

        # Write to temporary file for isolated execution
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(code)

        try:
            # Spawn isolated python process
            proc = await asyncio.create_subprocess_exec(
                sys.executable,
                str(temp_path),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            try:
                stdout_data, stderr_data = await asyncio.wait_for(
                    proc.communicate(), timeout=self.timeout_seconds
                )
                elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                stdout_str = stdout_data.decode("utf-8", errors="replace")
                stderr_str = stderr_data.decode("utf-8", errors="replace")

                return ExecutionResult(
                    success=(proc.returncode == 0),
                    stdout=stdout_str,
                    stderr=stderr_str,
                    exit_code=proc.returncode or 0,
                    execution_time_ms=round(elapsed_ms, 2),
                    error_message=None if proc.returncode == 0 else f"Process exited with code {proc.returncode}",
                )

            except asyncio.TimeoutError:
                try:
                    proc.kill()
                except ProcessLookupError:
                    pass
                elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                return ExecutionResult(
                    success=False,
                    stdout="",
                    stderr=f"Execution timed out after {self.timeout_seconds} seconds.",
                    exit_code=-1,
                    execution_time_ms=round(elapsed_ms, 2),
                    error_message=f"Timeout: Exceeded {self.timeout_seconds}s limit",
                )

        finally:
            try:
                temp_path.unlink(missing_ok=True)
            except Exception:
                pass
