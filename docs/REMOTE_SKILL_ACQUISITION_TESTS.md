# Remote Skill Acquisition Tests

> **Test Suite:** [`tests/test_remote_skill_acquisition.py`](../tests/test_remote_skill_acquisition.py)  
> **Adapter:** `GitRepositorySkillAdapter` in [`core/external_skill_manager.py`](../core/external_skill_manager.py)

---

## 1. Offline Deterministic Git Acquisition Matrix

| Test Case | Behavior Verified | Status |
| :--- | :--- | :--- |
| URL scheme validation | Rejects empty, `http://`, `git://`, `ssh://` with `INVALID_URL` | **Verified** |
| Error classification (`_classify_git_error`) | Maps stderr/timeouts to `AUTH_FAILURE`, `NETWORK_UNAVAILABLE`, `REPO_UNAVAILABLE`, `REF_NOT_FOUND`, `NETWORK_TIMEOUT` | **Verified** |
| Tag-to-SHA resolution (`resolve_remote_ref`) | Resolves tag `v1.0.0` via `git ls-remote` to exact 40-char commit SHA | **Verified** |
| Pinned commit SHA install | Installs `demo-git-skill` pinned to `v1.0.0` SHA with `authorized_to_execute=False` | **Verified** |
| Upstream drift detection (`verify_installed(check_source=True)`) | Detects `UPSTREAM_CHANGED` when upstream advances to `v2.0.0` | **Verified** |
| Update & re-authorization reset | Updating to `v2.0.0` preserves `v1.0.0` snapshot and resets `authorized_to_execute=False` | **Verified** |
| Tamper detection & rollback | Detects file modification via SHA-256 mismatch and restores `v1.0.0` cleanly | **Verified** |
| Clean removal & reinstallation | Removes skill + snapshots and cleanly reinstalls `v2.0.0` | **Verified** |
| Unavailable repo / missing ref / subdir traversal | Fails cleanly with `SkillSourceError` / `SkillSecurityError`, leaving lockfile uncorrupted | **Verified** |

---

## 2. Opt-In Live Public HTTPS Acquisition Test

- **Test:** `test_live_public_https_github_apache2_skill_acquisition` (`@pytest.mark.network`, gated by `SF_RUN_NETWORK_TESTS=1`).
- **Source Acquired:** `https://github.com/anthropics/skills.git#skills/mcp-builder` (verified `Apache-2.0`).
- **Observed Result:** Passed (`1 passed, 3 deselected in 9.29s`). Resolved `HEAD` to its 40-character commit SHA, verified `Apache-2.0`, installed into a temporary product workspace with `authorized_to_execute=False`, verified SHA-256 integrity, and **never executed** any downloaded code.
