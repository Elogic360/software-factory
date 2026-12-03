"""
Software Factory — Intelligence, Task Classification & Quota-Aware Model Routing Engine.

Classifies incoming engineering requests across 14 task categories and 10 operational
dimensions, then selects an appropriate model, reasoning effort, execution mode, and
fallback chain from the configurable model routing registry without hardcoding model
availability or fabricating provider quotas.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import yaml

TASK_CATEGORIES = [
    "INFORMATIONAL",
    "RESEARCH",
    "CODE_NAVIGATION",
    "DOCUMENTATION",
    "ROUTINE_IMPLEMENTATION",
    "BUG_FIX",
    "COMPLEX_DEBUGGING",
    "ARCHITECTURE",
    "DATABASE_ENGINEERING",
    "SECURITY",
    "REFACTORING",
    "INFRASTRUCTURE",
    "MULTI_AGENT_EXECUTION",
    "PRODUCTION_RELEASE",
]

EFFORT_LEVELS = ["LOW", "MEDIUM", "HIGH", "EXTRA_HIGH"]

CATEGORY_RULES: List[Tuple[str, List[str], int]] = [
    # (category, regex patterns, base priority weight)
    ("PRODUCTION_RELEASE", [
        r"\b(production release|prod deploy|release candidate|go[- ]live|cutover|rollback plan|ship to prod)\b",
    ], 10),
    ("SECURITY", [
        r"\b(security|vulnerab|owasp|pentest|threat model|secret leak|auth bypass|rbac|jwt|cve|injection|xss|csrf|supply[- ]chain)\b",
    ], 9),
    ("MULTI_AGENT_EXECUTION", [
        r"\b(multi[- ]agent|swarm|parallel agents|orchestrat\w+ (team|tracks|agents)|teamwork|fan[- ]out|subagents?)\b",
    ], 9),
    ("DATABASE_ENGINEERING", [
        r"\b(database|postgres|postgresql|mysql|sqlite|schema|migration|alembic|erd|index(ing)?|query plan|timescaledb|pgvector|sql)\b",
    ], 8),
    ("INFRASTRUCTURE", [
        r"\b(docker|kubernetes|k8s|helm|terraform|ci/cd|github actions|nginx|vps|dns|tls|cloudflare|devops|provision|container)\b",
    ], 8),
    ("ARCHITECTURE", [
        r"\b(architect\w*|system design|microservice|service boundar|adr|decision record|c4 diagram|scalab|distributed|integration contract)\b",
    ], 8),
    ("COMPLEX_DEBUGGING", [
        r"\b(race condition|deadlock|memory leak|intermittent|flaky|cross[- ]layer|root cause|rca|crash|corrupt|production incident|heisenbug)\b",
    ], 8),
    ("REFACTORING", [
        r"\b(refactor|moderniz|restructur|extract module|technical debt|decouple|migrate framework|clean up architecture)\b",
    ], 7),
    ("BUG_FIX", [
        r"\b(fix\b|bug|error|broken|failing test|regression|exception|traceback|hotfix|patch)\b",
    ], 6),
    ("RESEARCH", [
        r"\b(research|benchmark|compar\w+|evaluat\w+ options|investigat\w+ alternatives|literature|trade[- ]?off|feasibility)\b",
    ], 5),
    ("DOCUMENTATION", [
        r"\b(document\w*|readme|changelog|runbook|guide|contributing|api docs|adr writeup|docstring)\b",
    ], 5),
    ("CODE_NAVIGATION", [
        r"\b(where is|find file|locate|list routes|show definition|trace callers|who calls|inspect directory|map repo)\b",
    ], 5),
    ("ROUTINE_IMPLEMENTATION", [
        r"\b(implement|build|add endpoint|create component|add feature|write test|scaffold|wire up|add cli)\b",
    ], 4),
    ("INFORMATIONAL", [
        r"\b(what is|explain|how does|summarize|overview|status|help|describe)\b",
    ], 2),
]

HIGH_COMPLEXITY_SIGNALS = re.compile(
    r"\b(distributed|multi[- ]service|cross[- ]layer|zero[- ]downtime|migration|platform[- ]wide|enterprise|end[- ]to[- ]end|entire|all services|multi[- ]product)\b",
    re.IGNORECASE,
)
CRITICAL_RISK_SIGNALS = re.compile(
    r"\b(production|prod\b|delete data|drop table|secret rotation|credentials|payment|financial|money|auth bypass|billing|deploy)\b",
    re.IGNORECASE,
)


@dataclass
class TaskClassification:
    """Full 10-dimension task classification output."""

    request_summary: str
    category: str
    secondary_categories: List[str]
    complexity: str  # LOW, MEDIUM, HIGH, CRITICAL
    risk: str  # LOW, MEDIUM, HIGH, CRITICAL
    scope: str  # SINGLE_FILE, MODULE, SUBSYSTEM, REPOSITORY, MULTI_PRODUCT
    reasoning_effort: str  # LOW, MEDIUM, HIGH, EXTRA_HIGH
    context_tier_max: int  # 0..4
    tool_requirements: List[str]
    verification_requirements: List[str]
    expected_duration: str  # SHORT (<2m), MEDIUM (2-15m), LONG (15-60m), EXTENDED (>60m)
    quota_consideration: str
    recommended_execution_mode: str  # direct, subagent, /swarm, /boost, /teamwork, /run-workflow
    requires_human_approval: bool
    confidence: float
    matched_signals: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class TaskClassifier:
    """Deterministic, auditable 14-category engineering task classifier."""

    def classify(
        self,
        request: str,
        explicit_category: Optional[str] = None,
        affected_files: Optional[List[str]] = None,
        independent_review: bool = False,
    ) -> TaskClassification:
        text = (request or "").strip()
        lower = text.lower()
        scores: Dict[str, int] = {}
        signals: List[str] = []

        for cat, patterns, weight in CATEGORY_RULES:
            hits = 0
            for pat in patterns:
                matches = re.findall(pat, lower)
                if matches:
                    hits += len(matches)
                    signals.append(f"{cat}:{matches[0] if isinstance(matches[0], str) else matches[0][0]}")
            if hits:
                scores[cat] = hits * weight

        if explicit_category and explicit_category.upper() in TASK_CATEGORIES:
            primary = explicit_category.upper()
            secondary = [c for c, _ in sorted(scores.items(), key=lambda x: x[1], reverse=True) if c != primary][:2]
            confidence = 1.0
        elif scores:
            # Disambiguate read-only intent (navigation / research) from domain nouns (e.g., JWT, PostgreSQL)
            if "CODE_NAVIGATION" in scores and not re.search(
                r"\b(fix|audit|implement|refactor|create|migrate|deploy|patch|exploit|scan)\b", lower
            ):
                scores["CODE_NAVIGATION"] = max(scores.values()) + 2
            elif "RESEARCH" in scores and re.search(r"\b(compar\w+|trade[- ]?off|vs\.?|alternatives|feasibility)\b", lower) and not re.search(
                r"\b(create migration|implement|deploy|fix|audit|refactor)\b", lower
            ):
                scores["RESEARCH"] = max(scores.values()) + 2
            ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            primary = ranked[0][0]
            secondary = [c for c, _ in ranked[1:3]]
            confidence = min(0.95, 0.65 + 0.1 * min(3, len(signals)))
        else:
            primary = "INFORMATIONAL"
            secondary = []
            confidence = 0.50

        # Complexity assessment
        high_signal = bool(HIGH_COMPLEXITY_SIGNALS.search(text))
        crit_signal = bool(CRITICAL_RISK_SIGNALS.search(text))
        file_count = len(affected_files or [])

        if primary in ("PRODUCTION_RELEASE", "MULTI_AGENT_EXECUTION") or (high_signal and crit_signal):
            complexity = "CRITICAL" if crit_signal else "HIGH"
        elif primary in ("ARCHITECTURE", "COMPLEX_DEBUGGING", "SECURITY", "DATABASE_ENGINEERING", "INFRASTRUCTURE") or high_signal or file_count > 8:
            complexity = "HIGH"
        elif primary in ("ROUTINE_IMPLEMENTATION", "BUG_FIX", "REFACTORING", "RESEARCH") or file_count > 2:
            complexity = "MEDIUM"
        else:
            complexity = "LOW"

        # Risk assessment
        if primary == "PRODUCTION_RELEASE" or crit_signal:
            risk = "CRITICAL"
        elif primary in ("SECURITY", "DATABASE_ENGINEERING", "INFRASTRUCTURE", "REFACTORING"):
            risk = "HIGH"
        elif primary in ("ROUTINE_IMPLEMENTATION", "BUG_FIX", "COMPLEX_DEBUGGING", "ARCHITECTURE", "MULTI_AGENT_EXECUTION"):
            risk = "MEDIUM"
        else:
            risk = "LOW"

        # Scope estimation
        if "multi-product" in lower or "universal" in lower or "multiple repositories" in lower:
            scope = "MULTI_PRODUCT"
        elif primary in ("ARCHITECTURE", "MULTI_AGENT_EXECUTION", "PRODUCTION_RELEASE", "INFRASTRUCTURE") or file_count > 10:
            scope = "REPOSITORY"
        elif primary in ("REFACTORING", "DATABASE_ENGINEERING", "SECURITY", "COMPLEX_DEBUGGING") or file_count > 3:
            scope = "SUBSYSTEM"
        elif primary in ("ROUTINE_IMPLEMENTATION", "BUG_FIX", "DOCUMENTATION"):
            scope = "MODULE"
        else:
            scope = "SINGLE_FILE"

        # Reasoning effort policy (avoid unnecessary HIGH/EXTRA_HIGH)
        if risk == "CRITICAL" and complexity == "CRITICAL":
            effort = "EXTRA_HIGH"
        elif complexity in ("HIGH", "CRITICAL") or independent_review or primary in ("ARCHITECTURE", "SECURITY", "COMPLEX_DEBUGGING"):
            effort = "HIGH"
        elif complexity == "MEDIUM" or primary in ("ROUTINE_IMPLEMENTATION", "BUG_FIX", "DOCUMENTATION", "RESEARCH"):
            effort = "MEDIUM"
        else:
            effort = "LOW"

        # Tiered context cap
        tier_map = {
            "INFORMATIONAL": 1,
            "CODE_NAVIGATION": 2,
            "DOCUMENTATION": 2,
            "RESEARCH": 2,
            "ROUTINE_IMPLEMENTATION": 3,
            "BUG_FIX": 3,
            "DATABASE_ENGINEERING": 3,
            "INFRASTRUCTURE": 3,
            "SECURITY": 4,
            "COMPLEX_DEBUGGING": 4,
            "ARCHITECTURE": 4,
            "REFACTORING": 4,
            "MULTI_AGENT_EXECUTION": 4,
            "PRODUCTION_RELEASE": 4,
        }
        context_tier_max = tier_map.get(primary, 2)

        # Tool & verification requirements
        tools_map = {
            "INFORMATIONAL": ["knowledge_graph", "docs"],
            "CODE_NAVIGATION": ["codegraph", "grep", "files"],
            "DOCUMENTATION": ["files", "knowledge_graph"],
            "RESEARCH": ["web_search", "resources_registry", "knowledge_graph"],
            "ROUTINE_IMPLEMENTATION": ["files", "shell", "tests"],
            "BUG_FIX": ["files", "shell", "tests", "git_diff"],
            "COMPLEX_DEBUGGING": ["files", "shell", "logs", "cross_layer_debugger", "tests"],
            "ARCHITECTURE": ["knowledge_graph", "architecture_engine", "codegraph"],
            "DATABASE_ENGINEERING": ["database_engine", "migration_checker", "tests"],
            "SECURITY": ["security_auditor", "secret_scanner", "dependency_audit", "tests"],
            "REFACTORING": ["codegraph", "files", "tests", "static_analysis"],
            "INFRASTRUCTURE": ["shell", "docker_validator", "ci_validator"],
            "MULTI_AGENT_EXECUTION": ["orchestrator", "worktrees", "tests", "verifier"],
            "PRODUCTION_RELEASE": ["build", "full_test_suite", "security_gate", "rollback_plan"],
        }
        verify_map = {
            "LOW": ["sanity_check"],
            "MEDIUM": ["unit_tests", "lint_check", "diff_review"],
            "HIGH": ["unit_tests", "integration_tests", "static_analysis", "security_scan", "diff_review"],
            "CRITICAL": ["unit_tests", "integration_tests", "e2e_tests", "security_gate", "independent_review", "human_approval"],
        }
        duration_map = {
            "LOW": "SHORT (<2m)",
            "MEDIUM": "MEDIUM (2-15m)",
            "HIGH": "LONG (15-60m)",
            "CRITICAL": "EXTENDED (>60m)",
        }

        # Antigravity execution mode recommendation
        if primary == "MULTI_AGENT_EXECUTION" or scope == "MULTI_PRODUCT":
            exec_mode = "/teamwork" if complexity == "CRITICAL" else "/swarm"
        elif primary == "COMPLEX_DEBUGGING" and complexity in ("HIGH", "CRITICAL"):
            exec_mode = "/boost"
        elif primary == "RESEARCH" and complexity in ("MEDIUM", "HIGH"):
            exec_mode = "subagent"
        elif primary == "PRODUCTION_RELEASE":
            exec_mode = "/run-workflow"
        else:
            exec_mode = "direct"

        quota_note = (
            "Use economical model + LOW effort to conserve shared 5h/weekly quota."
            if effort == "LOW"
            else "Balanced quota usage; avoid unnecessary retries or redundant file reads."
            if effort == "MEDIUM"
            else "High-reasoning allocation justified by complexity/risk; limit parallel fan-out."
        )

        return TaskClassification(
            request_summary=text[:180],
            category=primary,
            secondary_categories=secondary,
            complexity=complexity,
            risk=risk,
            scope=scope,
            reasoning_effort=effort,
            context_tier_max=context_tier_max,
            tool_requirements=tools_map.get(primary, ["files"]),
            verification_requirements=verify_map[risk],
            expected_duration=duration_map[complexity],
            quota_consideration=quota_note,
            recommended_execution_mode=exec_mode,
            requires_human_approval=(risk == "CRITICAL"),
            confidence=round(confidence, 2),
            matched_signals=signals[:8],
        )


@dataclass
class RoutingDecision:
    """Auditable model & reasoning effort routing decision."""

    selected_model_id: str
    display_name: str
    provider: str
    quota_group: str
    reasoning_effort: str
    execution_mode: str
    fallback_models: List[str]
    task_category: str
    rationale: str
    quota_policy_note: str
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ModelRoutingEngine:
    """Configurable, quota-aware model router backed by registries/model_routing_registry.yaml."""

    def __init__(self, registry_path: Optional[Path] = None):
        if registry_path is None:
            registry_path = Path(__file__).resolve().parent.parent / "registries" / "model_routing_registry.yaml"
        self.registry_path = Path(registry_path)
        self.registry: Dict[str, Any] = self._load_registry()
        self.routing_history: List[Dict[str, Any]] = []
        self._disabled_models: set[str] = set()
        self._throttled_quota_groups: set[str] = set()

    def _load_registry(self) -> Dict[str, Any]:
        if not self.registry_path.exists():
            raise FileNotFoundError(f"Model routing registry not found: {self.registry_path}")
        with open(self.registry_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def list_models(self, include_unavailable: bool = False) -> List[Dict[str, Any]]:
        models = self.registry.get("models", [])
        if include_unavailable:
            return list(models)
        return [
            m for m in models
            if m.get("availability") != "unavailable" and m.get("model_id") not in self._disabled_models
        ]

    def set_model_availability(self, model_id: str, available: bool) -> None:
        if available:
            self._disabled_models.discard(model_id)
        else:
            self._disabled_models.add(model_id)

    def mark_quota_group_throttled(self, quota_group: str, throttled: bool = True) -> None:
        """Signals observed quota pressure for a shared quota group (e.g. gemini_shared or claude_shared)."""
        if throttled:
            self._throttled_quota_groups.add(quota_group)
        else:
            self._throttled_quota_groups.discard(quota_group)

    def _clamp_effort(self, requested_effort: str, supported_levels: List[str]) -> str:
        if requested_effort in supported_levels:
            return requested_effort
        req_idx = EFFORT_LEVELS.index(requested_effort) if requested_effort in EFFORT_LEVELS else 1
        # Pick highest supported <= requested, else lowest supported
        valid_indices = [EFFORT_LEVELS.index(lvl) for lvl in supported_levels if lvl in EFFORT_LEVELS]
        if not valid_indices:
            return "MEDIUM"
        lower_or_eq = [idx for idx in valid_indices if idx <= req_idx]
        chosen = max(lower_or_eq) if lower_or_eq else min(valid_indices)
        return EFFORT_LEVELS[chosen]

    def route(
        self,
        classification: TaskClassification,
        prefer_provider: Optional[str] = None,
        independent_reviewer_for_provider: Optional[str] = None,
        conserve_quota: bool = False,
    ) -> RoutingDecision:
        """Selects optimal available model and clamped reasoning effort for a classified task."""
        available = {m["model_id"]: m for m in self.list_models(include_unavailable=False)}
        if not available:
            raise RuntimeError("No available models configured in model_routing_registry.yaml")

        defaults = self.registry.get("task_routing_defaults", {}).get(classification.category, {})
        candidate_ids: List[str] = list(defaults.get("preferred_models", []))

        # Append any remaining available models matching preferred category, then all others
        for m_id, meta in available.items():
            if m_id not in candidate_ids and classification.category in meta.get("preferred_task_categories", []):
                candidate_ids.append(m_id)
        for m_id in available:
            if m_id not in candidate_ids:
                candidate_ids.append(m_id)

        # Filter to available
        candidates = [available[mid] for mid in candidate_ids if mid in available]

        # Independent reviewer preference: prefer a different provider than the author
        if independent_reviewer_for_provider:
            alt_provider = [c for c in candidates if c.get("provider") != independent_reviewer_for_provider]
            if alt_provider:
                candidates = alt_provider + [c for c in candidates if c not in alt_provider]

        # Explicit provider preference
        if prefer_provider:
            pref = [c for c in candidates if c.get("provider") == prefer_provider]
            if pref:
                candidates = pref + [c for c in candidates if c not in pref]

        # Quota-group pressure avoidance: deprioritize throttled shared quota groups
        if self._throttled_quota_groups:
            unthrottled = [c for c in candidates if c.get("quota_group") not in self._throttled_quota_groups]
            throttled = [c for c in candidates if c.get("quota_group") in self._throttled_quota_groups]
            if unthrottled:
                candidates = unthrottled + throttled

        # Quota conservation mode: prefer economical/standard tiers for non-CRITICAL tasks
        if conserve_quota and classification.risk != "CRITICAL":
            econ = [
                c for c in candidates
                if c.get("estimated_resource_tier") in ("economical", "economical_orchestrated", "standard")
            ]
            if econ:
                candidates = econ + [c for c in candidates if c not in econ]

        selected = candidates[0]
        fallbacks = [c["model_id"] for c in candidates[1:4]]

        requested_effort = classification.reasoning_effort
        if conserve_quota and requested_effort == "EXTRA_HIGH":
            requested_effort = "HIGH"
        elif conserve_quota and requested_effort == "HIGH" and classification.risk in ("LOW", "MEDIUM"):
            requested_effort = "MEDIUM"

        effort = self._clamp_effort(requested_effort, selected.get("supported_reasoning_levels", ["MEDIUM"]))
        qg = selected.get("quota_group", "unknown")
        qg_info = self.registry.get("quota_groups", {}).get(qg, {})

        rationale_parts = [
            f"Category={classification.category}",
            f"Complexity={classification.complexity}",
            f"Risk={classification.risk}",
            f"Tier={selected.get('estimated_resource_tier', 'unknown')}",
        ]
        if independent_reviewer_for_provider:
            rationale_parts.append(f"Independent review cross-provider from {independent_reviewer_for_provider}")
        if qg in self._throttled_quota_groups:
            rationale_parts.append(f"Warning: quota group '{qg}' marked throttled; no unthrottled alternative")

        decision = RoutingDecision(
            selected_model_id=selected["model_id"],
            display_name=selected["display_name"],
            provider=selected["provider"],
            quota_group=qg,
            reasoning_effort=effort,
            execution_mode=classification.recommended_execution_mode,
            fallback_models=fallbacks,
            task_category=classification.category,
            rationale="; ".join(rationale_parts),
            quota_policy_note=qg_info.get(
                "conservation_policy",
                "Shared provider quota pool; avoid redundant calls and unnecessary high-effort reasoning.",
            ),
        )
        self.routing_history.append(decision.to_dict())
        return decision

    def get_usage_summary(self) -> Dict[str, Any]:
        """Returns observed in-session routing counts grouped by model and quota group."""
        by_model: Dict[str, int] = {}
        by_quota_group: Dict[str, int] = {}
        by_effort: Dict[str, int] = {}
        for rec in self.routing_history:
            by_model[rec["selected_model_id"]] = by_model.get(rec["selected_model_id"], 0) + 1
            by_quota_group[rec["quota_group"]] = by_quota_group.get(rec["quota_group"], 0) + 1
            by_effort[rec["reasoning_effort"]] = by_effort.get(rec["reasoning_effort"], 0) + 1
        return {
            "total_routings": len(self.routing_history),
            "by_model": by_model,
            "by_quota_group": by_quota_group,
            "by_effort": by_effort,
            "throttled_quota_groups": sorted(self._throttled_quota_groups),
            "disabled_models": sorted(self._disabled_models),
        }
