# SPDX-License-Identifier: Apache-2.0
"""Minimal reference production-line extension handler (read-only Markdown QA)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#]+)\)")


def validate_markdown_docs(workspace_root: Path, relative_files: List[str]) -> Dict[str, Any]:
    """Checks that Markdown files start with an H1 heading and have no broken local links."""
    root = Path(workspace_root).resolve()
    issues: List[Dict[str, str]] = []
    checked = 0

    for rel in relative_files:
        p = (root / rel).resolve()
        try:
            p.relative_to(root)
        except ValueError:
            issues.append({"file": rel, "issue": "Path escapes workspace boundary"})
            continue
        if not p.exists() or not p.is_file():
            issues.append({"file": rel, "issue": "File not found"})
            continue

        checked += 1
        text = p.read_text(encoding="utf-8", errors="ignore")
        if not any(line.startswith("# ") for line in text.splitlines()[:10]):
            issues.append({"file": rel, "issue": "Missing top-level H1 heading"})

        for target in LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "file://")):
                continue
            resolved_target = (p.parent / target).resolve()
            if not resolved_target.exists():
                issues.append({"file": rel, "issue": f"Broken relative link: {target}"})

    return {
        "ok": len(issues) == 0,
        "files_checked": checked,
        "issues": issues,
    }
