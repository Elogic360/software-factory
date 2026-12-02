# Open-Source Contribution & Staged Release Strategy

> **Status:** Preparation Phase (Pending Owner License Approval & Private Asset Extraction)  
> **Repository:** `https://github.com/Elogic360/software-factory.git`

---

## 1. Release Maturity Classification

Capabilities are explicitly separated by verified maturity—planned capabilities are never announced as shipped:

| Maturity Tier | Components |
| :--- | :--- |
| **Stable (Verified Core)** | `factory.py` CLI, Capability/MCP/Skill Registries, 28-Neuron Central Memory, Constitution Guard, Browser/API/Database Engineering Planes |
| **Beta (Implemented & Unit/Integration Tested)** | Task Classifier (14 categories), Configurable Quota-Aware Model Router, Provenance Knowledge Graph (multi-product isolation), Tiered Context Pipeline (Tiers 0–4), Resources Registry, Modular Prompt Composer, 13-Role Multi-Agent Orchestrator, Execution Harness & Bounded Loops, Universal Product Intake, Evidence-Based Maturity Assessor (Stage 0–13), 11 Production Lines, 10 Product Profiles, DAG Workflow Orchestrator, Artifact Traceability Manager, Real Evaluator |
| **Experimental (Adapter Contracts Ready)** | Subject Factor Adapter Contract (awaiting live Subject Factor path confirmation), Read-Only `.codegraph`/`graphify-out` Adapters |
| **Planned (Not Yet Implemented)** | Optional external graph DB storage backend for multi-million-node scale, live provider telemetry plugins where official APIs exist |

---

## 2. Staged Open-Source Rollout Plan

- **Phase A — Foundation (`v3.0.0-alpha.1`):** Publish core architecture, discovery/contract docs, task classifier, model router, knowledge graph, and universal lifecycle engines on a reviewed feature branch.
- **Phase B — Developer Experience (`v3.0.0-beta.1`):** Finalize root `LICENSE` (after owner selection), extract Integral Market-specific assets (`intelligence/`, `specs/active/`, `MT5_*`, `IMCharts_*.pine`) into a separate private adapter repo, and add reproducible non-proprietary end-to-end sample products.
- **Phase C — Engineering Capabilities (`v3.0.0-rc.1`):** Full GitHub Actions matrix validation across Linux/macOS and Python 3.11–3.13, verified production-line blueprints, and documented skill/MCP onboarding guides.
- **Phase D — Integration Ecosystem (`v3.0.0`):** Documented provider adapters for external model providers, Git platforms, MCP servers, and agent runtimes (Antigravity, Claude Code, Codex, Cursor, Copilot, Gemini CLI, OpenCode).
- **Phase E — Community Governance (`v3.1.0`):** Public issue triage, RFC process for new production lines/profiles, and automated release changelog verification.
- **Phase F — Release Maturity (`v3.x`):** Semantic versioning guarantees, deprecation policies, signed release artifacts, and reproducible benchmark regression gates.

---

## 3. Pre-Publication Checklist (Mandatory Gates)

1. **Owner License Decision:** No root `LICENSE` exists yet. Confirm desired open-source license (e.g., MIT or Apache-2.0) and verify compatibility with vendored `integrations/ecc` (MIT) and `integrations/notfair`.
2. **Private Asset Separation:** Relocate or gitignore Integral Market-specific assets (`intelligence/`, `architecture/MT5_WORKER_SCALING_AND_CAPACITY_SPECIFICATION.md`, `specs/active/email-system-fixes.spec.md`, `scripts/IMCharts_Alert_Assistant_v1.pine`, and `FACTORY.yaml` `integral_market_root`).
3. **Secret & History Audit:** Confirm zero credentials in tracked files and commit history prior to making any remote public.
