"""
Unit and integration tests for Universal Product Intake, Evidence-Based Maturity Assessment,
11 Engineering Production Lines, Composable Product Profiles, Risk-Calibrated Quality Gates,
Universal Artifact Traceability, DAG Workflow Orchestration, Real Evaluator, and Universal CLI.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
import pytest

from core.artifact_manager import ArtifactManager
from core.maturity_assessor import MaturityAssessor
from core.product_intake import INTAKE_MODES, ProductIntakeEngine
from core.production_lines import ProductionLineRegistry
from core.real_evaluator import RealFactoryEvaluator
from core.workflow_engine import WorkflowCycleError, WorkflowOrchestrator, WorkflowStep

FACTORY_ROOT = Path(__file__).resolve().parent.parent


def test_universal_product_intake_all_modes_and_stack_detection(tmp_path: Path):
    repo = tmp_path / "acme-saas"
    repo.mkdir()
    (repo / "pyproject.toml").write_text('[project]\nname="acme"\n', encoding="utf-8")
    (repo / "Dockerfile").write_text("FROM python:3.12-slim\n", encoding="utf-8")
    (repo / "README.md").write_text("# Acme\n", encoding="utf-8")
    (repo / "tests").mkdir()

    intake = ProductIntakeEngine(registry_dir=tmp_path / "registered")
    assert len(INTAKE_MODES) == 7

    reg = intake.register_product(
        product_name="Acme Billing SaaS",
        description="Independent multi-tenant SaaS product",
        category="saas-platform",
        owner="acme-team",
        intake_mode="BROWNFIELD",
        repository_path=str(repo),
        risk_tier="HIGH",
    )
    assert reg.product_id == "acme-billing-saas"
    assert "Python" in reg.existing_stack
    assert "Docker" in reg.existing_stack
    assert reg.memory_namespace == "PRODUCT:acme-billing-saas"
    assert "infrastructure-devops" in reg.recommended_production_lines

    loaded = intake.get_product("acme-billing-saas")
    assert loaded["product_name"] == "Acme Billing SaaS"
    assert len(intake.list_products()) == 1


def test_maturity_assessor_evidence_based_and_rejects_unverified_claims(tmp_path: Path):
    assessor = MaturityAssessor()

    # 1. Empty greenfield folder -> STAGE_0_IDEA
    empty_dir = tmp_path / "idea-only"
    empty_dir.mkdir()
    res_empty = assessor.assess(empty_dir, claimed_stage="STAGE_10_PRODUCTION_DEPLOYMENT")
    assert res_empty.assigned_stage == "STAGE_0_IDEA"
    assert any("not supported by repository evidence" in r for r in res_empty.identified_risks)

    # 2. Well-structured repo with specs, architecture, code, tests, CI, security, monitoring
    mature_dir = tmp_path / "mature-app"
    for sub in ("src", "tests", "docs", "architecture", "migrations", ".github/workflows", "monitoring", "recovery"):
        (mature_dir / sub).mkdir(parents=True)
    for i in range(6):
        (mature_dir / "src" / f"mod_{i}.py").write_text("def run(): return True\n", encoding="utf-8")
    for i in range(5):
        (mature_dir / "tests" / f"test_mod_{i}.py").write_text("def test_ok(): assert True\n", encoding="utf-8")
    (mature_dir / "pyproject.toml").write_text('[project]\nname="mature"\n', encoding="utf-8")
    (mature_dir / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    (mature_dir / "README.md").write_text("# Mature\n", encoding="utf-8")
    (mature_dir / "CHANGELOG.md").write_text("# Changes\n", encoding="utf-8")
    (mature_dir / "SECURITY.md").write_text("# Security\n", encoding="utf-8")
    (mature_dir / "docs" / "PRD.md").write_text("# PRD\n", encoding="utf-8")
    (mature_dir / "docs" / "REQUIREMENTS.md").write_text("# Req\n", encoding="utf-8")
    (mature_dir / "architecture" / "ARCHITECTURE.md").write_text("# Arch\n", encoding="utf-8")
    (mature_dir / "architecture" / "ADR-001.md").write_text("# ADR\n", encoding="utf-8")
    (mature_dir / "Dockerfile").write_text("FROM python:3.12\n", encoding="utf-8")
    (mature_dir / ".github" / "workflows" / "deploy-ci.yml").write_text("name: CI\n", encoding="utf-8")
    (mature_dir / "monitoring" / "prometheus.yml").write_text("scrape_configs: []\n", encoding="utf-8")
    (mature_dir / "recovery" / "runbook.md").write_text("# Rollback\n", encoding="utf-8")

    res_mature = assessor.assess(mature_dir)
    assert res_mature.overall_maturity_score >= 60.0
    assert res_mature.assigned_stage in (
        "STAGE_9_RELEASE_PREPARATION",
        "STAGE_10_PRODUCTION_DEPLOYMENT",
        "STAGE_11_OPERATIONS_AND_MONITORING",
        "STAGE_12_CONTINUOUS_IMPROVEMENT",
    )

    # 3. Self-engineering check on software-factory itself
    res_self = assessor.assess(FACTORY_ROOT)
    assert res_self.files_scanned > 50
    assert res_self.overall_maturity_score > 65.0


def test_production_lines_profiles_and_risk_calibrated_gates():
    reg = ProductionLineRegistry()
    assert len(reg.list_production_lines()) == 11
    assert len(reg.list_profiles()) == 10

    composed = reg.compose_profile("fintech-platform", extra_lines=["modernization-refactoring"])
    line_ids = {l["id"] for l in composed["production_lines"]}
    assert "security-engineering" in line_ids
    assert "modernization-refactoring" in line_ids
    assert composed["risk_tier"] == "CRITICAL"

    # Risk-calibrated SECURITY gate: MEDIUM needs 2 checks, CRITICAL needs 4 checks
    med = reg.evaluate_lifecycle_gate(
        "SECURITY",
        {"secret_scan_passed": True, "dependency_scan_passed": True},
        risk_tier="MEDIUM",
    )
    assert med["status"] == "PASSED"

    crit_missing = reg.evaluate_lifecycle_gate(
        "SECURITY",
        {"secret_scan_passed": True, "dependency_scan_passed": True},
        risk_tier="CRITICAL",
    )
    assert crit_missing["status"] == "BLOCKED"
    assert "zero_critical_vulnerabilities" in crit_missing["missing_evidence"]


def test_artifact_traceability_and_dag_workflow_orchestrator(tmp_path: Path):
    mgr = ArtifactManager(storage_path=tmp_path / "artifacts.json")
    mgr.register_or_update("REQ-1", "demo", "product-discovery", "REQUIREMENT", "User Auth", "specs/auth.md", "analyst", status="VERIFIED", verification_status="VERIFIED")
    mgr.register_or_update("IMPL-1", "demo", "backend-engineering", "IMPLEMENTATION", "Auth Service", "src/auth.py", "backend", dependencies=["REQ-1"], status="VERIFIED", verification_status="VERIFIED")
    mgr.register_or_update("TEST-1", "demo", "testing-qa", "TEST", "Auth Tests", "tests/test_auth.py", "qa", dependencies=["IMPL-1"], status="VERIFIED", verification_status="VERIFIED")
    mgr.register_or_update("VER-1", "demo", "testing-qa", "VERIFICATION", "QA Signoff", "evidence/qa.json", "verifier", dependencies=["TEST-1"], status="VERIFIED", verification_status="VERIFIED")
    mgr.register_or_update("REL-1", "demo", "infrastructure-devops", "RELEASE", "v1.0.0", "CHANGELOG.md", "sre", dependencies=["VER-1"], status="VERIFIED", verification_status="VERIFIED")

    trace = mgr.validate_release_traceability("demo", "REL-1")
    assert trace["traceable"] is True
    assert trace["missing_categories"] == []

    # Cross-product artifact dependency is forbidden
    mgr.register_or_update("REQ-OTHER", "other-prod", "product-discovery", "REQUIREMENT", "Other", "x.md", "a")
    with pytest.raises(PermissionError):
        mgr.register_or_update("IMPL-BAD", "demo", "backend-engineering", "IMPLEMENTATION", "Bad", "y.py", "b", dependencies=["REQ-OTHER"])

    # DAG Workflow Orchestrator: parallel waves + approval pause + cycle detection
    orch = WorkflowOrchestrator(history_path=tmp_path / "wf.jsonl")
    steps = [
        WorkflowStep("arch", "Architecture", "architecture", "architecture-agent"),
        WorkflowStep("fe", "Frontend", "frontend-engineering", "frontend-engineer", dependencies=["arch"]),
        WorkflowStep("be", "Backend", "backend-engineering", "backend-engineer", dependencies=["arch"]),
        WorkflowStep("rel", "Release", "infrastructure-devops", "infrastructure-engineer", dependencies=["fe", "be"], requires_approval=True),
    ]
    waves = orch.compute_execution_waves(steps)
    assert [[s.step_id for s in w] for w in waves] == [["arch"], ["be", "fe"], ["rel"]]

    # Pauses on unapproved release step
    run1 = orch.execute_workflow("wf-1", "demo", steps, executors={"*": lambda s, c: {"ok": True}})
    assert run1["status"] == "PAUSED_FOR_APPROVAL"
    assert run1["step_results"]["rel"]["status"] == "AWAITING_APPROVAL"

    # Completes when approved
    run2 = orch.execute_workflow("wf-2", "demo", steps, executors={"*": lambda s, c: {"ok": True}}, approved_steps={"rel"})
    assert run2["status"] == "COMPLETED"

    # Detects cycle
    cyc_steps = [
        WorkflowStep("a", "A", "architecture", "architecture-agent", dependencies=["b"]),
        WorkflowStep("b", "B", "architecture", "architecture-agent", dependencies=["a"]),
    ]
    with pytest.raises(WorkflowCycleError):
        orch.compute_execution_waves(cyc_steps)


def test_real_evaluator_and_universal_cli():
    report = RealFactoryEvaluator(FACTORY_ROOT).run_all()
    assert report["benchmarks"]["task_classification"]["accuracy"] == 1.0
    assert report["benchmarks"]["model_routing"]["pass_rate"] == 1.0
    assert report["benchmarks"]["knowledge_graph_isolation"]["pass_rate"] == 1.0
    assert report["benchmarks"]["context_efficiency"]["within_budget"] is True

    # CLI smoke checks
    for cmd in (
        [sys.executable, str(FACTORY_ROOT / "factory.py"), "classify", "Design PostgreSQL migration"],
        [sys.executable, str(FACTORY_ROOT / "factory.py"), "route-model", "Refactor module", "--conserve-quota"],
        [sys.executable, str(FACTORY_ROOT / "factory.py"), "lines", "list"],
        [sys.executable, str(FACTORY_ROOT / "factory.py"), "self-eval"],
    ):
        proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
        parsed = json.loads(proc.stdout)
        assert isinstance(parsed, (dict, list))
