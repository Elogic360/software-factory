# SPDX-License-Identifier: Apache-2.0
"""
Software Factory — External Skill Manager, Project-Scoped Isolation & Source Adapters.

Manages external skills as versioned, independently governed, per-product dependencies
under `<product-root>/.software-factory/skills/` with:
  - Pluggable source adapters (LocalDirectory, GitRepository, RegistryIndex)
  - Separated publisher_metadata vs factory_metadata manifests
  - Reproducible per-product lockfile (`skills.lock.json`)
  - Operation-aware license & usage policy enforcement (`SkillPolicyEngine`)
  - Strict cross-product isolation, symlink/path-traversal rejection & SHA-256 integrity
  - Explicit separation between INSTALLED and AUTHORIZED_TO_EXECUTE
  - Isolated subprocess check execution (sanitized env, temp cwd, timeout, ConstitutionGuard)
  - Update security re-review, deterministic rollback, and append-only audit logs
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import yaml

from core.constitution_guard import ConstitutionGuard
from core.execution_isolation import RuntimeIsolationEngine
from core.runtime_permissions import validate_runtime_authorization
from core.security_auditor import SecurityAuditor
from core.skill_policy_engine import SkillPolicyEngine

MANIFEST_SCHEMA_VERSION = "1.0.0"
LOCKFILE_SCHEMA_VERSION = "1.0.0"
SKILL_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")


class SkillPolicyBlockedError(PermissionError):
    """Raised when SkillPolicyEngine blocks or holds a requested skill operation."""


class SkillSecurityError(PermissionError):
    """Raised when a skill violates isolation, symlink, integrity, or authorization controls."""


class SkillSourceError(RuntimeError):
    """Raised when an external skill source is unavailable, invalid, or revoked."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def compute_directory_sha256(root_dir: Path, ignore_names: Tuple[str, ...] = (".sf-skill-manifest.json",)) -> str:
    """Computes deterministic SHA-256 over all relative file paths and file contents."""
    root = Path(root_dir).resolve()
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.name in ignore_names:
            continue
        if p.is_symlink():
            raise SkillSecurityError(f"Symlink detected inside skill directory (forbidden for isolation): {p}")
        if p.is_file():
            rel = str(p.relative_to(root)).replace("\\", "/")
            h.update(rel.encode("utf-8"))
            h.update(b"\x00")
            h.update(p.read_bytes())
            h.update(b"\x00")
    return h.hexdigest()


def _assert_no_symlinks_or_traversal(src_dir: Path) -> None:
    root = src_dir.resolve()
    for p in root.rglob("*"):
        if p.is_symlink():
            raise SkillSecurityError(f"Symlink forbidden in external skill source: {p}")
        try:
            p.resolve().relative_to(root)
        except ValueError as exc:
            raise SkillSecurityError(f"Path traversal detected in external skill source: {p}") from exc


def _parse_skill_frontmatter(skill_dir: Path) -> Dict[str, Any]:
    skill_md = skill_dir / "SKILL.md"
    meta: Dict[str, Any] = {"name": skill_dir.name, "description": ""}
    if not skill_md.exists():
        return meta
    text = skill_md.read_text(encoding="utf-8", errors="ignore")
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            try:
                parsed = yaml.safe_load(parts[1]) or {}
                if isinstance(parsed, dict):
                    meta.update(parsed)
            except Exception:
                pass
    return meta


# ── Source Adapters ──────────────────────────────────────────────────────────

class SkillSourceAdapter(ABC):
    """Adapter contract for acquiring external skills from heterogeneous sources."""

    source_type: str = "base"

    @abstractmethod
    def inspect_source(self, source_uri: str, pinned_revision: Optional[str] = None) -> Dict[str, Any]:
        ...

    @abstractmethod
    def fetch_to_staging(self, source_uri: str, staging_dir: Path, pinned_revision: Optional[str] = None) -> Tuple[Path, str]:
        ...


class LocalDirectorySkillAdapter(SkillSourceAdapter):
    """Inspects and copies a verified local skill directory (or official mirror / test fixture)."""

    source_type = "local_directory"

    def inspect_source(self, source_uri: str, pinned_revision: Optional[str] = None) -> Dict[str, Any]:
        src = Path(source_uri).resolve()
        if not src.exists() or not src.is_dir():
            raise SkillSourceError(f"Local skill directory unavailable: {src}")
        _assert_no_symlinks_or_traversal(src)
        fm = _parse_skill_frontmatter(src)
        lic = SkillPolicyEngine.inspect_directory_license(src)
        digest = compute_directory_sha256(src)
        rev = pinned_revision or f"sha256:{digest[:12]}"
        return {
            "skill_id": re.sub(r"[^a-z0-9._-]+", "-", str(fm.get("name", src.name)).lower()).strip("-"),
            "name": str(fm.get("name", src.name)),
            "description": str(fm.get("description", "")),
            "publisher": str(fm.get("metadata", {}).get("author", "") if isinstance(fm.get("metadata"), dict) else "") or (
                "Anthropic, PBC" if "anthropic" in str(src).lower() else "unknown"
            ),
            "publisher_type": "official" if "anthropic" in str(src).lower() else "third_party",
            "source_type": self.source_type,
            "source_uri": str(src),
            "version": str(fm.get("version", "0.0.0-unversioned")),
            "immutable_revision": rev,
            "integrity_sha256": digest,
            "license_inspection": lic.to_dict(),
            "dependencies": list(fm.get("dependencies", [])) if isinstance(fm.get("dependencies"), list) else [],
            "supported_production_lines": list(fm.get("production_lines", [])) if isinstance(fm.get("production_lines"), list) else [],
            "required_permissions": {
                "filesystem_scope": "read_only_product",
                "network_access": False,
                "env_access": False,
                "cross_product_access": False,
            },
        }

    def fetch_to_staging(self, source_uri: str, staging_dir: Path, pinned_revision: Optional[str] = None) -> Tuple[Path, str]:
        src = Path(source_uri).resolve()
        if not src.exists() or not src.is_dir():
            raise SkillSourceError(f"Local skill directory unavailable: {src}")
        _assert_no_symlinks_or_traversal(src)
        digest = compute_directory_sha256(src)
        actual_rev = f"sha256:{digest[:12]}"
        if pinned_revision and pinned_revision != actual_rev and pinned_revision != digest:
            raise SkillSourceError(
                f"Revision pin mismatch for {src}: requested '{pinned_revision}', actual '{actual_rev}'."
            )
        dest = staging_dir / src.name
        shutil.copytree(src, dest, symlinks=False)
        return dest, actual_rev


class GitRepositorySkillAdapter(SkillSourceAdapter):
    """
    Acquires skills from a Git repository URL (HTTPS or local git repo) pinned to an
    immutable commit SHA or resolved tag. Uses GIT_TERMINAL_PROMPT=0 to fail cleanly
    on auth/network errors without hanging or scraping.
    """

    source_type = "git_repository"

    @staticmethod
    def _git_env() -> Dict[str, str]:
        env = dict(os.environ)
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["GIT_ASKPASS"] = "true"
        return env

    @staticmethod
    def _classify_git_error(stderr: str, timed_out: bool = False) -> str:
        if timed_out:
            return "NETWORK_TIMEOUT"
        low = (stderr or "").lower()
        if any(k in low for k in ("authentication failed", "could not read username", "permission denied", "403", "401")):
            return "AUTH_FAILURE"
        if any(k in low for k in ("could not resolve host", "unable to access", "connection refused", "network is unreachable")):
            return "NETWORK_UNAVAILABLE"
        if any(k in low for k in ("repository not found", "does not appear to be a git repository", "not found")):
            return "REPO_UNAVAILABLE"
        if any(k in low for k in ("did not match any file", "pathspec", "not a commit", "invalid reference")):
            return "REF_NOT_FOUND"
        return "GIT_SOURCE_ERROR"

    @classmethod
    def validate_repo_url(cls, repo_url: str) -> None:
        url = (repo_url or "").strip()
        if not url:
            raise SkillSourceError("INVALID_URL: Empty git repository URL.")
        allowed_prefixes = ("https://", "file://", "/")
        if not url.startswith(allowed_prefixes):
            raise SkillSourceError(
                f"INVALID_URL: Unsupported git URL scheme in '{url}'. Allowed: https://, file://, or absolute local path."
            )

    def resolve_remote_ref(self, source_uri: str, ref: str = "HEAD", timeout_seconds: float = 15.0) -> str:
        """Resolves a tag, branch, or HEAD on a remote/local Git repo to an immutable commit SHA."""
        repo_url = source_uri.split("#", 1)[0]
        self.validate_repo_url(repo_url)
        try:
            proc = subprocess.run(
                ["git", "ls-remote", repo_url, ref],
                env=self._git_env(),
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )
            if proc.returncode != 0:
                code = self._classify_git_error(proc.stderr)
                raise SkillSourceError(f"{code}: Unable to resolve '{ref}' on '{repo_url}': {proc.stderr.strip()}")
            lines = [l.strip() for l in proc.stdout.splitlines() if l.strip()]
            if not lines:
                raise SkillSourceError(f"REF_NOT_FOUND: Ref '{ref}' not found on '{repo_url}'.")
            return lines[0].split()[0]
        except subprocess.TimeoutExpired as exc:
            raise SkillSourceError(f"NETWORK_TIMEOUT: Timed out querying '{repo_url}'.") from exc

    def inspect_source(self, source_uri: str, pinned_revision: Optional[str] = None) -> Dict[str, Any]:
        with tempfile.TemporaryDirectory(prefix="sf_git_inspect_") as tmp:
            staged, commit_sha = self.fetch_to_staging(source_uri, Path(tmp), pinned_revision=pinned_revision)
            local = LocalDirectorySkillAdapter().inspect_source(str(staged), pinned_revision=commit_sha)
            local["source_type"] = self.source_type
            local["source_uri"] = source_uri
            local["immutable_revision"] = commit_sha
            return local

    def fetch_to_staging(
        self,
        source_uri: str,
        staging_dir: Path,
        pinned_revision: Optional[str] = None,
        timeout_seconds: float = 30.0,
    ) -> Tuple[Path, str]:
        dest = staging_dir / "git_skill"
        repo_url, subdir = (source_uri.split("#", 1) + [""])[:2]
        self.validate_repo_url(repo_url)
        try:
            proc = subprocess.run(
                ["git", "clone", "--quiet", repo_url, str(dest)],
                env=self._git_env(),
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )
            if proc.returncode != 0:
                code = self._classify_git_error(proc.stderr)
                raise SkillSourceError(f"{code}: Git clone failed for '{repo_url}': {proc.stderr.strip()}")

            if pinned_revision:
                co = subprocess.run(
                    ["git", "-C", str(dest), "checkout", "--quiet", pinned_revision],
                    env=self._git_env(),
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                if co.returncode != 0:
                    code = self._classify_git_error(co.stderr)
                    raise SkillSourceError(f"{code}: Git checkout '{pinned_revision}' failed: {co.stderr.strip()}")

            commit_sha = subprocess.check_output(
                ["git", "-C", str(dest), "rev-parse", "HEAD"],
                text=True,
                timeout=5,
            ).strip()
        except subprocess.TimeoutExpired as exc:
            raise SkillSourceError(f"NETWORK_TIMEOUT: Git acquisition timed out for '{repo_url}'.") from exc
        except SkillSourceError:
            raise
        except Exception as exc:
            raise SkillSourceError(f"GIT_SOURCE_ERROR: Git acquisition failed for '{source_uri}': {exc}") from exc

        git_meta = dest / ".git"
        if git_meta.exists():
            shutil.rmtree(git_meta)

        target = (dest / subdir).resolve() if subdir else dest.resolve()
        try:
            target.relative_to(dest.resolve())
        except ValueError as exc:
            raise SkillSecurityError(f"Subdir '{subdir}' escapes git clone root.") from exc
        if not target.exists():
            raise SkillSourceError(f"REPO_UNAVAILABLE: Subdir '{subdir}' not found inside '{repo_url}'.")
        _assert_no_symlinks_or_traversal(target)
        return target, commit_sha


class RegistryIndexSkillAdapter(SkillSourceAdapter):
    """Discovers and resolves external skills from a configurable YAML/JSON registry catalog."""

    source_type = "registry_index"

    def __init__(self, registry_path: Optional[Path] = None):
        if registry_path is None:
            registry_path = Path(__file__).resolve().parent.parent / "registries" / "external_skill_registry.yaml"
        self.registry_path = Path(registry_path)

    def _load(self) -> List[Dict[str, Any]]:
        if not self.registry_path.exists():
            return []
        data = yaml.safe_load(self.registry_path.read_text(encoding="utf-8")) or {}
        return list(data.get("skills", []))

    def search(self, query: str = "") -> List[Dict[str, Any]]:
        q = (query or "").strip().lower()
        entries = self._load()
        if not q:
            return entries
        return [
            e for e in entries
            if q in str(e.get("skill_id", "")).lower()
            or q in str(e.get("name", "")).lower()
            or q in str(e.get("description", "")).lower()
            or q in str(e.get("publisher", "")).lower()
        ]

    def get_entry(self, skill_id: str) -> Dict[str, Any]:
        for e in self._load():
            if e.get("skill_id") == skill_id:
                return e
        raise SkillSourceError(f"Skill '{skill_id}' not found in registry '{self.registry_path}'.")

    def inspect_source(self, source_uri: str, pinned_revision: Optional[str] = None) -> Dict[str, Any]:
        entry = self.get_entry(source_uri)
        if entry.get("revoked", False):
            raise SkillSourceError(f"Skill '{source_uri}' has been marked REVOKED in registry.")
        return {
            "skill_id": entry["skill_id"],
            "name": entry.get("name", entry["skill_id"]),
            "description": entry.get("description", ""),
            "publisher": entry.get("publisher", "unknown"),
            "publisher_type": entry.get("publisher_type", "third_party"),
            "source_type": entry.get("source_type", "registry_index"),
            "source_uri": entry.get("source_uri", ""),
            "version": entry.get("version", "0.0.0"),
            "immutable_revision": pinned_revision or entry.get("immutable_revision", "unpinned"),
            "integrity_sha256": entry.get("integrity_sha256", ""),
            "license_inspection": {
                "license_class": entry.get("license_class", "UNKNOWN"),
                "license_identifier": entry.get("license_identifier", "UNKNOWN"),
                "license_evidence": entry.get("license_evidence", "registry entry"),
                "terms_of_service_url": entry.get("terms_of_service_url", ""),
                "required_attribution": entry.get("required_attribution", ""),
                "is_dual_cc_by": "CC-BY" in str(entry.get("license_identifier", "")).upper(),
                "is_strong_copyleft": any(k in str(entry.get("license_identifier", "")).upper() for k in ("GPL", "AGPL")),
            },
            "dependencies": list(entry.get("dependencies", [])),
            "supported_production_lines": list(entry.get("supported_production_lines", [])),
            "required_permissions": entry.get("required_permissions", {
                "filesystem_scope": "read_only_product",
                "network_access": False,
                "env_access": False,
                "cross_product_access": False,
            }),
            "recommended_alternative": entry.get("recommended_alternative", ""),
        }

    def fetch_to_staging(self, source_uri: str, staging_dir: Path, pinned_revision: Optional[str] = None) -> Tuple[Path, str]:
        entry = self.get_entry(source_uri)
        if entry.get("revoked", False):
            raise SkillSourceError(f"Skill '{source_uri}' is REVOKED and cannot be fetched.")
        delegate_type = entry.get("source_type", "local_directory")
        delegate_uri = entry.get("source_uri", "")
        if delegate_type == "local_directory":
            p = Path(delegate_uri)
            if not p.is_absolute():
                p = (self.registry_path.parent.parent / p).resolve()
            return LocalDirectorySkillAdapter().fetch_to_staging(str(p), staging_dir, pinned_revision=pinned_revision)
        if delegate_type == "git_repository":
            return GitRepositorySkillAdapter().fetch_to_staging(delegate_uri, staging_dir, pinned_revision=pinned_revision)
        raise SkillSourceError(f"Unsupported registry delegate source_type '{delegate_type}' for '{source_uri}'.")


# ── Project-Scoped External Skill Manager ────────────────────────────────────

class ExternalSkillManager:
    """Manages isolated, lockfile-pinned external skills for a single product workspace."""

    def __init__(
        self,
        product_root: Path | str,
        product_id: Optional[str] = None,
        registry_path: Optional[Path] = None,
    ):
        self.product_root = Path(product_root).resolve()
        self.product_id = product_id or re.sub(r"[^a-z0-9-]+", "-", self.product_root.name.lower()).strip("-") or "product"
        self.sf_dir = self.product_root / ".software-factory"
        self.skills_dir = self.sf_dir / "skills"
        self.snapshots_dir = self.sf_dir / "skill-snapshots"
        self.lockfile_path = self.sf_dir / "skills.lock.json"
        self.provenance_path = self.sf_dir / "skills-provenance.jsonl"

        self.policy_engine = SkillPolicyEngine()
        self.security_auditor = SecurityAuditor()
        self.guard = ConstitutionGuard()
        self.registry_adapter = RegistryIndexSkillAdapter(registry_path=registry_path)
        self.adapters: Dict[str, SkillSourceAdapter] = {
            "local_directory": LocalDirectorySkillAdapter(),
            "git_repository": GitRepositorySkillAdapter(),
            "registry_index": self.registry_adapter,
        }

    def _ensure_dirs(self) -> None:
        self.skills_dir.mkdir(parents=True, exist_ok=True)
        self.snapshots_dir.mkdir(parents=True, exist_ok=True)

    def _load_lockfile(self) -> Dict[str, Any]:
        if not self.lockfile_path.exists():
            return {
                "lockfile_schema_version": LOCKFILE_SCHEMA_VERSION,
                "product_id": self.product_id,
                "product_root_name": self.product_root.name,
                "generated_at": _utc_now(),
                "skills": {},
            }
        return json.loads(self.lockfile_path.read_text(encoding="utf-8"))

    def _save_lockfile(self, lock_data: Dict[str, Any]) -> None:
        self._ensure_dirs()
        lock_data["generated_at"] = _utc_now()
        tmp = self.lockfile_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(lock_data, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, self.lockfile_path)

    def _record_provenance(self, event_type: str, skill_id: str, details: Dict[str, Any]) -> None:
        self._ensure_dirs()
        entry = {
            "timestamp": _utc_now(),
            "product_id": self.product_id,
            "event_type": event_type,
            "skill_id": skill_id,
            "details": details,
        }
        with open(self.provenance_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, sort_keys=True) + "\n")

    def search(self, query: str = "") -> List[Dict[str, Any]]:
        """Searches configured external skill registry without installing anything."""
        return self.registry_adapter.search(query)

    def inspect_skill(
        self,
        source_uri: str,
        source_type: str = "local_directory",
        pinned_revision: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Inspects manifest, publisher, license, permissions, and 8-operation policy verdicts BEFORE installation."""
        if source_type not in self.adapters:
            raise SkillSourceError(f"Unsupported source_type '{source_type}'.")
        info = self.adapters[source_type].inspect_source(source_uri, pinned_revision=pinned_revision)
        lic = info["license_inspection"]
        policy_matrix = self.policy_engine.evaluate_all_operations(
            lic["license_class"],
            license_identifier=lic["license_identifier"],
            is_dual_cc_by=lic.get("is_dual_cc_by", False),
            is_strong_copyleft=lic.get("is_strong_copyleft", False),
        )
        return {
            "inspection": info,
            "policy_matrix": policy_matrix,
            "local_install_verdict": policy_matrix["LOCAL_INSTALL"],
            "factory_package_verdict": policy_matrix["FACTORY_PACKAGE_INCLUSION"],
        }

    def install_skill(
        self,
        source_uri: str,
        source_type: str = "local_directory",
        skill_id: Optional[str] = None,
        pinned_revision: Optional[str] = None,
        owner_approval: Optional[str] = None,
        required_permissions_override: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Installs an external skill strictly inside `<product-root>/.software-factory/skills/<skill-id>/`.
        Refuses installation on BLOCKED, REQUIRES_LEGAL_REVIEW, or UNKNOWN policy outcomes.
        """
        inspected = self.inspect_skill(source_uri, source_type=source_type, pinned_revision=pinned_revision)
        info = inspected["inspection"]
        install_decision = inspected["local_install_verdict"]
        outcome = install_decision["outcome"]

        if outcome in ("BLOCKED", "REQUIRES_LEGAL_REVIEW", "UNKNOWN"):
            raise SkillPolicyBlockedError(
                f"Installation refused ({outcome}) for '{info['skill_id']}': {install_decision['rationale']}"
            )
        if outcome == "REQUIRES_OWNER_APPROVAL" and not (owner_approval and owner_approval.strip()):
            raise SkillPolicyBlockedError(
                f"Installation of '{info['skill_id']}' requires explicit owner_approval ({install_decision['rationale']})."
            )

        sid = skill_id or info["skill_id"]
        if not SKILL_ID_RE.match(sid):
            raise ValueError(f"Invalid skill_id '{sid}'.")

        perms = dict(required_permissions_override or info.get("required_permissions", {}))
        if perms.get("cross_product_access", False) is True:
            raise SkillSecurityError(f"Skill '{sid}' requests forbidden cross_product_access=True.")

        # Check dependency conflicts against installed lockfile
        lock = self._load_lockfile()
        missing_deps = [d for d in info.get("dependencies", []) if d not in lock["skills"]]
        if missing_deps:
            raise SkillSourceError(f"Unmet skill dependencies for '{sid}': {missing_deps}")

        self._ensure_dirs()
        with tempfile.TemporaryDirectory(prefix="sf_skill_stage_") as tmp:
            staged_dir, actual_rev = self.adapters[source_type].fetch_to_staging(
                source_uri, Path(tmp), pinned_revision=pinned_revision
            )
            _assert_no_symlinks_or_traversal(staged_dir)

            # Static security scan across text files in staged skill
            security_warnings: List[str] = []
            for fp in staged_dir.rglob("*"):
                if fp.is_file() and fp.suffix in (".py", ".sh", ".js", ".ts", ".md"):
                    scan = self.security_auditor.scan_content(fp.read_text(encoding="utf-8", errors="ignore"))
                    if scan.get("verdict") == "REJECTED":
                        raise SkillSecurityError(
                            f"Security auditor rejected '{sid}' file '{fp.name}' ({scan['verdict']})."
                        )
                    if not scan["is_clean"]:
                        security_warnings.append(f"{fp.name}: {scan.get('verdict', 'WARNING')}")

            # Re-verify license directly from fetched files (do not trust registry metadata blindly!)
            disk_lic = self.policy_engine.inspect_directory_license(staged_dir)
            disk_decision = self.policy_engine.evaluate(
                disk_lic.license_class,
                "LOCAL_INSTALL",
                license_identifier=disk_lic.license_identifier,
                is_dual_cc_by=disk_lic.is_dual_cc_by,
                is_strong_copyleft=disk_lic.is_strong_copyleft,
            )
            if disk_decision.outcome in ("BLOCKED", "REQUIRES_LEGAL_REVIEW", "UNKNOWN"):
                raise SkillPolicyBlockedError(
                    f"Fetched skill '{sid}' failed on-disk license check ({disk_decision.outcome}): {disk_decision.rationale}"
                )

            digest = compute_directory_sha256(staged_dir)
            expected_sha = info.get("integrity_sha256", "")
            if expected_sha and expected_sha != digest and source_type == "registry_index":
                raise SkillSecurityError(f"Integrity mismatch for '{sid}': expected {expected_sha}, got {digest}.")

            target_dir = (self.skills_dir / sid).resolve()
            try:
                target_dir.relative_to(self.skills_dir.resolve())
            except ValueError as exc:
                raise SkillSecurityError(f"Target skill path escapes product skills dir: {target_dir}") from exc

            if target_dir.exists():
                shutil.rmtree(target_dir)
            shutil.copytree(staged_dir, target_dir, symlinks=False)

        installed_at = _utc_now()
        manifest = {
            "manifest_schema_version": MANIFEST_SCHEMA_VERSION,
            "skill_id": sid,
            "publisher_metadata": {
                "name": info["name"],
                "description": info["description"],
                "publisher": info["publisher"],
                "publisher_type": info.get("publisher_type", "third_party"),
                "source_type": source_type,
                "source_uri": source_uri,
                "version": info["version"],
                "immutable_revision": actual_rev,
                "license_class": disk_lic.license_class,
                "license_identifier": disk_lic.license_identifier,
                "license_evidence": disk_lic.license_evidence,
                "terms_of_service_url": disk_lic.terms_of_service_url,
                "required_attribution": disk_lic.required_attribution,
                "installation_requirements": [],
                "runtime_requirements": ["python>=3.11"],
                "dependencies": list(info.get("dependencies", [])),
                "required_permissions": perms,
                "supported_production_lines": list(info.get("supported_production_lines", [])),
            },
            "factory_metadata": {
                "integrity_sha256": digest,
                "verification_status": "VERIFIED",
                "policy_verdict": disk_decision.outcome,
                "installed_at": installed_at,
                "installed_for_product": self.product_id,
                "enabled": True,
                "authorized_to_execute": False,  # Security invariant: installed != authorized
                "security_warnings": security_warnings,
            },
        }
        (target_dir / ".sf-skill-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

        prev_revs = list(lock["skills"].get(sid, {}).get("previous_revisions", []))
        lock["skills"][sid] = {
            "skill_id": sid,
            "version": info["version"],
            "immutable_revision": actual_rev,
            "source_type": source_type,
            "source_uri": source_uri,
            "integrity_sha256": digest,
            "license_class": disk_lic.license_class,
            "license_identifier": disk_lic.license_identifier,
            "policy_verdict": disk_decision.outcome,
            "enabled": True,
            "authorized_to_execute": False,
            "installed_at": installed_at,
            "previous_revisions": prev_revs,
        }
        self._save_lockfile(lock)
        self._record_provenance("SKILL_INSTALLED", sid, {
            "version": info["version"],
            "immutable_revision": actual_rev,
            "integrity_sha256": digest,
            "license_identifier": disk_lic.license_identifier,
            "policy_verdict": disk_decision.outcome,
            "owner_approval": owner_approval or "not_required",
        })
        return manifest

    def list_installed(self) -> List[Dict[str, Any]]:
        lock = self._load_lockfile()
        return list(lock.get("skills", {}).values())

    def set_enabled(self, skill_id: str, enabled: bool) -> Dict[str, Any]:
        lock = self._load_lockfile()
        if skill_id not in lock["skills"]:
            raise KeyError(f"Skill '{skill_id}' is not installed in product '{self.product_id}'.")
        lock["skills"][skill_id]["enabled"] = bool(enabled)
        self._save_lockfile(lock)
        mpath = self.skills_dir / skill_id / ".sf-skill-manifest.json"
        if mpath.exists():
            m = json.loads(mpath.read_text(encoding="utf-8"))
            m["factory_metadata"]["enabled"] = bool(enabled)
            mpath.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
        self._record_provenance("SKILL_ENABLED" if enabled else "SKILL_DISABLED", skill_id, {"enabled": bool(enabled)})
        return lock["skills"][skill_id]

    def authorize_execution(self, skill_id: str, approved_by: str, reason: str) -> Dict[str, Any]:
        if not approved_by.strip():
            raise ValueError("approved_by identity is required to authorize skill execution.")
        lock = self._load_lockfile()
        if skill_id not in lock["skills"]:
            raise KeyError(f"Skill '{skill_id}' is not installed in product '{self.product_id}'.")
        ver = self.verify_installed(skill_id)
        if not ver["all_valid"]:
            raise SkillSecurityError(f"Cannot authorize execution for '{skill_id}': integrity/verification failed.")
        lock["skills"][skill_id]["authorized_to_execute"] = True
        self._save_lockfile(lock)
        mpath = self.skills_dir / skill_id / ".sf-skill-manifest.json"
        if mpath.exists():
            m = json.loads(mpath.read_text(encoding="utf-8"))
            m["factory_metadata"]["authorized_to_execute"] = True
            mpath.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
        self._record_provenance("SKILL_EXECUTION_AUTHORIZED", skill_id, {"approved_by": approved_by, "reason": reason})
        return lock["skills"][skill_id]

    def execute_skill_check(
        self,
        skill_id: str,
        command: str,
        timeout_seconds: float = 5.0,
        profile_id: str = "READ_ONLY",
        human_approval_by: Optional[str] = None,
        fail_closed: bool = True,
    ) -> Dict[str, Any]:
        """
        Executes a skill check inside the real OS-level RuntimeIsolationEngine boundary
        (bwrap mount/network/PID namespaces + prlimit + clearenv) after enforcing:
          installed -> enabled -> authorized_to_execute -> integrity SHA-256 -> profile approval.
        """
        lock = self._load_lockfile()
        if skill_id not in lock["skills"]:
            raise KeyError(f"Skill '{skill_id}' is not installed in product '{self.product_id}'.")
        entry = lock["skills"][skill_id]

        auth = validate_runtime_authorization(
            profile_id=profile_id,
            installed=True,
            enabled=bool(entry.get("enabled", False)),
            authorized_to_execute=bool(entry.get("authorized_to_execute", False)),
            human_approval_by=human_approval_by,
        )
        if not auth["authorized"]:
            raise SkillSecurityError("; ".join(auth["violations"]))

        ver = self.verify_installed(skill_id)
        if not ver["all_valid"]:
            raise SkillSecurityError(f"Execution blocked for '{skill_id}': integrity check failed.")

        iso_engine = RuntimeIsolationEngine(audit_log_path=self.sf_dir / "runtime-isolation-audit.jsonl")
        iso_res = iso_engine.execute_isolated(
            command=command,
            workspace_root=self.product_root,
            profile_id=profile_id,
            timeout_seconds=timeout_seconds,
            fail_closed=fail_closed,
            human_approval_by=human_approval_by,
        )
        if not iso_res.allowed:
            raise SkillSecurityError(iso_res.refusal_reason or "RuntimeIsolationEngine refused execution.")

        result = {
            "skill_id": skill_id,
            "executed": iso_res.executed,
            "passed": iso_res.passed,
            "returncode": iso_res.returncode,
            "stdout": iso_res.stdout[:400],
            "stderr": iso_res.stderr[:400],
            "timed_out": iso_res.timed_out,
            "backend_used": iso_res.backend_used,
            "profile_id": iso_res.profile_id,
            "network_isolated": iso_res.network_isolated,
            "filesystem_isolated": iso_res.filesystem_isolated,
            "enforced_controls": iso_res.enforced_controls,
        }
        self._record_provenance("SKILL_CHECK_EXECUTED", skill_id, result)
        return result

    def verify_installed(self, skill_id: Optional[str] = None, check_source: bool = False) -> Dict[str, Any]:
        """Verifies SHA-256 integrity, symlink isolation, attribution notices, and optional upstream source availability."""
        lock = self._load_lockfile()
        targets = [skill_id] if skill_id else sorted(lock["skills"].keys())
        reports: List[Dict[str, Any]] = []
        all_valid = True

        for sid in targets:
            entry = lock["skills"].get(sid)
            if not entry:
                reports.append({"skill_id": sid, "status": "NOT_INSTALLED", "valid": False})
                all_valid = False
                continue
            sdir = self.skills_dir / sid
            issues: List[str] = []
            if not sdir.exists():
                issues.append("Skill directory missing on disk.")
            else:
                try:
                    actual_sha = compute_directory_sha256(sdir)
                    if actual_sha != entry["integrity_sha256"]:
                        issues.append(f"Integrity SHA-256 mismatch (expected {entry['integrity_sha256'][:12]}, got {actual_sha[:12]}).")
                except SkillSecurityError as exc:
                    issues.append(str(exc))

                # Ensure original license/notice files still exist for OPEN_SOURCE skills
                if entry.get("license_class") == "OPEN_SOURCE":
                    lic_files = list(sdir.glob("*LICENSE*")) + list(sdir.glob("*COPYING*"))
                    if not lic_files and not (sdir / "SKILL.md").exists():
                        issues.append("Attribution / license files missing.")

            if check_source:
                st = entry.get("source_type", "local_directory")
                su = entry.get("source_uri", "")
                try:
                    src_info = self.adapters[st].inspect_source(su)
                    if src_info.get("integrity_sha256") and src_info["integrity_sha256"] != entry["integrity_sha256"]:
                        issues.append("UPSTREAM_CHANGED: source content differs from pinned lockfile revision.")
                except Exception as exc:
                    issues.append(f"SOURCE_UNAVAILABLE: {exc}")

            valid = len(issues) == 0
            if not valid:
                all_valid = False
            reports.append({"skill_id": sid, "valid": valid, "issues": issues, "revision": entry["immutable_revision"]})

        return {"product_id": self.product_id, "all_valid": all_valid, "results": reports}

    def update_skill(
        self,
        skill_id: str,
        new_source_uri: Optional[str] = None,
        new_revision: Optional[str] = None,
        owner_approval: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Snapshots current installed skill, installs updated revision, and resets authorized_to_execute=False."""
        lock = self._load_lockfile()
        if skill_id not in lock["skills"]:
            raise KeyError(f"Skill '{skill_id}' is not installed.")
        current = lock["skills"][skill_id]
        cur_dir = self.skills_dir / skill_id
        snap_label = re.sub(r"[^a-zA-Z0-9._-]+", "_", current["immutable_revision"])
        snap_dir = self.snapshots_dir / skill_id / snap_label
        if snap_dir.exists():
            shutil.rmtree(snap_dir)
        shutil.copytree(cur_dir, snap_dir, symlinks=False)

        src_uri = new_source_uri or current["source_uri"]
        src_type = current["source_type"]
        prev_revs = list(current.get("previous_revisions", [])) + [current["immutable_revision"]]

        updated = self.install_skill(
            source_uri=src_uri,
            source_type=src_type,
            skill_id=skill_id,
            pinned_revision=new_revision,
            owner_approval=owner_approval,
        )
        lock2 = self._load_lockfile()
        lock2["skills"][skill_id]["previous_revisions"] = prev_revs
        lock2["skills"][skill_id]["authorized_to_execute"] = False  # Force security re-review after update
        self._save_lockfile(lock2)
        self._record_provenance("SKILL_UPDATED", skill_id, {
            "from_revision": current["immutable_revision"],
            "to_revision": lock2["skills"][skill_id]["immutable_revision"],
            "reauthorization_required": True,
        })
        return updated

    def rollback_skill(self, skill_id: str) -> Dict[str, Any]:
        """Rolls back an updated skill to its most recent verified snapshot."""
        lock = self._load_lockfile()
        if skill_id not in lock["skills"]:
            raise KeyError(f"Skill '{skill_id}' is not installed.")
        entry = lock["skills"][skill_id]
        prev_revs = list(entry.get("previous_revisions", []))
        if not prev_revs:
            raise SkillSourceError(f"No rollback snapshot recorded for '{skill_id}'.")
        target_rev = prev_revs.pop()
        snap_label = re.sub(r"[^a-zA-Z0-9._-]+", "_", target_rev)
        snap_dir = self.snapshots_dir / skill_id / snap_label
        if not snap_dir.exists():
            raise SkillSourceError(f"Snapshot directory missing: {snap_dir}")

        target_dir = self.skills_dir / skill_id
        if target_dir.exists():
            shutil.rmtree(target_dir)
        shutil.copytree(snap_dir, target_dir, symlinks=False)

        digest = compute_directory_sha256(target_dir)
        entry["immutable_revision"] = target_rev
        entry["integrity_sha256"] = digest
        entry["previous_revisions"] = prev_revs
        entry["authorized_to_execute"] = False
        self._save_lockfile(lock)
        self._record_provenance("SKILL_ROLLED_BACK", skill_id, {"restored_revision": target_rev, "integrity_sha256": digest})
        return entry

    def remove_skill(self, skill_id: str, purge_snapshots: bool = False) -> Dict[str, Any]:
        """Safely removes an external skill from this product workspace without affecting any other product."""
        lock = self._load_lockfile()
        if skill_id not in lock["skills"]:
            raise KeyError(f"Skill '{skill_id}' is not installed in product '{self.product_id}'.")
        # Check if another installed skill depends on this skill
        dependents = []
        for other_id in lock["skills"]:
            if other_id == skill_id:
                continue
            mpath = self.skills_dir / other_id / ".sf-skill-manifest.json"
            if mpath.exists():
                deps = json.loads(mpath.read_text(encoding="utf-8")).get("publisher_metadata", {}).get("dependencies", [])
                if skill_id in deps:
                    dependents.append(other_id)
        if dependents:
            raise SkillSourceError(f"Cannot remove '{skill_id}'; required by installed skills: {dependents}")

        sdir = self.skills_dir / skill_id
        if sdir.exists():
            shutil.rmtree(sdir)
        if purge_snapshots:
            snap_root = self.snapshots_dir / skill_id
            if snap_root.exists():
                shutil.rmtree(snap_root)
        removed = lock["skills"].pop(skill_id)
        self._save_lockfile(lock)
        self._record_provenance("SKILL_REMOVED", skill_id, {"removed_revision": removed["immutable_revision"]})
        return {"removed": True, "skill_id": skill_id, "product_id": self.product_id}

    def reconstruct_from_lockfile(self, lockfile_data: Dict[str, Any], owner_approval: Optional[str] = None) -> Dict[str, Any]:
        """Reproducibly reconstructs a product's approved skill environment strictly pinned to lockfile revisions & SHA-256."""
        reconstructed: List[str] = []
        for sid, spec in lockfile_data.get("skills", {}).items():
            manifest = self.install_skill(
                source_uri=spec["source_uri"],
                source_type=spec["source_type"],
                skill_id=sid,
                pinned_revision=spec["immutable_revision"],
                owner_approval=owner_approval,
            )
            actual_sha = manifest["factory_metadata"]["integrity_sha256"]
            if actual_sha != spec["integrity_sha256"]:
                raise SkillSecurityError(
                    f"Lockfile reproducibility failure for '{sid}': expected {spec['integrity_sha256']}, got {actual_sha}."
                )
            if not spec.get("enabled", True):
                self.set_enabled(sid, False)
            reconstructed.append(sid)
        return {"product_id": self.product_id, "reconstructed_skills": reconstructed, "count": len(reconstructed)}

    def audit_workspace(self) -> Dict[str, Any]:
        """Produces a full security, license, integrity, and policy audit of the product's external skills."""
        lock = self._load_lockfile()
        ver = self.verify_installed()
        entries = list(lock.get("skills", {}).values())
        return {
            "product_id": self.product_id,
            "skills_dir": str(self.skills_dir),
            "installed_count": len(entries),
            "authorized_to_execute_count": sum(1 for e in entries if e.get("authorized_to_execute")),
            "integrity_all_valid": ver["all_valid"],
            "verification_details": ver["results"],
            "policy_summary": {e["skill_id"]: {"license": e["license_identifier"], "verdict": e["policy_verdict"]} for e in entries},
        }
