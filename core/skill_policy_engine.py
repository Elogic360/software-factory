# SPDX-License-Identifier: Apache-2.0
"""
Software Factory — External Skill Licence & Usage Policy Engine.

Evaluates intended engineering operations against verified legal classifications
without conflating public accessibility with open source, and without turning
UNKNOWN or UNLICENSED status into automatic approval.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

LICENSE_CLASSES = {
    "OPEN_SOURCE",
    "SOURCE_AVAILABLE",
    "PROPRIETARY",
    "CUSTOM_LICENSE",
    "TOS_RESTRICTED",
    "UNLICENSED",
    "UNKNOWN",
}

SKILL_OPERATIONS = (
    "DOWNLOAD",
    "LOCAL_INSTALL",
    "LOCAL_EXECUTE",
    "MODIFY",
    "INTERNAL_COMMERCIAL_USE",
    "PRODUCT_DISTRIBUTION",
    "PUBLIC_REDISTRIBUTION",
    "FACTORY_PACKAGE_INCLUSION",
)

POLICY_OUTCOMES = {
    "ALLOWED",
    "ALLOWED_WITH_CONDITIONS",
    "REQUIRES_OWNER_APPROVAL",
    "REQUIRES_LEGAL_REVIEW",
    "BLOCKED",
    "UNKNOWN",
}

PERMISSIVE_SPDX = {"Apache-2.0", "MIT", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD", "PSF-2.0", "Unlicense"}
COPYLEFT_SPDX = {"GPL-2.0", "GPL-2.0-only", "GPL-3.0", "GPL-3.0-only", "AGPL-3.0", "AGPL-3.0-only"}


@dataclass
class LicenseInspection:
    license_class: str
    license_identifier: str
    license_evidence: str
    terms_of_service_url: str = ""
    required_attribution: str = ""
    is_dual_cc_by: bool = False
    is_strong_copyleft: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PolicyDecision:
    operation: str
    license_class: str
    license_identifier: str
    outcome: str
    conditions: List[str] = field(default_factory=list)
    rationale: str = ""
    requires_human_decision: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class SkillPolicyEngine:
    """Operation-aware legal & terms-of-service policy evaluator for external skills."""

    @staticmethod
    def inspect_directory_license(skill_dir: Path) -> LicenseInspection:
        """
        Inspects actual LICENSE* and SKILL.md files inside a skill directory.
        Never fabricates a license if none exists.
        """
        root = Path(skill_dir)
        lic_files = sorted(
            p for p in root.glob("*LICENSE*") if p.is_file()
        ) + sorted(
            p for p in root.glob("*COPYING*") if p.is_file()
        )
        skill_md = root / "SKILL.md"
        frontmatter_lic = ""
        if skill_md.exists():
            head = skill_md.read_text(encoding="utf-8", errors="ignore")[:1500]
            m = re.search(r"(?mi)^license:\s*(.+)$", head)
            if m:
                frontmatter_lic = m.group(1).strip().strip("'\"")

        if not lic_files and not frontmatter_lic:
            return LicenseInspection(
                license_class="UNLICENSED",
                license_identifier="NONE",
                license_evidence="No LICENSE file or license metadata found in skill directory.",
                required_attribution="",
            )

        combined_text = ""
        evidence_paths: List[str] = []
        for lf in lic_files:
            combined_text += "\n" + lf.read_text(encoding="utf-8", errors="ignore")
            evidence_paths.append(lf.name)
        low = (combined_text + "\n" + frontmatter_lic).lower()

        # Extract copyright line if present
        c_match = re.search(r"(?mi)^((?:©|copyright).+)$", combined_text)
        attribution = c_match.group(1).strip() if c_match else ""

        # 1. Terms-of-Service restricted (e.g., Anthropic Consumer/Commercial ToS document skills)
        if (
            "anthropic's consumer terms" in low
            or "commercial terms of service" in low
            or "retain copies of these" in low and "outside the services" in low
        ):
            tos_match = re.search(r"https://[^\s]+terms[^\s]*", combined_text)
            return LicenseInspection(
                license_class="TOS_RESTRICTED",
                license_identifier="Proprietary-Anthropic-ToS",
                license_evidence=f"{', '.join(evidence_paths) or 'SKILL.md'}: Terms-of-Service restrictions forbid extraction/copying/redistribution outside Services.",
                terms_of_service_url=tos_match.group(0) if tos_match else "https://www.anthropic.com/legal/commercial-terms",
                required_attribution=attribution or "© 2025 Anthropic, PBC. All rights reserved.",
            )

        # 2. Source-available
        if "source-available" in low or "business source license" in low or "sspl" in low:
            return LicenseInspection(
                license_class="SOURCE_AVAILABLE",
                license_identifier=frontmatter_lic or "Source-Available",
                license_evidence=", ".join(evidence_paths) or "SKILL.md",
                required_attribution=attribution,
            )

        # 3. Proprietary
        if "proprietary" in low and "apache" not in low and "mit license" not in low:
            return LicenseInspection(
                license_class="PROPRIETARY",
                license_identifier=frontmatter_lic or "Proprietary",
                license_evidence=", ".join(evidence_paths) or "SKILL.md",
                required_attribution=attribution,
            )

        # 4. Strong Copyleft (GPL/AGPL)
        if "gnu affero general public license" in low or "agpl" in frontmatter_lic.lower():
            return LicenseInspection(
                license_class="OPEN_SOURCE",
                license_identifier="AGPL-3.0",
                license_evidence=", ".join(evidence_paths) or "SKILL.md",
                required_attribution=attribution,
                is_strong_copyleft=True,
            )
        if "gnu general public license" in low or "gpl-" in frontmatter_lic.lower():
            return LicenseInspection(
                license_class="OPEN_SOURCE",
                license_identifier="GPL-3.0",
                license_evidence=", ".join(evidence_paths) or "SKILL.md",
                required_attribution=attribution,
                is_strong_copyleft=True,
            )

        # 5. Dual CC-BY-4.0 + Apache-2.0 / MIT
        has_cc_by = ("cc-by-4.0" in low) or ("creative commons attribution 4.0" in low)
        if "apache license" in low or "apache-2.0" in low:
            return LicenseInspection(
                license_class="OPEN_SOURCE",
                license_identifier="CC-BY-4.0 AND Apache-2.0" if has_cc_by else "Apache-2.0",
                license_evidence=", ".join(evidence_paths) or "SKILL.md",
                required_attribution=attribution or "Preserve Apache-2.0 LICENSE and NOTICE.",
                is_dual_cc_by=has_cc_by,
            )
        if "mit license" in low or frontmatter_lic.upper() == "MIT":
            return LicenseInspection(
                license_class="OPEN_SOURCE",
                license_identifier="MIT AND CC-BY-4.0" if has_cc_by else "MIT",
                license_evidence=", ".join(evidence_paths) or "SKILL.md",
                required_attribution=attribution or "Preserve MIT copyright notice.",
                is_dual_cc_by=has_cc_by,
            )
        if "bsd 3-clause" in low or "bsd-3-clause" in low:
            return LicenseInspection(
                license_class="OPEN_SOURCE",
                license_identifier="BSD-3-Clause",
                license_evidence=", ".join(evidence_paths) or "SKILL.md",
                required_attribution=attribution,
            )
        if "bsd 2-clause" in low or "bsd-2-clause" in low:
            return LicenseInspection(
                license_class="OPEN_SOURCE",
                license_identifier="BSD-2-Clause",
                license_evidence=", ".join(evidence_paths) or "SKILL.md",
                required_attribution=attribution,
            )

        # 6. Unknown / Custom (never assume open source!)
        return LicenseInspection(
            license_class="UNKNOWN",
            license_identifier=frontmatter_lic or "UNKNOWN",
            license_evidence=", ".join(evidence_paths) or "SKILL.md",
            required_attribution=attribution,
        )

    def evaluate(
        self,
        license_class: str,
        operation: str,
        license_identifier: str = "UNKNOWN",
        is_dual_cc_by: bool = False,
        is_strong_copyleft: bool = False,
    ) -> PolicyDecision:
        """Evaluates a single intended operation against the legal classification."""
        lcls = (license_class or "UNKNOWN").upper()
        op = (operation or "").upper()
        if lcls not in LICENSE_CLASSES:
            lcls = "UNKNOWN"
        if op not in SKILL_OPERATIONS:
            raise ValueError(f"Unsupported operation '{operation}'. Supported: {SKILL_OPERATIONS}")

        # Auto-detect strong copyleft / dual CC-BY from identifier if caller passed raw strings
        lic_up = (license_identifier or "").upper()
        if any(tok in lic_up for tok in ("GPL", "AGPL")):
            is_strong_copyleft = True
        if "CC-BY" in lic_up:
            is_dual_cc_by = True

        # 1. OPEN_SOURCE
        if lcls == "OPEN_SOURCE":
            if is_strong_copyleft:
                matrix = {
                    "DOWNLOAD": ("ALLOWED", [], "Public OSI copyleft source download permitted."),
                    "LOCAL_INSTALL": ("REQUIRES_OWNER_APPROVAL", ["Must remain strictly project-scoped; do not bundle into Apache-2.0 core."], "Strong copyleft requires owner sign-off even for local product installation."),
                    "LOCAL_EXECUTE": ("REQUIRES_OWNER_APPROVAL", ["Explicit execution authorization required."], "Strong copyleft execution requires owner sign-off."),
                    "MODIFY": ("REQUIRES_LEGAL_REVIEW", ["Copyleft derivative obligations apply."], "Modifying copyleft software triggers share-alike obligations."),
                    "INTERNAL_COMMERCIAL_USE": ("REQUIRES_LEGAL_REVIEW", ["Confirm AGPL network-interaction clause if exposed."], "Review copyleft/AGPL triggers."),
                    "PRODUCT_DISTRIBUTION": ("BLOCKED", [], "Strong copyleft is incompatible with Apache-2.0 proprietary/permissive product bundling."),
                    "PUBLIC_REDISTRIBUTION": ("BLOCKED", [], "Prohibited in Apache-2.0 public core distribution."),
                    "FACTORY_PACKAGE_INCLUSION": ("BLOCKED", [], "Prohibited by docs/DEPENDENCY_LICENSE_POLICY.md."),
                }
            elif is_dual_cc_by:
                matrix = {
                    "DOWNLOAD": ("ALLOWED", [], "Permitted under upstream dual license."),
                    "LOCAL_INSTALL": ("ALLOWED_WITH_CONDITIONS", ["Preserve original LICENSE, CC-BY-4.0 attribution, and copyright notices."], "Permitted for project-scoped installation with attribution."),
                    "LOCAL_EXECUTE": ("ALLOWED_WITH_CONDITIONS", ["Requires explicit execution authorization."], "Permitted with attribution and authorization."),
                    "MODIFY": ("ALLOWED_WITH_CONDITIONS", ["Indicate changes per Apache-2.0/CC-BY-4.0."], "Permitted with modification notices."),
                    "INTERNAL_COMMERCIAL_USE": ("ALLOWED_WITH_CONDITIONS", ["Preserve attribution notices."], "Permitted internally with notices."),
                    "PRODUCT_DISTRIBUTION": ("REQUIRES_OWNER_APPROVAL", ["Preserve CC-BY-4.0 attribution for non-code content."], "Owner review required before redistributing CC-BY-4.0 prose."),
                    "PUBLIC_REDISTRIBUTION": ("REQUIRES_OWNER_APPROVAL", ["Preserve CC-BY-4.0 + code license notices separately."], "Owner approval required to preserve dual-license notices."),
                    "FACTORY_PACKAGE_INCLUSION": ("REQUIRES_LEGAL_REVIEW", ["Do not relicense CC-BY-4.0 prose under Apache-2.0."], "Core Python package excludes dual CC-BY-4.0 skill bundles."),
                }
            else:
                matrix = {
                    "DOWNLOAD": ("ALLOWED", [], "Permissive OSI open-source download permitted."),
                    "LOCAL_INSTALL": ("ALLOWED_WITH_CONDITIONS", ["Preserve original LICENSE/NOTICE files verbatim."], "Permitted for isolated project-scoped installation."),
                    "LOCAL_EXECUTE": ("ALLOWED_WITH_CONDITIONS", ["Skill must be explicitly authorized_to_execute after inspection."], "Permitted after explicit security authorization."),
                    "MODIFY": ("ALLOWED_WITH_CONDITIONS", ["Retain original copyright & state changes where required."], "Permitted under permissive OSI license."),
                    "INTERNAL_COMMERCIAL_USE": ("ALLOWED", [], "Permissive OSI licenses allow commercial use."),
                    "PRODUCT_DISTRIBUTION": ("ALLOWED_WITH_CONDITIONS", ["Include upstream LICENSE/NOTICE in distribution."], "Permitted with attribution preserved."),
                    "PUBLIC_REDISTRIBUTION": ("ALLOWED_WITH_CONDITIONS", ["Retain upstream copyright, license, and attribution."], "Permitted with notices preserved."),
                    "FACTORY_PACKAGE_INCLUSION": ("ALLOWED_WITH_CONDITIONS", ["Must pass Dependency License Policy & remain optional if large."], "Compatible with Apache-2.0."),
                }
            outcome, conds, rationale = matrix[op]

        # 2. TOS_RESTRICTED
        elif lcls == "TOS_RESTRICTED":
            if op == "INTERNAL_COMMERCIAL_USE":
                outcome = "REQUIRES_LEGAL_REVIEW"
                conds = ["Only permitted inside the vendor's hosted Services under an active Agreement; never extract locally."]
                rationale = "Vendor Terms of Service restrict usage strictly to authorized vendor Services."
            else:
                outcome = "BLOCKED"
                conds = []
                rationale = "Vendor Terms of Service explicitly prohibit extraction, local retention, copying, modification, or redistribution outside vendor Services."

        # 3. SOURCE_AVAILABLE
        elif lcls == "SOURCE_AVAILABLE":
            if op == "DOWNLOAD":
                outcome, conds, rationale = "REQUIRES_OWNER_APPROVAL", ["Inspect source-available restrictions before downloading."], "Source-available terms are non-OSI."
            elif op in ("LOCAL_INSTALL", "LOCAL_EXECUTE", "INTERNAL_COMMERCIAL_USE"):
                outcome, conds, rationale = "REQUIRES_LEGAL_REVIEW", ["Verify commercial and non-production limits in upstream terms."], "Source-available usage requires legal verification."
            else:
                outcome, conds, rationale = "BLOCKED", [], "Source-available code cannot be modified freely or redistributed in an Apache-2.0 package."

        # 4. PROPRIETARY
        elif lcls == "PROPRIETARY":
            if op in ("DOWNLOAD", "LOCAL_INSTALL", "LOCAL_EXECUTE", "INTERNAL_COMMERCIAL_USE"):
                outcome, conds, rationale = "REQUIRES_LEGAL_REVIEW", ["Requires executed vendor license agreement."], "Proprietary materials require explicit contractual grant."
            else:
                outcome, conds, rationale = "BLOCKED", [], "Proprietary materials cannot be modified or redistributed."

        # 5. CUSTOM_LICENSE
        elif lcls == "CUSTOM_LICENSE":
            if op == "DOWNLOAD":
                outcome, conds, rationale = "REQUIRES_OWNER_APPROVAL", ["Review custom license text prior to use."], "Custom license is non-standard."
            elif op in ("PUBLIC_REDISTRIBUTION", "FACTORY_PACKAGE_INCLUSION"):
                outcome, conds, rationale = "BLOCKED", [], "Unvetted custom licenses are blocked from public/core distribution."
            else:
                outcome, conds, rationale = "REQUIRES_LEGAL_REVIEW", ["Legal review required for custom license terms."], "Custom license requires legal sign-off."

        # 6. UNLICENSED
        elif lcls == "UNLICENSED":
            if op == "DOWNLOAD":
                outcome, conds, rationale = "REQUIRES_LEGAL_REVIEW", ["Missing license means all rights reserved by default."], "No license grant present."
            else:
                outcome, conds, rationale = "BLOCKED", [], "Unlicensed third-party code carries default all-rights-reserved restrictions and cannot be installed or distributed."

        # 7. UNKNOWN (Never auto-approve!)
        else:
            if op == "DOWNLOAD":
                outcome, conds, rationale = "UNKNOWN", ["Verify upstream license before proceeding."], "License status is unknown."
            elif op in ("LOCAL_INSTALL", "LOCAL_EXECUTE", "INTERNAL_COMMERCIAL_USE"):
                outcome, conds, rationale = "REQUIRES_LEGAL_REVIEW", ["Resolve UNKNOWN license status before installation or use."], "Unknown legal status is never auto-approved."
            else:
                outcome, conds, rationale = "BLOCKED", [], "Cannot modify or redistribute material with UNKNOWN license."

        return PolicyDecision(
            operation=op,
            license_class=lcls,
            license_identifier=license_identifier,
            outcome=outcome,
            conditions=conds,
            rationale=rationale,
            requires_human_decision=outcome in ("REQUIRES_OWNER_APPROVAL", "REQUIRES_LEGAL_REVIEW", "UNKNOWN"),
        )

    def evaluate_all_operations(
        self,
        license_class: str,
        license_identifier: str = "UNKNOWN",
        is_dual_cc_by: bool = False,
        is_strong_copyleft: bool = False,
    ) -> Dict[str, Dict[str, Any]]:
        return {
            op: self.evaluate(
                license_class,
                op,
                license_identifier=license_identifier,
                is_dual_cc_by=is_dual_cc_by,
                is_strong_copyleft=is_strong_copyleft,
            ).to_dict()
            for op in SKILL_OPERATIONS
        }
