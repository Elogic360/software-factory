#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""
Software Factory — Non-Destructive Public Release Tree Staging Tool.

Defaults to `--dry-run` so it NEVER deletes or alters tracked files in the working
repository without explicit owner authorization. When passed `--export-dir <path>`,
it exports a clean public-ready snapshot excluding:
  1. All 24 Anthropic Terms-of-Service / source-available skill directories
  2. `integrations/anthropic-skills/skills/doc-coauthoring` (missing individual license)
  3. All Integral Market product-specific assets documented in `docs/INTEGRAL_MARKET_BOUNDARY_PLAN.md`
  4. Runtime caches, `.venv`, `.git`, and local logs

Then runs `LicenseAuditor` on the exported tree to verify 0 licensing/product leaks.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import List

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core.license_auditor import LicenseAuditor

EXCLUDED_TOP_LEVEL = {
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    "dist",
    "build",
    "intelligence",
    "logs",
    "cache",
}

EXCLUDED_RELATIVE_PREFIXES = (
    # Restricted Anthropic ToS / source-available skills (24 verified directories + doc-coauthoring)
    "integrations/anthropic-skills/skills/docx",
    "integrations/anthropic-skills/skills/pdf",
    "integrations/anthropic-skills/skills/pptx",
    "integrations/anthropic-skills/skills/xlsx",
    "integrations/anthropic-skills/skills/doc-coauthoring",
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
    # Integral Market product-specific assets (docs/INTEGRAL_MARKET_BOUNDARY_PLAN.md)
    "intelligence",
    "architecture/MT5_WORKER_SCALING_AND_CAPACITY_SPECIFICATION.md",
    "specs/active/email-system-fixes.spec.md",
    "scripts/IMCharts_Alert_Assistant_v1.pine",
    "dossiers/imcharts_imjournal_architecture.md",
    "dossiers/imcharts_tradingview_feasibility_report.md",
    "dossiers/imcharts_viewlink_bridge_architecture.md",
    "memory/decisions/ADR-010-mt5-gateway-ctrader-journal-analytics.md",
    "skills/im-",
    "skills/mt5-",
)


def should_exclude(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/")
    parts = norm.split("/")
    if parts[0] in EXCLUDED_TOP_LEVEL or "__pycache__" in parts:
        return True
    for pref in EXCLUDED_RELATIVE_PREFIXES:
        if norm == pref or norm.startswith(pref + "/") or (pref.endswith("-") and norm.startswith(pref)):
            return True
    return False


def stage_public_export(source_root: Path, export_dir: Path) -> dict:
    src = Path(source_root).resolve()
    dst = Path(export_dir).resolve()
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True, exist_ok=True)

    copied = 0
    excluded: List[str] = []
    for p in src.rglob("*"):
        rel = str(p.relative_to(src)).replace("\\", "/")
        if should_exclude(rel):
            excluded.append(rel)
            continue
        target = dst / rel
        if p.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif p.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)
            copied += 1

    audit = LicenseAuditor().audit_directory(dst).to_dict()
    return {
        "mode": "export",
        "source_root": str(src),
        "export_dir": str(dst),
        "files_copied": copied,
        "excluded_entries_count": len(excluded),
        "license_audit": audit,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage a clean, non-destructive public OSS export of Software Factory.")
    parser.add_argument("--export-dir", help="Destination directory for clean public export (omit for dry-run report).")
    args = parser.parse_args()

    if not args.export_dir:
        audit = LicenseAuditor().audit_directory(REPO_ROOT).to_dict()
        print(json.dumps({
            "mode": "dry-run",
            "excluded_rules_count": len(EXCLUDED_RELATIVE_PREFIXES),
            "working_repo_audit": audit,
        }, indent=2))
        return 0

    report = stage_public_export(REPO_ROOT, Path(args.export_dir))
    print(json.dumps(report, indent=2))
    return 0 if report["license_audit"]["public_release_clean"] else 1


if __name__ == "__main__":
    sys.exit(main())
