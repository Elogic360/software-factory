# Phase Zero — Complete Existing-System Discovery Report

> **Classification:** Evidence-Based Architectural Discovery  
> **Audit Date:** 2026-12-03  
> **Primary Workspace:** `/home/elogic360/Projects/IntegralMarket`  
> **Software Factory Repository:** `/home/elogic360/Projects/IntegralMarket/software-factory`  
> **Execution Environment:** Fedora Linux · Antigravity CLI `1.5.22` (`agy`)

---

## 1. Main Repository Discovery (`/home/elogic360/Projects/IntegralMarket`)

| Attribute | Verified Evidence |
| :--- | :--- |
| **Git Remote** | `origin` -> `https://github.com/Elogic360/integralMarket.git` |
| **Current Branch** | `master` (uncommitted local modifications present; strictly preserved untouched) |
| **Nested Git Repositories** | `software-factory/.git`, `bulwark-webmail/.git`, `im-whatsapp/openwa/.git`, `mt5docker/.git` |
| **Primary Product Architecture** | React 19 + TypeScript + Vite 7 SPA (`app/`) + 5 Python 3.12 FastAPI microservices (`integral-market-backend` `:8000`, `integral-expert-backend` `:8002`, `integral-market-intelligence` `:8003`, `integral-sensei-backend` `:8010`, `integral-mail-backend` `:8011`) + MT5/MT4 execution gateways + PostgreSQL 16/18 (TimescaleDB + pgvector) + Redis 7 + MongoDB 7 + Cloudflare Pages/R2 + Stalwart Mail |
| **Root Reference Documentation** | `SOFTWARE_PROJECT_STRUCTURE.md` (1,579 lines), `AGENTS.md` (235 lines, symlinked by `AGENT.md`), `GEMINI.md`, `CLAUDE.md`, `GOVERNANCE.md`, `architecture-manifest.json` |
| **Local Environment Defect Observed** | `/home/elogic360/Projects/IntegralMarket/.venv/bin/pytest` has a broken shebang pointing to an old path (`/home/elogic360/Desktop/little QUANTUM/Integral Market/.venv/bin/python3`). Not modified without approval. |

---

## 2. Independent Subject Factor Audit

### 2.1 Discovery Methodology
To satisfy the mandatory investigation requirement without assuming responsibilities or fabricating interfaces, the following exhaustive searches were executed:
1. Directory and filename search across `/home/elogic360/Projects/IntegralMarket` (depth 4) and `/home/elogic360/Projects` (depth 3) for `*subject*` and `*factor*`.
2. Full-text `rg -i "subject[-_ ]?factor"` across `/home/elogic360/Projects/IntegralMarket`.
3. Git commit history grep (`git log --all --grep="subject"`) in both `IntegralMarket` and `software-factory`.
4. Direct inspection of all intelligence, memory, context, graph, and agent directories across `IntegralMarket` and sibling directories under `/home/elogic360/Projects/`.

### 2.2 Evidence-Based Finding
**Status: NOT FOUND IN REPOSITORY**

No directory, package, Git repository, microservice, or module named **Subject Factor** (`subject-factor`, `subject_factor`, or `SubjectFactor`) exists anywhere inside `/home/elogic360/Projects/IntegralMarket` or `/home/elogic360/Projects`.

### 2.3 Inventory of Existing Independent Intelligence, Memory & Graph Subsystems Found
Rather than assuming any of these is Subject Factor—or merging/relocating/replacing them—each existing independent subsystem is documented with its verified ownership boundary:

| Subsystem Path | Type & Stack | Verified Responsibility | Ownership Boundary |
| :--- | :--- | :--- | :--- |
| `.codegraph/` | SQLite AST DB (`codegraph.db`, 30.4 MB) | Pre-indexed AST code graph (symbols, callers, callees, impact) | Read-only external tool state; never mutated directly by Factory |
| `graphify-out/` | JSON AST/semantic extraction cache (~28 MB) | Cached Graphify code extraction artifacts | External indexing cache; read-only inspection only |
| `integral-sensei-backend/` | FastAPI `:8010` + pgvector + Redis + stdio MCP (`mcp/server.py`) | Product-facing Sensei AI Trading Copilot (trading personas, RAG, calculators) | Integral Market product microservice; NOT engineering factory memory |
| `integral-market-intelligence/` | FastAPI `:8003` + Celery + MongoDB/PG | Financial Market Intelligence (IMI, sentiment, fundamentals, economic calendar) | Integral Market product microservice; NOT engineering intelligence |
| `context-engine/` | 2 Markdown files (`README.md`, `pipelines.md`, 590 B) | Early conceptual notes referencing Graphify and `.specify/` | Root repo documentation stub |
| `.specify/` | Spec Kit config + `memory/constitution.md` + templates | Feature specification templates and workflow registry | Root repo SDD configuration |
| `.mimocode/` | Plans & distillation reports | Active refactoring plans and distillation reports | Root repo refactoring notes |
| `software-factory/intelligence/` | TypeScript (`authority-tracker.ts`, `content-planner.ts`, `entities/integral-market.jsonld`) | Integral Market-specific SEO/content/entity JSON-LD generator | Product-specific marketing code currently co-located inside `software-factory/` (flagged for clean separation) |
| `~/Projects/agents-office/` | Independent Node.js repo (`brain/`, `graph-build.mjs`, `learn.mjs`) | Separate sibling project outside `IntegralMarket` | External sibling repository; untouched |

### 2.4 Architectural Decision for Subject Factor Integration
1. **Do NOT invent or mock** a fake Subject Factor service.
2. **Do NOT modify, relocate, or merge** `integral-sensei-backend`, `integral-market-intelligence`, `.codegraph`, or `graphify-out`.
3. **Implement a clean, decoupled `SubjectFactorAdapter` integration contract** (`core/subject_factor_adapter.py`) with capability negotiation, version checks, graceful degradation when unbound, and read-only adapters for verified local graph stores (`.codegraph/` and `graphify-out/`).
4. **Approval Gate:** Request explicit user confirmation of Subject Factor's exact path or remote repository before binding any live adapter.

---

## 3. Existing Software Factory Audit (`/home/elogic360/Projects/IntegralMarket/software-factory`)

### 3.1 Repository & Baseline Status
- **Git Remote:** `origin` -> `https://github.com/Elogic360/software-factory.git`
- **Branch at Discovery:** `main` (clean working tree at commit `c475fc64`), plus 3 historical feature branches (`feat/ecc-integration-and-capability-expansion`, `feat/universal-capability-factory`, `feat/verified-capability-stack-and-product-lifecycle`).
- **Existing Code Footprint:** 8,726 lines across `factory.py` (1,412 lines, 45 subcommands), 38 modules in `core/`, 4 servers in `mcp/`, 8 servers in `custom-mcp/`, 7 platform adapters in `adapters/`, 3 scripts in `context-engine/`, 71 curated skills in `skills/`, 8 golden archetypes in `projects/golden/`.
- **Baseline Verification:** `uv run --with pytest --with pyyaml --with pyjwt pytest -v` -> **88/88 tests passing**; `factory.py doctor` -> **14/14 checks passing**.

### 3.2 Verified Strengths vs. Architectural Gaps & Defects

| Area | Existing Status | Concrete Findings / Gaps |
| :--- | :--- | :--- |
| **CLI & Capability Registry** | `IMPLEMENTED` | 45 subcommands in `factory.py`, 5 YAML registries, JSON schema validator. |
| **Multi-Neuron Memory** | `IMPLEMENTED` | 28 neurons, 12 verbs, secret regex filter, per-project JSON files (`core/multi_neuron_memory.py`). Lacks typed Knowledge Graph entities/edges, conflict/staleness detection, and hard cross-product isolation policies. |
| **Token/Context Optimizer** | `PARTIALLY IMPLEMENTED` | Heuristic compression & budget packing (`core/context_optimizer.py`). Lacks structured Tier 0–4 context assembly pipeline integrating classification, KG retrieval, rules, skills, and source references. |
| **Task Classification & Model Routing** | `NOT IMPLEMENTED` | No 14-category task classifier, no configurable model registry (Gemini 4 Neon/Carbon/Hydrogen, Orchestrator, Claude Opus/Sonnet 5.5), no shared-quota-group awareness, no reasoning effort policy. |
| **Prompt Engineering Infrastructure** | `PARTIALLY IMPLEMENTED` | Only 1 static file (`prompts/ORCHESTRATOR.md`). No versioned modular templates or dynamic 9-section prompt composer. |
| **Role-Based Multi-Agent Orchestration** | `PARTIALLY IMPLEMENTED` | `ROLES.md` is a 928-byte summary; `agent_control_plane.py` covers platform negotiation & checkpoints, but lacks 13 formal role contracts, write-isolation validation, and Antigravity mode selection. |
| **Harness & Bounded Loop Engineering** | `PARTIALLY IMPLEMENTED` | `constitution_guard.py` handles destructive commands & TDD gate, but lacks risk tiers (`LOW/MEDIUM/HIGH/CRITICAL`), approval gates, audit logging, and deterministic primary + failure-recovery loops with bounded retries/timeouts. |
| **Evaluation Harness** | `BROKEN / MOCKED` | `core/eval_harness.py` hardcodes `success = True` and `tokens = 1450 + (i * 120)`. Must be superseded by real executable benchmarks. |
| **Universal Product Intake & Maturity** | `NOT IMPLEMENTED` | `factory.py init` only scaffolds `.factory/`. No multi-mode intake (`GREENFIELD`..`INTEGRATION`), no evidence-based 12-dimension / Stage 0–13 repository maturity scanner. |
| **Universal Production Lines & DAG Workflows** | `PARTIALLY IMPLEMENTED` | `manufacturing_line.py` has G0–G15 gates and flat work orders, but lacks 11 modular production lines, reusable product profiles, versioned artifact traceability (`REQUIREMENT -> RELEASE`), and sequential/parallel DAG orchestration. |
| **MCP Configuration Defect** | `BROKEN` | `software-factory/.mcp.json` contains doubled path `software-factory/software-factory/mcp/memory_server.py`. |
| **Open-Source Readiness** | `PARTIALLY IMPLEMENTED` | Missing `pyproject.toml`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`, `LICENSE` (requires owner approval), `.github/workflows/` (CI lived in `ci/factory-ci.yml`, not `.github/workflows/`), and issue/PR templates. `ci/factory-ci.yml` omitted `pyjwt` required by `test_raw_materials.py`. `FACTORY.yaml` hardcodes `integral_market_root: ".."`. |

---

## 4. Antigravity Environment & Customization Audit

| Scope | Location | Verified State |
| :--- | :--- | :--- |
| **CLI Runtime** | `/home/elogic360/.local/bin/agy` | Version `1.5.22` |
| **Global Config** | `~/.gemini/config/config.json` | Sandbox enabled; V2 permission grants migrated (untouched) |
| **Global MCP Config** | `~/.gemini/config/mcp_config.json` | 4 servers configured: `brevo`, `brevo-docs`, `metaeditor`, `terminal` (untouched; credentials redacted) |
| **Global Plugins** | `~/.gemini/config/plugins/` | 9 plugins installed (`android-cli-plugin`, `chrome-devtools-plugin`, `data-agent-kit-plugin`, `firebase`, `gemini-api`, `google-antigravity-sdk`, `google_maps_platform`, `modern-web-guidance-plugin`, `science`) |
| **Global Skills** | `~/.agents/skills/` | 16 skills installed |
| **CLI Settings** | `~/.gemini/antigravity-cli/settings.json` | Trusted workspaces configured including `/home/elogic360/Projects/IntegralMarket` |
| **Workspace Rules** | `IntegralMarket/AGENTS.md`, `GEMINI.md`, `.agents/rules/software-factory.md` | Active hierarchical discovery |
| **Workspace Skills** | `IntegralMarket/.agents/skills/` | 339 skills discovered |
| **Workspace MCP** | `IntegralMarket/.mcp.json` (20 servers), `IntegralMarket/.gemini/settings.json` (8 servers) | **Defect found:** `IntegralMarket/.gemini/settings.json` references stale path `/home/elogic360/Desktop/little QUANTUM/IntegralMarket/software-factory/mcp/*.py`. Flagged in Approval-Required Changes (not modified silently). |

---

## 5. Existing System Topology

```mermaid
flowchart TD
    subgraph ParentRepo["IntegralMarket (master, uncommitted user work preserved)"]
        APP["app/ (React 19 SPA)"]
        BE["5 FastAPI Backends + MT5 Gateways"]
        CG[".codegraph/ (SQLite AST, 30.4 MB)"]
        GF["graphify-out/ (AST JSON Cache, 28 MB)"]
        RULES["AGENTS.md / GEMINI.md / .agents/ (339 skills)"]
    end

    subgraph SFRepo["software-factory (independent git repo, main)"]
        CLI["factory.py (45 commands)"]
        CORE["core/ (38 Python modules)"]
        MEM["memory/ (28 Neurons, JSON)"]
        MCP["mcp/ & custom-mcp/"]
        INT["intelligence/ (IM-specific SEO TS)"]
        TESTS["tests/ (88 passing tests)"]
    end

    subgraph GlobalAGY["Global Antigravity (~/.gemini)"]
        GCONF["config.json + mcp_config.json"]
        GPLUG["9 Plugins + 16 ~/.agents/skills"]
    end

    RULES -.-> CLI
    CLI --> CORE
    CORE --> MEM
    GlobalAGY -.-> ParentRepo
```
