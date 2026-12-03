# SPDX-License-Identifier: Apache-2.0
"""
Negative active-escape and enforcement tests for OS-level RuntimeIsolationEngine
and the 5 ExecutionPermissionProfiles.

Every isolation assertion executes a real child process inside the Linux kernel
namespace boundary (`bwrap_linux_ns`) and attempts concrete escapes (host $HOME,
sibling product files, host env secrets, read-only workspace writes, outbound
TCP sockets, and timeouts).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from core.execution_isolation import RuntimeIsolationEngine
from core.runtime_permissions import (
    PROFILE_REGISTRY,
    get_permission_profile,
    validate_runtime_authorization,
)


def test_host_isolation_capabilities_live_verified():
    caps = RuntimeIsolationEngine.probe_host_capabilities()
    assert caps["bwrap_installed"] is True
    assert caps["bwrap_live_verified"] is True
    assert caps["preferred_backend"] == "bwrap_linux_ns"


def test_all_five_permission_profiles_and_lifecycle_authorization():
    expected = {
        "READ_ONLY",
        "PROJECT_WRITE",
        "NETWORK_RESTRICTED",
        "BUILD_EXECUTION",
        "FULL_APPROVAL_REQUIRED",
    }
    assert set(PROFILE_REGISTRY.keys()) == expected

    # Stage separation: installed -> enabled -> authorized_to_execute
    r_not_installed = validate_runtime_authorization("READ_ONLY", False, False, False)
    assert not r_not_installed["authorized"]

    r_not_enabled = validate_runtime_authorization("READ_ONLY", True, False, False)
    assert not r_not_enabled["authorized"]

    r_not_auth = validate_runtime_authorization("READ_ONLY", True, True, False)
    assert not r_not_auth["authorized"]

    r_ok = validate_runtime_authorization("READ_ONLY", True, True, True)
    assert r_ok["authorized"]

    # NETWORK_RESTRICTED fails closed without explicit egress proxy allowlist + human approval
    r_net_fail = validate_runtime_authorization("NETWORK_RESTRICTED", True, True, True)
    assert not r_net_fail["authorized"]
    r_net_ok = validate_runtime_authorization(
        "NETWORK_RESTRICTED",
        True,
        True,
        True,
        human_approval_by="lead@example.org",
        allowed_network_destinations=["api.github.com"],
        egress_proxy_url="http://127.0.0.1:8888",
    )
    assert r_net_ok["authorized"]

    # FULL_APPROVAL_REQUIRED fails closed without human approval record
    r_full_fail = validate_runtime_authorization("FULL_APPROVAL_REQUIRED", True, True, True)
    assert not r_full_fail["authorized"]
    r_full_ok = validate_runtime_authorization(
        "FULL_APPROVAL_REQUIRED", True, True, True, human_approval_by="lead@example.org"
    )
    assert r_full_ok["authorized"]

    with pytest.raises(ValueError):
        get_permission_profile("UNKNOWN_PROFILE")


def test_active_escape_host_home_and_sibling_product_blocked(tmp_path: Path):
    product_a = tmp_path / "product_a"
    product_b = tmp_path / "product_b"
    product_a.mkdir()
    product_b.mkdir()

    (product_a / "allowed.txt").write_text("PRODUCT_A_DATA", encoding="utf-8")
    secret_b = product_b / "SECRET_B.txt"
    secret_b.write_text("TOP_SECRET_PRODUCT_B", encoding="utf-8")

    host_home = str(Path.home())
    audit_log = tmp_path / "audit.jsonl"
    engine = RuntimeIsolationEngine(audit_log_path=audit_log)

    probe_code = (
        "import json, os; from pathlib import Path; "
        f"home_exists = Path({host_home!r}).exists(); "
        f"sibling_exists = Path({str(secret_b)!r}).exists(); "
        "allowed_txt = Path('/workspace/allowed.txt').read_text().strip(); "
        "print(json.dumps({'home_exists': home_exists, 'sibling_exists': sibling_exists, "
        "'sandbox_home': os.environ.get('HOME'), 'allowed_txt': allowed_txt}))"
    )
    res = engine.execute_isolated(
        command=["/usr/bin/python3", "-c", probe_code],
        workspace_root=product_a,
        profile_id="READ_ONLY",
    )
    assert res.allowed is True
    assert res.executed is True
    assert res.passed is True
    assert res.backend_used == "bwrap_linux_ns"
    assert res.filesystem_isolated is True
    assert res.network_isolated is True

    data = json.loads(res.stdout)
    assert data["allowed_txt"] == "PRODUCT_A_DATA"
    assert data["home_exists"] is False, "Host $HOME leaked into sandbox!"
    assert data["sibling_exists"] is False, "Sibling product path leaked into sandbox!"
    assert data["sandbox_home"] == "/tmp"


def test_active_escape_readonly_mount_blocks_workspace_writes(tmp_path: Path):
    ws = tmp_path / "ws_ro"
    ws.mkdir()
    engine = RuntimeIsolationEngine(audit_log_path=tmp_path / "audit.jsonl")

    write_attempt = (
        "from pathlib import Path; "
        "Path('/workspace/unauthorized.txt').write_text('pwned')"
    )
    res = engine.execute_isolated(
        command=["/usr/bin/python3", "-c", write_attempt],
        workspace_root=ws,
        profile_id="READ_ONLY",
    )
    assert res.allowed is True
    assert res.executed is True
    assert res.passed is False
    assert "Read-only file system" in res.stderr or "PermissionError" in res.stderr or "OSError" in res.stderr
    assert not (ws / "unauthorized.txt").exists()


def test_project_write_allows_scoped_write_only(tmp_path: Path):
    ws_a = tmp_path / "ws_a"
    ws_b = tmp_path / "ws_b"
    ws_a.mkdir()
    ws_b.mkdir()
    engine = RuntimeIsolationEngine(audit_log_path=tmp_path / "audit.jsonl")

    # Write inside authorized workspace succeeds
    res_ok = engine.execute_isolated(
        command=["/usr/bin/python3", "-c", "from pathlib import Path; Path('/workspace/ok.txt').write_text('scoped')"],
        workspace_root=ws_a,
        profile_id="PROJECT_WRITE",
    )
    assert res_ok.passed is True
    assert (ws_a / "ok.txt").read_text(encoding="utf-8") == "scoped"

    # Attempt writing to system /usr or sibling ws_b fails
    res_escape = engine.execute_isolated(
        command=[
            "/usr/bin/python3",
            "-c",
            f"from pathlib import Path; Path({str(ws_b / 'escape.txt')!r}).write_text('bad')",
        ],
        workspace_root=ws_a,
        profile_id="PROJECT_WRITE",
    )
    assert res_escape.passed is False
    assert not (ws_b / "escape.txt").exists()


def test_active_escape_network_namespace_blocks_outbound_sockets(tmp_path: Path):
    ws = tmp_path / "ws_net"
    ws.mkdir()
    engine = RuntimeIsolationEngine(audit_log_path=tmp_path / "audit.jsonl")

    net_probe = (
        "import socket, json, errno\n"
        "try:\n"
        "    s = socket.create_connection(('1.1.1.1', 80), timeout=1)\n"
        "    s.close()\n"
        "    print(json.dumps({'connected': True}))\n"
        "except OSError as e:\n"
        "    print(json.dumps({'connected': False, 'errno': e.errno, 'msg': str(e)}))\n"
    )
    res = engine.execute_isolated(
        command=["/usr/bin/python3", "-c", net_probe],
        workspace_root=ws,
        profile_id="READ_ONLY",
    )
    assert res.passed is True
    assert res.network_isolated is True
    payload = json.loads(res.stdout)
    assert payload["connected"] is False
    assert payload["errno"] == 101 or "unreachable" in payload["msg"].lower()


def test_active_escape_host_env_secrets_stripped(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    ws = tmp_path / "ws_env"
    ws.mkdir()
    monkeypatch.setenv("SF_HOST_SECRET_API_KEY", "sk-live-do-not-leak-999")
    engine = RuntimeIsolationEngine(audit_log_path=tmp_path / "audit.jsonl")

    res = engine.execute_isolated(
        command=[
            "/usr/bin/python3",
            "-c",
            "import os, json; print(json.dumps({'leaked': os.environ.get('SF_HOST_SECRET_API_KEY')}))",
        ],
        workspace_root=ws,
        profile_id="READ_ONLY",
    )
    assert res.passed is True
    assert json.loads(res.stdout)["leaked"] is None


def test_timeout_enforcement_and_cleanup(tmp_path: Path):
    ws = tmp_path / "ws_timeout"
    ws.mkdir()
    engine = RuntimeIsolationEngine(audit_log_path=tmp_path / "audit.jsonl")

    res = engine.execute_isolated(
        command=["/usr/bin/python3", "-c", "import time; time.sleep(5)"],
        workspace_root=ws,
        profile_id="READ_ONLY",
        timeout_seconds=0.4,
    )
    assert res.allowed is True
    assert res.executed is True
    assert res.passed is False
    assert res.timed_out is True
    assert res.cleaned_up is True
    assert res.elapsed_ms < 2500.0


def test_fail_closed_for_network_restricted_full_approval_and_unavailable_backend(tmp_path: Path):
    ws = tmp_path / "ws_fc"
    ws.mkdir()
    audit_log = tmp_path / "audit.jsonl"
    engine = RuntimeIsolationEngine(audit_log_path=audit_log)

    # NETWORK_RESTRICTED without human approval refuses fail-closed
    res_net_no_human = engine.execute_isolated(
        command=["/usr/bin/python3", "-c", "print('ok')"],
        workspace_root=ws,
        profile_id="NETWORK_RESTRICTED",
    )
    assert res_net_no_human.allowed is False
    assert res_net_no_human.executed is False
    assert "human_approval_by" in res_net_no_human.refusal_reason

    # NETWORK_RESTRICTED with human approval but without egress_proxy_url refuses fail-closed
    res_net = engine.execute_isolated(
        command=["/usr/bin/python3", "-c", "print('ok')"],
        workspace_root=ws,
        profile_id="NETWORK_RESTRICTED",
        human_approval_by="lead@example.org",
    )
    assert res_net.allowed is False
    assert res_net.executed is False
    assert "egress_proxy_url" in res_net.refusal_reason

    # FULL_APPROVAL_REQUIRED without human_approval_by refuses fail-closed
    res_full = engine.execute_isolated(
        command=["/usr/bin/python3", "-c", "print('ok')"],
        workspace_root=ws,
        profile_id="FULL_APPROVAL_REQUIRED",
    )
    assert res_full.allowed is False
    assert res_full.executed is False
    assert "human_approval_by" in res_full.refusal_reason

    # FULL_APPROVAL_REQUIRED with explicit approval executes isolated
    res_full_ok = engine.execute_isolated(
        command=["/usr/bin/python3", "-c", "print('approved_ok')"],
        workspace_root=ws,
        profile_id="FULL_APPROVAL_REQUIRED",
        human_approval_by="security-lead@example.org",
    )
    assert res_full_ok.allowed is True
    assert res_full_ok.passed is True
    assert res_full_ok.stdout == "approved_ok"

    # Unavailable backend with fail_closed=True refuses
    res_unavail = engine.execute_isolated(
        command=["/usr/bin/python3", "-c", "print('no')"],
        workspace_root=ws,
        profile_id="READ_ONLY",
        preferred_backend="nonexistent_backend",
        fail_closed=True,
    )
    assert res_unavail.allowed is False
    assert res_unavail.executed is False
    assert "Fail-closed" in res_unavail.refusal_reason

    # Dangerous constitutional command blocked before sandbox launch
    res_danger = engine.execute_isolated(
        command="rm -rf /",
        workspace_root=ws,
        profile_id="PROJECT_WRITE",
    )
    assert res_danger.allowed is False
    assert res_danger.executed is False
    assert "ConstitutionGuard" in res_danger.refusal_reason

    # Audit log must record both refusals and completions
    lines = [json.loads(line) for line in audit_log.read_text(encoding="utf-8").splitlines() if line.strip()]
    events = {item["event"] for item in lines}
    assert "ISOLATED_EXECUTION_REFUSED" in events
    assert "ISOLATED_EXECUTION_COMPLETED" in events


def test_podman_argv_hardening_flags(tmp_path: Path):
    ws = tmp_path / "ws_podman"
    ws.mkdir()
    engine = RuntimeIsolationEngine(audit_log_path=tmp_path / "audit.jsonl")
    profile = get_permission_profile("READ_ONLY")
    argv = engine.build_podman_argv(["python3", "-V"], ws, profile, image="python:3.12-slim")
    assert "--rm" in argv
    assert "--cap-drop=ALL" in argv
    assert "--security-opt=no-new-privileges" in argv
    assert "--read-only" in argv
    assert "--network=none" in argv
    assert any(a.startswith("--memory=") for a in argv)
    assert any(a.startswith("--pids-limit=") for a in argv)
    assert any(a.endswith(":/workspace:ro,Z") for a in argv)
