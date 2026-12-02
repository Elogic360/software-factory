# Third-Party Licenses & Ownership Exception Audit

> **Audit Date:** 2026-12-03  
> **Project License (Original Core):** `Apache-2.0` (proposed; effective upon repository owner sign-off)  
> **Audit Method:** Direct inspection of `pyproject.toml`, `LICENSE*`, `NOTICE*`, `THIRD_PARTY_NOTICES.md`, `package.json`, and `SKILL.md` SPDX headers across the repository.

---

## 1. Python Runtime & Development Dependencies

| Package | Version Constraint | License | Apache-2.0 Compatible | Usage |
| :--- | :--- | :--- | :--- | :--- |
| `PyYAML` | `>=6.0` | `MIT` | Yes | YAML registry & profile loading |
| `PyJWT` | `>=2.8.0` | `MIT` | Yes | JWT verification in `raw_materials/auth/` & tests |
| `pytest` (dev only) | `>=8.0` | `MIT` | Yes | Automated test runner |

---

## 2. Vendored Third-Party Directories (`integrations/` & `skills/nvidia/`)

Every vendored directory retains its original copyright and license files; none is silently relicensed under Apache-2.0.

| Path | Upstream Component | Verified License | Copyright Holder (As Found in Files) | Apache-2.0 Status |
| :--- | :--- | :--- | :--- | :--- |
| `integrations/openskills/` | `openskills@1.5.0` | `Apache-2.0` | Copyright 2025 OpenSkills Contributors | Compatible |
| `integrations/ecc/` | `ecc-universal@2.0.0` | `MIT` | Copyright (c) 2026 Affaan Mustafa | Compatible |
| `integrations/claude-skills-jeffallan/` | `claude-skills-jeffallan` | `MIT` | Copyright (c) 2025 (author not named in file) | Compatible (preserve LICENSE) |
| `integrations/claude-skills-secondsky/` | `claude-skills@3.2.3` | `MIT` | Copyright (c) 2025 Claude Skills Maintainers | Compatible |
| `integrations/goose-skills/` | `goose-skills@1.0.1` | `MIT` (`package.json`) | Athina AI | Compatible (add/preserve upstream LICENSE copy if redistributing) |
| `integrations/mercury-skills/` | `mercury-skills` | `MIT` | Copyright (c) 2025 Cosmic Stack Labs | Compatible |
| `integrations/notfair/` | `notfair` | `MIT` | Copyright (c) 2026 Toprank Contributors | Compatible |
| `integrations/prompt-guide/` | `DAIR.AI` / `nextra-docs-template` | `MIT` | Copyright (c) 2022 DAIR.AI / Shu Ding | Compatible |
| `integrations/ui-ux-pro-max/` | `ui-ux-pro-max` | `MIT` | Copyright (c) 2024 Next Level Builder | Compatible |
| `skills/nvidia/` | NVIDIA Agent Skills (201 skills) | `CC-BY-4.0 AND Apache-2.0` | Copyright (c) 2026, NVIDIA CORPORATION & AFFILIATES | **Dual-Licensed:** Code is Apache-2.0; prose/docs are CC-BY-4.0 (attribution required) |
| `integrations/antigravity-skills/` | `antigravity-awesome-skills@12.7.0` | `MIT` (code) + `CC-BY-4.0` (content) | Copyright (c) 2026 Antigravity User | **Dual-Licensed:** Preserve both `LICENSE` and `LICENSE-CONTENT` |
| `integrations/anthropic-skills/` | `anthropics/skills` | Mixed: `Apache-2.0` + **Source-Available (Non-OSS)** + `BSD-2-Clause` notices | Anthropic, PBC & third-party BSD notices | **BLOCKER / EXCEPTION (See Section 3)** |

---

## 3. Ownership & Licensing Exception Report (PUBLIC RELEASE BLOCKERS)

The following items **MUST NOT** be silently relicensed under Apache-2.0 and require explicit owner action before public open-source distribution:

### Exception 1 — Source-Available Anthropic Document Skills (`BLOCKER`)
- **Paths:** `integrations/anthropic-skills/skills/docx/`, `skills/pdf/`, `skills/pptx/`, `skills/xlsx/`
- **Evidence:** `integrations/anthropic-skills/README.md` explicitly states: *"These are source-available, not open source"*.
- **Required Action:** Remove `integrations/anthropic-skills/` (or at minimum those four source-available subdirectories) from the public open-source repository prior to public release, replacing them with an optional external installer reference.

### Exception 2 — Integral Market Proprietary / Product-Specific Assets (`BLOCKER`)
- **Paths:** `intelligence/`, `architecture/MT5_WORKER_SCALING_AND_CAPACITY_SPECIFICATION.md`, `specs/active/email-system-fixes.spec.md`, `scripts/IMCharts_Alert_Assistant_v1.pine`, `dossiers/imcharts_*.md`, `memory/decisions/ADR-010-mt5-gateway-ctrader-journal-analytics.md`, `skills/im-*`, `skills/mt5-*`, and `FACTORY.yaml` (`integral_market_root: ".."`).
- **Evidence:** Directly tied to Integral Market's trading/MT5/SEO product domain.
- **Required Action:** Follow the migration and isolation plan in `docs/INTEGRAL_MARKET_BOUNDARY_PLAN.md` before making the repository public.

### Exception 3 — Ownership Verification of Pre-Existing Commits (`OWNER CONFIRMATION`)
- **Evidence:** All 39 Git commits in `software-factory` are authored by `elogic360 <elogic360edmund@gmail.com>`.
- **Required Action:** Repository owner (`Elogic360`) confirms legal authority to grant the Apache-2.0 license on all original Software Factory source files and confirms exact legal entity name for `NOTICE` / `LICENSE` copyright line (`Elogic360` vs personal/corporate entity).
