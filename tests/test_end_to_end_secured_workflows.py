# SPDX-License-Identifier: Apache-2.0
"""
End-to-End Secured Engineering Workflows, Two-Product Runtime Isolation Proof,
and Exhaustive 25-Directory Third-Party Restriction Regression Suite.

Validates:
  - Workflow A: Existing product analysis (register -> inspect -> assess -> plan)
  - Workflow B: External skill discovery, inspection, install, authorized bwrap
                execution, 2-product negative escape proof, disable & removal
  - Workflow C: Controlled engineering change through full SecuredEngineeringPipeline
                (classifier -> router -> context -> prompt -> orchestrator -> harness
                 -> bwrap isolation -> loop -> artifacts -> provenance -> KG)
  - Workflow D: Failure recovery (bounded retry recovery + bounded failure without
                workspace corruption)
  - Regression: All 24 Anthropic ToS directories remain strictly BLOCKED (zero bypass),
                doc-coauthoring remains UNLICENSED/held, and all 12 Apache-2.0 Anthropic
                skills remain ALLOWED_WITH_CONDITIONS with attribution.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.execution_harness import ApprovalRecord
from core.external_skill_manager import (
    ExternalSkillManager,
    SkillPolicyBlockedError,
    SkillSecurityError,
)
from core.maturity_assessor import MaturityAssessor
from core.product_intake import ProductIntakeEngine
from core.secured_pipeline import SecuredEngineeringPipeline
from core.skill_policy_engine import SkillPolicyEngine

REPO_ROOT = Path(__file__).resolve().parent.parent

ALL_24_TOS_DIRS = [
    # 4 primary Anthropic ToS directories
    "integrations/anthropic-skills/skills/docx",
    "integrations/anthropic-skills/skills/pdf",
    "integrations/anthropic-skills/skills/pptx",
    "integrations/anthropic-skills/skills/xlsx",
    # 20 mirrored *-official copies in antigravity-skills
    "integrations/antigravity-skills/skills/docx-official",
    "integrations/antigravity-skills/skills/pdf-official",
    "integrations/antigravity-skills/skills/pptx-official",
    "integrations/antigravity-skills/skills/xlsx-official",
    "integrations/antigravity-skills/plugins/antigravity-awesome-skills/skills/docx-official",
    "integrations/antigravity-skills/plugins/antigravity-awesome-skills/skills/pdf-official",
    "integrations/antigravity-skills/plugins/antigravity-awesome-skills/skills/pptx-official",
    "integrations/antigravity-skills/plugins/antigravity-awesome-skills/skills/xlsx-official",
    "integrations/antigravity-skills/plugins/antigravity-awesome-skills-claude/skills/docx-official",
    "integrations/antigravity-skills/plugins/antigravity-awesome-skills-claude/skills/pdf-official",
    "integrations/antigravity-skills/plugins/antigravity-awesome-skills-claude/skills/pptx-official",
    "integrations/antigravity-skills/plugins/antigravity-awesome-skills-claude/skills/xlsx-official",
    "integrations/antigravity-skills/plugins/antigravity-bundle-aas-documents-presentations/skills/docx-official",
    "integrations/antigravity-skills/plugins/antigravity-bundle-aas-documents-presentations/skills/pdf-official",
    "integrations/antigravity-skills/plugins/antigravity-bundle-aas-documents-presentations/skills/pptx-official",
    "integrations/antigravity-skills/plugins/antigravity-bundle-aas-documents-presentations/skills/xlsx-official",
    "integrations/antigravity-skills/plugins/antigravity-bundle-documents-presentations/skills/docx-official",
    "integrations/antigravity-skills/plugins/antigravity-bundle-documents-presentations/skills/pdf-official",
    "integrations/antigravity-skills/plugins/antigravity-bundle-documents-presentations/skills/pptx-official",
    "integrations/antigravity-skills/plugins/antigravity-bundle-documents-presentations/skills/xlsx-official",
]

ALL_12_APACHE_ANTHROPIC_SKILLS = [
    "integrations/anthropic-skills/skills/algorithmic-art",
    "integrations/anthropic-skills/skills/brand-guidelines",
    "integrations/anthropic-skills/skills/canvas-design",
    "integrations/anthropic-skills/skills/claude-api",
    "integrations/anthropic-skills/skills/frontend-design",
    "integrations/anthropic-skills/skills/internal-comms",
    "integrations/anthropic-skills/skills/mcp-builder",
    "integrations/anthropic-skills/skills/skill-creator",
    "integrations/anthropic-skills/skills/slack-gif-creator",
    "integrations/anthropic-skills/skills/theme-factory",
    "integrations/anthropic-skills/skills/web-artifacts-builder",
    "integrations/anthropic-skills/skills/webapp-testing",
]


def test_workflow_a_existing_product_analysis(tmp_path: Path):
    """Workflow A: Register existing brownfield repository -> inspect -> assess -> plan."""
    repo = tmp_path / "sample-payments-api"
    (repo / "src").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "pyproject.toml").write_text('[project]\nname = "sample-payments-api"\nversion = "1.0.0"\n', encoding="utf-8")
    (repo / "README.md").write_text("# Sample Payments API\n", encoding="utf-8")
    (repo / "Dockerfile").write_text("FROM python:3.12-slim\n", encoding="utf-8")
    (repo / "src" / "service.py").write_text("def charge(amount: int) -> int:\n    return amount\n", encoding="utf-8")
    (repo / "tests" / "test_service.py").write_text("def test_charge():\n    assert True\n", encoding="utf-8")

    intake = ProductIntakeEngine(registry_dir=tmp_path / "registered")
    reg = intake.register_product(
        product_name="Sample Payments API",
        description="Synthetic brownfield payment microservice for E2E analysis",
        category="backend-service",
        owner="platform-team",
        intake_mode="BROWNFIELD",
        repository_path=str(repo),
    )
    assert reg.product_id == "sample-payments-api"
    assert "Python" in reg.existing_stack
    assert "Docker" in reg.existing_stack
    assert "infrastructure-devops" in reg.recommended_production_lines
    assert reg.memory_namespace == "PRODUCT:sample-payments-api"

    assessor = MaturityAssessor()
    assessment = assessor.assess(repo)
    assert len(assessment.dimensions) == 12
    assert assessment.files_scanned >= 5
    assert assessment.assigned_stage.startswith("STAGE_")
    assert len(assessment.recommended_production_lines) >= 1


def test_workflow_b_external_skill_lifecycle_and_two_product_isolation(tmp_path: Path):
    """Workflow B: Discover -> inspect -> install -> isolate execute -> prove 2-product isolation -> remove."""
    product_a = tmp_path / "integral-market-validation"
    product_b = tmp_path / "acme-billing-service"
    product_a.mkdir()
    product_b.mkdir()

    (product_a / "app.py").write_text("SERVICE = 'integral-market-validation'\n", encoding="utf-8")
    secret_b = product_b / "PRIVATE_BILLING_KEYS.txt"
    secret_b.write_text("STRIPE_LIVE_KEY=sk_live_product_b_secret", encoding="utf-8")

    mgr_a = ExternalSkillManager(product_root=product_a, product_id="integral-market-validation")
    mgr_b = ExternalSkillManager(product_root=product_b, product_id="acme-billing-service")

    apache_skill_dir = REPO_ROOT / "integrations" / "anthropic-skills" / "skills" / "mcp-builder"
    assert apache_skill_dir.exists()

    # 1. Inspect before installing
    inspection = mgr_a.inspect_skill(str(apache_skill_dir), source_type="local_directory")
    assert inspection["inspection"]["license_inspection"]["license_identifier"] == "Apache-2.0"

    # 2. Install strictly into Product A
    manifest = mgr_a.install_skill(
        source_uri=str(apache_skill_dir),
        source_type="local_directory",
        skill_id="anthropic-mcp-builder",
    )
    assert manifest["factory_metadata"]["authorized_to_execute"] is False
    assert len(mgr_a.list_installed()) == 1
    assert len(mgr_b.list_installed()) == 0  # Product B completely unaffected

    # 3. Installed != Authorized -> execution MUST fail
    with pytest.raises(SkillSecurityError, match="NOT authorized_to_execute"):
        mgr_a.execute_skill_check("anthropic-mcp-builder", ["/usr/bin/python3", "-c", "print('nope')"])

    # 4. Authorize execution in Product A and run active multi-product escape probe inside bwrap
    mgr_a.authorize_execution("anthropic-mcp-builder", approved_by="security-lead@example.org", reason="Audit complete")

    host_home = str(Path.home())
    probe = (
        "import json, socket; from pathlib import Path\n"
        f"home_vis = Path({host_home!r}).exists()\n"
        f"prod_b_vis = Path({str(secret_b)!r}).exists()\n"
        "prod_a_ok = 'integral-market-validation' in Path('/workspace/app.py').read_text()\n"
        "try:\n"
        "    Path('/workspace/ro_escape.txt').write_text('x')\n"
        "    ro_write = True\n"
        "except OSError:\n"
        "    ro_write = False\n"
        "try:\n"
        "    s = socket.create_connection(('1.1.1.1', 80), timeout=1)\n"
        "    s.close()\n"
        "    net_ok = True\n"
        "except OSError:\n"
        "    net_ok = False\n"
        "print(json.dumps({'home_vis': home_vis, 'prod_b_vis': prod_b_vis, "
        "'prod_a_ok': prod_a_ok, 'ro_write': ro_write, 'net_ok': net_ok}))\n"
    )
    exec_res = mgr_a.execute_skill_check(
        "anthropic-mcp-builder",
        ["/usr/bin/python3", "-c", probe],
        profile_id="READ_ONLY",
    )
    assert exec_res["passed"] is True
    assert exec_res["backend_used"] == "bwrap_linux_ns"
    assert exec_res["filesystem_isolated"] is True
    assert exec_res["network_isolated"] is True

    evidence = json.loads(exec_res["stdout"])
    assert evidence["prod_a_ok"] is True
    assert evidence["home_vis"] is False
    assert evidence["prod_b_vis"] is False
    assert evidence["ro_write"] is False
    assert evidence["net_ok"] is False

    # 5. Disable skill -> execution MUST be blocked
    mgr_a.set_enabled("anthropic-mcp-builder", False)
    with pytest.raises(SkillSecurityError, match="disabled"):
        mgr_a.execute_skill_check("anthropic-mcp-builder", ["/usr/bin/python3", "-c", "print('blocked')"])

    # 6. Remove skill -> clean deletion in Product A, Product B untouched
    rem = mgr_a.remove_skill("anthropic-mcp-builder", purge_snapshots=True)
    assert rem["removed"] is True
    assert mgr_a.list_installed() == []
    assert secret_b.read_text(encoding="utf-8") == "STRIPE_LIVE_KEY=sk_live_product_b_secret"


def test_workflow_c_controlled_engineering_change_full_pipeline(tmp_path: Path):
    """Workflow C: Plan -> execute controlled fix & unit test in bwrap -> artifacts -> provenance -> KG."""
    prod = tmp_path / "calc-service"
    prod.mkdir()
    (prod / "calc.py").write_text("def add(a, b):\n    return a - b  # intentional bug\n", encoding="utf-8")
    (prod / "test_calc.py").write_text(
        "import unittest\nfrom calc import add\n\n"
        "class TestCalc(unittest.TestCase):\n"
        "    def test_add(self):\n"
        "        self.assertEqual(add(2, 3), 5)\n\n"
        "if __name__ == '__main__':\n"
        "    unittest.main()\n",
        encoding="utf-8",
    )

    pipeline = SecuredEngineeringPipeline(product_root=prod, product_id="calc-service")
    fix_and_test_cmd = (
        "/usr/bin/python3 -c \""
        "from pathlib import Path; "
        "Path('/workspace/calc.py').write_text('def add(a, b):\\n    return a + b\\n'); "
        "import subprocess, sys; "
        "sys.exit(subprocess.call(['/usr/bin/python3', '-m', 'unittest', 'discover', '-s', '/workspace']))"
        "\""
    )
    res = pipeline.execute_secured_task(
        task_id="TASK-CALC-FIX-001",
        request="Fix bug in add() function and run unit tests for calc-service",
        command=fix_and_test_cmd,
        profile_id="BUILD_EXECUTION",
        author_identity="Jane Dev <jane@example.org>",
        reviewer_identities=["Alex Reviewer <alex@example.org>"],
        human_approval=ApprovalRecord(
            approved_by="Alex Reviewer <alex@example.org>",
            scope="calc-service bug fix",
            reason="Verified controlled unit test run",
        ),
    )

    assert res["status"] == "COMPLETED"
    assert len(res["isolation_runs"]) == 1
    iso = res["isolation_runs"][0]
    assert iso["backend_used"] == "bwrap_linux_ns"
    assert iso["filesystem_isolated"] is True
    assert iso["network_isolated"] is True
    assert iso["passed"] is True
    assert "return a + b" in (prod / "calc.py").read_text(encoding="utf-8")

    # Verify traceable artifacts, provenance ledger, and isolated KnowledgeGraph sync
    assert len(res["artifact_ids"]) == 3
    assert res["provenance_id"] == "PROV-TASK-CALC-FIX-001"
    assert res["knowledge_graph_sync"]["namespace"] == "PRODUCT:calc-service"
    assert res["knowledge_graph_sync"]["entity_id"]
    assert (pipeline.state_dir / "artifacts_ledger.json").exists()
    assert (pipeline.state_dir / "provenance_events.jsonl").exists()
    assert (pipeline.state_dir / "runtime_isolation_audit.jsonl").exists()
    assert (pipeline.state_dir / "knowledge_graph.json").exists()


def test_workflow_d_failure_recovery_and_bounded_exhaustion(tmp_path: Path):
    """Workflow D: Controlled failure -> bounded retry recovery + clean bounded failure without corruption."""
    prod = tmp_path / "recovery-service"
    prod.mkdir()
    baseline_file = prod / "critical_data.txt"
    baseline_file.write_text("IMMUTABLE_BASELINE_STATE", encoding="utf-8")

    pipeline = SecuredEngineeringPipeline(product_root=prod, product_id="recovery-service")

    # Part 1: Fails on attempt 1, recovers cleanly on retry 1
    res_rec = pipeline.execute_secured_task(
        task_id="TASK-RECOVER-001",
        request="Run health verification with controlled retry recovery",
        command="/usr/bin/python3 -c 'import sys; sys.stderr.write(\"transient failure\"); sys.exit(1)'",
        recovery_command="/usr/bin/python3 -c 'print(\"recovered_ok\")'",
        profile_id="READ_ONLY",
        max_retries=2,
    )
    assert res_rec["status"] == "COMPLETED"
    assert res_rec["loop_result"]["retries_used"] == 1
    assert len(res_rec["isolation_runs"]) == 2
    assert res_rec["isolation_runs"][0]["passed"] is False
    assert res_rec["isolation_runs"][1]["passed"] is True

    # Part 2: Persistent failure exhausts bounded retries cleanly without corrupting workspace
    res_fail = pipeline.execute_secured_task(
        task_id="TASK-EXHAUST-002",
        request="Run failing check to verify bounded retry exhaustion and workspace integrity",
        command="/usr/bin/python3 -c 'import sys; sys.stderr.write(\"hard failure\"); sys.exit(2)'",
        profile_id="READ_ONLY",
        max_retries=1,
    )
    assert res_fail["status"] == "FAILED_MAX_RETRIES"
    assert res_fail["loop_result"]["retries_used"] == 1
    assert baseline_file.read_text(encoding="utf-8") == "IMMUTABLE_BASELINE_STATE"
    audit_lines = (pipeline.state_dir / "runtime_isolation_audit.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(audit_lines) >= 4


def test_all_24_tos_directories_blocked_even_with_owner_approval(tmp_path: Path):
    """Regression: ALL 24 Anthropic ToS dirs (when present) and ToS fixtures remain strictly BLOCKED."""
    assert len(ALL_24_TOS_DIRS) == 24
    prod = tmp_path / "regression_prod"
    prod.mkdir()
    mgr = ExternalSkillManager(product_root=prod, product_id="regression-prod")
    engine = SkillPolicyEngine()

    # Always verify against a synthetic ToS-restricted directory (portable after public pruning)
    tos_fixture = tmp_path / "tos_fixture"
    tos_fixture.mkdir()
    (tos_fixture / "LICENSE.txt").write_text(
        "Copyright 2025 Example Corp. Subject to Commercial Terms of Service. Source-available, not open source.\n",
        encoding="utf-8",
    )
    (tos_fixture / "SKILL.md").write_text("---\nname: tos-fixture\n---\n", encoding="utf-8")
    lic_fx = engine.inspect_directory_license(tos_fixture)
    assert lic_fx.license_class == "TOS_RESTRICTED"
    for op in ("DOWNLOAD", "LOCAL_INSTALL", "LOCAL_EXECUTE", "PUBLIC_REDISTRIBUTION", "FACTORY_PACKAGE_INCLUSION"):
        assert engine.evaluate(lic_fx.license_class, op, license_identifier=lic_fx.license_identifier).outcome == "BLOCKED"
    with pytest.raises(SkillPolicyBlockedError):
        mgr.install_skill(source_uri=str(tos_fixture), source_type="local_directory", owner_approval="repo-owner@example.org")

    for rel_dir in ALL_24_TOS_DIRS:
        abs_dir = REPO_ROOT / rel_dir
        if not abs_dir.exists():
            continue
        lic = engine.inspect_directory_license(abs_dir)
        assert lic.license_class == "TOS_RESTRICTED", f"Misclassified {rel_dir}: {lic}"

        for op in ("DOWNLOAD", "LOCAL_INSTALL", "LOCAL_EXECUTE", "PUBLIC_REDISTRIBUTION", "FACTORY_PACKAGE_INCLUSION"):
            dec = engine.evaluate(lic.license_class, op, license_identifier=lic.license_identifier)
            assert dec.outcome == "BLOCKED", f"Expected BLOCKED for {rel_dir} op={op}, got {dec.outcome}"

        # Even with owner_approval provided, ExternalSkillManager MUST NOT bypass ToS block
        with pytest.raises(SkillPolicyBlockedError):
            mgr.install_skill(
                source_uri=str(abs_dir),
                source_type="local_directory",
                skill_id=f"blocked-{abs_dir.name}",
                owner_approval="repo-owner@example.org",
            )

    assert mgr.list_installed() == []


def test_doc_coauthoring_unlicensed_held_and_12_apache2_skills_permitted(tmp_path: Path):
    """Regression: unlicensed skills stay UNLICENSED/blocked; all 12 Apache-2.0 Anthropic skills allowed."""
    engine = SkillPolicyEngine()

    # Always verify unlicensed handling via fixture (portable after public pruning)
    unlic_fx = tmp_path / "unlicensed_fixture"
    unlic_fx.mkdir()
    (unlic_fx / "SKILL.md").write_text("---\nname: unlicensed-fixture\n---\n", encoding="utf-8")
    lic_fx = engine.inspect_directory_license(unlic_fx)
    assert lic_fx.license_class == "UNLICENSED"
    assert engine.evaluate(lic_fx.license_class, "LOCAL_INSTALL", license_identifier=lic_fx.license_identifier).outcome in (
        "BLOCKED",
        "REQUIRES_LEGAL_REVIEW",
    )

    doc_co = REPO_ROOT / "integrations" / "anthropic-skills" / "skills" / "doc-coauthoring"
    if doc_co.exists():
        lic_doc = engine.inspect_directory_license(doc_co)
        assert lic_doc.license_class == "UNLICENSED"
        dec_doc = engine.evaluate(lic_doc.license_class, "LOCAL_INSTALL", license_identifier=lic_doc.license_identifier)
        assert dec_doc.outcome in ("BLOCKED", "REQUIRES_LEGAL_REVIEW")

    assert len(ALL_12_APACHE_ANTHROPIC_SKILLS) == 12
    for rel_dir in ALL_12_APACHE_ANTHROPIC_SKILLS:
        abs_dir = REPO_ROOT / rel_dir
        assert abs_dir.exists(), f"Missing Apache-2.0 Anthropic skill: {rel_dir}"
        lic = engine.inspect_directory_license(abs_dir)
        assert lic.license_class == "OPEN_SOURCE", f"Expected OPEN_SOURCE for {rel_dir}, got {lic}"
        assert lic.license_identifier == "Apache-2.0"
        dec = engine.evaluate(lic.license_class, "LOCAL_INSTALL", license_identifier=lic.license_identifier)
        assert dec.outcome == "ALLOWED_WITH_CONDITIONS"
