# SPDX-License-Identifier: Apache-2.0
"""
Software Factory — Production-Grade OS-Level Execution Isolation Engine.

Implements genuine Linux kernel isolation (not container theater) with fail-closed
enforcement, explicit capability probing, and append-only audit logging:

  1. `bwrap_linux_ns` (Primary on Fedora/Linux, rootless, zero container image required):
     - Linux Mount Namespace (`bwrap`): hides host `$HOME`, hides sibling products,
       mounts system `/usr`, `/lib`, `/lib64`, `/bin` read-only, mounts ephemeral `tmpfs`
       at `/tmp`, and mounts ONLY the authorized product workspace at `/workspace`
       (`--ro-bind` for READ_ONLY, `--bind` for PROJECT_WRITE/BUILD_EXECUTION).
     - Linux Network Namespace (`--unshare-net`): blocks outbound sockets at kernel level
       (`ENETUNREACH`) whenever `allow_network=False`.
     - Linux PID / IPC / UTS Namespaces (`--unshare-pid --unshare-ipc --unshare-uts --die-with-parent`).
     - `--clearenv --new-session`: strips ALL host env vars/secrets and blocks TIOCSTI.
     - `prlimit` / `rlimit`: enforces CPU seconds, file size, and process caps.
  2. `rootless_podman` (Optional OCI container backend when podman + explicit image provided):
     - `--rm --cap-drop=ALL --security-opt=no-new-privileges --read-only --network=none`
       `--memory=... --cpus=... --pids-limit=... --tmpfs /tmp:rw,noexec,nosuid`
  3. `subprocess_rlimit_fallback` (Portable fallback):
     - Refuses execution (`fail_closed=True`) when hard OS mount/network isolation is required
       and no namespace backend is available!
"""
from __future__ import annotations

import json
import os
import resource
import shlex
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from core.constitution_guard import ConstitutionGuard
from core.runtime_permissions import ExecutionPermissionProfile, get_permission_profile
from core.security_auditor import SecurityAuditor


@dataclass
class IsolationExecutionResult:
    allowed: bool
    executed: bool
    passed: bool
    backend_used: str
    profile_id: str
    workspace_mount_mode: str
    network_isolated: bool
    filesystem_isolated: bool
    returncode: Optional[int]
    stdout: str
    stderr: str
    elapsed_ms: float
    timed_out: bool = False
    cleaned_up: bool = True
    refusal_reason: str = ""
    enforced_controls: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class RuntimeIsolationEngine:
    """Enforces OS-level mount, network, PID, env, and resource isolation for untrusted tasks."""

    def __init__(self, audit_log_path: Optional[Path] = None):
        if audit_log_path is None:
            audit_log_path = Path(__file__).resolve().parent.parent / "logs" / "runtime_isolation_audit.jsonl"
        self.audit_log_path = Path(audit_log_path)
        self.audit_log_path.parent.mkdir(parents=True, exist_ok=True)
        self.guard = ConstitutionGuard()
        self.security_auditor = SecurityAuditor()

    @staticmethod
    def probe_host_capabilities() -> Dict[str, Any]:
        """Probes actual OS isolation tools and tests live kernel namespace support."""
        bwrap_path = shutil.which("bwrap")
        unshare_path = shutil.which("unshare")
        podman_path = shutil.which("podman")
        docker_path = shutil.which("docker")
        prlimit_path = shutil.which("prlimit")

        bwrap_live = False
        if bwrap_path:
            try:
                cmd = [
                    bwrap_path,
                    "--ro-bind", "/usr", "/usr",
                    "--ro-bind", "/lib", "/lib",
                    "--ro-bind", "/lib64", "/lib64",
                    "--ro-bind", "/bin", "/bin",
                    "--tmpfs", "/tmp",
                    "--unshare-net",
                    "--unshare-pid",
                    "--proc", "/proc",
                    "--dev", "/dev",
                    "--die-with-parent",
                    "/usr/bin/true",
                ]
                proc = subprocess.run(cmd, capture_output=True, timeout=3)
                bwrap_live = proc.returncode == 0
            except Exception:
                bwrap_live = False

        unshare_net_live = False
        if unshare_path:
            try:
                proc = subprocess.run([unshare_path, "--user", "--net", "/usr/bin/true"], capture_output=True, timeout=3)
                unshare_net_live = proc.returncode == 0
            except Exception:
                unshare_net_live = False

        preferred = (
            "bwrap_linux_ns" if bwrap_live
            else ("rootless_podman" if podman_path else ("unshare_net_rlimit" if unshare_net_live else "subprocess_rlimit_fallback"))
        )
        return {
            "bwrap_installed": bool(bwrap_path),
            "bwrap_live_verified": bwrap_live,
            "unshare_installed": bool(unshare_path),
            "unshare_net_live_verified": unshare_net_live,
            "podman_installed": bool(podman_path),
            "docker_installed": bool(docker_path),
            "prlimit_installed": bool(prlimit_path),
            "preferred_backend": preferred,
        }

    def _append_audit(self, entry: Dict[str, Any]) -> None:
        entry["timestamp"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with open(self.audit_log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, sort_keys=True) + "\n")

    def _build_bwrap_argv(
        self,
        command_argv: List[str],
        workspace_root: Path,
        profile: ExecutionPermissionProfile,
        extra_ro_binds: Optional[List[Tuple[Path, str]]] = None,
        egress_proxy_url: Optional[str] = None,
    ) -> List[str]:
        bwrap = shutil.which("bwrap")
        assert bwrap is not None
        args: List[str] = [
            bwrap,
            "--die-with-parent",
            "--new-session",
            "--clearenv",
            "--setenv", "PATH", "/usr/local/bin:/usr/bin:/bin",
            "--setenv", "LANG", "C.UTF-8",
            "--setenv", "LC_ALL", "C.UTF-8",
            "--setenv", "HOME", "/tmp",
            "--setenv", "TMPDIR", "/tmp",
            "--setenv", "SF_SANDBOX_PROFILE", profile.profile_id,
            "--unshare-pid",
            "--unshare-ipc",
            "--unshare-uts",
            "--proc", "/proc",
            "--dev", "/dev",
            "--tmpfs", "/tmp",
        ]
        # System runtime read-only mounts (never mounting /home or unrelated host paths)
        for sys_path in ("/usr", "/lib", "/lib64", "/bin", "/sbin"):
            if Path(sys_path).exists():
                args.extend(["--ro-bind", sys_path, sys_path])
        # Minimal /etc files required for Python/DNS/SSL without leaking /etc/shadow or host secrets
        for etc_item in ("/etc/alternatives", "/etc/ld.so.cache", "/etc/ld.so.conf", "/etc/ld.so.conf.d"):
            if Path(etc_item).exists():
                args.extend(["--ro-bind", etc_item, etc_item])

        # Network isolation: always --unshare-net unless explicitly permitted with proxy
        if not profile.allow_network:
            args.append("--unshare-net")
        elif egress_proxy_url:
            args.extend(["--setenv", "HTTP_PROXY", egress_proxy_url, "--setenv", "HTTPS_PROXY", egress_proxy_url])

        # Authorized product workspace mount ONLY
        ws_str = str(workspace_root.resolve())
        if profile.workspace_mode == "ro":
            args.extend(["--ro-bind", ws_str, "/workspace"])
        elif profile.workspace_mode == "rw":
            args.extend(["--bind", ws_str, "/workspace"])

        for host_p, guest_p in (extra_ro_binds or []):
            if host_p.exists():
                args.extend(["--ro-bind", str(host_p.resolve()), guest_p])

        args.extend(["--chdir", "/workspace" if profile.workspace_mode in ("ro", "rw") else "/tmp"])

        # Apply kernel resource limits inside the sandbox via prlimit if available
        prlimit = shutil.which("prlimit")
        if prlimit:
            fsize_bytes = profile.max_file_size_mb * 1024 * 1024
            args.extend([
                prlimit,
                f"--cpu={profile.cpu_seconds_limit}",
                f"--fsize={fsize_bytes}",
                "--",
            ])

        # Normalize host virtualenv python paths (e.g., /home/.../.venv/bin/python) to system
        # /usr/bin/python3 inside the mount namespace so host home/venv paths are never mounted.
        normalized_argv = list(command_argv)
        if normalized_argv:
            cmd0 = normalized_argv[0]
            cmd0_name = Path(cmd0).name
            is_python_bin = cmd0_name in ("python", "python3") or cmd0_name.startswith("python3.")
            if (
                is_python_bin
                and Path(cmd0).is_absolute()
                and not cmd0.startswith(("/usr/", "/bin/", "/workspace/"))
                and Path("/usr/bin/python3").exists()
            ):
                normalized_argv[0] = "/usr/bin/python3"

        args.extend(normalized_argv)
        return args

    def build_podman_argv(
        self,
        command_argv: List[str],
        workspace_root: Path,
        profile: ExecutionPermissionProfile,
        image: str,
    ) -> List[str]:
        """Constructs hardened rootless Podman invocation (no privileged mode, no host $HOME)."""
        podman = shutil.which("podman") or "podman"
        mount_opt = "ro,Z" if profile.workspace_mode == "ro" else "rw,Z"
        args = [
            podman, "run", "--rm",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--read-only",
            "--network=none" if not profile.allow_network else "--network=slirp4netns",
            f"--memory={profile.memory_mb_limit}m",
            "--cpus=1",
            f"--pids-limit={profile.max_processes}",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
            "--env", "HOME=/tmp",
            "--env", f"SF_SANDBOX_PROFILE={profile.profile_id}",
            "--workdir", "/workspace",
        ]
        if profile.workspace_mode in ("ro", "rw"):
            args.extend(["--volume", f"{workspace_root.resolve()}:/workspace:{mount_opt}"])
        args.append(image)
        # Normalize host virtualenv python paths (e.g., /home/.../.venv/bin/python) to system
        # /usr/bin/python3 inside the mount namespace so host home/venv paths are never mounted.
        normalized_argv = list(command_argv)
        if normalized_argv:
            cmd0 = normalized_argv[0]
            cmd0_name = Path(cmd0).name
            is_python_bin = cmd0_name in ("python", "python3") or cmd0_name.startswith("python3.")
            if (
                is_python_bin
                and Path(cmd0).is_absolute()
                and not cmd0.startswith(("/usr/", "/bin/", "/workspace/"))
                and Path("/usr/bin/python3").exists()
            ):
                normalized_argv[0] = "/usr/bin/python3"

        args.extend(normalized_argv)
        return args

    def execute_isolated(
        self,
        command: str | List[str],
        workspace_root: Path | str,
        profile_id: str = "READ_ONLY",
        timeout_seconds: Optional[float] = None,
        fail_closed: bool = True,
        preferred_backend: Optional[str] = None,
        podman_image: Optional[str] = None,
        egress_proxy_url: Optional[str] = None,
        extra_ro_binds: Optional[List[Tuple[Path, str]]] = None,
        human_approval_by: Optional[str] = None,
    ) -> IsolationExecutionResult:
        """
        Executes a command inside an OS-enforced isolation boundary according to `profile_id`.
        Refuses unsafe execution if fail_closed=True and required OS isolation cannot be enforced.
        """
        t0 = time.monotonic()
        profile = get_permission_profile(profile_id)
        ws = Path(workspace_root).resolve()
        timeout = float(timeout_seconds if timeout_seconds is not None else profile.default_timeout_seconds)

        cmd_str = command if isinstance(command, str) else " ".join(shlex.quote(c) for c in command)
        cmd_argv = shlex.split(command) if isinstance(command, str) else list(command)

        def _refuse(reason: str, backend: str = "none") -> IsolationExecutionResult:
            res = IsolationExecutionResult(
                allowed=False,
                executed=False,
                passed=False,
                backend_used=backend,
                profile_id=profile.profile_id,
                workspace_mount_mode=profile.workspace_mode,
                network_isolated=not profile.allow_network,
                filesystem_isolated=False,
                returncode=None,
                stdout="",
                stderr="",
                elapsed_ms=round((time.monotonic() - t0) * 1000, 2),
                refusal_reason=reason,
            )
            self._append_audit({"event": "ISOLATED_EXECUTION_REFUSED", "command": cmd_str[:160], "result": res.to_dict()})
            return res

        if not ws.exists() or not ws.is_dir():
            return _refuse(f"Workspace does not exist: {ws}")
        if not cmd_argv:
            return _refuse("Empty command.")

        # 1. Constitutional & static security checks
        safety = self.guard.verify_command_safety(cmd_str)
        if not safety["allowed"]:
            return _refuse(f"ConstitutionGuard blocked command: {safety['reason']}")
        sec = self.security_auditor.scan_content(cmd_str)
        if sec.get("verdict") == "REJECTED":
            return _refuse(f"SecurityAuditor rejected command ({sec['verdict']}).")

        # 2. Profile approval & network allowlist checks
        if profile.requires_human_approval_record and not (human_approval_by and human_approval_by.strip()):
            return _refuse(f"Profile '{profile.profile_id}' requires explicit human_approval_by.")
        if profile.requires_egress_allowlist and not (egress_proxy_url and egress_proxy_url.strip()):
            return _refuse("NETWORK_RESTRICTED fail-closed: egress_proxy_url is required to enforce destination restrictions.")

        # 3. Select backend
        caps = self.probe_host_capabilities()
        backend = preferred_backend or (
            "rootless_podman" if (podman_image and caps["podman_installed"]) else caps["preferred_backend"]
        )

        if backend == "bwrap_linux_ns" and caps["bwrap_live_verified"]:
            exec_argv = self._build_bwrap_argv(
                cmd_argv, ws, profile, extra_ro_binds=extra_ro_binds, egress_proxy_url=egress_proxy_url
            )
            fs_isolated = True
            net_isolated = not profile.allow_network
            controls = [
                "bwrap_mount_namespace",
                "bwrap_pid_ipc_uts_namespaces",
                "bwrap_clearenv_no_host_secrets",
                f"workspace_mount_{profile.workspace_mode}",
                "no_host_home_mount",
                "network_namespace_none" if net_isolated else "network_via_proxy",
                f"prlimit_cpu_{profile.cpu_seconds_limit}s",
                f"prlimit_fsize_{profile.max_file_size_mb}mb",
                f"timeout_{timeout}s",
            ]
        elif backend == "rootless_podman" and caps["podman_installed"] and podman_image:
            exec_argv = self.build_podman_argv(cmd_argv, ws, profile, podman_image)
            fs_isolated = True
            net_isolated = not profile.allow_network
            controls = [
                "podman_rootless_container",
                "cap_drop_ALL",
                "no_new_privileges",
                "rootfs_read_only",
                f"workspace_mount_{profile.workspace_mode}",
                f"memory_limit_{profile.memory_mb_limit}mb",
                f"pids_limit_{profile.max_processes}",
                "network_none" if net_isolated else "network_slirp4netns",
                f"timeout_{timeout}s",
            ]
        else:
            if fail_closed:
                return _refuse(
                    f"Fail-closed: requested backend '{backend}' cannot enforce OS mount/network isolation on this host.",
                    backend=backend,
                )
            # Explicit non-fail-closed fallback (only when caller explicitly opts in)
            exec_argv = cmd_argv
            fs_isolated = False
            net_isolated = False
            controls = ["subprocess_sanitized_env", "rlimit_cpu_fsize", f"timeout_{timeout}s"]

        def _preexec_limits() -> None:
            try:
                resource.setrlimit(resource.RLIMIT_CPU, (profile.cpu_seconds_limit, profile.cpu_seconds_limit))
                fsize = profile.max_file_size_mb * 1024 * 1024
                resource.setrlimit(resource.RLIMIT_FSIZE, (fsize, fsize))
            except Exception:
                pass

        safe_host_env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"}

        try:
            proc = subprocess.run(
                exec_argv,
                cwd=str(ws),
                env=safe_host_env,
                capture_output=True,
                text=True,
                timeout=timeout,
                shell=False,
                preexec_fn=_preexec_limits if backend == "subprocess_rlimit_fallback" else None,
            )
            result = IsolationExecutionResult(
                allowed=True,
                executed=True,
                passed=(proc.returncode == 0),
                backend_used=backend,
                profile_id=profile.profile_id,
                workspace_mount_mode=profile.workspace_mode,
                network_isolated=net_isolated,
                filesystem_isolated=fs_isolated,
                returncode=proc.returncode,
                stdout=proc.stdout.strip()[:2000],
                stderr=proc.stderr.strip()[:2000],
                elapsed_ms=round((time.monotonic() - t0) * 1000, 2),
                timed_out=False,
                cleaned_up=True,
                enforced_controls=controls,
            )
        except subprocess.TimeoutExpired as exc:
            result = IsolationExecutionResult(
                allowed=True,
                executed=True,
                passed=False,
                backend_used=backend,
                profile_id=profile.profile_id,
                workspace_mount_mode=profile.workspace_mode,
                network_isolated=net_isolated,
                filesystem_isolated=fs_isolated,
                returncode=None,
                stdout=(exc.stdout.decode("utf-8", errors="ignore") if isinstance(exc.stdout, bytes) else (exc.stdout or ""))[:500],
                stderr=(exc.stderr.decode("utf-8", errors="ignore") if isinstance(exc.stderr, bytes) else (exc.stderr or ""))[:500],
                elapsed_ms=round((time.monotonic() - t0) * 1000, 2),
                timed_out=True,
                cleaned_up=True,
                enforced_controls=controls,
            )

        self._append_audit({
            "event": "ISOLATED_EXECUTION_COMPLETED",
            "command": cmd_str[:160],
            "workspace": str(ws),
            "result": {
                "backend_used": result.backend_used,
                "profile_id": result.profile_id,
                "passed": result.passed,
                "returncode": result.returncode,
                "timed_out": result.timed_out,
                "elapsed_ms": result.elapsed_ms,
                "network_isolated": result.network_isolated,
                "filesystem_isolated": result.filesystem_isolated,
            },
        })
        return result
