"""
Software Factory — Evidence-Based Product Maturity & Lifecycle Assessment Engine.

Inspects any software repository on disk and evaluates 12 maturity dimensions strictly
from verifiable filesystem and Git evidence (never unverified claims). Assigns an
evidence-supported lifecycle stage from STAGE_0_IDEA through STAGE_13_MODERNIZATION_OR_RETIREMENT.
"""
from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

LIFECYCLE_STAGES = [
    "STAGE_0_IDEA",
    "STAGE_1_DISCOVERY",
    "STAGE_2_REQUIREMENTS_AND_SPECIFICATION",
    "STAGE_3_ARCHITECTURE_AND_DESIGN",
    "STAGE_4_FOUNDATION_AND_INITIAL_IMPLEMENTATION",
    "STAGE_5_ACTIVE_DEVELOPMENT",
    "STAGE_6_INTEGRATION",
    "STAGE_7_TESTING_AND_QUALITY_ASSURANCE",
    "STAGE_8_SECURITY_AND_PERFORMANCE_VALIDATION",
    "STAGE_9_RELEASE_PREPARATION",
    "STAGE_10_PRODUCTION_DEPLOYMENT",
    "STAGE_11_OPERATIONS_AND_MONITORING",
    "STAGE_12_CONTINUOUS_IMPROVEMENT",
    "STAGE_13_MODERNIZATION_OR_RETIREMENT",
]

IGNORED_DIRS = {
    ".git", "node_modules", ".venv", "venv", "__pycache__", ".next", "dist",
    "build", ".pytest_cache", ".mypy_cache", "backups", "backups_consolidated",
}

CODE_EXTENSIONS = {".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java", ".kt", ".cs", ".rb", ".php"}


@dataclass
class DimensionEvidence:
    dimension: str
    score: int  # 0..100
    status: str  # STRONG, MODERATE, WEAK, MISSING
    evidence: List[str]
    gaps: List[str]


@dataclass
class MaturityAssessment:
    target_path: str
    assigned_stage: str
    overall_maturity_score: float
    dimensions: Dict[str, Dict[str, Any]]
    completed_stages: List[str]
    incomplete_stages: List[str]
    identified_risks: List[str]
    recommended_next_actions: List[str]
    recommended_production_lines: List[str]
    files_scanned: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class MaturityAssessor:
    """Scans a repository to compute an evidence-backed 12-dimension maturity profile."""

    @staticmethod
    def _status_for(score: int) -> str:
        if score >= 80:
            return "STRONG"
        if score >= 50:
            return "MODERATE"
        if score > 0:
            return "WEAK"
        return "MISSING"

    @staticmethod
    def _evidence_curve(count: int) -> int:
        if count <= 0:
            return 0
        if count == 1:
            return 55
        if count == 2:
            return 80
        return 100

    def _collect_paths(self, root: Path, max_files: int = 4000) -> Tuple[List[str], int]:
        rel_paths: List[str] = []
        count = 0
        if not root.exists():
            return rel_paths, 0
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS]
            rel_dir = Path(dirpath).relative_to(root)
            for fname in filenames:
                rel = str(rel_dir / fname) if str(rel_dir) != "." else fname
                rel_paths.append(rel)
                count += 1
                if count >= max_files:
                    return rel_paths, count
        return rel_paths, count

    @staticmethod
    def _git_commit_count(root: Path) -> int:
        try:
            out = subprocess.check_output(
                ["git", "-C", str(root), "rev-list", "--count", "HEAD"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=3,
            ).strip()
            return int(out)
        except Exception:
            return 0

    def assess(self, repo_path: str | Path, claimed_stage: Optional[str] = None) -> MaturityAssessment:
        root = Path(repo_path).resolve()
        paths, scanned = self._collect_paths(root)
        lower_paths = [p.lower() for p in paths]
        commits = self._git_commit_count(root)

        def find_matching(substrs: Tuple[str, ...], limit: int = 6) -> List[str]:
            hits = [p for p, lp in zip(paths, lower_paths) if any(s in lp for s in substrs)]
            return hits[:limit]

        code_files = [p for p in paths if Path(p).suffix.lower() in CODE_EXTENSIONS and "test" not in p.lower()]
        test_files = [
            p for p, lp in zip(paths, lower_paths)
            if (Path(p).suffix.lower() in CODE_EXTENSIONS)
            and any(k in lp for k in ("tests/", "test/", "test_", ".test.", ".spec.", "e2e/"))
        ]

        # 1. Requirements maturity (exclude Python requirements*.txt package manifests)
        req_hits = [
            p for p, lp in zip(paths, lower_paths)
            if any(s in lp for s in ("prd", "requirements.md", "requirement_spec", "spec.md", "specs/", "roadmap", "user_stor"))
            and not lp.endswith("requirements.txt")
        ][:6]
        req_score = self._evidence_curve(len(req_hits))
        req_ev = DimensionEvidence("requirements", req_score, self._status_for(req_score), req_hits, [] if req_score >= 55 else ["No formal PRD or executable specification files detected."])

        # 2. Architecture maturity
        arch_hits = find_matching(("architecture", "adr-", "decision", "diagram", "drawio", "manifest.json", "contracts"))
        arch_score = self._evidence_curve(len(arch_hits))
        arch_ev = DimensionEvidence("architecture", arch_score, self._status_for(arch_score), arch_hits, [] if arch_score >= 50 else ["Architecture specification or ADRs missing."])

        # 3. Codebase maturity
        manifests = find_matching(("package.json", "pyproject.toml", "requirements.txt", "go.mod", "cargo.toml", "pom.xml"))
        code_score = 0
        if code_files:
            code_score = min(100, 35 + min(40, len(code_files) * 4) + (20 if manifests else 0) + (5 if commits >= 5 else 0))
        code_ev = DimensionEvidence(
            "codebase",
            code_score,
            self._status_for(code_score),
            [f"{len(code_files)} source files", f"{commits} git commits"] + manifests[:3],
            [] if code_score >= 50 else ["Minimal or no structured source implementation found."],
        )

        # 4. Database maturity
        db_hits = find_matching(("alembic", "migrations/", "schema.sql", ".sql", "prisma", "database", "models/"))
        db_score = self._evidence_curve(len(db_hits))
        db_ev = DimensionEvidence("database", db_score, self._status_for(db_score), db_hits, [] if db_hits else ["No explicit schema or migration artifacts detected (acceptable if stateless)."])

        # 5. Testing maturity
        test_cfg = find_matching(("pytest.ini", "vitest.config", "jest.config", "playwright.config", "conftest.py"))
        test_score = min(100, (len(test_files) * 15) + (len(test_cfg) * 25))
        test_ev = DimensionEvidence(
            "testing",
            test_score,
            self._status_for(test_score),
            [f"{len(test_files)} test files"] + test_cfg[:3],
            [] if test_score >= 60 else ["Insufficient automated test coverage or test harness config."],
        )

        # 6. Security maturity
        sec_hits = find_matching(("security.md", "security", "threat_model", "codeowners", "dependabot", "audit", "rbac", "auth"))
        env_leaks = [p for p in paths if p.endswith(".env") and not p.endswith(".env.example")]
        sec_score = max(0, self._evidence_curve(len(sec_hits)) - (25 if env_leaks else 0))
        sec_gaps = []
        if not sec_hits:
            sec_gaps.append("No SECURITY.md, threat model, or security audit artifacts found.")
        if env_leaks:
            sec_gaps.append(f"Live .env files detected in workspace ({len(env_leaks)}); ensure excluded from VCS.")
        sec_ev = DimensionEvidence("security", sec_score, self._status_for(sec_score), sec_hits[:4], sec_gaps)

        # 7. Documentation maturity
        doc_hits = find_matching(("readme.md", "contributing.md", "changelog.md", "docs/", "runbook", "guide.md"))
        doc_score = self._evidence_curve(len(doc_hits))
        doc_ev = DimensionEvidence("documentation", doc_score, self._status_for(doc_score), doc_hits, [] if doc_score >= 55 else ["Core developer documentation (README/docs/CHANGELOG) is incomplete."])

        # 8. Infrastructure maturity
        infra_hits = find_matching(("dockerfile", "docker-compose", "k8s/", "helm", "terraform", ".github/workflows/", "nginx", "wrangler.toml"))
        infra_score = self._evidence_curve(len(infra_hits))
        infra_ev = DimensionEvidence("infrastructure", infra_score, self._status_for(infra_score), infra_hits, [] if infra_score >= 50 else ["No containerization, IaC, or CI workflow definitions detected."])

        # 9. Deployment maturity
        dep_hits = find_matching(("deploy", "release", "rollback", "docker-compose.prod", ".github/workflows/", "procfile"))
        dep_score = self._evidence_curve(len(dep_hits))
        dep_ev = DimensionEvidence("deployment", dep_score, self._status_for(dep_score), dep_hits, [] if dep_score >= 50 else ["No repeatable deployment or rollback pipeline detected."])

        # 10. Observability maturity
        obs_hits = find_matching(("prometheus", "grafana", "sentry", "opentelemetry", "telemetry", "monitoring/", "health", "metrics"))
        obs_score = self._evidence_curve(len(obs_hits))
        obs_ev = DimensionEvidence("observability", obs_score, self._status_for(obs_score), obs_hits, [] if obs_score >= 50 else ["No monitoring, metrics, or health telemetry artifacts detected."])

        # 11. Operational maturity (exclude .env.backup / image backups / substring collisions like NewsResearch)
        ops_hits = [
            p for p, lp in zip(paths, lower_paths)
            if any(s in lp for s in ("runbook", "recovery/", "incident", "/sre", "sre_", "operations", "disaster_recovery", "backup_script", "backup-"))
            and not lp.endswith((".backup", ".backup1", ".svg", ".png"))
        ][:6]
        ops_score = self._evidence_curve(len(ops_hits))
        ops_ev = DimensionEvidence("operations", ops_score, self._status_for(ops_score), ops_hits, [] if ops_score >= 50 else ["No backup, recovery, or operational runbooks detected."])

        # 12. Completeness (composite)
        all_dims = [req_ev, arch_ev, code_ev, db_ev, test_ev, sec_ev, doc_ev, infra_ev, dep_ev, obs_ev, ops_ev]
        comp_score = int(round(sum(d.score for d in all_dims) / len(all_dims)))
        comp_ev = DimensionEvidence(
            "completeness",
            comp_score,
            self._status_for(comp_score),
            [f"Composite average across 11 dimensions: {comp_score}/100"],
            [] if comp_score >= 75 else ["One or more lifecycle dimensions remain below production maturity."],
        )
        all_dims.append(comp_ev)

        # Evidence-based Stage 0..13 assignment (never trusting unverified claims)
        if not code_files and not req_hits and not doc_hits:
            stage_idx = 0  # STAGE_0_IDEA
        elif not code_files and not req_hits:
            stage_idx = 1  # STAGE_1_DISCOVERY
        elif not code_files and req_hits and not arch_hits:
            stage_idx = 2  # STAGE_2_REQUIREMENTS_AND_SPECIFICATION
        elif not code_files and arch_hits:
            stage_idx = 3  # STAGE_3_ARCHITECTURE_AND_DESIGN
        elif len(code_files) < 5:
            stage_idx = 4  # STAGE_4_FOUNDATION_AND_INITIAL_IMPLEMENTATION
        elif test_score < 40:
            stage_idx = 5  # STAGE_5_ACTIVE_DEVELOPMENT
        elif infra_score < 40:
            stage_idx = 7 if test_score >= 60 else 6
        elif sec_score < 50:
            stage_idx = 8  # STAGE_8_SECURITY_AND_PERFORMANCE_VALIDATION
        elif dep_score < 50:
            stage_idx = 9  # STAGE_9_RELEASE_PREPARATION
        elif obs_score < 50 or ops_score < 50:
            stage_idx = 10  # STAGE_10_PRODUCTION_DEPLOYMENT
        elif comp_score >= 80 and commits >= 20:
            stage_idx = 12  # STAGE_12_CONTINUOUS_IMPROVEMENT
        else:
            stage_idx = 11  # STAGE_11_OPERATIONS_AND_MONITORING

        assigned_stage = LIFECYCLE_STAGES[stage_idx]
        completed = LIFECYCLE_STAGES[:stage_idx]
        incomplete = LIFECYCLE_STAGES[stage_idx:]

        risks: List[str] = []
        next_actions: List[str] = []
        rec_lines: List[str] = []

        if claimed_stage and claimed_stage in LIFECYCLE_STAGES:
            if LIFECYCLE_STAGES.index(claimed_stage) > stage_idx:
                risks.append(
                    f"Claimed stage '{claimed_stage}' is not supported by repository evidence (verified at '{assigned_stage}')."
                )

        if test_score < 60:
            risks.append("Low automated test maturity increases regression risk.")
            next_actions.append("Establish automated unit and integration test suite with CI verification.")
            rec_lines.append("testing-qa")
        if sec_score < 60:
            risks.append("Security posture lacks verified policy/audit evidence or exposes local .env files.")
            next_actions.append("Run secret scan, add SECURITY.md, and validate auth/dependency controls.")
            rec_lines.append("security-engineering")
        if arch_score < 50:
            risks.append("Undocumented architecture slows onboarding and risks boundary drift.")
            next_actions.append("Document system architecture, component boundaries, and key ADRs.")
            rec_lines.append("architecture")
        if infra_score < 50 or dep_score < 50:
            next_actions.append("Add reproducible CI/CD pipeline, container/runtime definitions, and rollback plan.")
            rec_lines.append("infrastructure-devops")
        if obs_score < 50 or ops_score < 50:
            next_actions.append("Add health checks, monitoring telemetry, and operational recovery runbooks.")
            if "infrastructure-devops" not in rec_lines:
                rec_lines.append("infrastructure-devops")
        if not rec_lines:
            rec_lines = ["maintenance-continuous", "testing-qa", "security-engineering"]

        return MaturityAssessment(
            target_path=str(root),
            assigned_stage=assigned_stage,
            overall_maturity_score=round(float(comp_score), 1),
            dimensions={d.dimension: asdict(d) for d in all_dims},
            completed_stages=completed,
            incomplete_stages=incomplete,
            identified_risks=risks,
            recommended_next_actions=next_actions,
            recommended_production_lines=rec_lines,
            files_scanned=scanned,
        )
