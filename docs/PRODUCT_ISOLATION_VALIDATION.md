# Product Isolation Validation

> **Test Suites:** [`tests/test_runtime_isolation_and_permissions.py`](../tests/test_runtime_isolation_and_permissions.py), [`tests/test_end_to_end_secured_workflows.py`](../tests/test_end_to_end_secured_workflows.py)

---

## 1. Active Negative Escape Proofs (Live Kernel Enforcement)

All escape checks ran live child processes inside `bwrap_linux_ns` on Fedora Linux across two independent product workspaces (`product_a` / `integral-market-validation` and `product_b` / `acme-billing-service`):

| Escape Attempt Tested | Profile Used | Observed Kernel/Runtime Behavior | Verification Status |
| :--- | :--- | :--- | :--- |
| Read host `$HOME` (`/home/elogic360`) | `READ_ONLY` | `Path(host_home).exists() == False`; sandbox `$HOME == "/tmp"` | **Verified** |
| Read sibling product secret (`PRIVATE_BILLING_KEYS.txt`) | `READ_ONLY` | `Path(secret_b).exists() == False` inside `bwrap` | **Verified** |
| Write file into `/workspace` | `READ_ONLY` | Fails with `OSError` (`Read-only file system`); host file not created | **Verified** |
| Write file into sibling product under `PROJECT_WRITE` | `PROJECT_WRITE` | Scoped write inside `/workspace` succeeds; write to sibling `ws_b` fails | **Verified** |
| Open outbound TCP socket (`1.1.1.1:80`) | `READ_ONLY` | Kernel rejects socket (`OSError: [Errno 101] Network is unreachable`) | **Verified** |
| Read host secret env var (`SF_HOST_SECRET_API_KEY`) | `READ_ONLY` | `--clearenv` strips variable (`os.environ.get(...) is None`) | **Verified** |
| Exceed wall-clock timeout (`sleep 5` with `timeout=0.4s`) | `READ_ONLY` | Terminated cleanly (`timed_out=True`, `cleaned_up=True`, `<2.5s`) | **Verified** |
| Execute installed-but-unauthorized or disabled skill | `READ_ONLY` | Blocked by `ExternalSkillManager` (`SkillSecurityError`) before launch | **Verified** |
| Execute `NETWORK_RESTRICTED` without `egress_proxy_url` | `NETWORK_RESTRICTED` | Refused fail-closed (`allowed=False`, `executed=False`) | **Verified** |
| Execute `FULL_APPROVAL_REQUIRED` without `human_approval_by` | `FULL_APPROVAL_REQUIRED` | Refused fail-closed (`allowed=False`, `executed=False`) | **Verified** |

---

## 2. Two-Product Workspace Isolation Summary

- Installing `anthropic-mcp-builder` into Product A writes only to `<product_a>/.software-factory/skills/` and `<product_a>/.software-factory/skills.lock.json`.
- Product B's `ExternalSkillManager.list_installed()` remains `[]`, Product B cannot see Product A's skills, and Product A's sandboxed execution cannot see Product B's filesystem path.
