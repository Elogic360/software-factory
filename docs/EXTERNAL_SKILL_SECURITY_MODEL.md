# External Skill Security Model

External skills are treated as **untrusted third-party dependencies** until verified, pinned, isolated, and explicitly authorized.

---

## 1. Enforced Controls (Tested in `tests/test_external_skill_manager.py`)

| Control | Implementation | Verification Status |
| :--- | :--- | :--- |
| **Installed vs. Authorized Separation** | Newly installed skills default to `enabled=True, authorized_to_execute=False`. Execution refuses to run until `authorize_execution()` is explicitly called with a human authorizer identity. | **Implemented & Tested** |
| **Immutable Version & SHA-256 Pinning** | Every installed skill computes a deterministic directory SHA-256 digest over all relative paths + file contents and records it in `skills.lock.json`. Any post-install tampering fails `verify()`. | **Implemented & Tested** |
| **Workspace & Product Isolation** | Installed under `<product-root>/.software-factory/skills/<id>/`. Product A cannot read or resolve Product B's skills; cross-product permission flags (`cross_product_access: true`) are rejected. | **Implemented & Tested** |
| **Symlink & Path-Traversal Rejection** | Installation and integrity verification reject any symlink or `..` path component inside a skill source. | **Implemented & Tested** |
| **Sanitized Subprocess Execution Boundary** | `execute_skill_check()` runs inside a temporary working directory with a minimal sanitized environment (`PATH`, `LANG`, `LC_ALL` only — zero host secrets/API keys inherited), `ConstitutionGuard` command validation, `shell=False`, and hard wall-clock `timeout_seconds`. | **Implemented & Tested** |
| **Update Security Re-Review & Rollback** | `update_skill()` snapshots the prior verified directory, re-runs policy + security scans, resets `authorized_to_execute=False` on major/content change requiring re-authorization, and supports deterministic `rollback_skill()`. | **Implemented & Tested** |
| **Append-Only Per-Product Audit Log** | Every install, enable, disable, authorize, update, rollback, remove, and verification event appends to `<product-root>/.software-factory/skills-provenance.jsonl`. | **Implemented & Tested** |

---

## 2. Honest Limits (Not Claimed Beyond Enforcement)

- **OS-Level Network / Kernel Namespaces:** While `required_permissions.network_access` is declared, validated, and audited, pure-Python subprocess execution does **not** enforce kernel-level `netns`/`seccomp` firewalling without an optional container runtime (Docker/Podman). Operators requiring hard network isolation should run external skill checks inside a `--network=none` container.
- **Static Content Scanning:** `SecurityAuditor` detects known shell-injection / credential-exfiltration IOCs, not arbitrary semantic prompt-injection vulnerabilities; human review remains mandatory before authorizing execution.
