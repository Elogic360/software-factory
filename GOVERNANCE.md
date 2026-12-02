# Software Factory Governance Model

Software Factory adopts a distributed, merit-based maintainership model inspired by proven open-source engineering communities: low friction for new contributors, clear subsystem ownership, transparent technical decisions, and rigorous security and quality standards.

---

## 1. Governance Hierarchy

### A. Project Governance Council
**Scope:** Project-wide technical direction, architectural principles, governance amendments, licensing policy, maintainer appointments/emeritus transitions, release cadence, and community dispute escalation.

### B. Core Maintainers
**Scope:** Core execution engine (`core/`, `factory.py`), public extension contracts (`schemas/`), Knowledge Graph and multi-product memory isolation, agent orchestration, execution harness, bounded loops, security boundaries, and core releases.

### C. Production-Line Maintainers
**Scope:** Designated maintainers for each of the 11 universal production lines (`product-discovery`, `architecture`, `frontend-engineering`, `backend-engineering`, `database-data-engineering`, `ai-ml-engineering`, `infrastructure-devops`, `security-engineering`, `testing-qa`, `modernization-refactoring`, `maintenance-continuous`) and community-contributed production lines.
- Authorized to review and approve ordinary changes within their subsystem subject to project-wide security, testing, and licensing rules.

### D. Integration & Ecosystem Maintainers
**Scope:** MCP servers (`mcp/`, `custom-mcp/`), external model adapters, agent runtime adapters (`adapters/`), cloud/CI integrations, skills, and third-party extensions.

### E. Contributors
**Scope:** Open to anyone worldwide—no organization membership is required to open issues, submit RFCs, write docs, build extensions, or submit pull requests.

---

## 2. Merit-Based Advancement Pathway

```text
Contributor -> Trusted Contributor -> Reviewer -> Subsystem Maintainer -> Core Maintainer
```

Advancement is earned through sustained, verifiable stewardship:
- Engineering quality, test rigor, and architectural consistency.
- Thoughtful, constructive code and proposal reviews.
- Security awareness and respect for isolation and licensing boundaries.
- Reliability in supporting and maintaining past contributions.
- Positive community participation and mentorship.

**Explicit Non-Criteria:**
- Raw commit count or lines-of-code volume alone does NOT grant maintainership.
- **AI-generated code volume is NEVER a measure of merit.** Human judgment, verification quality, and long-term maintenance responsibility determine trust.

---

## 3. Review & Approval Thresholds

| Risk / Change Category | Required Approvals | Notes |
| :--- | :--- | :--- |
| **LOW** (docs, typos, isolated non-sensitive tests) | 1 qualified maintainer | Author may not self-approve as sole reviewer. |
| **MEDIUM** (ordinary features, production-line updates, extensions) | 1 qualified subsystem maintainer | Must pass mandatory CI checks and DCO verification. |
| **HIGH** (auth, data handling, public APIs, cross-subsystem changes) | 2 qualified independent maintainers | Includes affected subsystem maintainers; full integration + security tests required. |
| **CRITICAL** (security boundaries, isolation, harness, licensing, governance) | 2 Core Maintainers (plus Council for governance/licensing) | Independent human review mandatory; an AI agent may NEVER approve or merge its own change. |

---

## 4. Product Independence Principle

Software Factory is governed as a product-agnostic open-source platform. Individual adopters—including Integral Market—are users, validation targets, and integration partners, never owners of product-specific hardcoding inside the factory core.
