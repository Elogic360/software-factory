# Subject Factor Integration Boundaries & Onboarding Guide

> **Current Status:** `OPTIONAL / UNBOUND (GRACEFUL UNAVAILABLE)`  
> **Core Independence:** Software Factory operates at 100% full capability without a live Subject Factor instance. Subject Factor is strictly an optional, provider-independent external adapter.

---

## 1. Verified Current State

| Adapter | Status | Access Mode | Verification Evidence |
| :--- | :--- | :--- | :--- |
| `UnavailableSubjectFactorAdapter` (default primary) | `UNAVAILABLE` (expected) | Read-only | Returns structured degraded telemetry without breaking context assembly or CLI |
| `CodeGraphReadOnlyAdapter` | `HEALTHY` (when `.codegraph/codegraph.db` exists) | SQLite `file:<path>?mode=ro` (read-only) | Live verified against 12 SQLite tables; zero writes or locks |
| `GraphifyReadOnlyAdapter` | `HEALTHY` (when `graphify-out/` exists) | Read-only JSON inspection | Live verified against 7 JSON artifacts; zero mutations |

---

## 2. Boundary Guarantees

1. **No Fabricated Live Integration:** No stub or mock masquerades as a live Subject Factor service.
2. **Read-Only Default:** External graph/memory adapters never mutate external databases, files, or repositories.
3. **Contract Versioning:** `SubjectFactorGateway` checks `contract_version.split(".")[0] == "1"` (`subject-factor/v1`) before invoking any method.
4. **Namespace Isolation:** Every `retrieve_context(query, namespace, limit)` call passes the caller's isolated namespace (`PRODUCT:<id>` or `GLOBAL_FACTORY`).
5. **Failure Resilience:** Any adapter error, missing file, or version mismatch degrades cleanly to local `KnowledgeGraph` retrieval.

---

## 3. Information Required From Owner to Bind Live Subject Factor

When ready to connect an actual Subject Factor repository/service, supply:
1. **Repository path or service endpoint URI** (and deployment boundary).
2. **Authentication & permission model** (confirm read-only vs controlled-write scope).
3. **Public interface specification** (Python SDK, HTTP/REST, gRPC, or MCP tool schema).
4. **Supported capabilities subset** (`knowledge_extraction`, `subject_identification`, `context_retrieval`, `relationship_discovery`, `memory_access`, `graph_operations`).
5. **Multi-product namespace mapping** (how Subject Factor enforces isolation between unrelated products).
6. **License & distribution policy** (confirm external private adapter vs open-source plugin).

Once confirmed, implement a concrete subclass of `SubjectFactorContract` (`core/subject_factor_adapter.py`) as a separate extension without altering Software Factory core internals.
