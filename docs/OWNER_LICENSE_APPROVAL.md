# Owner License & Public Distribution Approval Record

> **Status:** `APPROVED BY OWNER (2026-12-03)`  
> **Intended Open-Source License:** `Apache-2.0` (Apache License, Version 2.0, January 2004)  
> **Owner Confirmation:** Repository owner (`Elogic360`) authorized Apache-2.0 licensing, pruning the 24+1 restricted/unlicensed directories and Integral Market product-specific assets on the public release branch, DCO 1.1 adoption, and pushing `v3.0.0-rc.1` to `https://github.com/Elogic360/software-factory.git`.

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

- [x] **Approval 1 — Legal Copyright Holder & Apache-2.0 Grant:** Confirmed copyright holder `Elogic360` and `Apache-2.0` licensing for original Software Factory files.
- [x] **Approval 2 — Per-Directory External Skill Migration Strategy (`docs/EXTERNAL_SKILL_MIGRATION_PLAN.md` & `docs/EXTERNAL_SKILL_INVENTORY.md`):** Approved retaining the 12 `Apache-2.0` Anthropic skills and pruning the 24 Anthropic ToS dirs + `doc-coauthoring` from the public release branch.
- [x] **Approval 3 — Integral Market Asset Migration (`docs/INTEGRAL_MARKET_BOUNDARY_PLAN.md`):** Authorized pruning Integral Market product-specific assets from the public Software Factory release branch.
- [x] **Approval 4 — DCO 1.1 & GitHub Publication:** Authorized DCO 1.1 (`git commit -s`), merging the clean `v3.0.0-rc.1` release into `main`, and pushing to `https://github.com/Elogic360/software-factory.git`.
