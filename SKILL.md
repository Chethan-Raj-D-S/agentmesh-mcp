---
name: agentmesh-mcp
description: "High-throughput multi-agent orchestration runtime built on the Model Context Protocol (MCP). Coordinates specialist agents (Code Runner, SQL Analyst, Vector Memory) via DAG workflows, AST-enforced sandboxed Python execution, and human-in-the-loop (HITL) approval gates."
version: 1.0.0
author: Chethan Raj D S <chethanraj.d.s@gmail.com>
license: Apache-2.0
repository: https://github.com/Chethan-Raj-D-S/agentmesh-mcp
tags:
  - mcp
  - multi-agent
  - orchestration
  - sandbox
  - security
  - hitl
  - langgraph
  - pgvector
---

# AgentMesh-MCP: Multi-Agent Orchestration & Sandboxed Tool Execution

AgentMesh-MCP is an enterprise-grade multi-agent runtime built directly on the **Model Context Protocol (MCP)**. It coordinates specialist agents across directed state graphs (DAG/DCG), enforces strict ephemeral Python process sandboxing with static AST inspection, provides cosine-similarity vector memory, and protects operational infrastructure through tiered Human-in-the-Loop (HITL) safety gates.

Compatible with **Claude Code**, **Cursor**, **Windsurf**, **GitHub Copilot**, **Antigravity**, and any standard MCP client.

---

## 1. When to Use This Skill

Activate this skill whenever an instruction or workflow requires:
1. **Multi-Agent Task Decomposition:** Complex, multi-step queries that require specialist delegation (e.g., retrieving semantic context, formulating database queries, and running data synthesis scripts in sequence).
2. **Safe Code Execution:** Generating and executing Python scripts without risking host security. AgentMesh runs scripts in an isolated subprocess protected by an AST analyzer blocking unauthorized modules (`os`, `sys`, `subprocess`, `socket`, `shutil`, `pty`) and enforces strict execution timeouts.
3. **Database Schema & Vector Search:** Inspecting relational Postgres schemas, querying pgvector HNSW indexes, or performing semantic similarity retrieval over enterprise memory.
4. **Governed / High-Risk Operations:** Workflows touching mutating or destructive endpoints that require deterministic pause-and-resume approval gates (HITL).
5. **Decoupled Tool Protocol:** Interfacing with enterprise tools over the universal Model Context Protocol without framework lock-in.

---

## 2. Core Architecture & Specialists

AgentMesh organizes execution through a deterministic State Graph supervised by a coordinator node:

```
                      ┌──────────────────────────────────────┐
                      │          User Task Request           │
                      └──────────────────┬───────────────────┘
                                         │
                                         ▼
                      ┌──────────────────────────────────────┐
                      │    Supervisor Coordinator Node       │
                      │   (Task Decomposition & Routing)     │
                      └───────┬──────────────┬───────────────┘
                              │              │
           ┌──────────────────┘              └──────────────────┐
           ▼                                                    ▼
┌──────────────────────┐                             ┌──────────────────────┐
│  SQL & Data Analyst  │                             │ System Code Runner   │
│ (Schema & Query Plan)│                             │ (Python Code Gen)    │
└──────────┬───────────┘                             └──────────┬───────────┘
           │                                                    │
           │                                                    ▼
           │                                         ┌──────────────────────┐
           │                                         │ Ephemeral Sandbox    │
           │                                         │ (AST Inspection +    │
           │                                         │  Timeout Quotas)     │
           │                                         └──────────┬───────────┘
           │                                                    │
           └──────────────────┬─────────────────────────────────┘
                              ▼
           ┌──────────────────────────────────────┐
           │    HITL Gatekeeper (Risk Policies)   │
           │  • Tier 1 (Read): Auto-execute       │
           │  • Tier 2 (Mutate): Idempotency      │
           │  • Tier 3 (Destructive): Pause Graph │
           └──────────────────┬───────────────────┘
                              │
                              ▼
           ┌──────────────────────────────────────┐
           │      MCP Protocol Tool Adapter       │
           │   (Universal Tool Call Execution)    │
           └──────────────────┬───────────────────┘
```

### Specialist Personas:
* **Supervisor (`coordinator`):** Analyzes incoming instructions, establishes dynamic DAG plans, monitors scratchpad state transitions, and synthesizes final cross-specialist outputs.
* **Code Runner (`code_runner`):** Generates calculation and data processing scripts, feeding them to the isolated ephemeral execution runner.
* **SQL & Data Analyst (`sql_analyst`):** Formulates read-only database query plans, inspects relational table constraints, and maps vector embeddings.
* **Researcher (`researcher`):** Queries semantic episodic memory using high-dimensional cosine similarity to extract domain context and historical precedents.

---

## 3. Installation & MCP Configuration

### Option A: Standard Stdio MCP Server (Claude Code, Cursor, Windsurf)

Add `agentmesh-mcp` to your MCP configuration file:

#### For Claude Desktop / Claude Code (`claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "agentmesh": {
      "command": "python",
      "args": ["-m", "agentmesh.server"],
      "cwd": "/path/to/agentmesh-mcp"
    }
  }
}
```

#### For Cursor (`.cursor/mcp.json`):
```json
{
  "mcpServers": {
    "agentmesh": {
      "command": "python -m agentmesh.server",
      "env": {
        "PYTHONPATH": "."
      }
    }
  }
}
```

#### For Claude Code CLI:
```bash
claude mcp add agentmesh -- python -m agentmesh.server
```

---

## 4. MCP Tool Specifications & Schemas

AgentMesh exposes the following tools over the standard Model Context Protocol:

### 1. `agentmesh_execute_workflow`
Decomposes high-level instructions and executes the complete multi-agent DAG with specialist coordination.
* **Parameters:**
  * `prompt` (*string*, required): The natural language instruction or complex task to execute.
* **Returns:**
  * `completed` (*boolean*): Whether the workflow reached terminal completion.
  * `plan` (*array of strings*): Sequence of assigned specialist agents.
  * `final_output` (*string*): Coherent synthesized result from all specialists.
  * `execution_steps` (*array*): Step-by-step trace of intermediate nodes.

### 2. `agentmesh_run_sandboxed_code`
Executes Python code inside an isolated ephemeral subprocess protected by static AST validation.
* **Parameters:**
  * `code` (*string*, required): Python source code to execute.
  * `timeout_seconds` (*number*, optional, default: `5.0`): Maximum process execution window.
* **Returns:**
  * `success` (*boolean*): Execution status.
  * `stdout` (*string*): Captured standard output.
  * `stderr` (*string*): Captured standard error or AST violation diagnostics.
  * `exit_code` (*integer*): Process exit status code.
  * `execution_time_ms` (*number*): Execution duration in milliseconds.

### 3. `agentmesh_sql_analysis`
Inspects relational database tables and generates guarded read-only analytical queries.
* **Parameters:**
  * `table_name` (*string*, required): Target table to analyze (`users`, `documents`, `transactions`).
  * `query_type` (*string*, optional, default: `"read"`): Operation intent (`"read"`, `"schema"`, `"index"`).
* **Returns:**
  * `query` (*string*): Formulated parameterized SQL query.
  * `is_safe_read_only` (*boolean*): Safety validation flag.
  * `projected_latency_ms` (*number*): Estimated execution latency.

### 4. `agentmesh_vector_search`
Queries semantic memory using cosine similarity over vectorized knowledge chunks.
* **Parameters:**
  * `query` (*string*, required): Search phrase or concept.
  * `top_k` (*integer*, optional, default: `3`): Maximum neighbor matches to return.
* **Returns:**
  * `matches` (*array*): List of retrieved memory documents with similarity scores (`0.0` to `1.0`).

### 5. `inspect_database_schema`
Retrieves column data types, foreign keys, and pgvector HNSW index configurations.
* **Parameters:**
  * `table_name` (*string*, required): Name of the relational table.

### 6. `calculate_compound_metrics`
Computes financial projections, compounding growth, and periodic intervals.
* **Parameters:**
  * `principal` (*number*, required): Starting balance.
  * `rate` (*number*, required): Periodic rate (e.g. `0.05` for 5%).
  * `periods` (*integer*, required): Number of elapsed compounding intervals.

---

## 5. Security & Sandboxing Boundaries

AgentMesh implements an 8-point security model to ensure safe multi-agent execution:

1. **AST Import Whitelist:** Blocks dangerous standard library modules:
   * Forbidden imports: `os`, `sys`, `subprocess`, `socket`, `shutil`, `pty`, `commands`, `builtins`.
2. **Forbidden Built-in Functions:** Static AST scanner rejects calls to `eval()`, `exec()`, `compile()`, `__import__()`, `open()`.
3. **Strict Timeout Caps:** Every Python sub-process is terminated via `SIGKILL` if runtime exceeds `timeout_seconds` (default: 5.0s), preventing infinite loops or resource exhaustion.
4. **Isolated Subprocess:** Code executes in a temporary scratch script outside the host agent's context and is immediately unlinked upon completion.
5. **Zero Outbound Sockets:** Sandbox prohibits raw socket creation and network binds.
6. **HITL Risk Categorization:**
   * **Tier 1 (Read-Only):** Automatic execution (SELECT queries, calculations, vector lookups).
   * **Tier 2 (Idempotent Mutation):** Verified against replay caches.
   * **Tier 3 (Destructive):** Execution graph pauses immediately; requires human approval payload before continuing.

---

## 6. End-to-End Workflow Examples

### Example A: Comprehensive Multi-Agent Investigation
```python
# Calling agentmesh_execute_workflow
result = await call_tool(
    "agentmesh_execute_workflow",
    {
        "prompt": "Inspect database schema for documents, retrieve vector memory on HNSW, and compute statistical growth"
    }
)
```
**Expected Trace:**
1. Supervisor establishes plan: `researcher -> sql_analyst -> code_runner`
2. `researcher` searches vector memory for HNSW architecture documentation.
3. `sql_analyst` retrieves `documents` schema and confirms `idx_documents_embedding (hnsw)`.
4. `code_runner` executes data transformation in the ephemeral sandbox.
5. Supervisor produces synthesized executive briefing.

### Example B: Safe Code Execution with Blocked Malicious AST
```python
# Calling agentmesh_run_sandboxed_code with malicious payload
result = await call_tool(
    "agentmesh_run_sandboxed_code",
    {
        "code": "import os\nos.system('rm -rf /')"
    }
)
```
**Expected Result:**
```json
{
  "success": false,
  "exit_code": 1,
  "execution_time_ms": 0.0,
  "stderr": "Security Violation: Forbidden module 'os' import detected on line 1.",
  "error_message": "Security Policy Violation: AST blocked forbidden modules/calls."
}
```

---

## 7. Error Handling & Diagnostics

| Error Signature | Root Cause | Recommended Recovery Action |
| :--- | :--- | :--- |
| `Security Policy Violation` | Code contains forbidden AST node (`os`, `eval`, `open`). | Strip system-level calls; use pure Python data transformations and math modules. |
| `Execution Timed Out` | Subprocess exceeded 5.0s execution quota. | Reduce loop iteration counts or pass a higher `timeout_seconds` argument. |
| `Validation Error: Missing required parameter` | Tool call omitted a required property. | Check tool schema via `tools/list` and provide all required keys. |
| `Graph Interrupted (Pending Approval)` | Operation triggered Tier 3 risk policy. | Submit human approval confirmation via `request_hitl_approval(approved=True)`. |

---

## 8. Author & Support

* **Architect:** Chethan Raj D S (`chethanraj.d.s@gmail.com`)
* **Credentials:** IIT Delhi Executive CTO Alumnus · B.E. Electrical & Electronics Engineering
* **Repository:** [https://github.com/Chethan-Raj-D-S/agentmesh-mcp](https://github.com/Chethan-Raj-D-S/agentmesh-mcp)
* **License:** Apache-2.0
