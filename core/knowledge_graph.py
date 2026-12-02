"""
Software Factory — Persistent Provenance-Backed Knowledge Graph & Multi-Product Memory Isolation.

Indexes and connects engineering knowledge across 26 entity types and 15 relationship types
without duplicating source code. Enforces strict namespace boundaries:
  - GLOBAL_FACTORY
  - PRODUCTION_LINE
  - PRODUCT:<product_id>
  - EXECUTION:<product_id>

An agent operating on Product A is strictly prevented from reading PRODUCT:<product_b>.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from collections import deque
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

ENTITY_TYPES: Set[str] = {
    "PROJECT", "REPOSITORY", "APPLICATION", "PACKAGE", "MODULE", "FILE",
    "FUNCTION", "CLASS", "DATABASE", "TABLE", "API", "SERVICE", "MODEL",
    "AGENT", "SKILL", "MCP_SERVER", "TOOL", "PROMPT", "RULE", "HOOK",
    "WORKFLOW", "DECISION", "REQUIREMENT", "TEST", "ISSUE", "RESOURCE",
}

RELATIONSHIP_TYPES: Set[str] = {
    "CONTAINS", "DEPENDS_ON", "IMPLEMENTS", "CALLS", "READS_FROM",
    "WRITES_TO", "PROVIDES", "USES", "GOVERNED_BY", "VERIFIED_BY",
    "DERIVED_FROM", "SUPERSEDES", "INTEGRATES_WITH", "REQUIRES", "RELATED_TO",
}

FRESHNESS_STATES: Set[str] = {"FRESH", "STALE", "CONFLICTED", "SUPERSEDED"}

SECRET_PATTERNS = [
    re.compile(r"bearer\s+[a-zA-Z0-9_\-\.]{20,}", re.IGNORECASE),
    re.compile(r"ghp_[a-zA-Z0-9]{30,}"),
    re.compile(r"sk-[a-zA-Z0-9]{20,}"),
    re.compile(r"AIza[0-9A-Za-z\-_]{30,}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"(?:password|secret_key|api_key|aws_secret_access_key)\s*[:=]\s*['\"][^'\"]{6,}['\"]", re.IGNORECASE),
]


class NamespaceIsolationError(PermissionError):
    """Raised when a cross-product memory access or link violates namespace boundaries."""


class SecretViolationError(ValueError):
    """Raised when an attempt is made to persist credentials or secrets into the graph."""


def _validate_namespace(namespace: str) -> str:
    ns = (namespace or "").strip()
    if ns in ("GLOBAL_FACTORY", "PRODUCTION_LINE"):
        return ns
    if ns.startswith(("PRODUCT:", "EXECUTION:")) and len(ns.split(":", 1)[1].strip()) > 0:
        return ns
    raise ValueError(
        f"Invalid namespace '{namespace}'. Must be GLOBAL_FACTORY, PRODUCTION_LINE, PRODUCT:<id>, or EXECUTION:<id>."
    )


def _check_no_secrets(*texts: str) -> None:
    joined = " ".join(t for t in texts if t)
    for pat in SECRET_PATTERNS:
        if pat.search(joined):
            raise SecretViolationError("Blocked attempt to store potential secret or credential in Knowledge Graph.")


def _content_hash(entity_type: str, name: str, description: str, source_location: str) -> str:
    payload = f"{entity_type}|{name.strip().lower()}|{description.strip()}|{source_location.strip()}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


@dataclass
class KnowledgeEntity:
    id: str
    entity_type: str
    name: str
    namespace: str
    description: str
    source_location: str
    evidence: str
    confidence: float = 1.0
    created_at: float = field(default_factory=time.time)
    last_verified_at: float = field(default_factory=time.time)
    revision: int = 1
    freshness_status: str = "FRESH"
    content_hash: str = ""
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class KnowledgeRelation:
    id: str
    source_id: str
    target_id: str
    relation_type: str
    namespace: str
    evidence: str
    confidence: float = 1.0
    created_at: float = field(default_factory=time.time)
    last_verified_at: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class KnowledgeGraph:
    """Persistent, provenance-backed, multi-product isolated Knowledge Graph."""

    def __init__(self, storage_path: Optional[Path] = None):
        if storage_path is None:
            storage_path = Path(__file__).resolve().parent.parent / "memory" / "knowledge_graph.json"
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.entities: Dict[str, KnowledgeEntity] = {}
        self.relations: Dict[str, KnowledgeRelation] = {}
        self._load()

    def _load(self) -> None:
        if not self.storage_path.exists():
            return
        try:
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for eid, edata in data.get("entities", {}).items():
                self.entities[eid] = KnowledgeEntity(**edata)
            for rid, rdata in data.get("relations", {}).items():
                self.relations[rid] = KnowledgeRelation(**rdata)
        except Exception:
            self.entities = {}
            self.relations = {}

    def save(self) -> None:
        """Atomically persists graph state to disk."""
        payload = {
            "schema_version": "1.0.0",
            "updated_at": time.time(),
            "entity_count": len(self.entities),
            "relation_count": len(self.relations),
            "entities": {k: v.to_dict() for k, v in self.entities.items()},
            "relations": {k: v.to_dict() for k, v in self.relations.items()},
        }
        tmp_path = self.storage_path.with_suffix(".json.tmp")
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        os.replace(tmp_path, self.storage_path)

    def allowed_namespaces_for(self, product_id: Optional[str], include_global: bool = True) -> Set[str]:
        """Returns the exact set of namespaces an agent for `product_id` may access."""
        allowed: Set[str] = set()
        if include_global:
            allowed.add("GLOBAL_FACTORY")
            allowed.add("PRODUCTION_LINE")
        if product_id:
            allowed.add(f"PRODUCT:{product_id}")
            allowed.add(f"EXECUTION:{product_id}")
        return allowed

    def _assert_readable(self, entity: KnowledgeEntity, requester_product_id: Optional[str], include_global: bool = True) -> None:
        allowed = self.allowed_namespaces_for(requester_product_id, include_global=include_global)
        if entity.namespace not in allowed:
            raise NamespaceIsolationError(
                f"Access denied: requester for product '{requester_product_id}' cannot read namespace '{entity.namespace}'."
            )

    def upsert_entity(
        self,
        entity_type: str,
        name: str,
        namespace: str,
        description: str,
        source_location: str,
        evidence: str,
        entity_id: Optional[str] = None,
        confidence: float = 1.0,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Tuple[KnowledgeEntity, str]:
        """
        Adds or incrementally updates an entity.
        Returns (entity, action) where action is 'CREATED', 'UNCHANGED', 'UPDATED', or 'CONFLICT_DETECTED'.
        """
        etype = entity_type.upper()
        if etype not in ENTITY_TYPES:
            raise ValueError(f"Unsupported entity_type '{entity_type}'.")
        ns = _validate_namespace(namespace)
        _check_no_secrets(name, description, evidence, source_location, json.dumps(metadata or {}))

        chash = _content_hash(etype, name, description, source_location)

        # 1. Exact duplicate detection inside the same namespace
        for existing in self.entities.values():
            if existing.namespace == ns and existing.content_hash == chash and existing.freshness_status != "SUPERSEDED":
                existing.last_verified_at = time.time()
                existing.freshness_status = "FRESH"
                self.save()
                return existing, "UNCHANGED"

        # 2. Update by explicit entity_id
        if entity_id and entity_id in self.entities:
            existing = self.entities[entity_id]
            if existing.namespace != ns:
                raise NamespaceIsolationError(
                    f"Cannot move entity '{entity_id}' across namespaces ({existing.namespace} -> {ns})."
                )
            existing.description = description
            existing.source_location = source_location
            existing.evidence = evidence
            existing.confidence = max(0.0, min(1.0, confidence))
            existing.last_verified_at = time.time()
            existing.revision += 1
            existing.content_hash = chash
            existing.freshness_status = "FRESH"
            if tags is not None:
                existing.tags = list(tags)
            if metadata is not None:
                existing.metadata.update(metadata)
            self.save()
            return existing, "UPDATED"

        # 3. Conflict detection: same namespace + entity_type + name with different content
        conflict_targets = [
            e for e in self.entities.values()
            if e.namespace == ns
            and e.entity_type == etype
            and e.name.strip().lower() == name.strip().lower()
            and e.freshness_status in ("FRESH", "CONFLICTED")
            and e.content_hash != chash
        ]

        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:32] or "node"
        eid = entity_id or f"{etype.lower()}:{ns.lower().replace(':', '-')}:{slug}:{chash[:6]}"

        status = "CONFLICTED" if conflict_targets else "FRESH"
        if conflict_targets:
            for ct in conflict_targets:
                ct.freshness_status = "CONFLICTED"

        entity = KnowledgeEntity(
            id=eid,
            entity_type=etype,
            name=name.strip(),
            namespace=ns,
            description=description.strip(),
            source_location=source_location.strip(),
            evidence=evidence.strip(),
            confidence=max(0.0, min(1.0, confidence)),
            freshness_status=status,
            content_hash=chash,
            tags=list(tags or []),
            metadata=dict(metadata or {}),
        )
        self.entities[eid] = entity
        self.save()
        return entity, ("CONFLICT_DETECTED" if conflict_targets else "CREATED")

    def add_relation(
        self,
        source_id: str,
        target_id: str,
        relation_type: str,
        evidence: str,
        confidence: float = 1.0,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> KnowledgeRelation:
        """Creates a typed provenance relationship while enforcing product isolation."""
        rtype = relation_type.upper()
        if rtype not in RELATIONSHIP_TYPES:
            raise ValueError(f"Unsupported relation_type '{relation_type}'.")
        if source_id not in self.entities or target_id not in self.entities:
            raise KeyError(f"Both source '{source_id}' and target '{target_id}' must exist in the Knowledge Graph.")

        src = self.entities[source_id]
        tgt = self.entities[target_id]
        _check_no_secrets(evidence, json.dumps(metadata or {}))

        # Prevent cross-product edges between two distinct PRODUCT:<x> namespaces
        src_prod = src.namespace.split(":", 1)[1] if src.namespace.startswith(("PRODUCT:", "EXECUTION:")) else None
        tgt_prod = tgt.namespace.split(":", 1)[1] if tgt.namespace.startswith(("PRODUCT:", "EXECUTION:")) else None
        if src_prod and tgt_prod and src_prod != tgt_prod:
            raise NamespaceIsolationError(
                f"Cross-product relationship forbidden between '{src.namespace}' and '{tgt.namespace}'."
            )

        rel_ns = src.namespace if src_prod else tgt.namespace
        rel_id = f"rel:{hashlib.sha256(f'{source_id}|{rtype}|{target_id}'.encode()).hexdigest()[:12]}"

        if rel_id in self.relations:
            existing = self.relations[rel_id]
            existing.evidence = evidence
            existing.last_verified_at = time.time()
            existing.confidence = max(0.0, min(1.0, confidence))
            self.save()
            return existing

        rel = KnowledgeRelation(
            id=rel_id,
            source_id=source_id,
            target_id=target_id,
            relation_type=rtype,
            namespace=rel_ns,
            evidence=evidence,
            confidence=max(0.0, min(1.0, confidence)),
            metadata=dict(metadata or {}),
        )
        self.relations[rel_id] = rel

        # Automatically mark target as SUPERSEDED when relation_type == SUPERSEDES
        if rtype == "SUPERSEDES":
            tgt.freshness_status = "SUPERSEDED"

        self.save()
        return rel

    def get_entity(self, entity_id: str, requester_product_id: Optional[str] = None) -> KnowledgeEntity:
        if entity_id not in self.entities:
            raise KeyError(f"Entity '{entity_id}' not found.")
        entity = self.entities[entity_id]
        self._assert_readable(entity, requester_product_id)
        return entity

    def search(
        self,
        query: str,
        product_id: Optional[str] = None,
        include_global: bool = True,
        entity_types: Optional[List[str]] = None,
        include_superseded: bool = False,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Namespace-isolated keyword and tag search across the Knowledge Graph."""
        allowed = self.allowed_namespaces_for(product_id, include_global=include_global)
        q_tokens = set(re.findall(r"\w+", (query or "").lower()))
        type_filter = {t.upper() for t in entity_types} if entity_types else None

        scored: List[Tuple[float, KnowledgeEntity]] = []
        for ent in self.entities.values():
            if ent.namespace not in allowed:
                continue
            if not include_superseded and ent.freshness_status == "SUPERSEDED":
                continue
            if type_filter and ent.entity_type not in type_filter:
                continue

            haystack = f"{ent.name} {ent.description} {' '.join(ent.tags)} {ent.source_location} {ent.entity_type}".lower()
            h_tokens = set(re.findall(r"\w+", haystack))
            overlap = len(q_tokens.intersection(h_tokens)) if q_tokens else 1
            if q_tokens and overlap == 0 and query.lower() not in haystack:
                continue

            # Prioritize product-specific entities over global ones when product_id matches
            ns_bonus = 2.0 if (product_id and ent.namespace == f"PRODUCT:{product_id}") else 0.5
            fresh_bonus = 1.0 if ent.freshness_status == "FRESH" else 0.2
            score = (overlap * 3.0) + ns_bonus + (ent.confidence * fresh_bonus)
            scored.append((score, ent))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {"score": round(sc, 2), "entity": ent.to_dict()}
            for sc, ent in scored[:limit]
        ]

    def traverse(
        self,
        start_entity_id: str,
        product_id: Optional[str] = None,
        max_depth: int = 2,
        relation_types: Optional[List[str]] = None,
        direction: str = "both",  # out, in, both
    ) -> Dict[str, Any]:
        """BFS traversal from start_entity_id respecting strict namespace isolation."""
        root = self.get_entity(start_entity_id, requester_product_id=product_id)
        allowed = self.allowed_namespaces_for(product_id, include_global=True)
        rel_filter = {r.upper() for r in relation_types} if relation_types else None

        visited_nodes: Dict[str, Dict[str, Any]] = {root.id: root.to_dict()}
        visited_edges: List[Dict[str, Any]] = []
        seen_edge_ids: Set[str] = set()
        queue: deque[Tuple[str, int]] = deque([(root.id, 0)])

        while queue:
            curr_id, depth = queue.popleft()
            if depth >= max_depth:
                continue
            for rel in self.relations.values():
                if rel_filter and rel.relation_type not in rel_filter:
                    continue
                next_id = None
                if direction in ("out", "both") and rel.source_id == curr_id:
                    next_id = rel.target_id
                elif direction in ("in", "both") and rel.target_id == curr_id:
                    next_id = rel.source_id
                if not next_id:
                    continue
                nxt = self.entities.get(next_id)
                if not nxt or nxt.namespace not in allowed:
                    continue
                if rel.id not in seen_edge_ids:
                    seen_edge_ids.add(rel.id)
                    visited_edges.append(rel.to_dict())
                if next_id not in visited_nodes:
                    visited_nodes[next_id] = nxt.to_dict()
                    queue.append((next_id, depth + 1))

        return {
            "root_id": start_entity_id,
            "max_depth": max_depth,
            "nodes": list(visited_nodes.values()),
            "edges": visited_edges,
        }

    def detect_stale_and_conflicts(
        self,
        max_age_days: int = 30,
        verify_source_paths: bool = False,
        base_dir: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Identifies stale entities (by age or missing source files) and unresolved conflicts."""
        now = time.time()
        max_age_sec = max_age_days * 86400
        stale_ids: List[str] = []
        conflict_ids: List[str] = []

        for eid, ent in self.entities.items():
            if ent.freshness_status == "SUPERSEDED":
                continue
            is_stale = (now - ent.last_verified_at) > max_age_sec
            if verify_source_paths and ent.source_location and not ent.source_location.startswith(("http://", "https://", "memory://")):
                candidate = Path(ent.source_location)
                if not candidate.is_absolute() and base_dir:
                    candidate = base_dir / candidate
                if not candidate.exists():
                    is_stale = True
            if is_stale:
                ent.freshness_status = "STALE"
                stale_ids.append(eid)
            if ent.freshness_status == "CONFLICTED":
                conflict_ids.append(eid)

        if stale_ids:
            self.save()

        return {
            "total_entities": len(self.entities),
            "stale_count": len(stale_ids),
            "stale_ids": stale_ids,
            "conflict_count": len(conflict_ids),
            "conflict_ids": conflict_ids,
        }

    def stats(self, product_id: Optional[str] = None) -> Dict[str, Any]:
        allowed = self.allowed_namespaces_for(product_id, include_global=True) if product_id else None
        entities = [e for e in self.entities.values() if (allowed is None or e.namespace in allowed)]
        by_ns: Dict[str, int] = {}
        by_type: Dict[str, int] = {}
        for e in entities:
            by_ns[e.namespace] = by_ns.get(e.namespace, 0) + 1
            by_type[e.entity_type] = by_type.get(e.entity_type, 0) + 1
        return {
            "total_entities": len(entities),
            "total_relations": len(self.relations),
            "by_namespace": by_ns,
            "by_entity_type": by_type,
        }
