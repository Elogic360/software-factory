---
name: Architecture Proposal (RFC)
about: Propose a major architectural change, contract update, or core subsystem enhancement
title: "[RFC] "
labels: ["rfc", "architecture"]
---

## 1. Problem
What concrete engineering limitation or requirement does this proposal address?

## 2. Motivation
Why does this belong in Software Factory core rather than an external extension?

## 3. Expected Outcome
What measurable capability will exist once implemented?

## 4. Affected Subsystems
List affected modules, registries, schemas, or CLI commands.

## 5. Proposed Architecture
Describe interfaces, data flows, and isolation boundaries.

## 6. Dependencies
List any new packages or external tools (must satisfy `docs/DEPENDENCY_LICENSE_POLICY.md`).

## 7. Risks
Identify operational, performance, or maintenance risks.

## 8. Security Implications
Address secret handling, permissions, sandboxing, and multi-product isolation.

## 9. Test Strategy
How will correctness and regressions be verified deterministically?

## 10. Compatibility Implications
Is this backward-compatible within the current MAJOR version, or does it require a deprecation/migration plan?
