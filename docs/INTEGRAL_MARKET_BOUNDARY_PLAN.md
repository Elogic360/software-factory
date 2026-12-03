# Integral Market & Product Separation — Complete Classification & Migration Mapping

> **Audit Date:** 2026-12-03  
> **Principle:** Software Factory is a product-agnostic open-source platform. Integral Market is an external product workspace, integration target, and validation environment—never hardcoded into the factory core.  
> **Non-Destructive Guarantee:** No tracked product assets have been blindly deleted or relocated in Git. Public Python distributions (`uv build` wheel/sdist) and `scripts/prepare_public_tree.py --export-dir` ALREADY exclude 100% of product-specific assets.

---

## 1. Asset Classification Taxonomy

1. `UNIVERSAL_FACTORY` — Reusable product-agnostic Software Factory capability.
2. `IM_PROPRIETARY` — Integral Market proprietary / product-specific code or architecture.
3. `REUSABLE_GENERIC_INTEGRATION` — Generalizable engineering integration once stripped of product branding.
4. `PRODUCT_DOCUMENTATION` — Documentation belonging to the Integral Market product repository.
5. `SYNTHETIC_REPLACEABLE_FIXTURE` — Product-specific sample/spec replaceable with a generic synthetic fixture.
6. `REQUIRES_OWNER_REVIEW` — Mixed generic + product asset requiring owner disposition before extraction.

---

## 2. Complete Migration Mapping Matrix

| Original Location | Classification | Target Destination | Ownership | Dependencies | Required Code Changes | Required Tests | Git History Strategy | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FACTORY.yaml` (`integral_market_root: ".."`) | `UNIVERSAL_FACTORY` (decoupled) | Retained in `software-factory/FACTORY.yaml` (`workspace_root: "."`) | Software Factory Core | None (verified zero code/test references to `integral_market_root`) | **Completed:** Replaced `integral_market_root: ".."` with `workspace_root: "."` and `registered_products_dir` | `test_factory_cli.py`, clean-install isolated test | Preserved in-place on feature branch | **COMPLETED** |
| `intelligence/` (TS SEO/JSON-LD engine) | `IM_PROPRIETARY` | `IntegralMarket/marketing-intelligence/` or private `integral-market-factory-pack` | Integral Market | Own `package.json` (zero imports from Python `core/`) | None in Python core; remove from public repo on owner approval | Verify `pytest` & `uv build` unaffected | `git subtree split --prefix=intelligence` into target repo before `git rm -r` | **STAGED (AWAITING OWNER APPROVAL)** |
| `architecture/MT5_WORKER_SCALING_AND_CAPACITY_SPECIFICATION.md` | `PRODUCT_DOCUMENTATION` | `IntegralMarket/docs/architecture/` | Integral Market | None | None | Docs QA check unaffected | Copy preserving commit attribution (`git log --follow`), then `git rm` on approval | **STAGED (AWAITING OWNER APPROVAL)** |
| `specs/active/email-system-fixes.spec.md` | `SYNTHETIC_REPLACEABLE_FIXTURE` | Move to `IntegralMarket/docs/email/`; replace with generic synthetic example spec in `specs/templates/` | Integral Market | None (`test_spec_compiler.py` uses inline/temp specs) | Add generic synthetic example if desired | `tests/test_spec_compiler.py` | Copy to product repo, `git rm` on approval | **STAGED (AWAITING OWNER APPROVAL)** |
| `scripts/IMCharts_Alert_Assistant_v1.pine` | `IM_PROPRIETARY` | `IntegralMarket/scripts/` | Integral Market | TradingView IMCharts webhook format; zero Factory dependencies | None | Verify `factory.py doctor` & `pytest` unaffected | Copy with commit ref, `git rm` on approval | **STAGED (AWAITING OWNER APPROVAL)** |
| `dossiers/imcharts_imjournal_architecture.md`, `imcharts_tradingview_feasibility_report.md`, `imcharts_viewlink_bridge_architecture.md` | `PRODUCT_DOCUMENTATION` | `IntegralMarket/docs/imcharts/` | Integral Market | None | None | Docs QA check | Copy with attribution, `git rm` on approval | **STAGED (AWAITING OWNER APPROVAL)** |
| `memory/decisions/ADR-010-mt5-gateway-ctrader-journal-analytics.md` | `PRODUCT_DOCUMENTATION` | `IntegralMarket/docs/decisions/` | Integral Market | Referenced in root `IntegralMarket/AGENTS.md` | Update `IntegralMarket/AGENTS.md` pointer (only with parent repo approval) | `tests/test_multi_neuron_memory.py` | Copy with attribution, `git rm` on approval | **STAGED (AWAITING OWNER APPROVAL)** |
| `skills/im-*` (19 skills: `im-agent-orchestration`, `im-api-contracts`, `im-architecture`, `im-backtesting`, `im-fastapi`, `im-market-data`, `im-observability`, `im-postgres`, `im-rag`, `im-react`, `im-redis`, `im-release-gate`, `im-repository-analysis`, `im-security`, `im-sensei`, `im-software-factory`, `im-timescaledb`, `im-tool-risk-policy`, `im-trading-journal`, `im-trading-risk`) | `REQUIRES_OWNER_REVIEW` (split between `IM_PROPRIETARY` e.g. `im-sensei`, `im-trading-journal` and `REUSABLE_GENERIC_INTEGRATION` e.g. `im-fastapi`, `im-postgres`) | Move product-specific skills to private `integral-market-skills` pack; optionally rename/generalize reusable ones | Split (Owner Review) | Referenced by `core/bundle_router.py` skill strings & `skills/` index | Update `core/bundle_router.py` skill names if `im-*` skills are renamed/removed | `tests/test_skill_selector.py`, `tests/test_targets_and_cross_layer.py` | Export via `git subtree` or private repo before pruning | **STAGED (AWAITING OWNER APPROVAL)** |
| `skills/mt5-integration`, `skills/mt5-scalability` | `REUSABLE_GENERIC_INTEGRATION` / `REQUIRES_OWNER_REVIEW` | Private trading extension pack or optional `domains/quantitative-finance/` external extension | Owner Review | Zero core engine dependencies | Remove Integral Market-specific port/host references if kept public | `tests/test_skill_selector.py` | Preserve in private pack before removal | **STAGED (AWAITING OWNER APPROVAL)** |

---

## 3. Verification of Public Package & Export Isolation

- **Python Distribution (`uv build`):** Wheel and sdist explicitly include only `factory.py`, `core/`, `mcp/`, `adapters/`, `capabilities/`, `raw_materials/`, `LICENSE`, `NOTICE`, and `README.md`. **Zero Integral Market assets** are included (`LicenseAuditor.audit_archive()` verified).
- **Non-Destructive Public Repo Export (`scripts/prepare_public_tree.py --export-dir <dir>`):** Produces a complete standalone open-source repository excluding every staged Integral Market asset and all 24+1 restricted Anthropic ToS directories, verified by `LicenseAuditor.audit_directory()` (`public_release_clean: true`).
