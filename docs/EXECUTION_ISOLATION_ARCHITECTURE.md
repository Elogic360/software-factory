# Execution Isolation Architecture

> **Module:** [`core/execution_isolation.py`](../core/execution_isolation.py)  
> **Status:** Implemented and verified on Fedora Linux (`bwrap 0.13.1`, `prlimit 2.42.4`, `unshare 2.42.4`)

---

## 1. Host Capability Matrix & Backend Selection

`RuntimeIsolationEngine.probe_host_capabilities()` probes actual host binaries and executes live kernel namespace checks (`bwrap_live_verified`, `unshare_net_live_verified`) instead of assuming isolation from binary presence alone.

| Backend ID | Mechanism | Live Status on Reference Host | Enforced Kernel Controls |
| :--- | :--- | :--- | :--- |
| `bwrap_linux_ns` *(Primary)* | Rootless Bubblewrap + `prlimit` | **Live Verified (`bwrap 0.13.1`)** | Mount namespace (`--ro-bind` / `--bind`), `--unshare-net` (when `allow_network=False`), `--unshare-pid`, `--unshare-ipc`, `--unshare-uts`, `--die-with-parent`, `--new-session`, `--clearenv`, ephemeral `--tmpfs /tmp`, `prlimit --cpu --fsize`, `subprocess` wall-clock timeout |
| `rootless_podman` *(Optional)* | Rootless Podman OCI container | Installed (`podman 6.2.1`); requires explicit `podman_image` | `--rm`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`, `--read-only`, `--network=none` / `--network=slirp4netns`, `--memory`, `--cpus=1`, `--pids-limit`, `--tmpfs /tmp:rw,noexec,nosuid,size=64m` |
| `subprocess_rlimit_fallback` | Sanitized `subprocess` + `rlimit` | Refused by default (`fail_closed=True`) | Refuses execution when hard OS mount/network isolation is unavailable unless caller explicitly sets `fail_closed=False` |

---

## 2. Fail-Closed Enforcement Rules

1. **Constitutional & Static Pre-Checks:** Every command passes through `ConstitutionGuard.verify_command_safety()` and `SecurityAuditor.scan_content()` before any process is spawned.
2. **Fail-Closed Backend Requirement:** When `fail_closed=True` (default), if the selected backend cannot enforce OS-level mount and network isolation, execution is refused and logged (`ISOLATED_EXECUTION_REFUSED`).
3. **Egress Proxy Fail-Closed:** `NETWORK_RESTRICTED` refuses execution unless both `human_approval_by` and `egress_proxy_url` are explicitly provided, because rootless Linux namespaces cannot enforce per-domain DNS/IP filtering without a dedicated proxy/firewall layer.
4. **Host Virtualenv Normalization:** When running `python`/`python3` from a host virtualenv under `/home/...`, `_build_bwrap_argv()` resolves it to `/usr/bin/python3` inside the namespace so host `$HOME` and host virtualenv directories never need to be mounted.
5. **Append-Only Audit Logging:** Every refusal and completion is written to `runtime_isolation_audit.jsonl`.

---

## 3. Honest Platform Limitations

- **Per-Domain Network Filtering:** Rootless `bwrap --unshare-net` provides binary offline isolation (`ENETUNREACH`). Fine-grained per-domain allowlisting requires an external `egress_proxy_url`; without it, `NETWORK_RESTRICTED` fails closed.
- **No Unapproved OCI Pulls:** `rootless_podman` is verified at the hardened CLI-argument builder level (`test_podman_argv_hardening_flags`), not against a newly pulled remote OCI image.
- **Non-Linux Hosts:** Hosts without `bwrap` or `podman` will fail closed under `fail_closed=True` unless `fail_closed=False` is explicitly chosen.
