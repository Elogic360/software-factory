# SPDX-License-Identifier: Apache-2.0
"""
Regression and release-readiness tests covering:
  - Workstream A: LicenseAuditor (directory + archive) & Apache-2.0 DocumentWorkflowAdapter
  - Workstream B: Non-destructive public export staging excluding restricted/IM files
  - Workstream D: Subject Factor gateway version mismatch & exception resilience
  - Workstream E: Real isolated CapabilityInstaller execution (success, failure, timeout, env isolation),
                  GoldenProjectRunner real filesystem verification, and RealFactoryEvaluator metric taxonomy
"""
from __future__ import annotations

import os
import sys
import zipfile
from pathlib import Path
import pytest

from core.capability_installer import CapabilityInstaller
from core.document_workflow_adapter import DocumentWorkflowAdapter
from core.eval_harness import EvalHarness
from core.golden_projects import GoldenProjectRunner
from core.license_auditor import LicenseAuditor
from core.real_evaluator import RealFactoryEvaluator
from core.subject_factor_adapter import (
    AdapterHealth,
    SubjectFactorContract,
    SubjectFactorGateway,
    UnavailableSubjectFactorAdapter,
)

FACTORY_ROOT = Path(__file__).resolve().parent.parent


def test_license_auditor_detects_restricted_tos_and_zero_copyleft(tmp_path: Path):
    auditor = LicenseAuditor()
    report = auditor.audit_directory(FACTORY_ROOT)
    assert report.apache_license_verified is True
    assert report.notice_present is True
    assert report.third_party_inventory_present is True
    # Zero GPL/AGPL anywhere in repo
    assert report.copyleft_files == []
    # Correctly preserves the 12 Apache-2.0 Anthropic skills
    assert len(report.approved_anthropic_apache_skills) == 12
    # Either unpruned working tree (24 ToS dirs) or pruned public release tree (0 ToS dirs & clean)
    if len(report.restricted_tos_files) == 0:
        assert report.integral_market_assets == []
        assert report.public_release_clean is True
    else:
        assert len(report.restricted_tos_files) == 24
        assert report.public_release_clean is False

    # Always verify ToS detection on a synthetic mini-repo
    mini = tmp_path / "mini_tos"
    (mini / "integrations" / "anthropic-skills" / "skills" / "docx").mkdir(parents=True)
    (mini / "LICENSE").write_text((FACTORY_ROOT / "LICENSE").read_text(encoding="utf-8"), encoding="utf-8")
    (mini / "NOTICE").write_text("Notice", encoding="utf-8")
    (mini / "THIRD_PARTY_LICENSES.md").write_text("TP", encoding="utf-8")
    (mini / "integrations" / "anthropic-skills" / "skills" / "docx" / "LICENSE.txt").write_text(
        "Governed by Commercial Terms of Service. Source-available, not open source.\n",
        encoding="utf-8",
    )
    mini_rep = auditor.audit_directory(mini)
    assert len(mini_rep.restricted_tos_files) == 1
    assert mini_rep.public_release_clean is False


def test_public_export_staging_produces_clean_tree(tmp_path: Path):
    sys.path.insert(0, str(FACTORY_ROOT / "scripts"))
    import prepare_public_tree  # type: ignore

    # Build a representative mini-repo containing both core files and restricted/IM blockers
    src = tmp_path / "src_repo"
    (src / "core").mkdir(parents=True)
    (src / "core" / "sample.py").write_text("# clean\n", encoding="utf-8")
    (src / "LICENSE").write_text((FACTORY_ROOT / "LICENSE").read_text(encoding="utf-8"), encoding="utf-8")
    (src / "NOTICE").write_text("Notice\n", encoding="utf-8")
    (src / "THIRD_PARTY_LICENSES.md").write_text("# Third Party\n", encoding="utf-8")
    # Add restricted Anthropic ToS & Integral Market files
    bad_anthropic = src / "integrations" / "anthropic-skills" / "skills" / "docx"
    bad_anthropic.mkdir(parents=True)
    (bad_anthropic / "LICENSE.txt").write_text("Anthropic's Consumer Terms of Service\n", encoding="utf-8")
    (src / "intelligence").mkdir()
    (src / "intelligence" / "index.ts").write_text("// private IM\n", encoding="utf-8")

    # Source tree is NOT clean
    assert LicenseAuditor().audit_directory(src).public_release_clean is False

    # Staged export IS 100% clean
    export_dir = tmp_path / "public_export"
    res = prepare_public_tree.stage_public_export(src, export_dir)
    assert res["license_audit"]["public_release_clean"] is True
    assert not (export_dir / "intelligence").exists()
    assert not (export_dir / "integrations" / "anthropic-skills" / "skills" / "docx").exists()


def test_document_workflow_adapter_ooxml_and_pdf(tmp_path: Path):
    adapter = DocumentWorkflowAdapter()
    backends = adapter.probe_available_backends()
    assert set(backends.keys()) == {"docx", "pdf", "pptx", "xlsx"}
    assert all(v["stdlib_baseline"] is True for v in backends.values())

    # Valid minimal DOCX (OOXML ZIP)
    docx_path = tmp_path / "sample.docx"
    with zipfile.ZipFile(docx_path, "w") as zf:
        zf.writestr("word/document.xml", "<w:document xmlns:w='http://example.com'><w:p><w:t>Hello Software Factory</w:t></w:p></w:document>")
    res_docx = adapter.inspect_document(docx_path)
    assert res_docx.valid_container is True
    assert "Hello Software Factory" in res_docx.extracted_text_preview

    # Valid minimal PPTX
    pptx_path = tmp_path / "deck.pptx"
    with zipfile.ZipFile(pptx_path, "w") as zf:
        zf.writestr("ppt/slides/slide1.xml", "<p:sld xmlns:p='http://example.com'><a:t xmlns:a='http://example.com'>Slide One</a:t></p:sld>")
    res_pptx = adapter.inspect_document(pptx_path)
    assert res_pptx.valid_container is True and res_pptx.metadata["slide_count"] == 1

    # Valid minimal XLSX
    xlsx_path = tmp_path / "sheet.xlsx"
    with zipfile.ZipFile(xlsx_path, "w") as zf:
        zf.writestr("xl/sharedStrings.xml", "<sst><si><t>Revenue</t></si></sst>")
        zf.writestr("xl/worksheets/sheet1.xml", "<worksheet/>")
    res_xlsx = adapter.inspect_document(xlsx_path)
    assert res_xlsx.valid_container is True and res_xlsx.metadata["sheet_count"] == 1

    # Valid minimal PDF
    pdf_path = tmp_path / "doc.pdf"
    pdf_path.write_bytes(b"%PDF-1.7\n1 0 obj << /Type /Page >> (Factory Report Text) endobj\n%%EOF\n")
    res_pdf = adapter.inspect_document(pdf_path)
    assert res_pdf.valid_container is True
    assert res_pdf.metadata["pdf_version"] == "1.7"
    assert "Factory Report Text" in res_pdf.extracted_text_preview


def test_capability_installer_isolated_execution_timeout_and_license_policy(tmp_path: Path):
    installer = CapabilityInstaller(sandbox_dir=str(tmp_path / "sandbox"))

    # GPL-3.0 is rejected under Apache-2.0 dependency policy
    gpl_res = installer.process_and_verify({"id": "gpl-pkg", "license": "GPL-3.0", "installation": {"command": "echo ok"}})
    assert gpl_res["license_verified"] is False
    assert gpl_res["verification_status"] == "FAILED"

    # Execution disabled without explicit permission
    denied = installer.execute_isolated_healthcheck("echo hi", allow_execution=False)
    assert denied["executed"] is False and denied["passed"] is False

    # Destructive command blocked even with allow_execution=True
    blocked = installer.execute_isolated_healthcheck("rm -rf /", allow_execution=True)
    assert blocked["executed"] is False and blocked["execution_mode"] == "BLOCKED_BY_CONSTITUTION_GUARD"

    # Real isolated execution succeeds and does NOT inherit host secrets
    os.environ["SF_TEST_SECRET_DO_NOT_LEAK"] = "super_secret_token"
    try:
        ok = installer.execute_isolated_healthcheck(
            f"{sys.executable} -c \"import os; print(os.environ.get('SF_TEST_SECRET_DO_NOT_LEAK', 'ISOLATED'))\"",
            allow_execution=True,
            timeout_seconds=5.0,
        )
        assert ok["executed"] is True and ok["passed"] is True
        assert ok["stdout"] == "ISOLATED"
    finally:
        os.environ.pop("SF_TEST_SECRET_DO_NOT_LEAK", None)

    # Real timeout enforcement
    timed_out = installer.execute_isolated_healthcheck(
        f"{sys.executable} -c \"import time; time.sleep(2)\"",
        allow_execution=True,
        timeout_seconds=0.2,
    )
    assert timed_out["passed"] is False and timed_out.get("timed_out") is True


def test_golden_projects_and_evaluator_honest_classification(tmp_path: Path):
    # Legacy EvalHarness is explicitly marked SIMULATED_LEGACY
    legacy_rep = EvalHarness().evaluate_task("demo", "agent", k=2)
    assert legacy_rep.measurement_type == "SIMULATED_LEGACY"

    # RealFactoryEvaluator classifies measured vs heuristic vs unavailable metrics explicitly
    real_rep = RealFactoryEvaluator(FACTORY_ROOT).run_all()
    cls = real_rep["metric_classifications"]
    assert cls["task_classification"] == "REAL_MEASURED"
    assert cls["context_efficiency"] == "HEURISTIC_TOKEN_ESTIMATE"
    assert cls["live_provider_token_usage"] == "UNAVAILABLE_TELEMETRY"
    assert cls["live_antigravity_quota_percentages"] == "UNAVAILABLE_TELEMETRY"

    # GoldenProjectRunner distinguishes simulated vs real filesystem verification
    sim = GoldenProjectRunner.run_archetype_simulation("rest_api")
    assert sim["execution_mode"] == "SIMULATED_MANIFEST_CHECK"

    real_verify = GoldenProjectRunner.verify_scaffolded_archetype("rest_api", tmp_path)
    assert real_verify["execution_mode"] == "REAL_FILESYSTEM_VERIFICATION"
    assert real_verify["verified"] is True


def test_subject_factor_gateway_version_mismatch_resilience():
    class IncompatibleV2Adapter(SubjectFactorContract):
        adapter_name = "future-v2"
        contract_version = "2.0.0"

        def health_check(self) -> AdapterHealth:
            return AdapterHealth(self.adapter_name, "HEALTHY", self.contract_version, ["context_retrieval"])

        def supported_capabilities(self):
            return {"context_retrieval"}

    gw = SubjectFactorGateway(primary_adapter=IncompatibleV2Adapter(), fallback_adapters=[UnavailableSubjectFactorAdapter()])
    resp = gw.retrieve_context("test", namespace="PRODUCT:demo")
    assert resp["items"] == []
    assert any("incompatible contract 2.0.0" in n for n in resp["degraded_notes"])
