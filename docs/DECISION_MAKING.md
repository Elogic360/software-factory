# Technical Decision-Making & RFC Process

Software Factory favors transparent, asynchronous, evidence-driven technical decisions with minimal bureaucracy.

---

## 1. Decision Tiers

| Change Tier | Mechanism | Approval Authority |
| :--- | :--- | :--- |
| **Routine (Docs, bug fixes, isolated tests)** | Pull request + issue reference | 1 qualified maintainer |
| **Subsystem Feature / Extension** | Issue discussion + PR + tests | Designated Subsystem / Production-Line Maintainer |
| **Architectural / Public Contract / New Core Production Line** | Lightweight Proposal (`.github/ISSUE_TEMPLATE/architecture_proposal.md` or `production_line_proposal.md`) + ADR in `architecture/decision-records/` | 2 independent Core / Subsystem Maintainers |
| **Governance, Licensing, Security Boundaries** | Written RFC + ADR + public comment window (minimum 7 days once public) | Project Governance Council |

---

## 2. Lightweight Proposal / RFC Contents

A proposal concisely specifies: Problem, Motivation, Expected Outcome, Affected Subsystems, Proposed Architecture, Dependencies, Risks, Security Implications, Test Strategy, and Compatibility Impact.

---

## 3. Consensus & Escalation

Decisions seek lazy technical consensus among affected maintainers based on engineering evidence and reproducible benchmarks. If consensus stalls, any maintainer may escalate to the Project Governance Council, which records the final rationale in an ADR under `architecture/decision-records/`.
