# External Skill Runtime Permissions

> **Module:** [`core/runtime_permissions.py`](../core/runtime_permissions.py)  
> **CLI:** `software-factory isolation profiles`

---

## 1. Five Runtime Execution Permission Profiles

| Profile ID | Workspace Mount | Network | Human Approval Required | CPU / Memory / File / Procs | Aligned MCP Class |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `READ_ONLY` *(Default)* | `ro` (`--ro-bind`) | Disabled (`--unshare-net`) | No | `15s` / `512MB` / `16MB` / `32` | `READ_ONLY` |
| `PROJECT_WRITE` | `rw` (`--bind`) | Disabled (`--unshare-net`) | No | `30s` / `768MB` / `32MB` / `48` | `CONTROLLED_WRITE` |
| `NETWORK_RESTRICTED` | `ro` (`--ro-bind`) | Proxy-gated (`egress_proxy_url` required) | **Yes** | `30s` / `512MB` / `16MB` / `32` | `EXECUTION` |
| `BUILD_EXECUTION` | `rw` (`--bind`) | Disabled (`--unshare-net`) | No | `60s` / `1536MB` / `64MB` / `96` | `EXECUTION` |
| `FULL_APPROVAL_REQUIRED` | `rw` (`--bind`) | Disabled (`--unshare-net`) | **Yes** (`ApprovalRecord`) | `60s` / `1024MB` / `64MB` / `64` | `ADMINISTRATIVE` |

---

## 2. Three-Stage Lifecycle Separation

`validate_runtime_authorization()` and `ExternalSkillManager.execute_skill_check()` enforce three distinct gates before `RuntimeIsolationEngine` is invoked:

1. **Installed (`installed=True`):** Acquired, policy-checked, SHA-256 verified, and locked under `<product-root>/.software-factory/skills/<skill-id>/`.
2. **Enabled (`enabled=True`):** Activated for routing within that specific product only (`set_enabled(skill_id, False)` immediately blocks execution).
3. **Authorized (`authorized_to_execute=True`):** Explicitly granted runtime execution trust with approver identity (`authorize_execution(skill_id, approved_by=...)`). Installing or updating a skill automatically resets `authorized_to_execute=False`.

---

## 3. Alignment Across Factory Subsystems

- **ExecutionHarness (`core/execution_harness.py`):** Evaluates safety rules and `ApprovalRecord` requirements before `SecuredEngineeringPipeline` invokes `RuntimeIsolationEngine`.
- **MCP & Extension Framework:** Profile `aligned_mcp_class` values map 1:1 to `READ_ONLY`, `CONTROLLED_WRITE`, `EXECUTION`, and `ADMINISTRATIVE` tiers.
