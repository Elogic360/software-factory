# SPDX-License-Identifier: Apache-2.0
"""
Comprehensive tests for the Software Factory External Skill Ecosystem:
  - License & Usage Policy Engine (7 legal classes x 8 operations)
  - Real on-disk classification of Apache-2.0, ToS-restricted, and unlicensed Anthropic skills
  - Project-scoped installation under <product-root>/.software-factory/skills/
  - Manifest & Lockfile schema compliance and reproducibility
  - Source adapters: LocalDirectory, RegistryIndex, and real GitRepository commit pinning
  - Security boundaries: installed != authorized_to_execute, sanitized env, timeouts,
    symlink rejection, tampering detection, cross-product isolation
  - Update (with re-authorization reset), rollback, dependency protection, and removal
  - Controlled 10-step Integral Market isolation validation + CLI smoke tests
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
import pytest

from core.external_skill_manager import (
    ExternalSkillManager,
    SkillPolicyBlockedError,
    SkillSecurityError,
    SkillSourceError,
)
from core.product_intake import ProductIntakeEngine
from core.skill_policy_engine import LICENSE_CLASSES, SKILL_OPERATIONS, SkillPolicyEngine

FACTORY_ROOT = Path(__file__).resolve().parent.parent


def _make_mit_skill(root: Path, name: str = "demo-skill", version: str = "1.0.0", body: str = "v1 body", deps: list | None = None) -> Path:
    sdir = root / name
    sdir.mkdir(parents=True, exist_ok=True)
    dep_yaml = f"dependencies: {json.dumps(deps)}\n" if deps else ""
    (sdir / "SKILL.md").write_text(
        f"---\nname: {name}\nversion: '{version}'\ndescription: Test MIT skill\n{dep_yaml}---\n# {name}\n{body}\n",
        encoding="utf-8",
    )
    (sdir / "LICENSE").write_text("MIT License\n\nCopyright (c) 2026 Test Publisher\n", encoding="utf-8")
    return sdir


def test_policy_engine_all_7_classes_and_8_operations():
    eng = SkillPolicyEngine()
    assert len(LICENSE_CLASSES) == 7
    assert len(SKILL_OPERATIONS) == 8

    # Permissive Apache-2.0 allows local install & package inclusion with attribution conditions
    assert eng.evaluate("OPEN_SOURCE", "LOCAL_INSTALL", "Apache-2.0").outcome == "ALLOWED_WITH_CONDITIONS"
    assert eng.evaluate("OPEN_SOURCE", "FACTORY_PACKAGE_INCLUSION", "Apache-2.0").outcome == "ALLOWED_WITH_CONDITIONS"

    # Strong copyleft (GPL-3.0) requires owner approval locally, BLOCKED in factory package
    assert eng.evaluate("OPEN_SOURCE", "LOCAL_INSTALL", "GPL-3.0").outcome == "REQUIRES_OWNER_APPROVAL"
    assert eng.evaluate("OPEN_SOURCE", "FACTORY_PACKAGE_INCLUSION", "GPL-3.0").outcome == "BLOCKED"

    # Dual Apache/MIT + CC-BY-4.0 allows local install with attribution, requires legal review for factory package
    assert eng.evaluate("OPEN_SOURCE", "LOCAL_INSTALL", "CC-BY-4.0 AND Apache-2.0").outcome == "ALLOWED_WITH_CONDITIONS"
    assert eng.evaluate("OPEN_SOURCE", "FACTORY_PACKAGE_INCLUSION", "CC-BY-4.0 AND Apache-2.0").outcome == "REQUIRES_LEGAL_REVIEW"

    # TOS_RESTRICTED blocks download, install, modify, redistribution, and factory inclusion
    for op in ("DOWNLOAD", "LOCAL_INSTALL", "LOCAL_EXECUTE", "MODIFY", "PRODUCT_DISTRIBUTION", "PUBLIC_REDISTRIBUTION", "FACTORY_PACKAGE_INCLUSION"):
        assert eng.evaluate("TOS_RESTRICTED", op, "Proprietary-Anthropic-ToS").outcome == "BLOCKED"

    # UNKNOWN and UNLICENSED NEVER auto-approve
    assert eng.evaluate("UNKNOWN", "DOWNLOAD").outcome == "UNKNOWN"
    assert eng.evaluate("UNKNOWN", "LOCAL_INSTALL").outcome == "REQUIRES_LEGAL_REVIEW"
    assert eng.evaluate("UNLICENSED", "LOCAL_INSTALL").outcome == "BLOCKED"
    assert eng.evaluate("SOURCE_AVAILABLE", "PUBLIC_REDISTRIBUTION").outcome == "BLOCKED"
    assert eng.evaluate("PROPRIETARY", "LOCAL_INSTALL").outcome == "REQUIRES_LEGAL_REVIEW"
    assert eng.evaluate("CUSTOM_LICENSE", "LOCAL_INSTALL").outcome == "REQUIRES_LEGAL_REVIEW"


def test_real_on_disk_anthropic_skills_classified_accurately():
    eng = SkillPolicyEngine()

    # 1. Real Apache-2.0 Anthropic skill (mcp-builder)
    mcp_dir = FACTORY_ROOT / "integrations" / "anthropic-skills" / "skills" / "mcp-builder"
    if mcp_dir.exists():
        lic = eng.inspect_directory_license(mcp_dir)
        assert lic.license_class == "OPEN_SOURCE"
        assert lic.license_identifier == "Apache-2.0"

    # 2. Real ToS-restricted Anthropic skill (docx)
    docx_dir = FACTORY_ROOT / "integrations" / "anthropic-skills" / "skills" / "docx"
    if docx_dir.exists():
        lic = eng.inspect_directory_license(docx_dir)
        assert lic.license_class == "TOS_RESTRICTED"
        assert eng.evaluate(lic.license_class, "LOCAL_INSTALL", lic.license_identifier).outcome == "BLOCKED"

    # 3. Real unlicensed Anthropic skill (doc-coauthoring)
    doc_dir = FACTORY_ROOT / "integrations" / "anthropic-skills" / "skills" / "doc-coauthoring"
    if doc_dir.exists():
        lic = eng.inspect_directory_license(doc_dir)
        assert lic.license_class == "UNLICENSED"
        assert eng.evaluate(lic.license_class, "LOCAL_INSTALL", lic.license_identifier).outcome == "BLOCKED"


def test_project_scoped_install_lockfile_reproducibility_update_rollback_and_removal(tmp_path: Path):
    sources = tmp_path / "sources"
    s_v1 = _make_mit_skill(sources / "v1", name="api-helper", version="1.0.0", body="v1 content")
    s_v2 = _make_mit_skill(sources / "v2", name="api-helper", version="2.0.0", body="v2 upgraded content")
    dep_skill = _make_mit_skill(sources / "v1", name="api-ext", version="1.0.0", body="depends on helper", deps=["api-helper"])

    prod_a = tmp_path / "product-a"
    prod_b = tmp_path / "product-b"
    prod_a.mkdir()
    prod_b.mkdir()

    mgr_a = ExternalSkillManager(prod_a, product_id="product-a")
    mgr_b = ExternalSkillManager(prod_b, product_id="product-b")

    # Install into Product A ONLY
    manifest = mgr_a.install_skill(str(s_v1), source_type="local_directory")
    assert manifest["manifest_schema_version"] == "1.0.0"
    assert manifest["factory_metadata"]["installed_for_product"] == "product-a"
    assert manifest["factory_metadata"]["authorized_to_execute"] is False
    # Attribution LICENSE preserved verbatim
    assert (prod_a / ".software-factory" / "skills" / "api-helper" / "LICENSE").exists()

    # Product B MUST remain completely isolated
    assert mgr_b.list_installed() == []
    assert not (prod_b / ".software-factory" / "skills" / "api-helper").exists()

    # Pin mismatch fails cleanly
    with pytest.raises(SkillSourceError, match="Revision pin mismatch"):
        mgr_b.install_skill(str(s_v1), source_type="local_directory", pinned_revision="sha256:000000000000")

    # Reconstruct Product B reproducibly from Product A's lockfile
    lock_a = json.loads((prod_a / ".software-factory" / "skills.lock.json").read_text(encoding="utf-8"))
    rec = mgr_b.reconstruct_from_lockfile(lock_a)
    assert rec["reconstructed_skills"] == ["api-helper"]
    lock_b = json.loads((prod_b / ".software-factory" / "skills.lock.json").read_text(encoding="utf-8"))
    assert lock_b["skills"]["api-helper"]["integrity_sha256"] == lock_a["skills"]["api-helper"]["integrity_sha256"]

    # Dependency enforcement: install dependent skill, then verify removal of dependency is blocked
    mgr_a.install_skill(str(dep_skill), source_type="local_directory")
    with pytest.raises(SkillSourceError, match="required by installed skills"):
        mgr_a.remove_skill("api-helper")
    mgr_a.remove_skill("api-ext")

    # Update resets authorized_to_execute=False and supports rollback
    mgr_a.authorize_execution("api-helper", approved_by="lead", reason="verified v1")
    v1_sha = mgr_a.list_installed()[0]["integrity_sha256"]
    mgr_a.update_skill("api-helper", new_source_uri=str(s_v2))
    v2_entry = mgr_a.list_installed()[0]
    assert v2_entry["integrity_sha256"] != v1_sha
    assert v2_entry["authorized_to_execute"] is False

    # Rollback restores exact v1 SHA-256
    rolled = mgr_a.rollback_skill("api-helper")
    assert rolled["integrity_sha256"] == v1_sha
    assert mgr_a.verify_installed("api-helper")["all_valid"] is True

    # Tampering detection
    (prod_a / ".software-factory" / "skills" / "api-helper" / "SKILL.md").write_text("TAMPERED", encoding="utf-8")
    tamper_check = mgr_a.verify_installed("api-helper")
    assert tamper_check["all_valid"] is False
    assert any("SHA-256 mismatch" in i for i in tamper_check["results"][0]["issues"])

    # Clean removal
    mgr_a.remove_skill("api-helper", purge_snapshots=True)
    assert mgr_a.list_installed() == []


def test_security_boundaries_symlinks_authorization_env_sanitization_and_policy_blocks(tmp_path: Path):
    prod = tmp_path / "secure-product"
    prod.mkdir()
    mgr = ExternalSkillManager(prod, product_id="secure-product")

    # 1. Symlink inside skill source MUST be rejected
    sym_skill = _make_mit_skill(tmp_path / "src", name="symlink-bad")
    secret_file = tmp_path / "host_secret.txt"
    secret_file.write_text("TOP_SECRET", encoding="utf-8")
    (sym_skill / "escape_link").symlink_to(secret_file)
    with pytest.raises(SkillSecurityError, match="Symlink"):
        mgr.install_skill(str(sym_skill), source_type="local_directory")

    # 2. Cross-product permission request MUST be rejected
    clean_skill = _make_mit_skill(tmp_path / "src", name="clean-exec")
    with pytest.raises(SkillSecurityError, match="cross_product_access"):
        mgr.install_skill(
            str(clean_skill),
            source_type="local_directory",
            required_permissions_override={
                "filesystem_scope": "read_only_product",
                "network_access": False,
                "env_access": False,
                "cross_product_access": True,
            },
        )

    # 3. ToS-restricted Anthropic docx skill MUST be blocked (no bypass)
    docx_dir = FACTORY_ROOT / "integrations" / "anthropic-skills" / "skills" / "docx"
    if docx_dir.exists():
        with pytest.raises(SkillPolicyBlockedError, match="BLOCKED"):
            mgr.install_skill(str(docx_dir), source_type="local_directory", owner_approval="admin")

    # 4. GPL-3.0 conditional approval: blocked without owner_approval, allowed with explicit owner_approval
    gpl_dir = tmp_path / "src" / "gpl-tool"
    gpl_dir.mkdir(parents=True)
    (gpl_dir / "SKILL.md").write_text("---\nname: gpl-tool\n---\n# GPL Tool\n", encoding="utf-8")
    (gpl_dir / "LICENSE").write_text("GNU GENERAL PUBLIC LICENSE\nVersion 3\n", encoding="utf-8")
    with pytest.raises(SkillPolicyBlockedError, match="owner_approval"):
        mgr.install_skill(str(gpl_dir), source_type="local_directory")
    mgr.install_skill(str(gpl_dir), source_type="local_directory", owner_approval="project-owner")

    # 5. Installed != Authorized to Execute; sanitized env blocks host secret leakage; timeout enforced
    mgr.install_skill(str(clean_skill), source_type="local_directory")
    with pytest.raises(SkillSecurityError, match="NOT authorized_to_execute"):
        mgr.execute_skill_check("clean-exec", "echo hi")

    mgr.authorize_execution("clean-exec", approved_by="security-lead", reason="reviewed")
    os.environ["SF_EXT_SKILL_SECRET"] = "must_not_leak"
    try:
        res = mgr.execute_skill_check(
            "clean-exec",
            f"{sys.executable} -c \"import os; print(os.environ.get('SF_EXT_SKILL_SECRET', 'CLEAN_ENV'))\"",
        )
        assert res["passed"] is True and res["stdout"] == "CLEAN_ENV"
    finally:
        os.environ.pop("SF_EXT_SKILL_SECRET", None)

    to_res = mgr.execute_skill_check("clean-exec", f"{sys.executable} -c \"import time; time.sleep(2)\"", timeout_seconds=0.2)
    assert to_res["passed"] is False and to_res.get("timed_out") is True


def test_git_repository_adapter_and_integral_market_10_step_validation(tmp_path: Path):
    # Create a real local Git repository containing a pinned Apache-2.0 skill
    git_repo = tmp_path / "upstream-skill-repo"
    git_repo.mkdir()
    _make_mit_skill(git_repo / "skills", name="mt5-telemetry-helper", version="1.0.0", body="Telemetry check helper")
    subprocess.run(["git", "-C", str(git_repo), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(git_repo), "config", "user.name", "Test Author"], check=True)
    subprocess.run(["git", "-C", str(git_repo), "config", "user.email", "test@example.org"], check=True)
    subprocess.run(["git", "-C", str(git_repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(git_repo), "commit", "-q", "-m", "init skill"], check=True)
    commit_sha = subprocess.check_output(["git", "-C", str(git_repo), "rev-parse", "HEAD"], text=True).strip()

    # Step 1-2: Register isolated validation workspaces for Integral Market & Second Product
    im_workspace = tmp_path / "IntegralMarket-Validation"
    other_workspace = tmp_path / "Unrelated-Product"
    im_workspace.mkdir()
    other_workspace.mkdir()
    intake = ProductIntakeEngine(registry_dir=tmp_path / "registered_products")
    reg_im = intake.register_product(
        product_name="Integral Market",
        description="Validation target product workspace",
        category="fintech-platform",
        owner="Elogic360",
        intake_mode="PRODUCTION",
        repository_path=str(im_workspace),
    )
    assert reg_im.product_id == "integral-market"

    # Step 3-5: Discover from registry & inspect official Apache-2.0 skill + pinned Git skill
    im_mgr = ExternalSkillManager(im_workspace, product_id="integral-market")
    other_mgr = ExternalSkillManager(other_workspace, product_id="unrelated-product")
    hits = im_mgr.search("mcp")
    assert any(h["skill_id"] == "anthropic-mcp-builder" for h in hits)

    insp = im_mgr.inspect_skill("anthropic-mcp-builder", source_type="registry_index")
    assert insp["local_install_verdict"]["outcome"] == "ALLOWED_WITH_CONDITIONS"

    # Step 6-7: Install real Apache-2.0 Anthropic skill + pinned Git skill into Integral Market workspace ONLY
    im_mgr.install_skill("anthropic-mcp-builder", source_type="registry_index")
    im_mgr.install_skill(f"{git_repo}#skills/mt5-telemetry-helper", source_type="git_repository", pinned_revision=commit_sha)
    assert len(im_mgr.list_installed()) == 2
    assert (im_workspace / ".software-factory" / "skills.lock.json").exists()
    assert (im_workspace / ".software-factory" / "skills-provenance.jsonl").exists()

    # Step 8: Enable, disable, verify, audit, and remove cleanly
    im_mgr.set_enabled("anthropic-mcp-builder", False)
    im_mgr.set_enabled("anthropic-mcp-builder", True)
    assert im_mgr.audit_workspace()["integrity_all_valid"] is True

    # Step 9: Second test product CANNOT access Integral Market's installed skills
    assert other_mgr.list_installed() == []
    assert not (other_workspace / ".software-factory" / "skills" / "anthropic-mcp-builder").exists()

    # Step 10: CLI smoke tests against Integral Market validation workspace
    proc_list = subprocess.run(
        [sys.executable, str(FACTORY_ROOT / "factory.py"), "skills", "list", "--product-root", str(im_workspace)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert len(json.loads(proc_list.stdout)) == 2

    proc_audit = subprocess.run(
        [sys.executable, str(FACTORY_ROOT / "factory.py"), "skills", "audit", "--product-root", str(im_workspace)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(proc_audit.stdout)["integrity_all_valid"] is True

    im_mgr.remove_skill("anthropic-mcp-builder")
    im_mgr.remove_skill("mt5-telemetry-helper")
    assert im_mgr.list_installed() == []
