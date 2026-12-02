# Universal Software Factory — Target System Architecture

> **Version:** 3.0.0-alpha  
> **Scope:** Product-Agnostic Universal Software Engineering Intelligence Platform  
> **Repository:** `/home/elogic360/Projects/IntegralMarket/software-factory`

---

## 1. Architectural Vision & Core Principles

The Software Factory is designed as a **reusable, product-agnostic, context-efficient, multi-agent software engineering platform** capable of ingesting any software product—from greenfield idea (Stage 0) to legacy modernization (Stage 13)—and guiding it through evidence-based engineering, verification, and delivery.

### Non-Negotiable Architectural Principles
1. **Product Agnosticism:** Core engines contain zero business logic specific to Integral Market or any single application. Integral Market operates as an independent registered product workspace.
2. **Evidence-Based State:** Maturity stages, quality gates, and benchmark scores are computed from real file/test/command evidence—never self-reported claims or simulated constants.
3. **Strict Multi-Product Memory Isolation:** Product-specific knowledge (`PRODUCT:<id>`) is namespace-isolated so agents working on Product A cannot read or contaminate Product B.
4. **Quota-Aware Model Intelligence:** Model availability, reasoning effort (`LOW`, `MEDIUM`, `HIGH`, `EXTRA_HIGH`), and shared provider quota groups (e.g., shared Gemini vs. shared Claude pools) are registry-driven and configurable.
5. **Subject Factor Independence:** External intelligence/graph engines integrate strictly through versioned adapter contracts with graceful degradation and read-only boundary guarantees.
6. **Deterministic Harness & Bounded Loops:** Security checks, destructive command blocking, risk-tiered approval gates, and retry/timeout ceilings are enforced programmatically—never solely by LLM instructions.

---

## 2. Target System Architecture Diagram

```mermaid
flowchart TB
    REQ["User / Product Request"] --> CLASS["Task Classification Engine\n(14 Categories, Risk, Effort)"]
    CLASS --> ROUTE["Model & Quota Routing Engine\n(Configurable Registry + Shared Quota Groups)"]
    CLASS --> PIPE["Tiered Context Assembly Pipeline\n(Tiers 0 -> 4, Budget Enforced)"]

    subgraph IntakeLifecycle["Universal Product Lifecycle Layer"]
        INTAKE["Universal Product Intake\n(7 Modes: Greenfield -> Integration)"]
        MATURE["Evidence-Based Maturity Assessor\n(12 Dimensions, Stages 0 -> 13)"]
        PROFILES["Product Profiles & 11 Production Lines"]
        WF["DAG Workflow Orchestrator\n(Sequential + Parallel Stages)"]
        ART["Artifact & Traceability Manager\n(REQ -> IMPL -> TEST -> VERIFY -> REL)"]
    end

    subgraph MemoryLayer["Memory, Knowledge & External Adapters"]
        KG["Provenance Knowledge Graph\n(26 Entity Types, 15 Relations, Namespaced)"]
        NEURONS["28-Neuron Central Memory\n(Existing Subsystem)"]
        RES["Software Resources & Research Registry\n(Official -> Unverified Trust Tiers)"]
        SFA["Subject Factor Adapter Layer\n(Contract + Read-Only CodeGraph/Graphify)"]
    end

    subgraph AgenticLayer["Agentic, Prompt & Harness Layer"]
        ORCH["13-Role Multi-Agent Orchestrator\n(Write-Scope Isolation + AGY Mode Selector)"]
        PROMPT["Modular Prompt Composer\n(10 Templates, 9 Mandatory Sections)"]
        HARNESS["Execution Harness\n(Risk Tiers, Approval Gates, Audit Log)"]
        LOOP["Bounded Engineering & Recovery Loops\n(Max Retries, Timeouts, Acceptance Criteria)"]
        GATES["Risk-Calibrated Quality Gates & Evals"]
    end

    INTAKE --> MATURE --> PROFILES --> WF
    WF --> ORCH
    PIPE --> KG
    PIPE --> NEURONS
    PIPE --> RES
    PIPE --> SFA
    PIPE --> PROMPT
    ROUTE --> ORCH
    PROMPT --> ORCH
    ORCH --> HARNESS --> LOOP --> GATES --> ART
    ART --> KG
```

---

## 3. Subsystem Responsibility Matrix

| Subsystem | Module / Registry | Primary Ownership | Explicit Non-Ownership |
| :--- | :--- | :--- | :--- |
| **Task Classification** | `core/intelligence_engine.py` | 14-category classification, complexity, risk, scope, effort, verification & execution mode recommendation | Does not call external LLM APIs |
| **Model Routing** | `core/intelligence_engine.py`, `registries/model_routing_registry.yaml` | Configurable model catalog, shared quota-group policy, effort selection, routing audit | Does not fabricate provider quotas/prices or control host CLI quotas |
| **Knowledge Graph** | `core/knowledge_graph.py` | Typed entities/edges, provenance, freshness/conflict/duplicate detection, strict namespace isolation | Does not duplicate full source code; source files remain authoritative |
| **Multi-Neuron Memory** | `core/multi_neuron_memory.py` | Existing 28-neuron ledger & 12 verbs (backward compatible) | Superseded for graph traversal by `KnowledgeGraph` |
| **Subject Factor Layer** | `core/subject_factor_adapter.py` | Contract ABC, version check, graceful fallback, read-only `.codegraph`/`graphify-out` bindings | Never mutates external repos/DBs or assumes Subject Factor internals |
| **Context Assembly** | `core/context_pipeline.py`, `core/context_optimizer.py` | Tier 0–4 staged retrieval & budget-aware context packing | Never preloads full repositories |
| **Resources Registry** | `core/resource_registry.py`, `registries/resources_registry.yaml` | Verified docs, standards, advisories with trust levels and staleness checks | Never treats unverified notes as official docs |
| **Prompt Engineering** | `core/prompt_engine.py`, `prompts/templates/` | Versioned modular templates & 9-section dynamic prompt composition | Never overrides constitutional safety rules |
| **Agent Orchestration** | `core/agent_orchestrator.py`, `registries/agent_roles_registry.yaml` | 13 role contracts, non-overlapping write validation, Antigravity mode selection | Does not bypass harness permissions |
| **Harness & Loops** | `core/execution_harness.py`, `core/loop_controller.py`, `core/constitution_guard.py` | Risk tiers, destructive blocking, human approval gates, bounded execution/recovery loops, JSONL audit | Never auto-approves `CRITICAL` or production deployment actions |
| **Product Intake & Maturity** | `core/product_intake.py`, `core/maturity_assessor.py` | Multi-product registration (7 modes) and real filesystem evidence-based Stage 0–13 assessment | Never trusts unverified stage claims |
| **Production Lines & Profiles** | `core/production_lines.py`, `registries/product_profiles.yaml` | 11 reusable production lines, 10+ composable product profiles, risk-calibrated quality gates | Zero product-specific business rules |
| **Workflow & Artifacts** | `core/workflow_engine.py`, `core/artifact_manager.py` | Sequential/parallel DAG orchestration & traceable artifact lineage (`REQ -> RELEASE`) | Does not execute untrusted shell payloads |
| **Real Evaluation & Metrics** | `core/real_evaluator.py` | Deterministic benchmarks for classifier, router, KG isolation, context packing, maturity scanner | Replaces simulated hardcoded metrics in legacy `eval_harness.py` |

---

## 4. Open-Source vs. Private Product Contribution Boundary

| Layer | Visibility | Included Directories / Files |
| :--- | :--- | :--- |
| **Open-Source Core** | Public-ready | `factory.py`, `core/`, `mcp/`, `adapters/`, `prompts/templates/`, `registries/` (generic entries), `architecture/`, `docs/`, `tests/`, `.github/` |
| **Public Production Lines & Profiles** | Public-ready | `registries/product_profiles.yaml`, `domains/`, `projects/golden/` |
| **Community Extensions** | Optional public | Reusable skills in `skills/`, generic MCP wrappers |
| **Private Product Workspaces** | Private / Gitignored | `products/<private-product>/`, product-specific memory namespaces, `.env` files, private credentials |
| **Integral Market-Specific Assets** | Separate / Private | `intelligence/` (Integral Market SEO/JSON-LD), `specs/active/email-system-fixes.spec.md`, `architecture/MT5_WORKER_SCALING_AND_CAPACITY_SPECIFICATION.md`, `scripts/IMCharts_Alert_Assistant_v1.pine` (documented for clean extraction prior to public release) |
