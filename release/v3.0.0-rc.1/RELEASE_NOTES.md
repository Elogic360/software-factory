# Software Factory `v3.0.0-rc.1` — Release Candidate Notes

> **Status:** Release Candidate Prepared (`ENGINEERING COMPLETE, OWNER APPROVAL REQUIRED`)  
> **Release Branch:** `release/v3.0.0-rc.1` (from `feature/universal-intelligence-factory`)  
> **Intended License:** `Apache-2.0` (pending owner legal sign-off in `docs/OWNER_LICENSE_APPROVAL.md`)  
> **Compatibility:** Python `>=3.11`, zero mandatory external databases or paid model access required for core operation.

---

## Highlights in `v3.0.0-rc.1`

### 1. Universal Intelligence & Context-Efficient Engineering
- **14-Category Task Classifier & Quota-Aware Model Router** (`core/intelligence_engine.py`, `registries/model_routing_registry.yaml`) supporting configurable model catalogs, shared Gemini/Claude quota groups, effort clamping, and cross-provider independent review.
- **Provenance Knowledge Graph with Hard Multi-Product Isolation** (`core/knowledge_graph.py`) supporting 26 entity types, 15 edge types, deduplication, conflict/staleness detection, secret rejection, and `NamespaceIsolationError` isolation across `GLOBAL_FACTORY`, `PRODUCTION_LINE`, `PRODUCT:<id>`, and `EXECUTION:<id>`.
- **Tiered Context Assembly (Tiers 0–4)** (`core/context_pipeline.py`) and **Modular Prompt Composer** (`core/prompt_engine.py`, 10 templates, 9 sections).
- **13-Role Agent Orchestrator** (`core/agent_orchestrator.py`), **Execution Harness** (`core/execution_harness.py`), and **Bounded 10-Stage / 7-Stage Recovery Loops** (`core/loop_controller.py`).

### 2. Universal Product Lifecycle Platform
- **Universal Product Intake** (`core/product_intake.py`, 7 intake modes) & **Evidence-Based Maturity Assessor** (`core/maturity_assessor.py`, 12 dimensions, Stages 0–13).
- **11 Reusable Production Lines**, **10 Composable Product Profiles**, **Risk-Calibrated Lifecycle Gates** (`core/production_lines.py`), **DAG Workflow Orchestrator** (`core/workflow_engine.py`), and **Artifact Traceability Manager** (`core/artifact_manager.py`).
- **Apache-2.0 Open-Source Document Workflow Adapter** (`core/document_workflow_adapter.py`) replacing restricted document skills for DOCX, PDF, PPTX, and XLSX workflows.
- **Hardened Isolated Subprocess Health-Check Runner** (`core/capability_installer.py`) and **Real Filesystem Golden Archetype Verifier** (`core/golden_projects.py`).

### 3. Open-Source Governance, AI Provenance & Extension Ecosystem
- **AI & Human Contribution Provenance Engine** (`core/contribution_provenance.py`, `schemas/contribution_provenance_schema.json` v1.0.0) with DCO 1.1 sign-off validation, risk-based human review enforcement, privacy/secret rejection, and Git-audited historical manifest (`provenance/historical_contributions.json`).
- **12-Contract Least-Privilege Extension Framework** (`core/extension_framework.py`, `schemas/extension_manifest_schema.json`) with working reference extension (`examples/extensions/docs-qa-line/`).
- **Automated License & Distribution Archive Auditor** (`core/license_auditor.py`) and **Non-Destructive Public Export Staging Tool** (`scripts/prepare_public_tree.py`).
- Full community governance (`GOVERNANCE.md`, `MAINTAINERS.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `SUPPORT.md`, `CODEOWNERS`, `CITATION.cff`, `LICENSE`, `NOTICE`, `THIRD_PARTY_LICENSES.md`, `.github/workflows/ci.yml`).

---

## Migration Notes from `v2.0.0`
- All 45 legacy CLI commands and 88 legacy unit tests remain backward-compatible.
- `FACTORY.yaml` replaced `integral_market_root: ".."` with product-agnostic `workspace_root: "."` and `registered_products_dir: "./projects/registered"`.
- `.mcp.json` replaced hardcoded machine paths with portable relative paths (`mcp/*.py`).
- Legacy `core/eval_harness.py` is explicitly tagged `SIMULATED_LEGACY`; use `core/real_evaluator.py` (`software-factory self-eval`) for real executable evaluations.
- Legacy `CapabilityInstaller` no longer permits `GPL-3.0` under the Apache-2.0 dependency policy; isolated subprocess health-check execution requires explicit `allow_execution=True`.

---

## Remaining Owner Actions Before Public Launch
See `docs/OWNER_LICENSE_APPROVAL.md` and `docs/FINAL_RELEASE_READINESS_REPORT.md` for the exact pre-publication sign-off checklist (Apache-2.0 legal entity confirmation, removal of 24+1 Anthropic ToS directories, Integral Market asset extraction, and GitHub push/visibility authorization).
