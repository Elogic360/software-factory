# SPDX-License-Identifier: Apache-2.0
"""
Software Factory Capability Installer & Lifecycle Verifier.

Supports:
  - Zero-infrastructure static verification by default (license + security audit)
  - Explicitly permitted, isolated subprocess health-check execution with sanitized
    environment (no host secrets inherited), temporary working directory with guaranteed
    cleanup, ConstitutionGuard command checks, and hard timeout enforcement.
"""
from __future__ import annotations

import os
import shlex
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, Optional

from core.constitution_guard import ConstitutionGuard
from core.security_auditor import SecurityAuditor

APPROVED_OSS_LICENSES = ("MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "PSF-2.0", "0BSD")


class CapabilityInstaller:
    """Enterprise Capability Installer ensuring verifiable, isolated, and reversible installations."""

    def __init__(self, sandbox_dir: Optional[str] = None):
        if sandbox_dir is None:
            self.sandbox_dir = Path(__file__).resolve().parent.parent / "cache" / "sandbox"
        else:
            self.sandbox_dir = Path(sandbox_dir)
        self.sandbox_dir.mkdir(parents=True, exist_ok=True)
        self.security_auditor = SecurityAuditor()
        self.guard = ConstitutionGuard()

    def execute_isolated_healthcheck(
        self,
        command: str,
        allow_execution: bool = False,
        timeout_seconds: float = 5.0,
    ) -> Dict[str, Any]:
        """
        Executes a health-check command in a temporary, isolated directory with sanitized
        environment variables (preventing secret inheritance) and strict wall-clock timeout.
        Requires explicit `allow_execution=True`.
        """
        if not allow_execution:
            return {
                "executed": False,
                "execution_mode": "STATIC_ONLY_EXECUTION_DISABLED",
                "passed": False,
                "reason": "Explicit allow_execution=True permission is required to run health-check commands.",
            }

        safety = self.guard.verify_command_safety(command)
        if not safety["allowed"]:
            return {
                "executed": False,
                "execution_mode": "BLOCKED_BY_CONSTITUTION_GUARD",
                "passed": False,
                "reason": safety["reason"],
            }

        sec = self.security_auditor.scan_content(command)
        if not sec["is_clean"]:
            return {
                "executed": False,
                "execution_mode": "BLOCKED_BY_SECURITY_AUDITOR",
                "passed": False,
                "reason": f"Security auditor rejected command ({sec['verdict']}).",
            }

        try:
            argv = shlex.split(command)
        except ValueError as exc:
            return {
                "executed": False,
                "execution_mode": "INVALID_COMMAND",
                "passed": False,
                "reason": str(exc),
            }

        if not argv:
            return {"executed": False, "execution_mode": "EMPTY_COMMAND", "passed": False, "reason": "Empty command."}

        # Minimal sanitized environment: never pass host API keys or private tokens
        safe_env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
        }

        t0 = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="sf_sandbox_", dir=str(self.sandbox_dir)) as tmp_dir:
            try:
                proc = subprocess.run(
                    argv,
                    cwd=tmp_dir,
                    env=safe_env,
                    capture_output=True,
                    text=True,
                    timeout=timeout_seconds,
                    shell=False,
                )
                return {
                    "executed": True,
                    "execution_mode": "ISOLATED_SUBPROCESS",
                    "passed": proc.returncode == 0,
                    "returncode": proc.returncode,
                    "stdout": proc.stdout.strip()[:500],
                    "stderr": proc.stderr.strip()[:500],
                    "elapsed_ms": round((time.monotonic() - t0) * 1000, 2),
                    "cleaned_up": True,
                }
            except subprocess.TimeoutExpired:
                return {
                    "executed": True,
                    "execution_mode": "ISOLATED_SUBPROCESS",
                    "passed": False,
                    "returncode": None,
                    "timed_out": True,
                    "elapsed_ms": round((time.monotonic() - t0) * 1000, 2),
                    "cleaned_up": True,
                }
            except FileNotFoundError as exc:
                return {
                    "executed": True,
                    "execution_mode": "ISOLATED_SUBPROCESS",
                    "passed": False,
                    "error": str(exc),
                    "cleaned_up": True,
                }

    def process_and_verify(
        self,
        capability_manifest: Dict[str, Any],
        execute_healthcheck: bool = False,
        timeout_seconds: float = 5.0,
    ) -> Dict[str, Any]:
        """
        Executes verification pipeline:
        1. Apache-2.0 compatible license verification
        2. Security static scan on install command
        3. Optional isolated subprocess health check (when `execute_healthcheck=True`)
        """
        cap_id = capability_manifest.get("id", "unknown-cap")
        license_type = str(capability_manifest.get("license", "UNKNOWN"))

        # 1. License Check (aligned strictly with docs/DEPENDENCY_LICENSE_POLICY.md)
        license_ok = any(lic in license_type for lic in APPROVED_OSS_LICENSES)

        # 2. Security scan on installation commands
        install_meta = capability_manifest.get("installation", {})
        install_cmd = install_meta.get("command", "")
        sec_result = self.security_auditor.scan_content(install_cmd)

        # 3. Health check (static-only by default; real isolated execution when explicitly requested)
        health_cmd = capability_manifest.get("health_check", {}).get("command", "")
        if execute_healthcheck and health_cmd:
            hc_res = self.execute_isolated_healthcheck(
                health_cmd, allow_execution=True, timeout_seconds=timeout_seconds
            )
            hc_ok = bool(hc_res["passed"])
            mode = hc_res["execution_mode"]
        else:
            hc_res = {
                "executed": False,
                "execution_mode": "STATIC_MANIFEST_ONLY",
                "passed": None,
            }
            hc_ok = True
            mode = "STATIC_MANIFEST_ONLY"

        verified = license_ok and sec_result["is_clean"] and hc_ok

        return {
            "capability_id": cap_id,
            "license_verified": license_ok,
            "security_verdict": sec_result["verdict"],
            "trust_level": sec_result["trust_level"],
            "verification_mode": mode,
            "health_check_result": hc_res,
            "verification_status": "VERIFIED" if verified else "FAILED",
            "rollback_strategy": capability_manifest.get("rollback", {}).get("strategy", "version-pin"),
            "timestamp": time.time(),
        }
