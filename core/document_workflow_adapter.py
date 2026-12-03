# SPDX-License-Identifier: Apache-2.0
"""
Software Factory — Open-Source Document Workflow Adapter (DOCX, PDF, PPTX, XLSX).

Provides legitimate, Apache-2.0 compatible document inspection and workflow interfaces
replacing restricted/source-available third-party document skills without bundling any
proprietary code.

Zero-dependency stdlib baseline inspects OOXML containers (.docx, .pptx, .xlsx) via
`zipfile` + `xml.etree.ElementTree` and basic PDF structure, while dynamically probing
for optional open-source external libraries (`pypdf` BSD-3, `python-docx` MIT,
`python-pptx` MIT, `openpyxl` MIT).
"""
from __future__ import annotations

import importlib.util
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List

SUPPORTED_FORMATS = ("docx", "pdf", "pptx", "xlsx")

OPTIONAL_OSS_BACKENDS = {
    "docx": {"package": "docx", "pip_name": "python-docx", "license": "MIT"},
    "pdf": {"package": "pypdf", "pip_name": "pypdf", "license": "BSD-3-Clause"},
    "pptx": {"package": "pptx", "pip_name": "python-pptx", "license": "MIT"},
    "xlsx": {"package": "openpyxl", "pip_name": "openpyxl", "license": "MIT"},
}


@dataclass
class DocumentInspectionResult:
    file_path: str
    format: str
    size_bytes: int
    valid_container: bool
    extracted_text_preview: str
    metadata: Dict[str, Any]
    backend_used: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class DocumentWorkflowAdapter:
    """Apache-2.0 open-source adapter for DOCX, PDF, PPTX, and XLSX inspection workflows."""

    @staticmethod
    def probe_available_backends() -> Dict[str, Dict[str, Any]]:
        status: Dict[str, Dict[str, Any]] = {}
        for fmt, info in OPTIONAL_OSS_BACKENDS.items():
            installed = importlib.util.find_spec(info["package"]) is not None
            status[fmt] = {
                "stdlib_baseline": True,
                "optional_package": info["pip_name"],
                "optional_license": info["license"],
                "optional_installed": installed,
            }
        return status

    def inspect_document(self, file_path: Path | str, max_preview_chars: int = 500) -> DocumentInspectionResult:
        p = Path(file_path)
        if not p.exists() or not p.is_file():
            raise FileNotFoundError(f"Document not found: {p}")

        ext = p.suffix.lower().lstrip(".")
        if ext not in SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported document format '.{ext}'. Supported: {SUPPORTED_FORMATS}")

        size_bytes = p.stat().st_size
        if ext == "pdf":
            return self._inspect_pdf_stdlib(p, size_bytes, max_preview_chars)
        return self._inspect_ooxml_stdlib(p, ext, size_bytes, max_preview_chars)

    @staticmethod
    def _inspect_pdf_stdlib(path: Path, size_bytes: int, max_chars: int) -> DocumentInspectionResult:
        raw = path.read_bytes()
        valid = raw.startswith(b"%PDF-")
        version_match = re.match(rb"%PDF-([0-9]+\.[0-9]+)", raw[:16])
        pdf_version = version_match.group(1).decode("ascii") if version_match else "unknown"
        page_markers = len(re.findall(rb"/Type\s*/Page\b", raw))
        # Extract printable parenthesized PDF text literals as a lightweight preview
        literals = re.findall(rb"\(([\x20-\x7e]{3,120})\)", raw)
        preview = " ".join(lit.decode("latin-1", errors="ignore") for lit in literals[:20])[:max_chars]
        return DocumentInspectionResult(
            file_path=str(path),
            format="pdf",
            size_bytes=size_bytes,
            valid_container=valid,
            extracted_text_preview=preview.strip(),
            metadata={"pdf_version": pdf_version, "estimated_page_objects": page_markers},
            backend_used="stdlib-pdf-inspector",
        )

    @staticmethod
    def _inspect_ooxml_stdlib(path: Path, fmt: str, size_bytes: int, max_chars: int) -> DocumentInspectionResult:
        if not zipfile.is_zipfile(path):
            return DocumentInspectionResult(
                file_path=str(path),
                format=fmt,
                size_bytes=size_bytes,
                valid_container=False,
                extracted_text_preview="",
                metadata={"error": "Not a valid OOXML ZIP container"},
                backend_used="stdlib-ooxml-inspector",
            )

        texts: List[str] = []
        meta: Dict[str, Any] = {}
        with zipfile.ZipFile(path, "r") as zf:
            names = zf.namelist()
            meta["archive_entries"] = len(names)
            target_xmls: List[str] = []
            if fmt == "docx":
                target_xmls = [n for n in names if n == "word/document.xml"]
            elif fmt == "pptx":
                target_xmls = sorted(n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n))
                meta["slide_count"] = len(target_xmls)
            elif fmt == "xlsx":
                target_xmls = [n for n in names if n in ("xl/sharedStrings.xml", "xl/workbook.xml")]
                meta["sheet_count"] = len([n for n in names if re.match(r"xl/worksheets/sheet\d+\.xml$", n)])

            for xml_name in target_xmls:
                try:
                    root = ET.fromstring(zf.read(xml_name))
                    for elem in root.iter():
                        if elem.text and elem.text.strip():
                            texts.append(elem.text.strip())
                except ET.ParseError:
                    continue

        preview = " ".join(texts)[:max_chars]
        return DocumentInspectionResult(
            file_path=str(path),
            format=fmt,
            size_bytes=size_bytes,
            valid_container=len(meta.get("archive_entries", 0) and names) > 0,
            extracted_text_preview=preview,
            metadata=meta,
            backend_used="stdlib-ooxml-inspector",
        )
