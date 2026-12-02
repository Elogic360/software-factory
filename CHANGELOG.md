# Changelog

All notable changes to **Software Factory** are documented in this file.
This project follows Semantic Versioning (`MAJOR.MINOR.PATCH`).

## [3.0.0-alpha.1] - 2026-12-03

### Added
- **Phase Zero Discovery & Target Architecture:** Added `architecture/DISCOVERY_REPORT.md`, `architecture/system-architecture.md`, `architecture/integration-contracts.md`, and `architecture/decision-records/ADR-011-universal-intelligence-factory.md`.
- **Intelligence & Quota-Aware Model Routing (`core/intelligence_engine.py`, `registries/model_routing_registry.yaml`):** 14-category / 10-dimension task classifier and configurable model router with shared Gemini/Claude quota-group awareness and reasoning effort clamping.
- **Provenance Knowledge Graph (`core/knowledge_graph.py`):** 26 entity types, 15 relationship types, provenance, content-hash deduplication, conflict/staleness detection, BFS traversal, and strict multi-product namespace isolation (`GLOBAL_FACTORY`, `PRODUCTION_LINE`, `PRODUCT:<id>`, `EXECUTION:<id>`).
- **Subject Factor Integration Layer (`core/subject_factor_adapter.py`):** Versioned `SubjectFactorContract`, graceful unavailable fallback, and verified read-only adapters for `.codegraph/codegraph.db` and `graphify-out/`.
- **Tiered Context Assembly Pipeline (`core/context_pipeline.py`):** 10-stage context pipeline enforcing Tiers 0–4 and heuristic token budgets without full-repository preloading.
- **Software Resources Registry (`core/resource_registry.py`, `registries/resources_registry.yaml`):** Trust-tiered (`OFFICIAL` -> `UNVERIFIED_RESEARCH`) technical resource catalog.
- **Modular Prompt Engineering (`core/prompt_engine.py`, `prompts/templates/catalog.yaml`):** 10 versioned templates, 9-section dynamic task prompt composition, and instruction conflict detection.
- **13-Role Multi-Agent Orchestrator (`core/agent_orchestrator.py`, `registries/agent_roles_registry.yaml`):** Role contracts, write-scope overlap validation, and Antigravity execution mode selection.
- **Execution Harness & Bounded Loop Controller (`core/execution_harness.py`, `core/loop_controller.py`):** Risk tiers (`LOW`–`CRITICAL`), mandatory human approval gates, secret scanning, JSONL audit logs, primary 10-stage engineering loop, and 7-stage failure recovery loop.
- **Universal Product Lifecycle Platform:** Added `core/product_intake.py` (7 intake modes), `core/maturity_assessor.py` (evidence-based 12-dimension / Stage 0–13 scanner), `core/production_lines.py` (11 reusable production lines, 10 composable profiles in `registries/product_profiles.yaml`, risk-calibrated quality gates), `core/artifact_manager.py` (versioned release traceability), and `core/workflow_engine.py` (sequential/parallel DAG orchestrator).
- **Real Executable Evaluator (`core/real_evaluator.py`):** Deterministic non-fabricated benchmarks for task classification, model routing, multi-product KG isolation, context efficiency, and self-engineering audit.
- **Universal CLI Subcommands (`core/universal_cli.py`, `factory.py`):** Added `classify`, `route-model`, `kg`, `context-pack`, `intake`, `assess`, `lines`, `artifacts`, `harness`, and `self-eval`.
- **Open-Source Readiness:** Added `pyproject.toml`, `.github/workflows/ci.yml`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, issue/PR templates, and `docs/OPEN_SOURCE_RELEASE_STRATEGY.md`.

### Fixed
- Fixed broken doubled path (`software-factory/software-factory/mcp/...`) in `.mcp.json`, replacing it with portable relative paths.
- Included `PyJWT` in `pyproject.toml` and GitHub Actions CI so `tests/test_raw_materials.py` executes cleanly in CI.

## [2.0.0] - 2026-09-07
- Baseline Software Factory release with 28-neuron central memory, G0–G15 manufacturing gates, browser/API/database engineering planes, 7 agent platform adapters, and 88 unit tests.
