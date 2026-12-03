"""
Software Factory — 11 Universal Engineering Production Lines, Composable Product Profiles
& Risk-Calibrated Lifecycle Quality Gates.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml

PRODUCTION_LINES: Dict[str, Dict[str, Any]] = {
    "product-discovery": {
        "id": "product-discovery",
        "name": "Product Discovery Production Line",
        "responsibilities": [
            "Requirements discovery", "Stakeholder & market analysis", "Scope definition",
            "Feasibility & risk analysis", "Product specification & acceptance criteria",
        ],
        "deliverables": ["PRD.md", "FUNCTIONAL_SPEC.md", "NON_FUNCTIONAL_SPEC.md", "ROADMAP.md", "RISK_REGISTER.md"],
        "primary_roles": ["requirements-analyst", "research-agent"],
        "default_stage": "STAGE_2_REQUIREMENTS_AND_SPECIFICATION",
    },
    "architecture": {
        "id": "architecture",
        "name": "Architecture Production Line",
        "responsibilities": [
            "System & application architecture", "Service decomposition", "Database & API architecture",
            "Security & scalability planning", "Technology selection & ADRs",
        ],
        "deliverables": ["ARCHITECTURE.md", "DIAGRAMS", "API_CONTRACTS", "DATA_MODEL", "ADR_RECORDS"],
        "primary_roles": ["architecture-agent", "security-engineer"],
        "default_stage": "STAGE_3_ARCHITECTURE_AND_DESIGN",
    },
    "frontend-engineering": {
        "id": "frontend-engineering",
        "name": "Frontend Engineering Production Line",
        "responsibilities": [
            "Framework-agnostic UI architecture", "Routing & state management", "Design systems",
            "Responsive & accessible interfaces (WCAG)", "API integration & frontend testing",
        ],
        "deliverables": ["UI_COMPONENTS", "ROUTING_LAYER", "FRONTEND_TESTS", "A11Y_REPORT"],
        "primary_roles": ["frontend-engineer", "testing-engineer"],
        "default_stage": "STAGE_5_ACTIVE_DEVELOPMENT",
    },
    "backend-engineering": {
        "id": "backend-engineering",
        "name": "Backend Engineering Production Line",
        "responsibilities": [
            "Service architecture", "Versioned APIs", "Business logic", "Authn/Authz",
            "Background jobs, events, WebSockets & external integrations",
        ],
        "deliverables": ["BACKEND_SERVICES", "API_SPEC", "BACKEND_TESTS"],
        "primary_roles": ["backend-engineer", "testing-engineer"],
        "default_stage": "STAGE_5_ACTIVE_DEVELOPMENT",
    },
    "database-data-engineering": {
        "id": "database-data-engineering",
        "name": "Database & Data Engineering Production Line",
        "responsibilities": [
            "Database discovery & schema design", "Safe migrations & indexing", "Query optimization",
            "Transactions, backup/recovery & data validation pipelines",
        ],
        "deliverables": ["SCHEMA_DDL", "MIGRATION_SCRIPTS", "ERD_DIAGRAMS", "MIGRATION_SAFETY_REPORT"],
        "primary_roles": ["database-engineer", "backend-engineer"],
        "default_stage": "STAGE_4_FOUNDATION_AND_INITIAL_IMPLEMENTATION",
    },
    "ai-ml-engineering": {
        "id": "ai-ml-engineering",
        "name": "AI & Machine Learning Production Line",
        "responsibilities": [
            "Provider-independent LLM integration", "RAG & retrieval architecture", "Agent systems",
            "Real evaluation benchmarks", "Inference optimization & AI security",
        ],
        "deliverables": ["AI_ARCHITECTURE", "EVAL_SUITE", "MODEL_ROUTING_CONFIG", "AI_SAFETY_REPORT"],
        "primary_roles": ["architecture-agent", "backend-engineer", "testing-engineer"],
        "default_stage": "STAGE_5_ACTIVE_DEVELOPMENT",
    },
    "infrastructure-devops": {
        "id": "infrastructure-devops",
        "name": "Infrastructure & DevOps Production Line",
        "responsibilities": [
            "Containerization (Docker/K8s)", "CI/CD pipelines", "IaC, networking, DNS & TLS",
            "Secrets management, logging, monitoring, backup & disaster recovery",
        ],
        "deliverables": ["DOCKERFILES", "CI_WORKFLOWS", "IAC_MANIFESTS", "ROLLBACK_RUNBOOK"],
        "primary_roles": ["infrastructure-engineer", "production-readiness-auditor"],
        "default_stage": "STAGE_9_RELEASE_PREPARATION",
    },
    "security-engineering": {
        "id": "security-engineering",
        "name": "Security Engineering Production Line",
        "responsibilities": [
            "Threat modeling", "Dependency & supply-chain auditing", "Static/dynamic analysis",
            "Authn/Authz testing", "Secret detection & vulnerability remediation",
        ],
        "deliverables": ["THREAT_MODEL.md", "SAST_REPORT.json", "SECRET_SCAN_REPORT", "COMPLIANCE_EVIDENCE"],
        "primary_roles": ["security-engineer", "code-reviewer"],
        "default_stage": "STAGE_8_SECURITY_AND_PERFORMANCE_VALIDATION",
    },
    "testing-qa": {
        "id": "testing-qa",
        "name": "Software Testing & QA Production Line",
        "responsibilities": [
            "Test strategy", "Unit, integration, E2E & contract testing",
            "Regression, load, security & accessibility testing", "Release acceptance verification",
        ],
        "deliverables": ["TEST_STRATEGY.md", "UNIT_TEST_REPORT", "INTEGRATION_REPORT", "E2E_REPORT"],
        "primary_roles": ["testing-engineer", "independent-verifier"],
        "default_stage": "STAGE_7_TESTING_AND_QUALITY_ASSURANCE",
    },
    "modernization-refactoring": {
        "id": "modernization-refactoring",
        "name": "Modernization & Refactoring Production Line",
        "responsibilities": [
            "Legacy discovery & architectural reconstruction", "Technical debt assessment",
            "Incremental dependency/framework/DB migrations", "Compatibility validation",
        ],
        "deliverables": ["LEGACY_AUDIT.md", "MIGRATION_PLAN.md", "COMPATIBILITY_TESTS"],
        "primary_roles": ["architecture-agent", "backend-engineer", "testing-engineer"],
        "default_stage": "STAGE_13_MODERNIZATION_OR_RETIREMENT",
    },
    "maintenance-continuous": {
        "id": "maintenance-continuous",
        "name": "Maintenance & Continuous Engineering Production Line",
        "responsibilities": [
            "Bug triage & hotfixes", "Iterative feature delivery", "Dependency & security patching",
            "Incident RCA, regression testing & documentation freshness",
        ],
        "deliverables": ["CHANGELOG.md", "INCIDENT_RCA", "REGRESSION_REPORT"],
        "primary_roles": ["backend-engineer", "testing-engineer", "code-reviewer"],
        "default_stage": "STAGE_12_CONTINUOUS_IMPROVEMENT",
    },
}

LIFECYCLE_GATES: Dict[str, Dict[str, Any]] = {
    "REQUIREMENTS": {
        "required_evidence": ["requirements_documented", "scope_understood", "acceptance_criteria_defined"],
        "critical_extra": ["critical_ambiguities_resolved"],
    },
    "ARCHITECTURE": {
        "required_evidence": ["architecture_documented", "dependencies_identified", "decisions_recorded"],
        "critical_extra": ["security_reviewed", "data_architecture_validated"],
    },
    "IMPLEMENTATION": {
        "required_evidence": ["features_implemented", "tests_passed"],
        "critical_extra": ["type_checks_passed", "conventions_verified"],
    },
    "INTEGRATION": {
        "required_evidence": ["api_contracts_verified", "dependencies_integrated"],
        "critical_extra": ["db_compatibility_checked", "e2e_workflows_validated"],
    },
    "SECURITY": {
        "required_evidence": ["secret_scan_passed", "dependency_scan_passed"],
        "critical_extra": ["security_tests_passed", "zero_critical_vulnerabilities"],
    },
    "RELEASE": {
        "required_evidence": ["build_verified", "regression_tests_passed", "release_notes_prepared"],
        "critical_extra": ["deployment_plan_documented", "rollback_strategy_established"],
    },
    "PRODUCTION": {
        "required_evidence": ["health_checks_verified", "monitoring_and_logging_ready", "human_production_approval"],
        "critical_extra": ["backup_and_recovery_verified", "operational_runbooks_ready"],
    },
}


class ProductionLineRegistry:
    """Manages reusable production lines, composable product profiles, and risk-calibrated gates."""

    def __init__(self, profiles_path: Optional[Path] = None):
        if profiles_path is None:
            profiles_path = Path(__file__).resolve().parent.parent / "registries" / "product_profiles.yaml"
        self.profiles_path = Path(profiles_path)
        self.profiles = self._load_profiles()

    def _load_profiles(self) -> Dict[str, Dict[str, Any]]:
        if not self.profiles_path.exists():
            return {}
        with open(self.profiles_path, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
        return raw.get("profiles", {})

    def list_production_lines(self) -> List[Dict[str, Any]]:
        return list(PRODUCTION_LINES.values())

    def get_production_line(self, line_id: str) -> Dict[str, Any]:
        if line_id not in PRODUCTION_LINES:
            raise KeyError(f"Unknown production line '{line_id}'. Available: {sorted(PRODUCTION_LINES)}")
        return PRODUCTION_LINES[line_id]

    def list_profiles(self) -> Dict[str, Dict[str, Any]]:
        return dict(self.profiles)

    def compose_profile(
        self,
        base_profile_id: Optional[str] = None,
        extra_lines: Optional[List[str]] = None,
        risk_tier: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Composes a custom or profile-derived production line blueprint."""
        lines: List[str] = []
        gates: List[str] = ["REQUIREMENTS", "IMPLEMENTATION", "SECURITY", "RELEASE"]
        tier = (risk_tier or "MEDIUM").upper()

        if base_profile_id:
            if base_profile_id not in self.profiles:
                raise KeyError(f"Unknown product profile '{base_profile_id}'. Available: {sorted(self.profiles)}")
            prof = self.profiles[base_profile_id]
            lines.extend(prof.get("production_lines", []))
            gates = list(prof.get("required_gates", gates))
            if not risk_tier:
                tier = str(prof.get("default_risk_tier", "MEDIUM")).upper()

        for lid in extra_lines or []:
            self.get_production_line(lid)  # validates existence
            if lid not in lines:
                lines.append(lid)

        return {
            "base_profile": base_profile_id or "custom",
            "risk_tier": tier,
            "production_lines": [PRODUCTION_LINES[lid] for lid in lines],
            "required_gates": gates,
        }

    def evaluate_lifecycle_gate(
        self,
        gate_name: str,
        evidence: Dict[str, Any],
        risk_tier: str = "MEDIUM",
    ) -> Dict[str, Any]:
        """Evaluates a risk-calibrated quality gate strictly from supplied evidence."""
        gname = gate_name.upper()
        if gname not in LIFECYCLE_GATES:
            raise ValueError(f"Unknown lifecycle gate '{gate_name}'. Allowed: {sorted(LIFECYCLE_GATES)}")
        gate_spec = LIFECYCLE_GATES[gname]
        tier = risk_tier.upper()

        required = list(gate_spec["required_evidence"])
        if tier in ("HIGH", "CRITICAL"):
            required.extend(gate_spec["critical_extra"])

        # Low-risk informational tools can waive heavy PRODUCTION/INTEGRATION extras
        missing = [req for req in required if not bool(evidence.get(req))]
        passed = len(missing) == 0

        return {
            "gate": gname,
            "risk_tier": tier,
            "status": "PASSED" if passed else "BLOCKED",
            "required_checks": required,
            "missing_evidence": missing,
            "verified_evidence": [req for req in required if bool(evidence.get(req))],
        }
