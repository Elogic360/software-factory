# SPDX-License-Identifier: Apache-2.0
"""
Remote & Git Repository External Skill Acquisition Tests.

Includes:
  - Deterministic offline Git acquisition tests (tag/commit resolution, commit SHA
    pinning, upstream drift detection, update, rollback, clean reinstallation,
    invalid URL rejection, auth/timeout/unavailable-repo/ref-not-found handling).
  - Opt-in live public HTTPS GitHub acquisition test (`@pytest.mark.network`,
    enabled only when `SF_RUN_NETWORK_TESTS=1`), strictly cloning a legally
    permitted Apache-2.0 public skill without ever executing cloned code.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from core.external_skill_manager import (
    ExternalSkillManager,
    GitRepositorySkillAdapter,
    SkillSecurityError,
    SkillSourceError,
)


def _git(cwd: Path, *args: str) -> str:
    env = dict(os.environ)
    env["GIT_AUTHOR_NAME"] = "Test Maintainer"
    env["GIT_AUTHOR_EMAIL"] = "maintainer@example.org"
    env["GIT_COMMITTER_NAME"] = "Test Maintainer"
    env["GIT_COMMITTER_EMAIL"] = "maintainer@example.org"
    return subprocess.check_output(["git", *args], cwd=str(cwd), env=env, text=True).strip()


def _create_skill_git_repo(repo_dir: Path) -> dict[str, str]:
    """Creates a local Git repository with Apache-2.0 skill versions tagged v1.0.0 and v2.0.0."""
    repo_dir.mkdir(parents=True, exist_ok=True)
    _git(repo_dir, "init", "-b", "main")
    skill_dir = repo_dir / "skills" / "demo-git-skill"
    skill_dir.mkdir(parents=True, exist_ok=True)

    (skill_dir / "LICENSE.txt").write_text(
        "Apache License\nVersion 2.0, January 2004\nhttp://www.apache.org/licenses/\n",
        encoding="utf-8",
    )
    (skill_dir / "SKILL.md").write_text(
        "---\nname: demo-git-skill\nversion: 1.0.0\ndescription: Clean Apache-2.0 skill v1\n---\n# Demo Skill v1\n",
        encoding="utf-8",
    )
    _git(repo_dir, "add", ".")
    _git(repo_dir, "commit", "-m", "Release v1.0.0")
    _git(repo_dir, "tag", "v1.0.0")
    sha_v1 = _git(repo_dir, "rev-parse", "HEAD")

    (skill_dir / "SKILL.md").write_text(
        "---\nname: demo-git-skill\nversion: 2.0.0\ndescription: Clean Apache-2.0 skill v2\n---\n# Demo Skill v2\n",
        encoding="utf-8",
    )
    _git(repo_dir, "add", ".")
    _git(repo_dir, "commit", "-m", "Release v2.0.0")
    _git(repo_dir, "tag", "v2.0.0")
    sha_v2 = _git(repo_dir, "rev-parse", "HEAD")

    return {"v1": sha_v1, "v2": sha_v2}


def test_git_url_validation_and_error_classification():
    adapter = GitRepositorySkillAdapter()

    for bad_url in ("", "http://insecure.example.com/repo.git", "git://example.com/repo.git", "ssh://git@host/repo.git"):
        with pytest.raises(SkillSourceError, match="INVALID_URL"):
            adapter.validate_repo_url(bad_url)

    assert adapter._classify_git_error("fatal: Authentication failed for 'https://x'") == "AUTH_FAILURE"
    assert adapter._classify_git_error("fatal: could not read Username for 'https://x'") == "AUTH_FAILURE"
    assert adapter._classify_git_error("fatal: unable to access '...': Could not resolve host") == "NETWORK_UNAVAILABLE"
    assert adapter._classify_git_error("remote: Repository not found.") == "REPO_UNAVAILABLE"
    assert adapter._classify_git_error("error: pathspec 'nonexistent' did not match any file") == "REF_NOT_FOUND"
    assert adapter._classify_git_error("anything", timed_out=True) == "NETWORK_TIMEOUT"


def test_git_tag_pinning_drift_update_rollback_and_reinstall(tmp_path: Path):
    upstream = tmp_path / "upstream_skill_repo"
    shas = _create_skill_git_repo(upstream)
    source_uri = f"file://{upstream}#skills/demo-git-skill"

    adapter = GitRepositorySkillAdapter()
    resolved_v1 = adapter.resolve_remote_ref(source_uri, ref="v1.0.0")
    assert resolved_v1 == shas["v1"]

    product_root = tmp_path / "product_alpha"
    product_root.mkdir()
    mgr = ExternalSkillManager(product_root=product_root, product_id="product-alpha")

    # 1. Install pinned to v1.0.0 commit SHA
    manifest_v1 = mgr.install_skill(
        source_uri=source_uri,
        source_type="git_repository",
        skill_id="demo-git-skill",
        pinned_revision=resolved_v1,
    )
    assert manifest_v1["publisher_metadata"]["immutable_revision"] == shas["v1"]
    assert manifest_v1["factory_metadata"]["authorized_to_execute"] is False

    # 2. Check upstream drift detection (HEAD is v2.0.0 while lockfile is pinned to v1.0.0)
    drift = mgr.verify_installed("demo-git-skill", check_source=True)
    assert drift["all_valid"] is False
    assert any("UPSTREAM_CHANGED" in issue for issue in drift["results"][0]["issues"])

    # 3. Local integrity is still clean
    local_ver = mgr.verify_installed("demo-git-skill", check_source=False)
    assert local_ver["all_valid"] is True

    # 4. Authorize v1, then update to v2.0.0 -> must reset authorized_to_execute=False
    mgr.authorize_execution("demo-git-skill", approved_by="lead@example.org", reason="v1 verified")
    manifest_v2 = mgr.update_skill("demo-git-skill", new_revision=shas["v2"])
    assert manifest_v2["publisher_metadata"]["immutable_revision"] == shas["v2"]
    installed_map = {item["skill_id"]: item for item in mgr.list_installed()}
    assert installed_map["demo-git-skill"]["authorized_to_execute"] is False
    assert shas["v1"] in installed_map["demo-git-skill"]["previous_revisions"]

    # 5. Tamper with installed file -> integrity verification fails
    installed_skill_md = product_root / ".software-factory" / "skills" / "demo-git-skill" / "SKILL.md"
    installed_skill_md.write_text("TAMPERED", encoding="utf-8")
    tampered = mgr.verify_installed("demo-git-skill")
    assert tampered["all_valid"] is False
    assert any("SHA-256 mismatch" in i for i in tampered["results"][0]["issues"])

    # 6. Rollback cleanly restores v1.0.0 snapshot & passes integrity verification
    rolled = mgr.rollback_skill("demo-git-skill")
    assert rolled["immutable_revision"] == shas["v1"]
    assert mgr.verify_installed("demo-git-skill")["all_valid"] is True

    # 7. Remove and cleanly reinstall
    rem = mgr.remove_skill("demo-git-skill", purge_snapshots=True)
    assert rem["removed"] is True
    assert mgr.list_installed() == []

    reinstalled = mgr.install_skill(
        source_uri=source_uri,
        source_type="git_repository",
        skill_id="demo-git-skill",
        pinned_revision=shas["v2"],
    )
    assert reinstalled["publisher_metadata"]["immutable_revision"] == shas["v2"]
    assert mgr.verify_installed("demo-git-skill")["all_valid"] is True


def test_git_unavailable_repo_missing_ref_and_subdir_traversal_fail_cleanly(tmp_path: Path):
    upstream = tmp_path / "upstream_repo"
    _create_skill_git_repo(upstream)
    product_root = tmp_path / "product_beta"
    product_root.mkdir()
    mgr = ExternalSkillManager(product_root=product_root, product_id="product-beta")

    # Unavailable repository
    with pytest.raises(SkillSourceError, match="REPO_UNAVAILABLE|GIT_SOURCE_ERROR"):
        mgr.install_skill(
            source_uri=f"file://{tmp_path / 'does_not_exist_repo'}",
            source_type="git_repository",
            skill_id="missing-repo",
        )

    # Nonexistent ref
    with pytest.raises(SkillSourceError, match="REF_NOT_FOUND|GIT_SOURCE_ERROR"):
        mgr.install_skill(
            source_uri=f"file://{upstream}#skills/demo-git-skill",
            source_type="git_repository",
            skill_id="bad-ref",
            pinned_revision="nonexistent-tag-999",
        )

    # Path traversal in subdir fragment
    with pytest.raises(SkillSecurityError, match="escapes git clone root"):
        mgr.install_skill(
            source_uri=f"file://{upstream}#../../etc",
            source_type="git_repository",
            skill_id="escape-subdir",
        )

    # Workspace lockfile remains clean and uncorrupted
    assert mgr.list_installed() == []


@pytest.mark.network
@pytest.mark.skipif(
    os.environ.get("SF_RUN_NETWORK_TESTS") != "1",
    reason="Opt-in live HTTPS network test; set SF_RUN_NETWORK_TESTS=1 to run.",
)
def test_live_public_https_github_apache2_skill_acquisition(tmp_path: Path):
    """
    Controlled live public HTTPS Git acquisition test.
    Acquires ONLY a legally permitted public Apache-2.0 skill from GitHub,
    inspects license/provenance/SHA-256, verifies authorized_to_execute=False,
    and NEVER executes any downloaded code.
    """
    source_uri = "https://github.com/anthropics/skills.git#skills/mcp-builder"
    adapter = GitRepositorySkillAdapter()
    head_sha = adapter.resolve_remote_ref(source_uri, ref="HEAD", timeout_seconds=20.0)
    assert len(head_sha) == 40

    product_root = tmp_path / "live_https_product"
    product_root.mkdir()
    mgr = ExternalSkillManager(product_root=product_root, product_id="live-https-product")

    manifest = mgr.install_skill(
        source_uri=source_uri,
        source_type="git_repository",
        skill_id="anthropic-mcp-builder",
        pinned_revision=head_sha,
    )
    assert manifest["publisher_metadata"]["immutable_revision"] == head_sha
    assert manifest["publisher_metadata"]["license_identifier"] == "Apache-2.0"
    assert manifest["factory_metadata"]["authorized_to_execute"] is False
    assert mgr.verify_installed("anthropic-mcp-builder")["all_valid"] is True
