"""
Software Factory — Universal Product Artifact & Traceability Manager.

Maintains versioned, provenance-tracked engineering artifacts per product and validates
end-to-end delivery lineage:
  REQUIREMENT -> IMPLEMENTATION -> TEST -> VERIFICATION -> RELEASE
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

ARTIFACT_CATEGORIES = {
    "REQUIREMENT",
    "ARCHITECTURE",
    "DIAGRAM",
    "API_SPEC",
    "DATABASE_SCHEMA",
    "MIGRATION",
    "IMPLEMENTATION",
    "TEST",
    "VERIFICATION",
    "INFRASTRUCTURE",
    "SECURITY_REPORT",
    "PERFORMANCE_REPORT",
    "RELEASE",
    "RUNBOOK",
    "MAINTENANCE",
}

TRACEABILITY_CHAIN = ["REQUIREMENT", "IMPLEMENTATION", "TEST", "VERIFICATION", "RELEASE"]


@dataclass
class EngineeringArtifact:
    artifact_id: str
    product_id: str
    production_line: str
    category: str
    title: str
    version: str
    source: str
    owner: str
    status: str = "DRAFT"  # DRAFT, IN_REVIEW, VERIFIED, SUPERSEDED
    verification_status: str = "UNVERIFIED"  # UNVERIFIED, VERIFIED, FAILED
    dependencies: List[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    history: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ArtifactManager:
    """Manages per-product engineering deliverables, versions, and release traceability."""

    def __init__(self, storage_path: Optional[Path] = None):
        if storage_path is None:
            storage_path = Path(__file__).resolve().parent.parent / "state" / "artifacts_ledger.json"
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.artifacts: Dict[str, EngineeringArtifact] = {}
        self._load()

    def _load(self) -> None:
        if not self.storage_path.exists():
            return
        try:
            data = json.loads(self.storage_path.read_text(encoding="utf-8"))
            for aid, adata in data.get("artifacts", {}).items():
                self.artifacts[aid] = EngineeringArtifact(**adata)
        except Exception:
            self.artifacts = {}

    def _save(self) -> None:
        payload = {
            "schema_version": "1.0.0",
            "updated_at": time.time(),
            "artifacts": {k: v.to_dict() for k, v in self.artifacts.items()},
        }
        tmp = self.storage_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(tmp, self.storage_path)

    def register_or_update(
        self,
        artifact_id: str,
        product_id: str,
        production_line: str,
        category: str,
        title: str,
        source: str,
        owner: str,
        version: str = "1.0.0",
        status: str = "DRAFT",
        verification_status: str = "UNVERIFIED",
        dependencies: Optional[List[str]] = None,
    ) -> EngineeringArtifact:
        """Creates or updates an existing artifact in-place (avoiding duplicate docs)."""
        cat = category.upper()
        if cat not in ARTIFACT_CATEGORIES:
            raise ValueError(f"Unsupported artifact category '{category}'.")

        deps = list(dependencies or [])
        for dep_id in deps:
            if dep_id in self.artifacts and self.artifacts[dep_id].product_id != product_id:
                raise PermissionError(
                    f"Cross-product artifact dependency forbidden: '{artifact_id}' ({product_id}) -> '{dep_id}' ({self.artifacts[dep_id].product_id})."
                )

        if artifact_id in self.artifacts:
            art = self.artifacts[artifact_id]
            if art.product_id != product_id:
                raise PermissionError(f"Artifact '{artifact_id}' belongs to product '{art.product_id}', not '{product_id}'.")
            art.history.append({
                "previous_version": art.version,
                "previous_status": art.status,
                "updated_at": art.updated_at,
            })
            art.version = version
            art.title = title
            art.source = source
            art.owner = owner
            art.status = status
            art.verification_status = verification_status
            art.dependencies = deps
            art.updated_at = time.time()
        else:
            art = EngineeringArtifact(
                artifact_id=artifact_id,
                product_id=product_id,
                production_line=production_line,
                category=cat,
                title=title,
                version=version,
                source=source,
                owner=owner,
                status=status,
                verification_status=verification_status,
                dependencies=deps,
            )
            self.artifacts[artifact_id] = art

        self._save()
        return art

    def list_by_product(self, product_id: str, category: Optional[str] = None) -> List[Dict[str, Any]]:
        res = [a.to_dict() for a in self.artifacts.values() if a.product_id == product_id]
        if category:
            res = [a for a in res if a["category"] == category.upper()]
        return res

    def validate_release_traceability(self, product_id: str, release_artifact_id: str) -> Dict[str, Any]:
        """
        Walks backward from a RELEASE artifact through dependencies to verify an unbroken
        REQUIREMENT -> IMPLEMENTATION -> TEST -> VERIFICATION -> RELEASE chain.
        """
        if release_artifact_id not in self.artifacts:
            raise KeyError(f"Release artifact '{release_artifact_id}' not found.")
        root = self.artifacts[release_artifact_id]
        if root.product_id != product_id:
            raise PermissionError(f"Artifact '{release_artifact_id}' does not belong to product '{product_id}'.")

        visited: Dict[str, EngineeringArtifact] = {}
        stack = [release_artifact_id]
        while stack:
            curr_id = stack.pop()
            if curr_id in visited or curr_id not in self.artifacts:
                continue
            art = self.artifacts[curr_id]
            if art.product_id != product_id:
                continue
            visited[curr_id] = art
            stack.extend(art.dependencies)

        present_categories = {a.category for a in visited.values()}
        missing = [cat for cat in TRACEABILITY_CHAIN if cat not in present_categories]
        unverified = [
            a.artifact_id for a in visited.values()
            if a.category in ("TEST", "VERIFICATION") and a.verification_status != "VERIFIED"
        ]

        return {
            "product_id": product_id,
            "release_artifact_id": release_artifact_id,
            "traceable": (len(missing) == 0 and len(unverified) == 0),
            "present_categories": sorted(present_categories),
            "missing_categories": missing,
            "unverified_gate_artifacts": unverified,
            "linked_artifact_ids": sorted(visited.keys()),
        }
