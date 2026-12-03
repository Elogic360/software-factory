# Runtime Security, Isolation & End-to-End Validation Implementation Report

> **Repository:** `software-factory` (`feature/universal-intelligence-factory` & local `release/v3.0.0-rc.1`)  
> **Verification Date:** 2026-12-03

---

## 1. Strict Capability & Verification Classification

### Implemented and Verified
- **Real OS-Level Execution Isolation (`core/execution_isolation.py`):** Live rootless `bwrap_linux_ns` (`bwrap 0.13.1` + `prlimit 2.42.4`) enforcing mount/PID/IPC/UTS/network namespaces, `--clearenv`, `--new-session`, `--ro-bind` vs `--bind`, CPU/file-size limits, wall-clock timeouts, and append-only `runtime_isolation_audit.jsonl` logging.
- **Five Runtime Permission Profiles & 3-Stage Lifecycle (`core/runtime_permissions.py`, `core/external_skill_manager.py`):** `READ_ONLY`, `PROJECT_WRITE`, `NETWORK_RESTRICTED`, `BUILD_EXECUTION`, `FULL_APPROVAL_REQUIRED` enforcing `installed -> enabled -> authorized_to_execute` plus fail-closed `human_approval_by` / `egress_proxy_url` gates.
- **Hardened Git Acquisition (`GitRepositorySkillAdapter`):** `GIT_TERMINAL_PROMPT=0`, URL scheme validation (`INVALID_URL`), explicit error classification (`AUTH_FAILURE`, `NETWORK_UNAVAILABLE`, `NETWORK_TIMEOUT`, `REPO_UNAVAILABLE`, `REF_NOT_FOUND`), tag-to-SHA pinning, drift detection, rollback, and opt-in live public HTTPS GitHub acquisition of `Apache-2.0` `mcp-builder` (never executing cloned code).
- **Coherent Secured Orchestration (`core/secured_pipeline.py`):** Wires `TaskClassifier` -> `ModelRoutingEngine` -> `ContextAssemblyPipeline` -> `PromptComposer` -> `AgentOrchestrator` -> `ExecutionHarness` -> `ExternalSkillManager` -> `RuntimeIsolationEngine` -> `LoopController` -> `ArtifactManager` + `ContributionProvenanceEngine` + `KnowledgeGraph`.
- **Two-Product Active Runtime Isolation & 25-Directory Regression:** Proven via active negative escape tests (`tests/test_runtime_isolation_and_permissions.py`, `tests/test_end_to_end_secured_workflows.py`). All 24 ToS dirs remain `BLOCKED` even with `owner_approval`; `doc-coauthoring` remains `UNLICENSED`/blocked; all 12 `Apache-2.0` Anthropic skills remain `ALLOWED_WITH_CONDITIONS`.
- **Independent Clean-Install Validation:** Verified in a stripped `/tmp` environment with packaged `registries/` and `prompts/` (`116` wheel members, `191` sdist members, `0` blocked hits).

### Implemented but Partially Verified
- **`rootless_podman` Backend (`core/execution_isolation.py`):** Hardened `build_podman_argv()` (`--cap-drop=ALL`, `--security-opt=no-new-privileges`, `--read-only`, `--network=none`, `--memory`, `--pids-limit`) is verified by unit tests (`test_podman_argv_hardening_flags`), while live OCI container execution was not run because no generic Python OCI image is pre-pulled and unapproved remote image pulls were avoided.

### Designed but Not Implemented
- **Built-In Per-Domain HTTP/DNS Egress Proxy:** `NETWORK_RESTRICTED` fails closed when `egress_proxy_url` is omitted; Software Factory does not bundle its own forward proxy daemon.

### Blocked by Platform Limitations
- **Rootless Kernel Per-Domain Firewalling:** Linux rootless `--unshare-net` provides binary network disablement (`ENETUNREACH`), not per-FQDN filtering without an external proxy.

### Blocked by Third-Party Restrictions
- **24 Anthropic ToS Directories + 1 Unlicensed Directory (`doc-coauthoring`):** Remain strictly blocked from installation, bundling, and execution.

### Requires Owner Approval
- **Legal Sign-Off on `Apache-2.0` Relicensing (`docs/OWNER_LICENSE_APPROVAL.md`), Public Repository Visibility, GitHub Push, and Integral Market Private Asset Migration:** All remain untouched and awaiting explicit owner execution.

---

## 2. Verification Summary & Release Readiness

- **Offline Test Suite:** `137 passed, 1 deselected/skipped (opt-in network test)` across `tests/` and `examples/extensions/`.
- **Opt-In Live HTTPS Acquisition Test:** `1 passed` (`SF_RUN_NETWORK_TESTS=1`).
- **Factory Health & Schemas:** `14/14` doctor checks, `18/18` capability schema validations, `14/14` task classifier benchmark, `4/4` model routing benchmark, `3/3` KG isolation benchmark.
- **Release Readiness Assessment:** Technically ready for local `v3.0.0-rc.1` candidate tagging/review; **public release remains gated** on owner sign-off (`docs/OWNER_LICENSE_APPROVAL.md`), executing the clean public tree export (`scripts/prepare_public_tree.py`), and owner push decision.
