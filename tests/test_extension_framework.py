# SPDX-License-Identifier: Apache-2.0
"""
Tests for Production-Line & Ecosystem Extension Framework:
  - 12 supported extension types
  - Least-privilege permission sandboxing & cross-product isolation
  - Apache-2.0 compatible license enforcement
  - Semver compatibility validation
  - Reference docs-qa-line discovery, registration, lifecycle transitions, and CLI
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
import pytest

from core.extension_framework import (
    EXTENSION_TYPES,
    ExtensionManager,
    ExtensionPermissionError,
    ExtensionValidationError,
)

FACTORY_ROOT = Path(__file__).resolve().parent.parent


def _base_manifest() -> dict:
    return {
        "id": "sample-valid-ext",
        "name": "Sample Valid Extension",
        "version": "1.0.0",
        "extension_type": "production_line",
        "maintainer": "community-dev",
        "description": "A minimal valid extension for automated contract tests.",
        "capabilities": ["sample-check"],
        "required_interfaces": ["production_line/v1"],
        "dependencies": [],
        "permissions": {
            "filesystem_scope": "read_only_workspace",
            "network_access": False,
            "cross_product_access": False,
            "allowed_paths": ["docs/*"],
        },
        "security_classification": "READ_ONLY",
        "compatibility_range": ">=3.0.0,<4.0.0",
        "test_suite": "test_extension.py",
        "license": "Apache-2.0",
        "provenance": {
            "origin_classification": "HUMAN_AUTHORED",
            "author_identity": "dev <dev@example.org>",
            "ai_assistance_used": False,
        },
    }


def test_extension_framework_supports_12_types_and_enforces_security_boundaries(tmp_path: Path):
    assert len(EXTENSION_TYPES) == 12
    mgr = ExtensionManager(registry_path=tmp_path / "ext_reg.json")

    valid = _base_manifest()
    assert mgr.validate_manifest(valid)["valid"] is True

    # Cross-product access MUST be rejected
    bad_cross = _base_manifest()
    bad_cross["permissions"]["cross_product_access"] = True
    res_cross = mgr.validate_manifest(bad_cross)
    assert res_cross["valid"] is False and any("Cross-product" in e for e in res_cross["errors"])

    # ADMINISTRATIVE classification blocked by default
    bad_admin = _base_manifest()
    bad_admin["security_classification"] = "ADMINISTRATIVE"
    res_admin = mgr.validate_manifest(bad_admin)
    assert res_admin["valid"] is False

    # Incompatible license (GPL-3.0) rejected
    bad_lic = _base_manifest()
    bad_lic["license"] = "GPL-3.0-only"
    res_lic = mgr.validate_manifest(bad_lic)
    assert res_lic["valid"] is False

    # Incompatible core version range rejected
    bad_ver = _base_manifest()
    bad_ver["compatibility_range"] = ">=4.0.0,<5.0.0"
    res_ver = mgr.validate_manifest(bad_ver)
    assert res_ver["valid"] is False

    # Path traversal rejected
    bad_path = _base_manifest()
    bad_path["permissions"]["allowed_paths"] = ["../secrets/*"]
    res_path = mgr.validate_manifest(bad_path)
    assert res_path["valid"] is False


def test_reference_docs_qa_extension_discovery_registration_and_cli(tmp_path: Path):
    mgr = ExtensionManager(registry_path=tmp_path / "ext_reg.json")
    examples_dir = FACTORY_ROOT / "examples" / "extensions"

    discovered = mgr.discover_extensions(examples_dir)
    assert len(discovered) >= 1
    assert all(item["valid"] for item in discovered)

    ext = mgr.register_from_directory(examples_dir / "docs-qa-line", enable=True)
    assert ext.lifecycle_state == "ENABLED"
    assert ext.manifest["id"] == "docs-qa-production-line"

    mgr.set_lifecycle_state("docs-qa-production-line", "DISABLED")
    assert mgr.extensions["docs-qa-production-line"].lifecycle_state == "DISABLED"

    # CLI smoke test
    proc = subprocess.run(
        [sys.executable, str(FACTORY_ROOT / "factory.py"), "extensions", "discover", "--dir", str(examples_dir)],
        capture_output=True,
        text=True,
        check=True,
    )
    items = json.loads(proc.stdout)
    assert items and items[0]["valid"] is True
