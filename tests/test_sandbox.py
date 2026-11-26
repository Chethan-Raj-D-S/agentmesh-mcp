"""Tests for Ephemeral Execution Sandbox and AST static security checks."""
import pytest
from agentmesh.sandbox.executor import EphemeralSandbox
from agentmesh.sandbox.security import validate_python_code


@pytest.mark.asyncio
async def test_sandbox_successful_execution():
    sandbox = EphemeralSandbox(timeout_seconds=5.0)
    code = "x = 10\ny = 25\nprint(f'SUM: {x + y}')"
    result = await sandbox.execute_code(code)

    assert result.success is True
    assert "SUM: 35" in result.stdout
    assert result.exit_code == 0
    assert result.execution_time_ms > 0


@pytest.mark.asyncio
async def test_sandbox_blocks_forbidden_imports():
    sandbox = EphemeralSandbox(timeout_seconds=5.0)
    malicious_code = "import subprocess\nsubprocess.run(['dir'], shell=True)"
    result = await sandbox.execute_code(malicious_code)

    assert result.success is False
    assert "Security Policy Violation" in result.error_message
    assert "subprocess" in result.stderr


@pytest.mark.asyncio
async def test_sandbox_blocks_forbidden_calls():
    is_safe, violations = validate_python_code("eval('1 + 1')")
    assert is_safe is False
    assert any("eval" in v for v in violations)


@pytest.mark.asyncio
async def test_sandbox_enforces_timeout():
    sandbox = EphemeralSandbox(timeout_seconds=0.5)
    infinite_loop_code = "import time\nwhile True:\n    time.sleep(0.1)"
    result = await sandbox.execute_code(infinite_loop_code)

    assert result.success is False
    assert "Timeout" in result.error_message
    assert result.exit_code == -1
