# Security, Trust & Risk Governance Policy

## 1. Responsible Vulnerability Disclosure

**Do NOT report security vulnerabilities, secret leaks, or sandbox/isolation bypasses in public issues or pull requests.**

Report security issues privately via GitHub Private Vulnerability Reporting (Security Advisories) or direct private maintainer contact. Include:
- Affected component, version, and file path.
- Minimal reproduction steps and impact assessment.
- Suggested remediation (if known).

Maintainers target an initial acknowledgment within 72 hours and coordinate responsible remediation and advisory publication.

---

## 2. Core Security Controls

| Domain | Enforced Policy & Mechanism |
| :--- | :--- |
| **Secret Management** | Zero hardcoded credentials, tokens, private keys, or live `.env` files in VCS. Enforced by `ExecutionHarness.scan_for_secrets`, `KnowledgeGraph`, `MultiNeuronMemory`, `ContributionProvenanceEngine`, and CI secret scans. |
| **Dependency & Supply-Chain Security** | All dependencies must pass `docs/DEPENDENCY_LICENSE_POLICY.md` allowlist checks and pin minimal trusted scopes. CI verifies license metadata and prevents unverified third-party code drops. |
| **Third-Party Code Imports** | Must retain original license/copyright notices, pass compatibility audit (`THIRD_PARTY_LICENSES.md`), and never introduce source-available or copyleft-incompatible material into the Apache-2.0 core. |
| **Extension & Plugin Isolation** | Enforced by `core/extension_framework.py`: extensions declare explicit `filesystem_scope`, cannot enable `cross_product_access`, cannot traverse outside workspace bounds, and `ADMINISTRATIVE` extensions are blocked by default. |
| **MCP Least-Privilege Access** | Every MCP server is classified as `READ_ONLY`, `CONTROLLED_WRITE`, `EXECUTION`, or `ADMINISTRATIVE` (`architecture/integration-contracts.md`). Lazy, task-scoped loading prevents exposing unnecessary tools. |
| **Model-Provider Access** | Model capabilities and quota policies are registry-driven (`registries/model_routing_registry.yaml`); API credentials are never stored in registries or provenance logs. |
| **User-Data & Privacy Protection** | Multi-product Knowledge Graph enforces strict `PRODUCT:<id>` namespace isolation (`NamespaceIsolationError`). Provenance records explicitly reject hidden chain-of-thought, raw sensitive prompts, and personal data leaks. |
| **AI-Generated Code Review** | AI-generated changes MUST declare a responsible human author and pass independent human maintainer review (`ContributionProvenanceEngine.validate_review_governance`). |
| **Release Integrity & Maintainer Access** | Protected branches, mandatory CI status checks, DCO sign-off verification, traceable release artifacts (`ArtifactManager`), and MFA/least-privilege access for maintainers. |

---

## 3. Risk-Based Approval Matrix

| Risk Tier | Scope Examples | Required Verification & Human Authorization |
| :--- | :--- | :--- |
| **LOW** | Documentation fixes, isolated non-sensitive tests | Standard CI + 1 human maintainer approval. |
| **MEDIUM** | Ordinary features, production-line updates, read-only extensions | Full unit/integration CI + DCO + 1 subsystem maintainer approval. |
| **HIGH** | Authentication/RBAC, data handling, external execution, public contracts/APIs | Full CI + security/contract tests + DCO + **2 independent human maintainer approvals**. |
| **CRITICAL** | Harness safety rules, multi-product isolation, secret handling, supply-chain controls, licensing/governance, production deployment | Full CI + security audit + explicit `ApprovalRecord` + **2 independent Core Maintainer approvals** (AI agents may NEVER self-approve or merge). |
