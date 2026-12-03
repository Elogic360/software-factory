"""
Software Factory — Deterministic Execution & Verification Harness.

Enforces programmatic safety controls before and after agent execution:
  - Workspace & Git boundary checks
  - Command safety validation (delegating to ConstitutionGuard)
  - Secret leakage scanning on text/diffs
  - File write boundary enforcement
  - Risk tiers: LOW, MEDIUM, HIGH, CRITICAL
  - Mandatory human approval gate for CRITICAL operations
  - Append-only JSONL execution audit log
"""
from __future__ import annotations

import fnmatch
import json
import re
import subprocess
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.constitution_guard import ConstitutionGuard

RISK_LEVELS = ("LOW", "MEDIUM", "HIGH", "CRITICAL")

SECRET_LEAK_PATTERNS = [
    (r"ghp_[A-Za-z0-9]{30,}", "GitHub Personal Access Token"),
    (r"sk-[A-Za-z0-9]{20,}", "API Secret Key (sk-*)"),
    (r"AIza[0-9A-Za-z\-_]{30,}", "Google API Key"),
    (r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", "Private Cryptographic Key"),
    (r"(?:SECRET_KEY|API_KEY|PASSWORD|ACCESS_TOKEN)\s*[:=]\s*['\"][^'\"<]{8,}['\"]", "Hardcoded Secret Assignment"),
]


@dataclass
class ApprovalRecord:
    approved_by: str
    reason: str
    scope: str
    timestamp: float = field(default_factory=time.time)


@dataclass
class HarnessCheckResult:
    allowed: bool
    risk_level: str
    requires_human_approval: bool
    checks_passed: List[str]
    violations: List[str]
    workspace_git_status: Optional[Dict[str, Any]] = None
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ExecutionHarness:
    """Programmatic execution gatekeeper and audit logger for autonomous engineering."""

    def __init__(
        self,
        workspace_root: Optional[Path] = None,
        audit_log_path: Optional[Path] = None,
    ):
        self.workspace_root = Path(workspace_root or Path(__file__).resolve().parent.parent).resolve()
        self.guard = ConstitutionGuard()
        if audit_log_path is None:
            audit_log_path = Path(__file__).resolve().parent.parent / "logs" / "harness_audit.jsonl"
        self.audit_log_path = Path(audit_log_path)
        self.audit_log_path.parent.mkdir(parents=True, exist_ok=True)

    def inspect_git_state(self, repo_path: Optional[Path] = None) -> Dict[str, Any]:
        target = Path(repo_path or self.workspace_root)
        try:
            branch = subprocess.check_output(
                ["git", "-C", str(target), "rev-parse", "--abbrev-ref", "HEAD"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=3,
            ).strip()
            status_out = subprocess.check_output(
                ["git", "-C", str(target), "status", "--porcelain"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=3,
            ).splitlines()
            return {
                "is_git_repo": True,
                "branch": branch,
                "dirty": len(status_out) > 0,
                "changed_entries": len(status_out),
            }
        except Exception:
            return {"is_git_repo": False, "branch": None, "dirty": False, "changed_entries": 0}

    def scan_for_secrets(self, text: str) -> List[Dict[str, str]]:
        findings = []
        for pattern, label in SECRET_LEAK_PATTERNS:
            if re.search(pattern, text):
                findings.append({"type": label, "pattern": pattern})
        return findings

    def check_write_boundaries(
        self,
        target_files: List[str],
        allowed_patterns: Optional[List[str]] = None,
    ) -> List[str]:
        violations = []
        for fp in target_files:
            # Block path traversal outside workspace
            resolved = (self.workspace_root / fp).resolve() if not Path(fp).is_absolute() else Path(fp).resolve()
            try:
                rel = str(resolved.relative_to(self.workspace_root))
            except ValueError:
                violations.append(f"Path '{fp}' escapes workspace boundary '{self.workspace_root}'.")
                continue
            if allowed_patterns is not None:
                if not any(fnmatch.fnmatch(rel, pat) for pat in allowed_patterns):
                    violations.append(f"Path '{rel}' is outside allowed write patterns {allowed_patterns}.")
        return violations

    def classify_risk(
        self,
        action_description: str,
        command: Optional[str] = None,
        target_files: Optional[List[str]] = None,
    ) -> str:
        combined = f"{action_description} {command or ''} {' '.join(target_files or [])}".lower()
        if re.search(r"\b(production deploy|prod deploy|drop database|drop table|secret rotation|delete data|rm -rf|force[- ]push|kube.*apply.*prod)\b", combined):
            return "CRITICAL"
        if re.search(r"\b(migration|alembic|terraform|k8s|kubernetes|docker-compose\.prod|github/workflows|auth|rbac|jwt|security)\b", combined):
            return "HIGH"
        if target_files or command:
            return "MEDIUM"
        return "LOW"

    def pre_execute_check(
        self,
        action_description: str,
        command: Optional[str] = None,
        target_files: Optional[List[str]] = None,
        allowed_write_patterns: Optional[List[str]] = None,
        payload_text: str = "",
        explicit_risk: Optional[str] = None,
        approval: Optional[ApprovalRecord] = None,
        record_audit: bool = True,
    ) -> HarnessCheckResult:
        """Runs deterministic pre-execution security, boundary, and approval gates."""
        risk = explicit_risk.upper() if explicit_risk and explicit_risk.upper() in RISK_LEVELS else self.classify_risk(
            action_description, command=command, target_files=target_files
        )
        checks_passed: List[str] = []
        violations: List[str] = []

        # 1. Workspace check
        if self.workspace_root.exists():
            checks_passed.append("workspace_exists")
        else:
            violations.append(f"Workspace does not exist: {self.workspace_root}")

        # 2. Git inspection
        git_state = self.inspect_git_state()
        checks_passed.append("git_state_inspected")

        # 3. Command safety check
        if command:
            cmd_verdict = self.guard.verify_command_safety(command)
            if cmd_verdict["allowed"]:
                checks_passed.append("command_safety_passed")
            else:
                violations.append(f"Destructive command blocked: {cmd_verdict['reason']}")

        # 4. Write boundary check
        if target_files:
            wb_violations = self.check_write_boundaries(target_files, allowed_write_patterns)
            if wb_violations:
                violations.extend(wb_violations)
            else:
                checks_passed.append("write_boundaries_passed")

        # 5. Secret scan
        secret_hits = self.scan_for_secrets(payload_text + " " + (command or ""))
        if secret_hits:
            violations.append(f"Potential secrets detected: {[s['type'] for s in secret_hits]}")
        else:
            checks_passed.append("secret_scan_clean")

        # 6. Human approval gate for CRITICAL operations
        needs_approval = risk == "CRITICAL"
        if needs_approval:
            if approval and approval.approved_by.strip():
                checks_passed.append(f"human_approval_verified({approval.approved_by})")
            else:
                violations.append("CRITICAL operation blocked: explicit human approval record is required.")

        result = HarnessCheckResult(
            allowed=(len(violations) == 0),
            risk_level=risk,
            requires_human_approval=needs_approval,
            checks_passed=checks_passed,
            violations=violations,
            workspace_git_status=git_state,
        )

        if record_audit:
            self._append_audit({
                "event": "pre_execute_check",
                "action": action_description[:160],
                "result": result.to_dict(),
            })
        return result

    def post_execute_validate(
        self,
        action_description: str,
        modified_files: List[str],
        test_files: List[str],
        tests_passed: bool,
        diff_text: str = "",
        record_audit: bool = True,
    ) -> Dict[str, Any]:
        """Runs deterministic post-execution validation: TDD gate, secret scan, and invariant check."""
        tdd = self.guard.evaluate_tdd_gate(modified_files, test_files, test_run_passed=tests_passed)
        secret_hits = self.scan_for_secrets(diff_text)
        invariant_hits = []
        if diff_text:
            for fp in modified_files:
                invariant_hits.extend(self.guard.scan_code_invariants(fp, diff_text))

        passed = (tdd["status"] == "PASSED") and (not secret_hits) and (not invariant_hits)
        report = {
            "passed": passed,
            "tdd_gate": tdd,
            "secret_findings": secret_hits,
            "invariant_violations": invariant_hits,
            "timestamp": time.time(),
        }
        if record_audit:
            self._append_audit({
                "event": "post_execute_validate",
                "action": action_description[:160],
                "passed": passed,
                "secret_count": len(secret_hits),
                "invariant_count": len(invariant_hits),
            })
        return report

    def _append_audit(self, entry: Dict[str, Any]) -> None:
        with open(self.audit_log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
