# Owner License & Public Distribution Approval Record

> **Status:** `PENDING OWNER LEGAL CONFIRMATION`  
> **Intended Open-Source License:** `Apache-2.0` (Apache License, Version 2.0, January 2004)  
> **Important Legal Notice:** This document is a technical preparation record. **The Apache-2.0 license grant is NOT represented as legally executed for public distribution until the repository owner confirms items 1–6 below.**

---

## 1. Copyright Holder & Legal Entity Confirmation

| Field | Currently Recorded Value (From Git Metadata) | Action Required From Owner |
| :--- | :--- | :--- |
| **Git Author Identity (All 43 Commits)** | `elogic360 <elogic360edmund@gmail.com>` | Confirm authority to license all original code |
| **GitHub Organization / Account** | `https://github.com/Elogic360/software-factory.git` | Confirm repository visibility change intent |
| **Legal Copyright Holder Name** | `Elogic360` *(placeholder from repo owner handle)* | Confirm exact legal entity or individual name (`<OWNER_LEGAL_NAME_CONFIRMATION_REQUIRED>`) for `LICENSE` Appendix & `NOTICE` |

---

## 2. Scope Covered by Proposed `Apache-2.0` License

Applies **exclusively** to original Software Factory code, schemas, registries, prompts, documentation, examples, and tests authored by the repository owner and future DCO-signed contributors (`factory.py`, `core/`, `mcp/`, `adapters/`, `schemas/`, `registries/`, `prompts/`, `examples/extensions/`, `architecture/` excluding Integral Market docs, `docs/`, `tests/`, `.github/`).

---

## 3. Explicit Ownership & Third-Party Exceptions (NOT Licensed Under Apache-2.0)

1. **24 Anthropic Terms-of-Service / Source-Available Skill Directories (`BLOCKER`):**
   - `integrations/anthropic-skills/skills/{docx,pdf,pptx,xlsx}` (4)
   - `integrations/antigravity-skills/**/skills/{docx-official,pdf-official,pptx-official,xlsx-official}` (20 mirrored copies across 5 directories)
   - Plus `integrations/anthropic-skills/skills/doc-coauthoring` (missing individual `LICENSE.txt`).
   - **Disposition:** Must be removed from the public repository (or excluded via `scripts/prepare_public_tree.py`) prior to public launch. Replaced in core by Apache-2.0 `core/document_workflow_adapter.py`.
2. **12 Compatible Anthropic Apache-2.0 Skills (`integrations/anthropic-skills/skills/*`):**
   - Retain Anthropic's original `Apache-2.0` `LICENSE.txt` and `THIRD_PARTY_NOTICES.md`.
3. **Dual-Licensed Third-Party Skills (`skills/nvidia/` & `integrations/antigravity-skills/`):**
   - `skills/nvidia/`: `Apache-2.0` (code) + `CC-BY-4.0` (prose), Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES.
   - `integrations/antigravity-skills/`: `MIT` (code) + `CC-BY-4.0` (content), Copyright (c) 2026 Antigravity User (after removing the 20 mirrored `*-official` Anthropic ToS dirs).
4. **MIT / Apache-2.0 Vendored Skill Packs (`integrations/ecc`, `openskills`, `claude-skills-*`, `goose-skills`, `mercury-skills`, `notfair`, `prompt-guide`, `ui-ux-pro-max`):**
   - Retain upstream copyright & license notices verbatim (see `THIRD_PARTY_LICENSES.md`).
5. **Integral Market Product-Specific Assets (`BLOCKER`):**
   - `intelligence/`, `architecture/MT5_WORKER_SCALING_AND_CAPACITY_SPECIFICATION.md`, `specs/active/email-system-fixes.spec.md`, `scripts/IMCharts_Alert_Assistant_v1.pine`, `dossiers/imcharts_*.md`, `memory/decisions/ADR-010-*.md`, `skills/im-*`, `skills/mt5-*`.
   - **Disposition:** Explicitly excluded from the Apache-2.0 license grant; migrate per `docs/INTEGRAL_MARKET_BOUNDARY_PLAN.md` before public release.

---

## 4. Owner Sign-Off Checklist

- [ ] **Approval 1 — Legal Copyright Holder & Apache-2.0 Grant:** Confirm exact legal copyright holder name for `LICENSE` and `NOTICE`, and confirm legal authority to license all original Software Factory files under `Apache-2.0`.
- [ ] **Approval 2 — Per-Directory External Skill Migration Strategy (`docs/EXTERNAL_SKILL_MIGRATION_PLAN.md` & `docs/EXTERNAL_SKILL_INVENTORY.md`):** Approve the prioritized per-directory strategy rather than blanket deletion:
  1. Retain & preserve attribution for the 12 verified `Apache-2.0` Anthropic skills (installable per-product via `ExternalSkillManager`).
  2. Hold `integrations/anthropic-skills/skills/doc-coauthoring` (`UNKNOWN` license) pending upstream legal confirmation.
  3. Replace the 24 Anthropic ToS-restricted document skill directories (`4` in `anthropic-skills` + `20` mirrored copies in `antigravity-skills`) with Apache-2.0 `core/document_workflow_adapter.py` + optional MIT/BSD tools, and authorize pruning those 24 non-redistributable directories prior to public release.
  4. Migrate permitted non-redistributable / product-specific skills into isolated project-scoped `.software-factory/skills/` installations.
- [ ] **Approval 3 — Integral Market Asset Migration (`docs/INTEGRAL_MARKET_BOUNDARY_PLAN.md`):** Authorize relocating/pruning Integral Market product-specific assets prior to public release.
- [ ] **Approval 4 — DCO 1.1 & GitHub Publication:** Authorize adoption of DCO 1.1 (`git commit -s`), pushing the release branch to `https://github.com/Elogic360/software-factory.git`, opening a PR into `main`, and any future visibility change.
