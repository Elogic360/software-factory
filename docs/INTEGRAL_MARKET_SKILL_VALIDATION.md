# Integral Market — Project-Scoped External Skill Ecosystem Validation

> **Validation Basis:** Automated, reproducible 10-step verification in `tests/test_external_skill_manager.py::test_git_repository_adapter_and_integral_market_10_step_validation`.  
> **Non-Intrusive Guarantee:** Executed against an isolated temporary validation workspace (`IntegralMarket-Validation`) alongside a second unrelated product workspace (`Unrelated-Product`) so the live parent `/home/elogic360/Projects/IntegralMarket` tree remains 100% untouched.

---

## 10-Step Validation Walkthrough & Verified Outcomes

| Step | Requirement | Verified Implementation & Evidence |
| :--- | :--- | :--- |
| 1 | Software Factory installed independently | Runs from `software-factory` core with zero dependency on parent `IntegralMarket` files |
| 2 | Integral Market registered as an independent product | `ProductIntakeEngine.register_product("Integral Market", mode="PRODUCTION", ...)` assigns isolated namespace `PRODUCT:integral-market` |
| 3 | Factory discovers suitable external skills | `ExternalSkillManager.search("mcp")` discovers `anthropic-mcp-builder` from `registries/external_skill_registry.yaml` |
| 4 | Publisher, source, version & terms inspected pre-install | `inspect_skill("anthropic-mcp-builder")` verifies `Anthropic, PBC`, `Apache-2.0`, and permissions; `inspect_skill("anthropic-docx-tos")` honestly flags `TOS_RESTRICTED` -> `BLOCKED` |
| 5 | Policy engine evaluates proposed use | `SkillPolicyEngine` returns `ALLOWED_WITH_CONDITIONS` for `Apache-2.0` (`LOCAL_INSTALL`) and `BLOCKED` for `TOS_RESTRICTED` |
| 6 | Installed strictly into Integral Market workspace only | Installs real Apache-2.0 `anthropic-mcp-builder` + real Git-pinned synthetic fixture `mt5-telemetry-helper` (commit SHA pinned) into `IntegralMarket-Validation/.software-factory/skills/` |
| 7 | Recorded in lockfile & provenance ledger | Writes `IntegralMarket-Validation/.software-factory/skills.lock.json` (SHA-256 + revision) and appends events to `skills-provenance.jsonl` |
| 8 | Enabled, disabled, updated, rolled back & removed | Lifecycle operations verified with `authorized_to_execute` reset on update and exact SHA-256 verification on rollback |
| 9 | Second test product cannot access Integral Market's skills | `Unrelated-Product` reports `0` installed skills and zero access to `IntegralMarket-Validation/.software-factory/` |
| 10 | Packaging Software Factory excludes product skills | `uv build` wheel/sdist + `LicenseAuditor.audit_archive()` verified clean (`0` product skills, `0` restricted directories) |
