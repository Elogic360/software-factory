# SPDX-License-Identifier: Apache-2.0
"""
Tests for AI & Human Contribution Provenance Engine, DCO validation,
Risk-Based Review Governance, Multi-Product Isolation, Historical Manifest,
and Open-Source Governance/Licensing File Integrity.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
import pytest

from core.artifact_manager import ArtifactManager
from core.contribution_provenance import (
    ContributionProvenanceEngine,
    ContributionProvenanceRecord,
    ProvenanceValidationError,
)
from core.knowledge_graph import KnowledgeGraph, NamespaceIsolationError

FACTORY_ROOT = Path(__file__).resolve().parent.parent


def test_dco_signoff_validation():
    good_msg = "feat(core): add provenance check\n\nSigned-off-by: Jane Doe <jane@example.org>\n"
    bad_msg = "feat(core): missing trailer\n"
    assert ContributionProvenanceEngine.validate_dco_signoff(good_msg)["signed_off"] is True
    assert ContributionProvenanceEngine.validate_dco_signoff(bad_msg)["signed_off"] is False


def test_provenance_ledger_validation_privacy_and_conflicts(tmp_path: Path):
    eng = ContributionProvenanceEngine(ledger_path=tmp_path / "events.jsonl")

    rec = ContributionProvenanceRecord(
        contribution_id="PR-101",
        issue_id="ISSUE-42",
        pull_request_id="101",
        commit_sha="abc1234",
        author_identity="alice <alice@example.org>",
        reviewer_identities=["bob <bob@example.org>"],
        production_line="backend-engineering",
        feature_id="add-rate-limiter",
        artifact_ids=["IMPL-101"],
        origin_classification="AI_ASSISTED_HUMAN",
        ai_assistance_used=True,
        ai_provider="gemini",
        model_identifier="gemini-4-neon",
        model_version="observed",
        ai_roles=["generated", "tested"],
        responsible_human="alice <alice@example.org>",
        human_review_status="APPROVED",
        risk_tier="MEDIUM",
        dco_signed_off=True,
        namespace="PRODUCT:acme",
    )

    ev, status = eng.record_event(rec)
    assert status == "RECORDED"
    assert ev["record_sha256"]

    # Duplicate commit returns DUPLICATE
    _, dup_status = eng.record_event(rec)
    assert dup_status == "DUPLICATE"

    # Conflicting commit for same contribution_id is rejected
    bad_conflict = rec.to_dict()
    bad_conflict["commit_sha"] = "different999"
    with pytest.raises(ProvenanceValidationError, match="Conflict"):
        eng.record_event(bad_conflict)

    # Privacy violation: raw prompt / hidden chain of thought rejected
    bad_priv = rec.to_dict()
    bad_priv["contribution_id"] = "PR-102"
    bad_priv["raw_prompt"] = "confidential internal prompt"
    with pytest.raises(ProvenanceValidationError, match="Privacy"):
        eng.record_event(bad_priv)

    # Secret leakage rejected
    bad_sec = rec.to_dict()
    bad_sec["contribution_id"] = "PR-103"
    bad_sec["feature_id"] = "ghp_123456789012345678901234567890123456"
    with pytest.raises(ProvenanceValidationError, match="Secret"):
        eng.record_event(bad_sec)


def test_review_governance_enforces_risk_tiers_and_blocks_self_approval():
    base = ContributionProvenanceRecord(
        contribution_id="PR-200",
        author_identity="alice",
        reviewer_identities=["alice"],  # self-review only!
        origin_classification="AI_GENERATED_HUMAN_REVIEWED",
        ai_assistance_used=True,
        responsible_human="alice",
        human_review_status="PENDING",
        risk_tier="MEDIUM",
        dco_signed_off=True,
    ).to_dict()

    v1 = ContributionProvenanceEngine.validate_review_governance(base)
    assert v1["approved_for_merge"] is False
    assert len(v1["violations"]) >= 2

    # HIGH risk needs 2 independent human maintainers + APPROVED status
    base["risk_tier"] = "HIGH"
    base["reviewer_identities"] = ["bob"]
    base["human_review_status"] = "APPROVED"
    v2 = ContributionProvenanceEngine.validate_review_governance(base)
    assert v2["approved_for_merge"] is False

    base["reviewer_identities"] = ["bob", "carol"]
    v3 = ContributionProvenanceEngine.validate_review_governance(base)
    assert v3["approved_for_merge"] is True


def test_provenance_integrates_with_kg_and_artifacts_preserving_isolation(tmp_path: Path):
    eng = ContributionProvenanceEngine(ledger_path=tmp_path / "events.jsonl")
    kg = KnowledgeGraph(storage_path=tmp_path / "kg.json")
    arts = ArtifactManager(storage_path=tmp_path / "arts.json")

    arts.register_or_update("ART-A1", "alpha", "backend-engineering", "IMPLEMENTATION", "Alpha Mod", "a.py", "alice")
    arts.register_or_update("ART-B1", "beta", "backend-engineering", "IMPLEMENTATION", "Beta Mod", "b.py", "bob")

    rec_a = ContributionProvenanceRecord(
        contribution_id="PR-A1",
        author_identity="alice",
        artifact_ids=["ART-A1"],
        namespace="PRODUCT:alpha",
        dco_signed_off=True,
    )
    sync = eng.sync_to_knowledge_graph(rec_a, kg)
    assert sync["namespace"] == "PRODUCT:alpha"

    # Product Beta MUST NOT read Product Alpha's provenance node
    with pytest.raises(NamespaceIsolationError):
        kg.get_entity(sync["entity_id"], requester_product_id="beta")

    # Cross-product artifact reference flagged
    rec_bad = rec_a.to_dict()
    rec_bad["artifact_ids"] = ["ART-A1", "ART-B1"]
    ver = eng.verify_linked_artifacts(rec_bad, arts, product_id="alpha")
    assert ver["valid"] is False
    assert ver["cross_product_violations"] == ["ART-B1"]


def test_historical_manifest_and_licensing_files_valid():
    hist_path = FACTORY_ROOT / "provenance" / "historical_contributions.json"
    manifest = json.loads(hist_path.read_text(encoding="utf-8"))
    assert manifest["total_historical_commits"] >= 39

    eng = ContributionProvenanceEngine()
    for rec in manifest["contributions"]:
        assert eng.validate_record(rec)["valid"] is True

    # Verify Apache-2.0 LICENSE and core governance files exist
    lic_text = (FACTORY_ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "Apache License" in lic_text and "Version 2.0, January 2004" in lic_text
    for req in ("NOTICE", "THIRD_PARTY_LICENSES.md", "GOVERNANCE.md", "MAINTAINERS.md", "CODEOWNERS", "CITATION.cff", "SUPPORT.md"):
        assert (FACTORY_ROOT / req).exists(), f"Missing required governance file: {req}"

    # CLI smoke test for provenance validate-dco
    proc = subprocess.run(
        [sys.executable, str(FACTORY_ROOT / "factory.py"), "provenance", "validate-dco", "--message", "fix: ok\n\nSigned-off-by: Dev <dev@example.org>"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(proc.stdout)["signed_off"] is True
