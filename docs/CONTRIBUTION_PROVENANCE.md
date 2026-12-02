# Contribution Provenance Specification

Software Factory maintains auditable, machine-readable provenance for human, AI-assisted, third-party, and automated engineering contributions.

- **Schema:** `schemas/contribution_provenance_schema.json` (`v1.0.0`)
- **Implementation:** `core/contribution_provenance.py` (`ContributionProvenanceEngine`)
- **Historical Manifest:** `provenance/historical_contributions.json`

---

## 1. Six Origin Classifications

Every contribution record classifies its origin transparently:
1. `HUMAN_AUTHORED` — Authored directly by a human contributor without AI code generation.
2. `AI_ASSISTED_HUMAN` — Human-directed engineering assisted by AI tools (refactoring, drafting, test generation, analysis) and verified by the human author.
3. `AI_GENERATED_HUMAN_REVIEWED` — Primarily AI-generated code that has undergone mandatory independent human review and acceptance.
4. `IMPORTED_THIRD_PARTY` — External open-source component imported with original copyright and license preserved.
5. `AUTO_GENERATED_ARTIFACT` — Deterministic machine-generated build, test, or diagnostic artifact.
6. `PRE_EXISTING_BASELINE` — Historical work predating provenance enforcement (unavailable historical metadata is recorded as `not_recorded`, never fabricated).

---

## 2. Canonical Schema Fields (`v1.0.0`)

`contribution_id`, `issue_id`, `pull_request_id`, `repository_id`, `commit_sha`, `author_identity`, `reviewer_identities`, `production_line`, `feature_id`, `artifact_ids`, `origin_classification`, `ai_assistance_used`, `ai_provider`, `model_identifier`, `model_version`, `tool_versions`, `ai_roles`, `responsible_human`, `human_review_status`, `test_results`, `security_scan_results`, `approval_records`, `merge_timestamp`, `release_version`, `provenance_schema_version`, `risk_tier`, `dco_signed_off`, `namespace`, `artifact_hashes`.

Unverifiable fields MUST be recorded as `"unknown"` or `"not_recorded"`—never invented.

---

## 3. Integrity, Privacy & Subsystem Integration

- **Append-Only Event Ledger:** Validated events append to `provenance/contribution_events.jsonl` with SHA-256 record hashes, duplicate detection, and conflict rejection.
- **Privacy & Secret Rejection:** Rejects hidden chain-of-thought, raw sensitive prompts (`raw_prompt`, `chain_of_thought`), API keys, and credentials.
- **Multi-Product Isolation:** `sync_to_knowledge_graph()` and `verify_linked_artifacts()` strictly honor `PRODUCT:<id>` vs `GLOBAL_FACTORY` boundaries so contributions to one product cannot leak private details into another product's context.
