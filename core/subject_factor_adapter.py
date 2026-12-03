"""
Software Factory — Subject Factor Integration Layer & Read-Only External Graph Adapters.

Preserves strict ownership and deployment independence:
- Subject Factor is accessed exclusively via `SubjectFactorContract` (versioned interface).
- Never mutates external subsystems or assumes Subject Factor internals.
- Gracefully degrades when Subject Factor is unbound or unavailable.
- Provides verified read-only adapters for local `.codegraph/codegraph.db` and `graphify-out/`.
"""
from __future__ import annotations

import json
import sqlite3
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

SUPPORTED_CONTRACT_MAJOR = "1"


@dataclass
class AdapterHealth:
    adapter_name: str
    status: str  # HEALTHY, DEGRADED, UNAVAILABLE
    contract_version: str
    capabilities: List[str]
    read_only: bool = True
    detail: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ExternalContextItem:
    source_adapter: str
    subject: str
    summary: str
    source_uri: str
    namespace: str
    confidence: float = 0.8
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class SubjectFactorContract(ABC):
    """Versioned integration contract for Subject Factor or compatible external intelligence systems."""

    contract_version: str = "1.0.0"
    adapter_name: str = "base"

    @abstractmethod
    def health_check(self) -> AdapterHealth:
        ...

    @abstractmethod
    def supported_capabilities(self) -> Set[str]:
        ...

    def retrieve_context(self, query: str, namespace: str, limit: int = 5) -> List[ExternalContextItem]:
        return []

    def discover_relationships(self, subject_id: str, namespace: str, depth: int = 1) -> List[Dict[str, Any]]:
        return []

    def identify_subjects(self, text: str, namespace: str) -> List[Dict[str, Any]]:
        return []


class UnavailableSubjectFactorAdapter(SubjectFactorContract):
    """Safe default adapter when Subject Factor has not yet been bound or is offline."""

    adapter_name = "subject-factor-unbound"
    contract_version = "1.0.0"

    def __init__(self, reason: str = "Subject Factor location not found during Phase Zero discovery; awaiting owner confirmation."):
        self.reason = reason

    def health_check(self) -> AdapterHealth:
        return AdapterHealth(
            adapter_name=self.adapter_name,
            status="UNAVAILABLE",
            contract_version=self.contract_version,
            capabilities=[],
            read_only=True,
            detail=self.reason,
        )

    def supported_capabilities(self) -> Set[str]:
        return set()


class CodeGraphReadOnlyAdapter(SubjectFactorContract):
    """Read-only adapter inspecting an existing `.codegraph/codegraph.db` SQLite AST index."""

    adapter_name = "codegraph-readonly"
    contract_version = "1.0.0"

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)

    def _connect_ro(self) -> sqlite3.Connection:
        uri = f"file:{self.db_path.resolve()}?mode=ro"
        return sqlite3.connect(uri, uri=True, timeout=2.0)

    def health_check(self) -> AdapterHealth:
        if not self.db_path.exists():
            return AdapterHealth(
                adapter_name=self.adapter_name,
                status="UNAVAILABLE",
                contract_version=self.contract_version,
                capabilities=[],
                read_only=True,
                detail=f"CodeGraph DB not found at {self.db_path}",
            )
        try:
            conn = self._connect_ro()
            cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cur.fetchall()]
            conn.close()
            return AdapterHealth(
                adapter_name=self.adapter_name,
                status="HEALTHY",
                contract_version=self.contract_version,
                capabilities=sorted(self.supported_capabilities()),
                read_only=True,
                detail=f"Read-only SQLite access verified ({len(tables)} tables: {', '.join(tables[:6])}).",
            )
        except Exception as exc:
            return AdapterHealth(
                adapter_name=self.adapter_name,
                status="DEGRADED",
                contract_version=self.contract_version,
                capabilities=[],
                read_only=True,
                detail=f"Unable to read CodeGraph DB: {exc}",
            )

    def supported_capabilities(self) -> Set[str]:
        return {"context_retrieval", "graph_operations"} if self.db_path.exists() else set()

    def retrieve_context(self, query: str, namespace: str, limit: int = 5) -> List[ExternalContextItem]:
        if not self.db_path.exists() or not query.strip():
            return []
        results: List[ExternalContextItem] = []
        try:
            conn = self._connect_ro()
            cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = {row[0] for row in cur.fetchall()}
            token = f"%{query.strip().split()[0]}%"
            for candidate_table in ("nodes", "symbols", "entities", "files"):
                if candidate_table not in tables:
                    continue
                cols = [r[1] for r in conn.execute(f"PRAGMA table_info({candidate_table})").fetchall()]
                name_col = next((c for c in ("name", "symbol", "path", "file_path", "id") if c in cols), None)
                if not name_col:
                    continue
                path_col = next((c for c in ("file_path", "path", "file", name_col) if c in cols), name_col)
                rows = conn.execute(
                    f"SELECT {name_col}, {path_col} FROM {candidate_table} WHERE {name_col} LIKE ? LIMIT ?",
                    (token, limit),
                ).fetchall()
                for name_val, path_val in rows:
                    results.append(
                        ExternalContextItem(
                            source_adapter=self.adapter_name,
                            subject=str(name_val),
                            summary=f"AST symbol '{name_val}' indexed in {candidate_table} ({path_val})",
                            source_uri=str(path_val),
                            namespace=namespace,
                            confidence=0.85,
                            metadata={"table": candidate_table},
                        )
                    )
                if results:
                    break
            conn.close()
        except Exception:
            return []
        return results[:limit]


class GraphifyReadOnlyAdapter(SubjectFactorContract):
    """Read-only adapter inspecting an existing `graphify-out/` extraction directory."""

    adapter_name = "graphify-readonly"
    contract_version = "1.0.0"

    def __init__(self, graphify_dir: Path):
        self.graphify_dir = Path(graphify_dir)

    def health_check(self) -> AdapterHealth:
        if not self.graphify_dir.exists():
            return AdapterHealth(
                adapter_name=self.adapter_name,
                status="UNAVAILABLE",
                contract_version=self.contract_version,
                capabilities=[],
                read_only=True,
                detail=f"Graphify directory not found at {self.graphify_dir}",
            )
        json_files = sorted(p.name for p in self.graphify_dir.glob("*.json"))
        return AdapterHealth(
            adapter_name=self.adapter_name,
            status="HEALTHY" if json_files else "DEGRADED",
            contract_version=self.contract_version,
            capabilities=sorted(self.supported_capabilities()),
            read_only=True,
            detail=f"Read-only Graphify cache detected ({len(json_files)} JSON artifacts).",
        )

    def supported_capabilities(self) -> Set[str]:
        return {"context_retrieval", "knowledge_extraction"} if self.graphify_dir.exists() else set()

    def retrieve_context(self, query: str, namespace: str, limit: int = 5) -> List[ExternalContextItem]:
        detect_file = self.graphify_dir / ".graphify_detect.json"
        if not detect_file.exists():
            return []
        try:
            data = json.loads(detect_file.read_text(encoding="utf-8"))
            summary = f"Graphify detection metadata keys: {', '.join(list(data.keys())[:8])}" if isinstance(data, dict) else "Graphify cache present"
            return [
                ExternalContextItem(
                    source_adapter=self.adapter_name,
                    subject="graphify-index",
                    summary=summary,
                    source_uri=str(detect_file),
                    namespace=namespace,
                    confidence=0.75,
                )
            ][:limit]
        except Exception:
            return []


class SubjectFactorGateway:
    """Facade enforcing contract version compatibility and graceful degradation across adapters."""

    def __init__(self, primary_adapter: Optional[SubjectFactorContract] = None, fallback_adapters: Optional[List[SubjectFactorContract]] = None):
        self.primary = primary_adapter or UnavailableSubjectFactorAdapter()
        self.fallbacks = list(fallback_adapters or [])

    def _is_version_compatible(self, adapter: SubjectFactorContract) -> bool:
        return str(adapter.contract_version).split(".")[0] == SUPPORTED_CONTRACT_MAJOR

    def health_report(self) -> Dict[str, Any]:
        primary_health = self.primary.health_check().to_dict()
        fallback_health = [a.health_check().to_dict() for a in self.fallbacks]
        return {
            "primary_adapter": primary_health,
            "fallback_adapters": fallback_health,
            "contract_major_required": SUPPORTED_CONTRACT_MAJOR,
        }

    def retrieve_context(self, query: str, namespace: str, limit: int = 5) -> Dict[str, Any]:
        items: List[Dict[str, Any]] = []
        degraded_reasons: List[str] = []

        for adapter in [self.primary] + self.fallbacks:
            if not self._is_version_compatible(adapter):
                degraded_reasons.append(f"{adapter.adapter_name}: incompatible contract {adapter.contract_version}")
                continue
            health = adapter.health_check()
            if health.status == "UNAVAILABLE":
                degraded_reasons.append(f"{adapter.adapter_name}: {health.detail}")
                continue
            if "context_retrieval" not in adapter.supported_capabilities():
                continue
            fetched = adapter.retrieve_context(query, namespace=namespace, limit=limit)
            items.extend(x.to_dict() for x in fetched)
            if len(items) >= limit:
                break

        return {
            "items": items[:limit],
            "degraded_notes": degraded_reasons,
            "primary_status": self.primary.health_check().status,
        }
