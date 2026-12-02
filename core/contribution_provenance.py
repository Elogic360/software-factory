# SPDX-License-Identifier: Apache-2.0
"""
Software Factory — AI-Assisted & Human Contribution Provenance Engine.

Implements:
  - Versioned machine-readable provenance schema (v1.0.0) covering all 23 canonical fields
  - Six origin classifications (HUMAN_AUTHORED .. PRE_EXISTING_BASELINE)
  - Append-only JSONL contribution event ledger with duplicate & conflict detection
  - DCO (`Signed-off-by:`) validation & risk-based review governance (blocking self-approval)
  - Strict privacy & secret guards (never storing hidden CoT, raw sensitive prompts, or secrets)
  - Namespace-isolated integration with KnowledgeGraph, ArtifactManager, and WorkflowOrchestrator
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from core.artifact_manager import ArtifactManager
from core.execution_harness import ExecutionHarness
from core.knowledge_graph import KnowledgeGraph

PROVENANCE_SCHEMA_VERSION = "1.0.0"

ORIGIN_CLASSIFICATIONS = {
    "HUMAN_AUTHORED",
    "AI_ASSISTED_HUMAN",
    "AI_GENERATED_HUMAN_REVIEWED",
    "IMPORTED_THIRD_PARTY",
    "AUTO_GENERATED_ARTIFACT",
    "PRE_EXISTING_BASELINE",
}

HUMAN_REVIEW_STATUSES = {"PENDING", "APPROVED", "CHANGES_REQUESTED", "REJECTED", "NOT_RECORDED"}
RISK_TIERS = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
AI_ROLE_VALUES = {"generated", "modified", "reviewed", "tested", "not_applicable", "not_recorded"}

FORBIDDEN_PRIVATE_KEYS = {
    "chain_of_thought",
    "raw_prompt",
    "private_prompt",
    "hidden_reasoning",
    "api_key",
    "secret",
    "password",
    "token",
}

DCO_PATTERN = re.compile(r"^Signed-off-by:\s+.+\s+<[^@\s]+@[^@\s]+>$", re.MULTILINE)


class ProvenanceValidationError(ValueError):
    """Raised when a provenance record violates schema, privacy, or governance rules."""


@dataclass
class ContributionProvenanceRecord:
    contribution_id: str
    issue_id: str = "not_recorded"
    pull_request_id: str = "not_recorded"
    repository_id: str = "Elogic360/software-factory"
    commit_sha: str = "unknown"
    author_identity: str = "unknown"
    reviewer_identities: List[str] = field(default_factory=list)
    production_line: str = "core"
    feature_id: str = "unknown"
    artifact_ids: List[str] = field(default_factory=list)
    origin_classification: str = "HUMAN_AUTHORED"
    ai_assistance_used: Any = False  # bool or "not_recorded" / "unknown"
    ai_provider: str = "none"
    model_identifier: str = "none"
    model_version: str = "not_recorded"
    tool_versions: Dict[str, str] = field(default_factory=dict)
    ai_roles: List[str] = field(default_factory=lambda: ["not_applicable"])
    responsible_human: str = "unknown"
    human_review_status: str = "PENDING"
    test_results: Dict[str, Any] = field(default_factory=lambda: {"status": "not_recorded"})
    security_scan_results: Dict[str, Any] = field(default_factory=lambda: {"status": "not_recorded"})
    approval_records: List[Dict[str, Any]] = field(default_factory=list)
    merge_timestamp: Optional[str] = None
    release_version: str = "unreleased"
    provenance_schema_version: str = PROVENANCE_SCHEMA_VERSION
    risk_tier: str = "MEDIUM"
    dco_signed_off: bool = False
    namespace: str = "GLOBAL_FACTORY"
    artifact_hashes: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ContributionProvenanceEngine:
    """Append-only, privacy-safe contribution provenance ledger & governance validator."""

    def __init__(self, ledger_path: Optional[Path] = None):
        if ledger_path is None:
            ledger_path = Path(__file__).resolve().parent.parent / "provenance" / "contribution_events.jsonl"
        self.ledger_path = Path(ledger_path)
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        self.harness = ExecutionHarness()

    @staticmethod
    def validate_dco_signoff(commit_message: str) -> Dict[str, Any]:
        """Verifies DCO 1.1 `Signed-off-by: Name <email>` trailer in a commit message."""
        matches = DCO_PATTERN.findall(commit_message or "")
        return {
            "signed_off": len(matches) > 0,
            "signoffs": [m.strip() for m in matches],
        }

    @staticmethod
    def compute_file_sha256(file_path: Path) -> str:
        h = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()

    def validate_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Validates a provenance dict against schema v1.0.0, privacy, and secret policies."""
        errors: List[str] = []

        # Privacy & secret check: forbid storing hidden CoT / raw prompts / credentials
        lower_keys = {k.lower() for k in record.keys()}
        forbidden_hits = lower_keys.intersection(FORBIDDEN_PRIVATE_KEYS)
        if forbidden_hits:
            errors.append(f"Privacy violation: forbidden keys present: {sorted(forbidden_hits)}")

        serialized = json.dumps(record, default=str)
        if "<thought>" in serialized.lower() or "chain-of-thought" in serialized.lower():
            errors.append("Privacy violation: hidden reasoning / chain-of-thought must not be stored.")

        secret_hits = self.harness.scan_for_secrets(serialized)
        if secret_hits:
            errors.append(f"Secret violation: {[s['type'] for s in secret_hits]}")

        required_fields = (
            "contribution_id", "issue_id", "pull_request_id", "repository_id", "commit_sha",
            "author_identity", "reviewer_identities", "production_line", "feature_id",
            "artifact_ids", "origin_classification", "ai_assistance_used", "ai_provider",
            "model_identifier", "model_version", "tool_versions", "human_review_status",
            "test_results", "security_scan_results", "approval_records", "merge_timestamp",
            "release_version", "provenance_schema_version",
        )
        missing = [f for f in required_fields if f not in record]
        if missing:
            errors.append(f"Missing required provenance fields: {missing}")

        if record.get("provenance_schema_version") != PROVENANCE_SCHEMA_VERSION:
            errors.append(f"Unsupported provenance_schema_version: {record.get('provenance_schema_version')}")

        origin = record.get("origin_classification")
        if origin not in ORIGIN_CLASSIFICATIONS:
            errors.append(f"Invalid origin_classification '{origin}'.")

        if record.get("human_review_status") not in HUMAN_REVIEW_STATUSES:
            errors.append(f"Invalid human_review_status '{record.get('human_review_status')}'.")

        if record.get("risk_tier", "MEDIUM") not in RISK_TIERS:
            errors.append(f"Invalid risk_tier '{record.get('risk_tier')}'.")

        for role in record.get("ai_roles", []):
            if role not in AI_ROLE_VALUES:
                errors.append(f"Invalid ai_role '{role}'.")

        # AI-generated code MUST declare a responsible human
        if origin in ("AI_ASSISTED_HUMAN", "AI_GENERATED_HUMAN_REVIEWED") or record.get("ai_assistance_used") is True:
            if not record.get("responsible_human") or record.get("responsible_human") in ("unknown", "none", ""):
                errors.append("AI-assisted/AI-generated contribution must specify a responsible_human.")

        return {"valid": len(errors) == 0, "errors": errors}

    @staticmethod
    def validate_review_governance(
        record: Dict[str, Any],
        crosses_multiple_subsystems: bool = False,
    ) -> Dict[str, Any]:
        """
        Enforces Software Factory review governance:
          - LOW/MEDIUM: >= 1 independent human reviewer (not the sole author).
          - HIGH/CRITICAL or multi-subsystem: >= 2 independent human reviewers.
          - AI-generated contributions require APPROVED human review before merge.
        """
        author = str(record.get("author_identity", "")).strip().lower()
        reviewers = [str(r).strip() for r in record.get("reviewer_identities", []) if str(r).strip()]
        independent = [r for r in reviewers if r.lower() != author and not r.lower().startswith("ai:")]

        risk = str(record.get("risk_tier", "MEDIUM")).upper()
        required_approvals = 2 if (risk in ("HIGH", "CRITICAL") or crosses_multiple_subsystems) else 1

        violations: List[str] = []
        if len(independent) < required_approvals:
            violations.append(
                f"Risk tier {risk} requires at least {required_approvals} independent human maintainer approval(s); found {len(independent)}."
            )

        if record.get("origin_classification") == "AI_GENERATED_HUMAN_REVIEWED" or record.get("ai_assistance_used") is True:
            if record.get("human_review_status") != "APPROVED":
                violations.append("AI-assisted/AI-generated contributions require human_review_status == 'APPROVED' before merge.")

        if not record.get("dco_signed_off", False) and record.get("origin_classification") not in ("PRE_EXISTING_BASELINE", "IMPORTED_THIRD_PARTY", "AUTO_GENERATED_ARTIFACT"):
            violations.append("Contributor DCO sign-off (`git commit -s`) is required.")

        return {
            "approved_for_merge": len(violations) == 0,
            "required_independent_approvals": required_approvals,
            "independent_human_reviewers": independent,
            "violations": violations,
        }

    def load_events(self) -> List[Dict[str, Any]]:
        if not self.ledger_path.exists():
            return []
        events: List[Dict[str, Any]] = []
        with open(self.ledger_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        events.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
        return events

    def record_event(self, record: ContributionProvenanceRecord | Dict[str, Any]) -> Tuple[Dict[str, Any], str]:
        """
        Appends a validated provenance event to the immutable JSONL ledger.
        Returns (event_payload, status) where status is 'RECORDED', 'DUPLICATE', or raises on conflict/invalid.
        """
        data = record.to_dict() if isinstance(record, ContributionProvenanceRecord) else dict(record)
        validation = self.validate_record(data)
        if not validation["valid"]:
            raise ProvenanceValidationError("; ".join(validation["errors"]))

        existing = self.load_events()
        for ev in existing:
            prev = ev.get("record", {})
            if prev.get("contribution_id") == data["contribution_id"]:
                if prev.get("commit_sha") == data["commit_sha"] and prev.get("author_identity") == data["author_identity"]:
                    return ev, "DUPLICATE"
                raise ProvenanceValidationError(
                    f"Conflict detected: contribution_id '{data['contribution_id']}' already exists with different commit/author."
                )

        event = {
            "event_type": "CONTRIBUTION_PROVENANCE_RECORDED",
            "recorded_at": time.time(),
            "record_sha256": hashlib.sha256(json.dumps(data, sort_keys=True).encode("utf-8")).hexdigest(),
            "record": data,
        }
        with open(self.ledger_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(event, sort_keys=True) + "\n")
        return event, "RECORDED"

    def sync_to_knowledge_graph(
        self,
        record: ContributionProvenanceRecord | Dict[str, Any],
        kg: KnowledgeGraph,
    ) -> Dict[str, Any]:
        """Integrates a provenance record into KnowledgeGraph while respecting multi-product isolation."""
        data = record.to_dict() if isinstance(record, ContributionProvenanceRecord) else dict(record)
        ns = data.get("namespace", "GLOBAL_FACTORY")
        ent, action = kg.upsert_entity(
            entity_type="DECISION",
            name=f"Contribution {data['contribution_id']} ({data['feature_id']})",
            namespace=ns,
            description=(
                f"Origin={data['origin_classification']}; author={data['author_identity']}; "
                f"line={data['production_line']}; ai_used={data['ai_assistance_used']}; "
                f"review={data['human_review_status']}"
            ),
            source_location=f"git:{data['repository_id']}@{data['commit_sha']}",
            evidence=f"PR={data['pull_request_id']} Issue={data['issue_id']} Schema={data['provenance_schema_version']}",
            tags=[data["production_line"], data["origin_classification"], f"risk:{data.get('risk_tier', 'MEDIUM')}"],
            metadata={"contribution_id": data["contribution_id"], "commit_sha": data["commit_sha"]},
        )
        return {"entity_id": ent.id, "action": action, "namespace": ns}

    def verify_linked_artifacts(
        self,
        record: ContributionProvenanceRecord | Dict[str, Any],
        artifact_manager: ArtifactManager,
        product_id: str,
    ) -> Dict[str, Any]:
        """Verifies all artifact_ids referenced by a contribution exist inside the same product boundary."""
        data = record.to_dict() if isinstance(record, ContributionProvenanceRecord) else dict(record)
        missing = []
        cross_product = []
        verified = []
        for aid in data.get("artifact_ids", []):
            art = artifact_manager.artifacts.get(aid)
            if not art:
                missing.append(aid)
            elif art.product_id != product_id:
                cross_product.append(aid)
            else:
                verified.append(aid)
        return {
            "valid": (not missing and not cross_product),
            "verified_artifacts": verified,
            "missing_artifacts": missing,
            "cross_product_violations": cross_product,
        }

    def export_audit_summary(self, namespace: Optional[str] = None) -> Dict[str, Any]:
        """Exports a privacy-safe audit summary filtered optionally by namespace."""
        events = self.load_events()
        records = [e["record"] for e in events if (namespace is None or e["record"].get("namespace") == namespace)]
        by_origin: Dict[str, int] = {}
        by_line: Dict[str, int] = {}
        for r in records:
            o = r.get("origin_classification", "UNKNOWN")
            by_origin[o] = by_origin.get(o, 0) + 1
            pl = r.get("production_line", "unknown")
            by_line[pl] = by_line.get(pl, 0) + 1
        return {
            "schema_version": PROVENANCE_SCHEMA_VERSION,
            "total_contributions": len(records),
            "by_origin_classification": by_origin,
            "by_production_line": by_line,
            "records": records,
        }
