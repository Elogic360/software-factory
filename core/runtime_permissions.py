# SPDX-License-Identifier: Apache-2.0
"""
Software Factory — Runtime Execution Permission Profiles.

Aligns runtime isolation policies with existing ExecutionHarness risk tiers,
ExtensionManager security classifications, and ExternalSkillManager's strict
separation of:
  1. INSTALLED (present on disk in product workspace)
  2. ACTIVATED / ENABLED (available for routing)
  3. AUTHORIZED_TO_EXECUTE (explicitly granted runtime execution trust)
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

RUNTIME_PERMISSION_PROFILES = (
    "READ_ONLY",
    "PROJECT_WRITE",
    "NETWORK_RESTRICTED",
    "BUILD_EXECUTION",
    "FULL_APPROVAL_REQUIRED",
)


@dataclass(frozen=True)
class ExecutionPermissionProfile:
    profile_id: str
    description: str
    workspace_mode: str  # "ro" | "rw" | "none"
    allow_network: bool
    requires_egress_allowlist: bool
    cpu_seconds_limit: int
    memory_mb_limit: int
    max_file_size_mb: int
    max_processes: int
    default_timeout_seconds: float
    requires_execution_authorization: bool
    requires_human_approval_record: bool
    aligned_mcp_class: str  # READ_ONLY | CONTROLLED_WRITE | EXECUTION | ADMINISTRATIVE

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


PROFILE_REGISTRY: Dict[str, ExecutionPermissionProfile] = {
    "READ_ONLY": ExecutionPermissionProfile(
        profile_id="READ_ONLY",
        description="Inspect permitted project files mounted read-only; zero network, zero host home access.",
        workspace_mode="ro",
        allow_network=False,
        requires_egress_allowlist=False,
        cpu_seconds_limit=15,
        memory_mb_limit=512,
        max_file_size_mb=16,
        max_processes=32,
        default_timeout_seconds=15.0,
        requires_execution_authorization=True,
        requires_human_approval_record=False,
        aligned_mcp_class="READ_ONLY",
    ),
    "PROJECT_WRITE": ExecutionPermissionProfile(
        profile_id="PROJECT_WRITE",
        description="Modify authorized files strictly within the selected product workspace; zero network.",
        workspace_mode="rw",
        allow_network=False,
        requires_egress_allowlist=False,
        cpu_seconds_limit=30,
        memory_mb_limit=768,
        max_file_size_mb=32,
        max_processes=48,
        default_timeout_seconds=30.0,
        requires_execution_authorization=True,
        requires_human_approval_record=False,
        aligned_mcp_class="CONTROLLED_WRITE",
    ),
    "NETWORK_RESTRICTED": ExecutionPermissionProfile(
        profile_id="NETWORK_RESTRICTED",
        description="Read-only workspace with explicitly approved network egress destinations via allowlist/proxy.",
        workspace_mode="ro",
        allow_network=True,
        requires_egress_allowlist=True,
        cpu_seconds_limit=30,
        memory_mb_limit=512,
        max_file_size_mb=16,
        max_processes=32,
        default_timeout_seconds=30.0,
        requires_execution_authorization=True,
        requires_human_approval_record=True,
        aligned_mcp_class="EXECUTION",
    ),
    "BUILD_EXECUTION": ExecutionPermissionProfile(
        profile_id="BUILD_EXECUTION",
        description="Execute approved build and test commands inside isolated workspace with offline network namespace.",
        workspace_mode="rw",
        allow_network=False,
        requires_egress_allowlist=False,
        cpu_seconds_limit=60,
        memory_mb_limit=1536,
        max_file_size_mb=64,
        max_processes=96,
        default_timeout_seconds=60.0,
        requires_execution_authorization=True,
        requires_human_approval_record=False,
        aligned_mcp_class="EXECUTION",
    ),
    "FULL_APPROVAL_REQUIRED": ExecutionPermissionProfile(
        profile_id="FULL_APPROVAL_REQUIRED",
        description="High-risk execution requiring explicit human ApprovalRecord, audit logging, and strict cleanup.",
        workspace_mode="rw",
        allow_network=False,
        requires_egress_allowlist=False,
        cpu_seconds_limit=60,
        memory_mb_limit=1024,
        max_file_size_mb=64,
        max_processes=64,
        default_timeout_seconds=60.0,
        requires_execution_authorization=True,
        requires_human_approval_record=True,
        aligned_mcp_class="ADMINISTRATIVE",
    ),
}


def get_permission_profile(profile_id: str) -> ExecutionPermissionProfile:
    pid = (profile_id or "").strip().upper()
    if pid not in PROFILE_REGISTRY:
        raise ValueError(f"Unknown runtime permission profile '{profile_id}'. Allowed: {RUNTIME_PERMISSION_PROFILES}")
    return PROFILE_REGISTRY[pid]


def validate_runtime_authorization(
    profile_id: str,
    installed: bool,
    enabled: bool,
    authorized_to_execute: bool,
    human_approval_by: Optional[str] = None,
    allowed_network_destinations: Optional[List[str]] = None,
    egress_proxy_url: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Validates the 3-stage lifecycle separation (installed -> enabled -> authorized_to_execute)
    plus profile-specific human approval and network allowlist requirements.
    """
    profile = get_permission_profile(profile_id)
    violations: List[str] = []

    if not installed:
        violations.append("Capability/skill is not installed in the target product workspace.")
    if not enabled:
        violations.append("Capability/skill is disabled (activation required before execution).")
    if profile.requires_execution_authorization and not authorized_to_execute:
        violations.append("Capability/skill is installed/enabled but NOT authorized_to_execute.")
    if profile.requires_human_approval_record and not (human_approval_by and human_approval_by.strip()):
        violations.append(f"Profile '{profile.profile_id}' requires explicit human approval record.")
    if profile.requires_egress_allowlist:
        if not allowed_network_destinations:
            violations.append("NETWORK_RESTRICTED requires non-empty allowed_network_destinations.")
        if not (egress_proxy_url and egress_proxy_url.strip()):
            violations.append(
                "NETWORK_RESTRICTED fail-closed: rootless kernel namespaces cannot enforce per-domain egress without an explicit egress_proxy_url."
            )

    return {
        "authorized": len(violations) == 0,
        "profile": profile.to_dict(),
        "violations": violations,
    }
