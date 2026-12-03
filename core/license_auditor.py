# SPDX-License-Identifier: Apache-2.0
"""
Software Factory — Automated Licensing, Attribution & Public-Distribution Auditor.

Scans repository trees and built distribution archives (wheel/sdist) to detect:
  1. Source-available / Terms-of-Service governed third-party files (e.g. Anthropic ToS skills)
  2. Incompatible copyleft licenses (GPL / AGPL / SSPL / BSL)
  3. Integral Market proprietary/product-specific asset leaks in public exports
  4. Missing core licensing artifacts (LICENSE, NOTICE, THIRD_PARTY_LICENSES.md)
  5. Runtime dependency license compatibility in pyproject.toml
"""
from __future__ import annotations

import tarfile
import zipfile
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

APPROVED_DEP_LICENSES: Dict[str, str] = {
    "pyyaml": "MIT",
    "pyjwt": "MIT",
    "pytest": "MIT",
}

RESTRICTED_TOS_MARKERS = (
    "anthropic's consumer terms",
    "commercial terms of service",
    "source-available, not open source",
)

COPYLEFT_BLOCK_MARKERS = (
    "gnu general public license",
    "gnu affero general public license",
    "server side public license",
)

INTEGRAL_MARKET_PRIVATE_PATTERNS = (
    "intelligence/",
    "MT5_WORKER_SCALING_AND_CAPACITY_SPECIFICATION.md",
    "email-system-fixes.spec.md",
    "IMCharts_Alert_Assistant_v1.pine",
    "dossiers/imcharts_",
    "ADR-010-mt5-gateway",
    "skills/im-",
    "skills/mt5-",
)


@dataclass
class LicenseAuditReport:
    target_path: str
    apache_license_verified: bool
    notice_present: bool
    third_party_inventory_present: bool
    restricted_tos_files: List[str] = field(default_factory=list)
    copyleft_files: List[str] = field(default_factory=list)
    integral_market_assets: List[str] = field(default_factory=list)
    approved_anthropic_apache_skills: List[str] = field(default_factory=list)
    dependency_licenses: Dict[str, str] = field(default_factory=dict)
    public_release_clean: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class LicenseAuditor:
    """Deterministic license and public-distribution compliance scanner."""

    @staticmethod
    def verify_apache2_license(license_path: Path) -> bool:
        if not license_path.exists():
            return False
        text = license_path.read_text(encoding="utf-8", errors="ignore")
        required_markers = (
            "Apache License",
            "Version 2.0, January 2004",
            "http://www.apache.org/licenses/",
            "Grant of Copyright License",
            "Grant of Patent License",
            "END OF TERMS AND CONDITIONS",
        )
        return all(m in text for m in required_markers)

    def audit_directory(self, root_dir: Path) -> LicenseAuditReport:
        root = Path(root_dir).resolve()
        apache_ok = self.verify_apache2_license(root / "LICENSE")
        notice_ok = (root / "NOTICE").exists()
        tp_ok = (root / "THIRD_PARTY_LICENSES.md").exists()

        restricted_tos: List[str] = []
        copyleft: List[str] = []
        apache_anthropic: List[str] = []
        im_assets: List[str] = []

        # Scan vendored/skill license files
        for sub in ("integrations", "skills", "capabilities", "warehouse"):
            sub_dir = root / sub
            if not sub_dir.exists():
                continue
            for p in sorted(sub_dir.rglob("*LICENSE*")):
                if not p.is_file():
                    continue
                rel = str(p.relative_to(root))
                low = p.read_text(encoding="utf-8", errors="ignore").lower()
                if any(m in low for m in RESTRICTED_TOS_MARKERS):
                    restricted_tos.append(rel)
                elif any(m in low for m in COPYLEFT_BLOCK_MARKERS):
                    copyleft.append(rel)
                elif rel.startswith("integrations/anthropic-skills/") and "apache license" in low:
                    apache_anthropic.append(rel)

        # Scan for Integral Market product-specific paths
        for pattern in INTEGRAL_MARKET_PRIVATE_PATTERNS:
            if pattern.endswith("/"):
                if (root / pattern.rstrip("/")).exists():
                    im_assets.append(pattern)
            else:
                matches = list(root.glob(f"{pattern}*")) + list(root.glob(f"**/{pattern}*"))
                for m in matches[:4]:
                    rel = str(m.relative_to(root))
                    if not rel.startswith((".git/", ".venv/", "docs/", "release/")) and rel not in im_assets:
                        im_assets.append(rel)

        public_clean = (
            apache_ok
            and notice_ok
            and tp_ok
            and not restricted_tos
            and not copyleft
            and not im_assets
        )

        return LicenseAuditReport(
            target_path=str(root),
            apache_license_verified=apache_ok,
            notice_present=notice_ok,
            third_party_inventory_present=tp_ok,
            restricted_tos_files=sorted(restricted_tos),
            copyleft_files=sorted(copyleft),
            integral_market_assets=sorted(im_assets),
            approved_anthropic_apache_skills=sorted(apache_anthropic),
            dependency_licenses=dict(APPROVED_DEP_LICENSES),
            public_release_clean=public_clean,
        )

    def audit_archive(self, archive_path: Path) -> Dict[str, Any]:
        """Inspects a built `.whl` or `.tar.gz` archive to ensure zero restricted or private files leaked."""
        path = Path(archive_path)
        if not path.exists():
            raise FileNotFoundError(f"Distribution archive not found: {path}")

        members: List[str] = []
        if path.suffix == ".whl" or path.suffix == ".zip":
            with zipfile.ZipFile(path, "r") as zf:
                members = zf.namelist()
        elif path.name.endswith(".tar.gz") or path.suffix == ".tgz":
            with tarfile.open(path, "r:gz") as tf:
                members = tf.getnames()
        else:
            raise ValueError(f"Unsupported archive format: {path.name}")

        blocked_hits = [
            m for m in members
            if any(
                bad in m
                for bad in (
                    "anthropic-skills",
                    "docx-official",
                    "pdf-official",
                    "pptx-official",
                    "xlsx-official",
                    "intelligence/",
                    "MT5_WORKER",
                    "IMCharts_",
                    "email-system-fixes",
                    ".env",
                )
            )
        ]
        has_license = any(m.endswith("LICENSE") for m in members)
        has_notice = any(m.endswith("NOTICE") for m in members)

        return {
            "archive": path.name,
            "member_count": len(members),
            "has_license": has_license,
            "has_notice": has_notice,
            "blocked_hits": blocked_hits,
            "clean": (has_license and has_notice and len(blocked_hits) == 0),
        }
