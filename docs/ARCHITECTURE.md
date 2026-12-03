# Software Factory Architecture Guide

This entry point summarizes Software Factory's modular architecture for new contributors and adopters. For complete component specifications, diagrams, and ADRs, see:

- **Target System Architecture:** `architecture/system-architecture.md`
- **Integration Contracts (Subject Factor, Models, MCP, Git/CI):** `architecture/integration-contracts.md`
- **Phase Zero Forensic Discovery Audit:** `architecture/DISCOVERY_REPORT.md`
- **Architecture Decision Records (ADRs):** `architecture/decision-records/`

---

## Core Architectural Layers

1. **Intelligence & Routing (`core/intelligence_engine.py`, `registries/model_routing_registry.yaml`):** 14-category task classification and configurable, quota-group-aware model & reasoning-effort routing.
2. **Memory, Knowledge Graph & External Adapters (`core/knowledge_graph.py`, `core/multi_neuron_memory.py`, `core/subject_factor_adapter.py`):** Typed entity-relationship graph with strict multi-product namespace isolation (`GLOBAL_FACTORY`, `PRODUCTION_LINE`, `PRODUCT:<id>`, `EXECUTION:<id>`) plus decoupled read-only adapters for external graph stores.
3. **Context & Prompt Engineering (`core/context_pipeline.py`, `core/context_optimizer.py`, `core/prompt_engine.py`):** Tier 0–4 budget-enforced context assembly and versioned 9-section prompt composition.
4. **Multi-Agent Orchestration, Harness & Bounded Loops (`core/agent_orchestrator.py`, `core/execution_harness.py`, `core/loop_controller.py`, `core/constitution_guard.py`):** 13 engineering roles with write-scope conflict rejection, risk-tiered human approval gates, secret scanning, and bounded 10-stage execution + 7-stage recovery loops.
5. **Universal Product Lifecycle (`core/product_intake.py`, `core/maturity_assessor.py`, `core/production_lines.py`, `core/workflow_engine.py`, `core/artifact_manager.py`):** 7 intake modes, evidence-based 12-dimension / Stage 0–13 maturity scanner, 11 reusable production lines, 10 composable product profiles, DAG workflow waves, and end-to-end release traceability.
6. **Open-Source Ecosystem Layer (`core/contribution_provenance.py`, `core/extension_framework.py`, `core/real_evaluator.py`):** Machine-readable human & AI contribution provenance, least-privilege extension contracts across 12 extension types, and deterministic self-evaluations.
