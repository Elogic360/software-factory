# SPDX-License-Identifier: Apache-2.0
"""
Software Factory — Production-Line & Ecosystem Extension Framework.

Enables external developers to build, validate, register, isolate, and manage extensions
across all 12 stable contract types without modifying Software Factory core:
  production_line, product_profile, agent_role, skill, prompt_template, model_adapter,
  tool_adapter, mcp_server, evaluation_suite, workflow_stage, infrastructure_provider,
  artifact_type.

Enforces least-privilege permissions, cross-product isolation, license compatibility,
semver compatibility checks, and lifecycle state transitions.
"""
from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import yaml

FACTORY_CORE_VERSION = (3, 0, 0)

EXTENSION_TYPES = {
    "production_line",
    "product_profile",
    "agent_role",
    "skill",
    "prompt_template",
    "model_adapter",
    "tool_adapter",
    "mcp_server",
    "evaluation_suite",
    "workflow_stage",
    "infrastructure_provider",
    "artifact_type",
}

SECURITY_CLASSES = {"READ_ONLY", "CONTROLLED_WRITE", "EXECUTION", "ADMINISTRATIVE"}
LIFECYCLE_STATES = {"REGISTERED", "ENABLED", "DISABLED", "DEPRECATED", "QUARANTINED"}

APPROVED_LICENSES = {
    "Apache-2.0",
    "MIT",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "ISC",
    "PSF-2.0",
    "0BSD",
    "Unlicense",
}

ALLOWED_FS_SCOPES = {"none", "read_only_workspace", "scoped_output_only"}
SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:[a-zA-Z0-9.-]+)?$")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,63}$")


class ExtensionValidationError(ValueError):
    """Raised when an extension manifest fails contract, security, or license checks."""


class ExtensionPermissionError(PermissionError):
    """Raised when an extension requests disallowed or cross-product permissions."""


@dataclass
class RegisteredExtension:
    manifest: Dict[str, Any]
    source_dir: str
    lifecycle_state: str = "REGISTERED"
    registered_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ExtensionManager:
    """Discovers, validates, isolates, and manages Software Factory extensions."""

    def __init__(self, registry_path: Optional[Path] = None):
        if registry_path is None:
            registry_path = Path(__file__).resolve().parent.parent / "state" / "extensions_registry.json"
        self.registry_path = Path(registry_path)
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        self.extensions: Dict[str, RegisteredExtension] = {}
        self._load()

    def _load(self) -> None:
        if not self.registry_path.exists():
            return
        try:
            raw = json.loads(self.registry_path.read_text(encoding="utf-8"))
            for eid, edata in raw.get("extensions", {}).items():
                self.extensions[eid] = RegisteredExtension(**edata)
        except Exception:
            self.extensions = {}

    def _save(self) -> None:
        payload = {
            "schema_version": "1.0.0",
            "updated_at": time.time(),
            "extensions": {k: v.to_dict() for k, v in self.extensions.items()},
        }
        tmp = self.registry_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(tmp, self.registry_path)

    @staticmethod
    def _parse_version(v: str) -> Optional[Tuple[int, int, int]]:
        m = SEMVER_RE.match((v or "").strip())
        if not m:
            return None
        return (int(m.group(1)), int(m.group(2)), int(m.group(3)))

    def is_compatible(self, compatibility_range: str) -> bool:
        """Evaluates simple semver constraints such as '>=3.0.0,<4.0.0' against FACTORY_CORE_VERSION."""
        spec = (compatibility_range or "").strip()
        if not spec:
            return False
        for part in [p.strip() for p in spec.split(",") if p.strip()]:
            m = re.match(r"^(>=|<=|>|<|==)\s*(\d+\.\d+\.\d+)$", part)
            if not m:
                return False
            op, ver_str = m.group(1), m.group(2)
            target = self._parse_version(ver_str)
            if target is None:
                return False
            cur = FACTORY_CORE_VERSION
            if op == ">=" and not (cur >= target):
                return False
            if op == "<=" and not (cur <= target):
                return False
            if op == ">" and not (cur > target):
                return False
            if op == "<" and not (cur < target):
                return False
            if op == "==" and not (cur == target):
                return False
        return True

    def validate_manifest(self, manifest: Dict[str, Any], allow_administrative: bool = False) -> Dict[str, Any]:
        """Validates an extension manifest against all contract, isolation, and license rules."""
        errors: List[str] = []
        required = (
            "id", "name", "version", "extension_type", "maintainer", "description",
            "capabilities", "required_interfaces", "dependencies", "permissions",
            "security_classification", "compatibility_range", "test_suite", "license", "provenance",
        )
        missing = [k for k in required if k not in manifest]
        if missing:
            errors.append(f"Missing required manifest fields: {missing}")
            return {"valid": False, "errors": errors}

        if not ID_RE.match(str(manifest["id"])):
            errors.append(f"Invalid extension id '{manifest['id']}'; must be lowercase slug (3-64 chars).")

        if self._parse_version(str(manifest["version"])) is None:
            errors.append(f"Invalid semantic version '{manifest['version']}'.")

        if manifest["extension_type"] not in EXTENSION_TYPES:
            errors.append(f"Unsupported extension_type '{manifest['extension_type']}'.")

        if not isinstance(manifest["capabilities"], list) or not manifest["capabilities"]:
            errors.append("capabilities must be a non-empty list.")

        sec_cls = str(manifest["security_classification"]).upper()
        if sec_cls not in SECURITY_CLASSES:
            errors.append(f"Invalid security_classification '{sec_cls}'.")
        elif sec_cls == "ADMINISTRATIVE" and not allow_administrative:
            errors.append("ADMINISTRATIVE extensions are blocked by default; require explicit Core Maintainer approval.")

        # Strict least-privilege permissions & isolation
        perms = manifest.get("permissions") or {}
        if not isinstance(perms, dict):
            errors.append("permissions must be an object.")
        else:
            if perms.get("filesystem_scope") not in ALLOWED_FS_SCOPES:
                errors.append(f"Disallowed filesystem_scope '{perms.get('filesystem_scope')}'. Allowed: {sorted(ALLOWED_FS_SCOPES)}")
            if perms.get("cross_product_access", False) is True:
                errors.append("Cross-product access is strictly forbidden for extensions.")
            for p in perms.get("allowed_paths", []):
                if ".." in str(p) or str(p).startswith("/"):
                    errors.append(f"Unsafe extension path '{p}': must be relative within workspace.")

        # License compatibility check
        lic = str(manifest.get("license", "")).strip()
        if lic not in APPROVED_LICENSES:
            errors.append(f"License '{lic}' is not in the Apache-2.0 compatible allowlist: {sorted(APPROVED_LICENSES)}.")

        # Compatibility range check
        if not self.is_compatible(str(manifest.get("compatibility_range", ""))):
            errors.append(
                f"Extension compatibility_range '{manifest.get('compatibility_range')}' is incompatible with core v{'.'.join(map(str, FACTORY_CORE_VERSION))}."
            )

        # Provenance metadata check
        prov = manifest.get("provenance") or {}
        if not isinstance(prov, dict) or not prov.get("author_identity") or not prov.get("origin_classification"):
            errors.append("provenance must include author_identity and origin_classification.")

        return {"valid": len(errors) == 0, "errors": errors}

    def discover_extensions(self, search_dir: Path) -> List[Dict[str, Any]]:
        """Discovers `extension.yaml` manifests inside a directory tree and validates each."""
        found: List[Dict[str, Any]] = []
        root = Path(search_dir)
        if not root.exists():
            return found
        for mfile in sorted(root.rglob("extension.yaml")):
            try:
                manifest = yaml.safe_load(mfile.read_text(encoding="utf-8")) or {}
                verdict = self.validate_manifest(manifest)
                found.append({
                    "manifest_path": str(mfile),
                    "id": manifest.get("id", "unknown"),
                    "extension_type": manifest.get("extension_type", "unknown"),
                    "valid": verdict["valid"],
                    "errors": verdict["errors"],
                    "manifest": manifest,
                })
            except Exception as exc:
                found.append({
                    "manifest_path": str(mfile),
                    "id": "parse-error",
                    "extension_type": "unknown",
                    "valid": False,
                    "errors": [str(exc)],
                    "manifest": {},
                })
        return found

    def register_from_directory(self, ext_dir: Path, enable: bool = False) -> RegisteredExtension:
        mfile = Path(ext_dir) / "extension.yaml"
        if not mfile.exists():
            raise FileNotFoundError(f"extension.yaml not found in {ext_dir}")
        manifest = yaml.safe_load(mfile.read_text(encoding="utf-8")) or {}
        verdict = self.validate_manifest(manifest)
        if not verdict["valid"]:
            if any("Cross-product" in e or "ADMINISTRATIVE" in e for e in verdict["errors"]):
                raise ExtensionPermissionError("; ".join(verdict["errors"]))
            raise ExtensionValidationError("; ".join(verdict["errors"]))

        # Verify declared test_suite file exists
        test_file = Path(ext_dir) / str(manifest["test_suite"])
        if not test_file.exists():
            raise ExtensionValidationError(f"Declared test_suite not found: {test_file}")

        entry = RegisteredExtension(
            manifest=manifest,
            source_dir=str(Path(ext_dir).resolve()),
            lifecycle_state="ENABLED" if enable else "REGISTERED",
        )
        self.extensions[manifest["id"]] = entry
        self._save()
        return entry

    def set_lifecycle_state(self, extension_id: str, new_state: str) -> RegisteredExtension:
        state = new_state.upper()
        if state not in LIFECYCLE_STATES:
            raise ValueError(f"Invalid lifecycle state '{new_state}'. Allowed: {sorted(LIFECYCLE_STATES)}")
        if extension_id not in self.extensions:
            raise KeyError(f"Extension '{extension_id}' is not registered.")
        ext = self.extensions[extension_id]
        ext.lifecycle_state = state
        ext.updated_at = time.time()
        self._save()
        return ext

    def list_registered(self, extension_type: Optional[str] = None) -> List[Dict[str, Any]]:
        items = [e.to_dict() for e in self.extensions.values()]
        if extension_type:
            items = [i for i in items if i["manifest"].get("extension_type") == extension_type]
        return items
