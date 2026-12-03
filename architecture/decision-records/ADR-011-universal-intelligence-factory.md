# ADR-011: Universal Intelligence Factory, Multi-Product Isolation & Subject Factor Boundary

- **Status:** Accepted (Additive Foundation)
- **Date:** 2026-12-03
- **Deciders:** Software Factory Architecture Team
- **Supersedes:** None (extends existing `software-factory` v2.0.0 architecture and ADR-009/ADR-010)

## Context
Phase Zero discovery of `/home/elogic360/Projects/IntegralMarket` and `/home/elogic360/Projects/IntegralMarket/software-factory` established that:
1. `software-factory` already has a solid 2.0.0 baseline (45 CLI subcommands, 38 core modules, 28-neuron memory, 88 passing tests), but lacks task classification, configurable quota-aware model routing, a typed provenance knowledge graph with multi-product namespace isolation, tiered context assembly, versioned prompt composition, 13-role agent write-isolation orchestration, bounded execution/recovery loops, universal product intake/maturity assessment, reusable production lines, real executable evaluations, and open-source governance files.
2. No codebase named **Subject Factor** exists in `/home/elogic360/Projects/IntegralMarket` or `/home/elogic360/Projects`, while several independent intelligence/graph subsystems do exist (`.codegraph/`, `graphify-out/`, `integral-sensei-backend/`, `integral-market-intelligence/`).
3. `core/eval_harness.py` previously returned simulated hardcoded benchmark metrics, and `software-factory/.mcp.json` contained broken doubled paths.

## Decision
1. **Additive Evolution:** Implement all new universal intelligence, knowledge graph, product intake, maturity assessment, production line, DAG workflow, artifact traceability, harness, loop, and real evaluation engines additively in `core/`, `registries/`, `prompts/templates/`, `architecture/`, and `tests/`, preserving 100% backward compatibility with existing 88 tests and CLI commands.
2. **Zero New Infrastructure Dependencies:** Use Python standard library + `pyyaml` (already used) with atomic JSON/YAML persistence so the open-source core runs reproducibly everywhere without external database servers.
3. **Strict Multi-Product Namespace Isolation:** Partition the Knowledge Graph into `GLOBAL_FACTORY`, `PRODUCTION_LINE`, `PRODUCT:<id>`, and `EXECUTION:<id>` namespaces with enforced cross-product isolation.
4. **Subject Factor Adapter Boundary:** Expose `SubjectFactorContract` with graceful unavailable degradation and read-only adapters for `.codegraph/` and `graphify-out/`. Defer live Subject Factor binding until the user confirms its exact path or repository.
5. **Open-Source Separation & Governance:** Add `pyproject.toml`, `.github/workflows/ci.yml`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`, and issue/PR templates on a dedicated feature branch (`feature/universal-intelligence-factory`). Defer root `LICENSE` selection and relocation of Integral Market-specific files (`intelligence/`, `specs/active/`) until owner approval.

## Consequences
- **Positive:** Any software product (greenfield, brownfield, legacy, production, migration, recovery, integration) can be registered, assessed with real filesystem evidence, routed to appropriate models and production lines, and verified deterministically.
- **Trade-offs:** File-backed JSON/YAML graphs scale cleanly to tens of thousands of nodes per product; extremely large multi-million-node deployments would later plug in an optional graph storage adapter behind the same interface.
- **Compliance:** Preserves all uncommitted changes in parent `IntegralMarket`, leaves global Antigravity config untouched, and avoids silent breaking changes.
