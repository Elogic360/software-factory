# Changelog

All notable changes to **Software Factory** are documented in this file.
This project follows Semantic Versioning (`MAJOR.MINOR.PATCH`).

## [3.0.0-rc.1] - 2026-12-03

### Added
- **Release Readiness & Compliance (`v3.0.0-rc.1`):**
  - Added `core/license_auditor.py` (exhaustive repo + `.whl`/`.tar.gz` license & isolation scanner catching all 24 Anthropic ToS directories while verifying 12 Apache-2.0 Anthropic skills and 0 GPL/AGPL files).
  - Added Apache-2.0 `core/document_workflow_adapter.py` (stdlib OOXML DOCX/PPTX/XLSX + PDF inspector + optional MIT/BSD backend probing).
  - Added non-destructive `scripts/prepare_public_tree.py` public export staging script verified in an isolated clean-install test.
  - Added `docs/OWNER_LICENSE_APPROVAL.md`, `docs/SUBJECT_FACTOR_ONBOARDING.md`, `docs/FINAL_RELEASE_READINESS_REPORT.md`, and complete `release/v3.0.0-rc.1/` evidence artifacts (`RELEASE_NOTES.md`, `PROPOSED_PR.md`, `SHA256SUMS.txt`, `PACKAGE_MANIFEST.txt`, `DEPENDENCY_LICENSE_MANIFEST.json`, `SECURITY_SCAN_REPORT.json`, `PROVENANCE_SUMMARY.json`).
  - Hardened `core/capability_installer.py` with isolated subprocess health-check execution (explicit permission gate, sanitized env, temp dir cleanup, timeouts, Apache-2.0 license allowlist), added `GoldenProjectRunner.verify_scaffolded_archetype()`, and tagged `RealFactoryEvaluator` vs legacy `EvalHarness` metric classifications explicitly.
  - Added **External Skill Ecosystem** (`core/skill_policy_engine.py`, `core/external_skill_manager.py`, `registries/external_skill_registry.yaml`, `schemas/external_skill_manifest_schema.json`, `schemas/external_skill_lockfile_schema.json`): project-scoped isolated installation (`<product-root>/.software-factory/skills/`), reproducible lockfiles, 7-class × 8-operation policy engine, Local/Git/Registry adapters, `INSTALLED` vs `AUTHORIZED_TO_EXECUTE` separation, sanitized execution, rollback, backward-compatible `factory.py skills` CLI extensions, exhaustive 24+1 directory audit (`docs/EXTERNAL_SKILL_INVENTORY.md`), per-directory migration plan (`docs/EXTERNAL_SKILL_MIGRATION_PLAN.md`), Integral Market 10-step validation (`docs/INTEGRAL_MARKET_SKILL_VALIDATION.md`), and full implementation report (`docs/EXTERNAL_SKILL_IMPLEMENTATION_REPORT.md`).
  - Added **Runtime Security, OS Isolation & End-to-End Validation** (`core/runtime_permissions.py`, `core/execution_isolation.py`, `core/secured_pipeline.py`, `factory.py isolation probe|profiles`): rootless Linux kernel namespace isolation (`bwrap_linux_ns` + `prlimit`, optional `rootless_podman`, fail-closed fallback), 5 permission profiles (`READ_ONLY`, `PROJECT_WRITE`, `NETWORK_RESTRICTED`, `BUILD_EXECUTION`, `FULL_APPROVAL_REQUIRED`), hardened `GitRepositorySkillAdapter` (URL validation, error classification, `resolve_remote_ref`, `GIT_TERMINAL_PROMPT=0`), active negative escape proofs, 2-product runtime isolation, 25-directory restriction regression checks, independent clean-install validation (including packaged `registries/` and `prompts/`), and 7 runtime security reports (`docs/EXECUTION_ISOLATION_ARCHITECTURE.md`, `docs/EXTERNAL_SKILL_RUNTIME_PERMISSIONS.md`, `docs/PRODUCT_ISOLATION_VALIDATION.md`, `docs/REMOTE_SKILL_ACQUISITION_TESTS.md`, `docs/END_TO_END_PRODUCT_VALIDATION.md`, `docs/INDEPENDENT_INSTALLATION_VALIDATION.md`, `docs/RUNTIME_SECURITY_IMPLEMENTATION_REPORT.md`).
  - Expanded automated tests to 137 offline passing checks + 1 opt-in live HTTPS GitHub acquisition check (`tests/test_runtime_isolation_and_permissions.py`, `tests/test_remote_skill_acquisition.py`, `tests/test_end_to_end_secured_workflows.py`) and upgraded `.github/workflows/ci.yml` to audit built wheel/sdist archives.

### Changed
- Decoupled `FACTORY.yaml` from `integral_market_root: ".."` to product-agnostic `workspace_root: "."` and `registered_products_dir: "./projects/registered"`.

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
- **Open-Source Governance, Licensing, AI Provenance & Extension Ecosystem:**
  - Added official Apache License 2.0 (`LICENSE`), `NOTICE`, forensic `THIRD_PARTY_LICENSES.md` (identifying Anthropic source-available exception & NVIDIA/Antigravity dual licenses), `docs/LICENSING.md`, and `docs/DEPENDENCY_LICENSE_POLICY.md`.
  - Added distributed governance (`GOVERNANCE.md`, `MAINTAINERS.md`, `CODEOWNERS`, `SUPPORT.md`, `CITATION.cff`), DCO 1.1 contribution workflow (`CONTRIBUTING.md`), `docs/DECISION_MAKING.md`, `docs/RELEASE_PROCESS.md`, `docs/COMMUNITY_RECOGNITION.md`, and `docs/INTEGRAL_MARKET_BOUNDARY_PLAN.md`.
  - Added machine-readable AI & Human Contribution Provenance Engine (`core/contribution_provenance.py`, `schemas/contribution_provenance_schema.json`, `docs/CONTRIBUTION_PROVENANCE.md`, `docs/AI_CONTRIBUTION_POLICY.md`) and Git-audited historical contribution inventory (`docs/PROJECT_CONTRIBUTION_HISTORY.md`, `provenance/historical_contributions.json`).
  - Added Production-Line & Ecosystem Extension Framework (`core/extension_framework.py`, `schemas/extension_manifest_schema.json`, `docs/PRODUCTION_LINE_DEVELOPMENT.md`) with minimal tested reference extension (`examples/extensions/docs-qa-line/`).
  - Added `provenance` and `extensions` CLI subcommands, upgraded `.github/workflows/ci.yml` (adding governance, provenance, docs QA, DCO, and wheel/sdist build checks), and added security/RFC/production-line/release templates.
- **Open-Source Readiness:** Added `pyproject.toml`, `.github/workflows/ci.yml`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, issue/PR templates, and `docs/OPEN_SOURCE_RELEASE_STRATEGY.md`.

### Fixed
- Fixed broken doubled path (`software-factory/software-factory/mcp/...`) in `.mcp.json`, replacing it with portable relative paths.
- Included `PyJWT` in `pyproject.toml` and GitHub Actions CI so `tests/test_raw_materials.py` executes cleanly in CI.

## [2.0.0] - 2026-09-07
- Baseline Software Factory release with 28-neuron central memory, G0–G15 manufacturing gates, browser/API/database engineering planes, 7 agent platform adapters, and 88 unit tests.
