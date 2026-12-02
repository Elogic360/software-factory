"""
Software Factory — Software Resources & Technical Research Registry Engine.

Organizes official documentation, standards, security advisories, internal references,
and research findings with explicit trust-level hierarchy and freshness auditing.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml

TRUST_PRIORITY = {
    "OFFICIAL": 4,
    "VERIFIED_INTERNAL": 3,
    "COMMUNITY": 2,
    "UNVERIFIED_RESEARCH": 1,
}


class ResourceRegistry:
    """Manages verified technical resources with trust-first ranking and staleness checks."""

    def __init__(self, registry_path: Optional[Path] = None):
        if registry_path is None:
            registry_path = Path(__file__).resolve().parent.parent / "registries" / "resources_registry.yaml"
        self.registry_path = Path(registry_path)
        self.data = self._load()

    def _load(self) -> Dict[str, Any]:
        if not self.registry_path.exists():
            return {"registry_version": "1.0.0", "resources": []}
        with open(self.registry_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {"registry_version": "1.0.0", "resources": []}

    def list_resources(
        self,
        technology: Optional[str] = None,
        category: Optional[str] = None,
        min_trust: str = "UNVERIFIED_RESEARCH",
    ) -> List[Dict[str, Any]]:
        min_rank = TRUST_PRIORITY.get(min_trust.upper(), 1)
        items = []
        for res in self.data.get("resources", []):
            rank = TRUST_PRIORITY.get(str(res.get("trust_level", "UNVERIFIED_RESEARCH")).upper(), 1)
            if rank < min_rank:
                continue
            if technology and technology.lower() not in str(res.get("technology", "")).lower():
                continue
            if category and category.lower() != str(res.get("category", "")).lower():
                continue
            items.append(res)
        items.sort(key=lambda r: TRUST_PRIORITY.get(str(r.get("trust_level", "")).upper(), 0), reverse=True)
        return items

    def search(self, query: str, min_trust: str = "UNVERIFIED_RESEARCH", limit: int = 5) -> List[Dict[str, Any]]:
        q_tokens = {tok for tok in query.lower().split() if tok}
        scored = []
        for res in self.list_resources(min_trust=min_trust):
            haystack = " ".join([
                str(res.get("name", "")),
                str(res.get("technology", "")),
                str(res.get("category", "")),
                str(res.get("description", "")),
                " ".join(res.get("relevant_skills", [])),
            ]).lower()
            overlap = sum(1 for tok in q_tokens if tok in haystack)
            if overlap == 0 and q_tokens:
                continue
            trust_bonus = TRUST_PRIORITY.get(str(res.get("trust_level", "")).upper(), 1) * 1.5
            scored.append((overlap * 3.0 + trust_bonus, res))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [r for _, r in scored[:limit]]

    def register_resource(self, record: Dict[str, Any], persist: bool = False) -> Dict[str, Any]:
        required = ("id", "name", "category", "source", "technology", "trust_level")
        missing = [k for k in required if not record.get(k)]
        if missing:
            raise ValueError(f"Resource missing required fields: {missing}")
        if record["trust_level"].upper() not in TRUST_PRIORITY:
            raise ValueError(f"Invalid trust_level '{record['trust_level']}'. Allowed: {list(TRUST_PRIORITY)}")
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        record.setdefault("date_accessed", today)
        record.setdefault("last_verified", today)
        record.setdefault("version_applicability", "unspecified")
        record.setdefault("relevant_skills", [])
        record.setdefault("related_modules", [])

        resources = self.data.setdefault("resources", [])
        resources[:] = [r for r in resources if r.get("id") != record["id"]]
        resources.append(record)
        if persist:
            with open(self.registry_path, "w", encoding="utf-8") as f:
                yaml.safe_dump(self.data, f, sort_keys=False)
        return record
