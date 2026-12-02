# Software Factory — Integration Contracts Specification

> **Version:** 1.0.0  
> **Contract Compatibility Policy:** Semantic Versioning (`MAJOR.MINOR.PATCH`). Breaking contract changes require a `MAJOR` bump and explicit approval.

---

## 1. Subject Factor Integration Contract (`subject-factor/v1`)

### 1.1 Ownership & Isolation Rules
- **Subject Factor** is treated as a first-class, independently owned and deployed subsystem.
- Software Factory MUST NOT directly import internal Subject Factor private modules, mutate its storage schemas, or duplicate its core services.
- All communication crosses the `SubjectFactorContract` adapter boundary (`core/subject_factor_adapter.py`).

### 1.2 Contract Interface

| Operation | Input | Output | Failure / Unavailable Semantics |
| :--- | :--- | :--- | :--- |
| `health_check()` | None | `AdapterHealth(status, contract_version, capabilities, detail)` | Returns `status="UNAVAILABLE"` without raising unhandled exceptions |
| `supported_capabilities()` | None | `Set[str]` subset of `{knowledge_extraction, subject_identification, context_retrieval, relationship_discovery, memory_access, graph_operations}` | Empty set when unbound |
| `retrieve_context(query, namespace, limit)` | Query string, isolated namespace (`PRODUCT:<id>`), max items | `List[ExternalContextItem]` with provenance & source URI | Returns `[]` with degraded telemetry marker |
| `discover_relationships(subject_id, namespace, depth)` | Subject identifier, namespace, hop depth | `List[ExternalRelationship]` | Returns `[]` with degraded telemetry marker |
| `identify_subjects(text, namespace)` | Text input, namespace | `List[SubjectMatch]` | Returns `[]` when unsupported |

### 1.3 Data Sharing & Namespace Policy
- **Shared across boundary (read-only by default):** Provenance-tagged context summaries, subject identifiers, relationship references, health metadata.
- **Strictly isolated:** Raw credentials, private product memory belonging to other namespaces, internal storage files.
- **Version check:** Software Factory validates `contract_version.split(".")[0] == "1"` before invoking adapter methods.

### 1.4 Verified Local Read-Only Graph Adapters
Because Subject Factor was not found in `/home/elogic360/Projects/IntegralMarket` during Phase Zero discovery, Software Factory provides two verified **read-only** adapters implementing the same contract for existing local graph stores:
1. **`CodeGraphReadOnlyAdapter`**: Opens `.codegraph/codegraph.db` in SQLite immutable/read-only URI mode (`file:<path>?mode=ro`) for table/symbol metadata and read-only queries. Never writes or locks the DB.
2. **`GraphifyReadOnlyAdapter`**: Reads `graphify-out/` JSON manifests and caches in read-only mode to inspect extraction statistics and entity summaries.

---

## 2. AI Model Provider & Execution Environment Contract

- **Model Registry Contract (`registries/model_routing_registry.yaml`):**
  - Provider-neutral fields: `model_id`, `display_name`, `provider`, `quota_group`, `availability`, `supported_reasoning_levels`, `preferred_task_categories`, `planner_suitability`, `executor_suitability`, `tool_compatibility`, `estimated_resource_tier`, `last_verified`.
  - No hardcoded availability checks; operators update availability or override models via config or CLI.
- **Agent Execution Environment Contract (`adapters/`):**
  - Antigravity (`agy`) is one supported runtime alongside Claude Code, Codex, Cursor, Copilot, Gemini CLI, and OpenCode.
  - Mode selection maps abstract orchestration strategies (`DIRECT`, `BOUNDED_SUBAGENT`, `PARALLEL_SWARM`, `DEEP_BOOST`, `MULTI_MILESTONE_TEAM`, `DETERMINISTIC_WORKFLOW`) to runtime-native primitives (in Antigravity: direct execution, `invoke_subagent`, `/swarm`, `/boost`, `/teamwork`, `/run-workflow`).

---

## 3. MCP Server Security & Least-Privilege Contract

Every MCP server registered in `registries/mcp_registry.yaml` is classified into one of four mandatory security classes:

| Classification | Permitted Operations | Default Access Policy |
| :--- | :--- | :--- |
| `READ_ONLY` | Documentation lookup, AST inspection, read-only queries, time | Allowed for `LOW`–`CRITICAL` tasks on demand (lazy-loaded) |
| `CONTROLLED_WRITE` | Scoped file/PR/issue updates, memory writes, browser interaction | Requires task-category match and workspace boundary check |
| `EXECUTION` | Shell, terminal, local service execution | Requires `ConstitutionGuard` command check + harness audit |
| `ADMINISTRATIVE` | Infrastructure provisioning, destructive DB ops, production deploy | Blocked by default; requires explicit human approval record |

---

## 4. Git & CI Provider Portability Contract

- Workflows, intake records, and maturity scanners operate on standard local Git repositories (`git status`, `git rev-parse`, `git remote -v`) and standard filesystem artifacts.
- GitHub Actions (`.github/workflows/ci.yml`) is provided as the reference CI implementation without coupling core Python modules to GitHub-only APIs.
