# Integral Market & Subject Factor Boundary & Migration Plan

> **Audit Date:** 2026-12-03  
> **Principle:** Software Factory MUST remain a product-agnostic open-source platform. Integral Market is a customer, integration target, and validation workspace—never hardcoded into the factory core.  
> **Safety Rule:** No files are deleted blindly. Every product-specific asset is inventoried below with its recommended destination and migration action pending owner approval.

---

## 1. Integral Market-Specific Assets Inventory & Disposition Plan

| Asset Path in `software-factory/` | Evidence of Product Coupling | Recommended Destination | Pre-Public-Release Action (Awaiting Owner Approval) |
| :--- | :--- | :--- | :--- |
| `intelligence/` | TypeScript SEO/content/entity engine containing `entities/integral-market.jsonld`, `best-trading-journal-mt5.md`, `how-to-trade-forex-kenya.md` | Move to `IntegralMarket` repo or private `integral-market-factory-pack` repo | Extract & remove from public `software-factory` core |
| `architecture/MT5_WORKER_SCALING_AND_CAPACITY_SPECIFICATION.md` | Specific to Integral Market MT5 Wine worker farm architecture | Move to `IntegralMarket/docs/architecture/` | Extract & remove from public core |
| `specs/active/email-system-fixes.spec.md` | Specific to Integral Market email infrastructure | Move to `IntegralMarket/docs/email/` or private product workspace | Extract; replace with synthetic sample spec in `examples/` |
| `scripts/IMCharts_Alert_Assistant_v1.pine` | TradingView Pine Script specific to Integral Market IMCharts | Move to `IntegralMarket/scripts/` | Extract & remove from public core |
| `dossiers/imcharts_imjournal_architecture.md`, `imcharts_tradingview_feasibility_report.md`, `imcharts_viewlink_bridge_architecture.md` | Product dossiers specific to Integral Market IMCharts & IMJournal | Move to `IntegralMarket/docs/imcharts/` | Extract & remove from public core |
| `memory/decisions/ADR-010-mt5-gateway-ctrader-journal-analytics.md` | Product ADR for Integral Market MT5/cTrader/IMJournal | Move to `IntegralMarket/docs/decisions/` | Extract & remove from public core |
| `skills/im-*` (19 skills) & `skills/mt5-*` (2 skills) | Integral Market prefixed operational skills (`im-sensei`, `im-trading-journal`, `mt5-integration`, etc.) | Split: generalize reusable patterns into `domains/quantitative-finance/` or move proprietary IM workflows to private product pack | Owner review per skill before public release |
| `FACTORY.yaml` (`integral_market_root: ".."`) | Hardcodes parent relative path to Integral Market | Replace with product-agnostic `workspace_root: "."` + registered products via `core/product_intake.py` | Update upon owner sign-off (checked against legacy tests) |

---

## 2. Third-Party Non-OSS Exception Boundary

| Asset Path | Finding | Pre-Public-Release Action |
| :--- | :--- | :--- |
| `integrations/anthropic-skills/skills/{docx,pdf,pptx,xlsx}` | Explicitly marked **source-available, not open source** in upstream README | Remove prior to public open-source distribution; document optional upstream reference only |

---

## 3. Subject Factor Boundary Status

- **Discovery Status:** Exhaustive searches across `/home/elogic360/Projects/IntegralMarket` and `/home/elogic360/Projects` confirmed no `Subject Factor` codebase is currently present in the workspace.
- **Preserved Architecture:** `core/subject_factor_adapter.py` maintains the versioned `SubjectFactorContract` (`v1.0.0`), graceful `UnavailableSubjectFactorAdapter` fallback, and verified **read-only** adapters for local `.codegraph/codegraph.db` and `graphify-out/`.
- **Rule:** No simulated or fabricated Subject Factor integration will be created. Live binding awaits owner confirmation of Subject Factor's exact repository location and integration permissions.
