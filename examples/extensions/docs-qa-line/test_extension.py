# SPDX-License-Identifier: Apache-2.0
"""Self-contained unit test for the minimal docs-qa-production-line extension."""
from __future__ import annotations

import importlib.util
from pathlib import Path

EXT_DIR = Path(__file__).resolve().parent


def _load_handler():
    spec = importlib.util.spec_from_file_location("docs_qa_handler", EXT_DIR / "handler.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def test_docs_qa_extension_detects_missing_heading_and_broken_link(tmp_path: Path):
    handler = _load_handler()
    (tmp_path / "README.md").write_text("# Good Doc\n\nSee [Guide](guide.md).\n", encoding="utf-8")
    (tmp_path / "guide.md").write_text("# Guide\n\nAll good.\n", encoding="utf-8")

    ok_res = handler.validate_markdown_docs(tmp_path, ["README.md", "guide.md"])
    assert ok_res["ok"] is True and ok_res["files_checked"] == 2

    (tmp_path / "bad.md").write_text("No heading here.\nSee [Missing](nope.md).\n", encoding="utf-8")
    bad_res = handler.validate_markdown_docs(tmp_path, ["bad.md"])
    assert bad_res["ok"] is False
    assert len(bad_res["issues"]) == 2
