"""
Software Factory — Role-Based Multi-Agent Orchestration & Write-Isolation Engine.

Manages the 13 engineering agent roles, enforces non-overlapping write scopes across
concurrent agent tracks, validates least-privilege MCP classifications, and selects the
right Antigravity execution mode (direct, subagent, /swarm, /boost, /teamwork, /run-workflow).
"""
from __future__ import annotations

import fnmatch
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml

from core.intelligence_engine import ModelRoutingEngine, TaskClassification, TaskClassifier

MCP_PERMISSION_RANK = {
    "READ_ONLY": 1,
    "CONTROLLED_WRITE": 2,
    "EXECUTION": 3,
    "ADMINISTRATIVE": 4,
}


@dataclass
class AgentAssignment:
    role_id: str
    task_title: str
    write_paths: List[str]
    model_id: str
    reasoning_effort: str
    mcp_permission_class: str
    required_skills: List[str]
    input_contract: List[str]
    output_contract: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class WriteConflictError(ValueError):
    """Raised when parallel agent tracks claim overlapping write paths without isolation."""


class AgentOrchestrator:
    """Coordinates specialized engineering agents with strict write-boundary safety."""

    def __init__(
        self,
        roles_registry_path: Optional[Path] = None,
        classifier: Optional[TaskClassifier] = None,
        router: Optional[ModelRoutingEngine] = None,
    ):
        if roles_registry_path is None:
            roles_registry_path = Path(__file__).resolve().parent.parent / "registries" / "agent_roles_registry.yaml"
        self.roles_registry_path = Path(roles_registry_path)
        self.roles = self._load_roles()
        self.classifier = classifier or TaskClassifier()
        self.router = router or ModelRoutingEngine()

    def _load_roles(self) -> Dict[str, Dict[str, Any]]:
        if not self.roles_registry_path.exists():
            raise FileNotFoundError(f"Agent roles registry not found: {self.roles_registry_path}")
        with open(self.roles_registry_path, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
        return {r["role_id"]: r for r in raw.get("roles", [])}

    def list_roles(self) -> List[Dict[str, Any]]:
        return list(self.roles.values())

    def get_role(self, role_id: str) -> Dict[str, Any]:
        if role_id not in self.roles:
            raise KeyError(f"Unknown agent role '{role_id}'. Available: {sorted(self.roles)}")
        return self.roles[role_id]

    @staticmethod
    def _paths_overlap(path_a: str, path_b: str) -> bool:
        a = path_a.strip().rstrip("/")
        b = path_b.strip().rstrip("/")
        if not a or not b:
            return False
        if a == b:
            return True
        if fnmatch.fnmatch(a, b) or fnmatch.fnmatch(b, a):
            return True
        a_base = a.rstrip("/*")
        b_base = b.rstrip("/*")
        return a_base.startswith(b_base + "/") or b_base.startswith(a_base + "/")

    def validate_write_isolation(self, assignments: List[AgentAssignment]) -> Dict[str, Any]:
        """Verifies no two concurrent agent tracks have overlapping write scopes."""
        conflicts: List[Dict[str, Any]] = []
        for i in range(len(assignments)):
            for j in range(i + 1, len(assignments)):
                a = assignments[i]
                b = assignments[j]
                for pa in a.write_paths:
                    for pb in b.write_paths:
                        if self._paths_overlap(pa, pb):
                            conflicts.append({
                                "agent_a": a.role_id,
                                "path_a": pa,
                                "agent_b": b.role_id,
                                "path_b": pb,
                            })
        return {
            "isolated": len(conflicts) == 0,
            "conflict_count": len(conflicts),
            "conflicts": conflicts,
        }

    def select_roles_for_classification(self, cls: TaskClassification) -> List[str]:
        """Selects minimal necessary roles (never spawning unnecessary agents for trivial tasks)."""
        cat_to_roles = {
            "INFORMATIONAL": ["research-agent"],
            "CODE_NAVIGATION": ["research-agent"],
            "RESEARCH": ["research-agent"],
            "DOCUMENTATION": ["requirements-analyst"],
            "ROUTINE_IMPLEMENTATION": ["backend-engineer", "testing-engineer"],
            "BUG_FIX": ["backend-engineer", "testing-engineer"],
            "COMPLEX_DEBUGGING": ["backend-engineer", "testing-engineer", "independent-verifier"],
            "ARCHITECTURE": ["architecture-agent", "security-engineer"],
            "DATABASE_ENGINEERING": ["database-engineer", "testing-engineer"],
            "SECURITY": ["security-engineer", "code-reviewer"],
            "REFACTORING": ["architecture-agent", "backend-engineer", "testing-engineer", "code-reviewer"],
            "INFRASTRUCTURE": ["infrastructure-engineer", "security-engineer"],
            "MULTI_AGENT_EXECUTION": ["project-orchestrator", "backend-engineer", "testing-engineer", "independent-verifier"],
            "PRODUCTION_RELEASE": ["project-orchestrator", "security-engineer", "independent-verifier", "production-readiness-auditor"],
        }
        roles = list(cat_to_roles.get(cls.category, ["backend-engineer"]))
        # Always include independent verification for HIGH/CRITICAL risk
        if cls.risk in ("HIGH", "CRITICAL") and "independent-verifier" not in roles:
            roles.append("independent-verifier")
        return roles

    def plan_orchestration(
        self,
        request: str,
        custom_tracks: Optional[List[Dict[str, Any]]] = None,
        enforce_isolation: bool = True,
    ) -> Dict[str, Any]:
        """Builds a coordinated agent execution plan with routed models and write-isolation checks."""
        cls = self.classifier.classify(request)
        assignments: List[AgentAssignment] = []
        primary_provider: Optional[str] = None

        if custom_tracks:
            for tr in custom_tracks:
                role = self.get_role(tr["role_id"])
                tr_cls = self.classifier.classify(tr.get("task_title", request))
                is_reviewer = role["role_id"] in ("code-reviewer", "independent-verifier", "production-readiness-auditor")
                route = self.router.route(
                    tr_cls,
                    independent_reviewer_for_provider=primary_provider if is_reviewer else None,
                )
                if primary_provider is None:
                    primary_provider = route.provider
                assignments.append(
                    AgentAssignment(
                        role_id=role["role_id"],
                        task_title=tr.get("task_title", request),
                        write_paths=list(tr.get("write_paths", role.get("write_scope_patterns", []))),
                        model_id=route.selected_model_id,
                        reasoning_effort=route.reasoning_effort,
                        mcp_permission_class=role["mcp_permission_class"],
                        required_skills=list(role.get("required_skills", [])),
                        input_contract=list(role.get("input_contract", [])),
                        output_contract=list(role.get("output_contract", [])),
                    )
                )
        else:
            for role_id in self.select_roles_for_classification(cls):
                role = self.get_role(role_id)
                is_reviewer = role_id in ("code-reviewer", "independent-verifier", "production-readiness-auditor")
                route = self.router.route(
                    cls,
                    independent_reviewer_for_provider=primary_provider if is_reviewer else None,
                )
                if primary_provider is None:
                    primary_provider = route.provider
                assignments.append(
                    AgentAssignment(
                        role_id=role_id,
                        task_title=f"{role['title']}: {request[:80]}",
                        write_paths=list(role.get("write_scope_patterns", [])),
                        model_id=route.selected_model_id,
                        reasoning_effort=route.reasoning_effort,
                        mcp_permission_class=role["mcp_permission_class"],
                        required_skills=list(role.get("required_skills", [])),
                        input_contract=list(role.get("input_contract", [])),
                        output_contract=list(role.get("output_contract", [])),
                    )
                )

        isolation = self.validate_write_isolation(assignments)
        if enforce_isolation and not isolation["isolated"]:
            raise WriteConflictError(
                f"Overlapping agent write scopes detected: {isolation['conflicts']}. "
                "Assign disjoint paths or isolate tracks in separate git worktrees."
            )

        return {
            "classification": cls.to_dict(),
            "execution_mode": cls.recommended_execution_mode,
            "coordinator": "project-orchestrator" if len(assignments) > 1 else assignments[0].role_id,
            "assignments": [a.to_dict() for a in assignments],
            "write_isolation": isolation,
        }
