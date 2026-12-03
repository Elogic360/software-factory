# End-to-End Product Validation

> **Test Suite:** [`tests/test_end_to_end_secured_workflows.py`](../tests/test_end_to_end_secured_workflows.py)  
> **Pipeline:** [`core/secured_pipeline.py`](../core/secured_pipeline.py)

---

## 1. Validated End-to-End Engineering Workflows

| Workflow | Scope & Target | Execution Boundary | Verified Artifacts & Outcomes |
| :--- | :--- | :--- | :--- |
| **A. Existing Product Analysis** | Synthetic brownfield `sample-payments-api` (`pyproject.toml`, `Dockerfile`, `src/`, `tests/`) | Filesystem intake + `MaturityAssessor` | Auto-detected `Python`, `Docker`; assigned `PRODUCT:sample-payments-api`; evaluated 12 maturity dimensions; recommended production lines |
| **B. External Skill Lifecycle** | Real `Apache-2.0` `mcp-builder` skill across `integral-market-validation` & `acme-billing-service` | `bwrap_linux_ns` (`READ_ONLY`) | Inspected, installed to Product A only, blocked before authorization, executed isolated escape checks, blocked after `set_enabled(False)`, cleanly removed |
| **C. Controlled Engineering Change** | Synthetic `calc-service` bug fix & `unittest` run | `bwrap_linux_ns` (`BUILD_EXECUTION`) | Passed `TaskClassifier`, `ModelRoutingEngine`, `ContextAssemblyPipeline`, `PromptComposer`, `AgentOrchestrator`, `ExecutionHarness`, `LoopController`; recorded 3 artifacts, `PROV-TASK-CALC-FIX-001`, and `PRODUCT:calc-service` KG sync |
| **D. Failure Recovery & Exhaustion** | Synthetic `recovery-service` (`baseline_file` integrity check) | `bwrap_linux_ns` (`READ_ONLY`) | Part 1 recovered on retry 1 (`COMPLETED`); Part 2 exhausted `max_retries=1` (`FAILED_MAX_RETRIES`) without corrupting workspace and logged all runs to `runtime_isolation_audit.jsonl` |

---

## 2. Real vs. Synthetic Distinction

- **Real:** OS kernel isolation (`bwrap 0.13.1` + `prlimit 2.42.4`), real `Apache-2.0` `mcp-builder` skill directory, real `unittest` execution, real SHA-256 verification, real JSONL audit/provenance logs, and real `KnowledgeGraph` persistence.
- **Synthetic:** Sample product repositories (`sample-payments-api`, `calc-service`, `recovery-service`) created inside `tmp_path` so Integral Market and host files remain untouched.
