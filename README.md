# Software Factory — Universal AI-Native Software Engineering Platform

> **A product-agnostic, context-efficient, multi-agent software engineering intelligence platform** that takes software products from any lifecycle stage (Stage 0 Idea through Stage 13 Legacy Modernization) through evidence-based architecture, implementation, verification, and delivery.

---

## Status & Release Maturity

- **Version:** `3.0.0-alpha.1` (Proposed License: `Apache-2.0` — see `LICENSE`, `NOTICE`, and `THIRD_PARTY_LICENSES.md` for owner sign-off and third-party/product boundary exceptions)
- **Core Compatibility:** Python `>=3.11`, zero mandatory external database infrastructure
- **Supported Agent Runtimes:** Antigravity (`agy`), Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI, OpenCode

---

## Core Capabilities

| Subsystem | Module / Location | Status |
| :--- | :--- | :--- |
| **Task Classification & Model Routing** | `core/intelligence_engine.py`, `registries/model_routing_registry.yaml` | Beta (Tested) |
| **Provenance Knowledge Graph (Multi-Product Isolated)** | `core/knowledge_graph.py` | Beta (Tested) |
| **Subject Factor Integration Contract & Read-Only Adapters** | `core/subject_factor_adapter.py` | Experimental |
| **Tiered Context Assembly Pipeline (Tiers 0–4)** | `core/context_pipeline.py`, `core/context_optimizer.py` | Beta (Tested) |
| **Universal Product Intake (7 Modes)** | `core/product_intake.py` | Beta (Tested) |
| **Evidence-Based Maturity Assessor (12 Dimensions, Stage 0–13)** | `core/maturity_assessor.py` | Beta (Tested) |
| **11 Production Lines, 10 Composable Profiles & Quality Gates** | `core/production_lines.py`, `registries/product_profiles.yaml` | Beta (Tested) |
| **DAG Workflow Orchestrator & Artifact Traceability** | `core/workflow_engine.py`, `core/artifact_manager.py` | Beta (Tested) |
| **13-Role Multi-Agent Orchestrator (Write Isolation)** | `core/agent_orchestrator.py`, `registries/agent_roles_registry.yaml` | Beta (Tested) |
| **Modular Prompt Composer (10 Templates, 9 Sections)** | `core/prompt_engine.py`, `prompts/templates/catalog.yaml` | Beta (Tested) |
| **Execution Harness & Bounded Engineering Loops** | `core/execution_harness.py`, `core/loop_controller.py`, `core/constitution_guard.py` | Beta (Tested) |
| **Software Resources Registry (Trust-Tiered)** | `core/resource_registry.py`, `registries/resources_registry.yaml` | Beta (Tested) |
| **Real Executable Benchmarks & Self-Evaluation** | `core/real_evaluator.py` | Beta (Tested) |
| **28-Neuron Central Memory & Engineering Planes** | `core/multi_neuron_memory.py`, `core/browser_orchestrator.py`, `core/api_testing_engine.py`, `core/database_engine.py` | Stable (Tested) |

---

## Quick Start (Zero Private Dependencies)

```bash
# 1. Install in editable mode (or run directly with uv)
pip install -e ".[dev]"

# 2. Verify factory health and registries
python3 factory.py doctor
python3 factory.py validate

# 3. Classify a task & select a quota-aware model
python3 factory.py classify "Design PostgreSQL migration and RBAC security audit"
python3 factory.py route-model "Refactor legacy billing module" --conserve-quota

# 4. Register any external software product & assess real repository maturity
python3 factory.py intake register --name "Demo Service" --mode BROWNFIELD --category rest-api-platform --path /path/to/repo
python3 factory.py assess /path/to/repo

# 5. Assemble a tiered, budget-bounded context brief
python3 factory.py context-pack "Fix webhook signature validation" --product demo-service --budget 1800

# 6. Inspect the 11 universal production lines & composable product profiles
python3 factory.py lines list
python3 factory.py lines profiles

# 7. Run pre-execution harness checks & real self-evaluations
python3 factory.py harness --action-desc "Run unit tests" --command "pytest tests/"
python3 factory.py self-eval
```

---

## Testing & Continuous Integration

```bash
# Run full test suite with uv (no global pip pollution)
uv run --with pytest --with pyyaml --with pyjwt pytest tests/ -v
```

Automated CI runs via `.github/workflows/ci.yml` on Python 3.11 and 3.12.

---

## Architecture, Governance & Open-Source Documentation

- **Architecture & Contracts:** `docs/ARCHITECTURE.md`, `architecture/system-architecture.md`, `architecture/integration-contracts.md`, `architecture/DISCOVERY_REPORT.md`
- **Licensing & Third-Party Audit:** `LICENSE` (Apache-2.0), `NOTICE`, `THIRD_PARTY_LICENSES.md`, `docs/LICENSING.md`, `docs/DEPENDENCY_LICENSE_POLICY.md`
- **Governance & Community:** `GOVERNANCE.md`, `MAINTAINERS.md`, `CONTRIBUTING.md` (DCO 1.1), `CODE_OF_CONDUCT.md`, `SUPPORT.md`, `CODEOWNERS`, `CITATION.cff`, `docs/DECISION_MAKING.md`, `docs/COMMUNITY_RECOGNITION.md`
- **AI Provenance & Contribution History:** `docs/AI_CONTRIBUTION_POLICY.md`, `docs/CONTRIBUTION_PROVENANCE.md`, `docs/PROJECT_CONTRIBUTION_HISTORY.md`, `provenance/historical_contributions.json`
- **Extending Software Factory:** `docs/PRODUCTION_LINE_DEVELOPMENT.md`, `examples/extensions/docs-qa-line/`
- **Security, Releases & Product Boundaries:** `SECURITY.md`, `docs/RELEASE_PROCESS.md`, `docs/OPEN_SOURCE_RELEASE_STRATEGY.md`, `docs/INTEGRAL_MARKET_BOUNDARY_PLAN.md`, `CHANGELOG.md`
