# Third-Party Licenses & Ownership Exception Audit

> **Audit Date:** 2026-12-03  
> **Project License (Original Core):** `Apache-2.0` (proposed; effective upon repository owner sign-off — see `docs/OWNER_LICENSE_APPROVAL.md`)  
> **Audit Method:** Exhaustive programmatic inspection via `core/license_auditor.py` of all `LICENSE*`, `NOTICE*`, `THIRD_PARTY_NOTICES.md`, `package.json`, `pyproject.toml`, and `SKILL.md` SPDX headers across the entire repository.

---

## 1. Python Runtime & Development Dependencies

| Package | Version Constraint | Verified License | Apache-2.0 Compatible | Usage |
| :--- | :--- | :--- | :--- | :--- |
| `PyYAML` | `>=6.0` | `MIT` | Yes | YAML registry & profile loading |
| `PyJWT` | `>=2.8.0` | `MIT` | Yes | JWT verification in `raw_materials/auth/` & tests |
| `pytest` (dev only) | `>=8.0` | `MIT` | Yes | Automated test runner |

Optional Open-Source Document Backends (NOT bundled; user-installed via `core/document_workflow_adapter.py`):
- `python-docx` (`MIT`), `pypdf` (`BSD-3-Clause`), `python-pptx` (`MIT`), `openpyxl` (`MIT`).

---

## 2. Vendored Third-Party Directories (`integrations/` & `skills/nvidia/`)

Every vendored directory retains its original copyright and license files; none is silently relicensed under Apache-2.0. **Zero GPL/AGPL files were found.**

| Path | Upstream Component | Verified License | Copyright Holder (As Found in Files) | Apache-2.0 Status |
| :--- | :--- | :--- | :--- | :--- |
| `integrations/openskills/` | `openskills@1.5.0` | `Apache-2.0` | Copyright 2025 OpenSkills Contributors | Compatible |
| `integrations/ecc/` | `ecc-universal@2.0.0` | `MIT` | Copyright (c) 2026 Affaan Mustafa | Compatible |
| `integrations/claude-skills-jeffallan/` | `claude-skills-jeffallan` | `MIT` | Copyright (c) 2025 (author not named in file) | Compatible (preserve LICENSE) |
| `integrations/claude-skills-secondsky/` | `claude-skills@3.2.3` | `MIT` | Copyright (c) 2025 Claude Skills Maintainers | Compatible |
| `integrations/goose-skills/` | `goose-skills@1.0.1` | `MIT` (`package.json`) | Athina AI | Compatible (preserve upstream MIT notice) |
| `integrations/mercury-skills/` | `mercury-skills` | `MIT` | Copyright (c) 2025 Cosmic Stack Labs | Compatible |
| `integrations/notfair/` | `notfair` | `MIT` | Copyright (c) 2026 Toprank Contributors | Compatible |
| `integrations/prompt-guide/` | `DAIR.AI` / `nextra-docs-template` | `MIT` | Copyright (c) 2022 DAIR.AI / Shu Ding | Compatible |
| `integrations/ui-ux-pro-max/` | `ui-ux-pro-max` | `MIT` | Copyright (c) 2024 Next Level Builder | Compatible |
| `skills/nvidia/` | NVIDIA Agent Skills (201 skills) | `CC-BY-4.0 AND Apache-2.0` | Copyright (c) 2026, NVIDIA CORPORATION & AFFILIATES | **Dual-Licensed:** Code is Apache-2.0; prose is CC-BY-4.0 (attribution required) |
| `integrations/anthropic-skills/` *(12 skills only)* | `algorithmic-art`, `brand-guidelines`, `canvas-design`, `claude-api`, `frontend-design`, `internal-comms`, `mcp-builder`, `skill-creator`, `slack-gif-creator`, `theme-factory`, `web-artifacts-builder`, `webapp-testing` | `Apache-2.0` (verified individual `LICENSE.txt`) | Anthropic, PBC | **Compatible** (preserve individual `LICENSE.txt` and `THIRD_PARTY_NOTICES.md`) |
| `integrations/anthropic-skills/` *(4 skills + 1 unlicensed)* | `docx`, `pdf`, `pptx`, `xlsx` + `doc-coauthoring` | **Anthropic Consumer/Commercial ToS (Source-Available, NOT OSS)** / missing individual license | © 2025 Anthropic, PBC. All rights reserved. | **BLOCKED — Must exclude/remove before public release (Exception 1)** |
| `integrations/antigravity-skills/` *(core)* | `antigravity-awesome-skills@12.7.0` | `MIT` (code) + `CC-BY-4.0` (content) | Copyright (c) 2026 Antigravity User | **Dual-Licensed** — EXCEPT 20 mirrored `*-official` Anthropic ToS subdirectories (see Exception 1!) |

---

## 3. Ownership & Licensing Exception Report (PUBLIC RELEASE BLOCKERS)

The following items **MUST NOT** be distributed in a public Apache-2.0 repository and are automatically excluded by `scripts/prepare_public_tree.py` and flagged by `core/license_auditor.py`:

### Exception 1 — 24 Anthropic Terms-of-Service / Source-Available Skill Directories + 1 Unlicensed Skill (`BLOCKER`)
- **Verified License Text:** `© 2025 Anthropic, PBC. All rights reserved.` governed by Anthropic Consumer/Commercial Terms of Service (NOT an OSI-approved open-source license).
- **Exact Affected Paths (24 restricted + 1 missing individual license):**
  1. `integrations/anthropic-skills/skills/{docx,pdf,pptx,xlsx}` (4)
  2. `integrations/antigravity-skills/skills/{docx-official,pdf-official,pptx-official,xlsx-official}` (4)
  3. `integrations/antigravity-skills/plugins/antigravity-awesome-skills/skills/{docx-official,pdf-official,pptx-official,xlsx-official}` (4)
  4. `integrations/antigravity-skills/plugins/antigravity-awesome-skills-claude/skills/{docx-official,pdf-official,pptx-official,xlsx-official}` (4)
  5. `integrations/antigravity-skills/plugins/antigravity-bundle-aas-documents-presentations/skills/{docx-official,pdf-official,pptx-official,xlsx-official}` (4)
  6. `integrations/antigravity-skills/plugins/antigravity-bundle-documents-presentations/skills/{docx-official,pdf-official,pptx-official,xlsx-official}` (4)
  7. `integrations/anthropic-skills/skills/doc-coauthoring` (no individual `LICENSE.txt` verified)
- **Replacement Provided:** `core/document_workflow_adapter.py` provides legitimate Apache-2.0 stdlib + optional MIT/BSD (`python-docx`, `pypdf`, `python-pptx`, `openpyxl`) document workflows.
- **Note on Built Python Package:** `uv build` wheel and sdist ALREADY exclude all of `integrations/` (0 restricted files in package archives).

### Exception 2 — Integral Market Product-Specific Assets (`BLOCKER`)
- Full asset-by-asset classification and migration mapping in `docs/INTEGRAL_MARKET_BOUNDARY_PLAN.md`.
- **Note on Built Python Package:** `uv build` wheel and sdist ALREADY exclude all Integral Market assets (verified by `LicenseAuditor.audit_archive()`).

### Exception 3 — Owner Legal Sign-Off on Apache-2.0 (`OWNER APPROVAL`)
- Formal approval checklist recorded in `docs/OWNER_LICENSE_APPROVAL.md`.
