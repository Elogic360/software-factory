---
name: Production-Line Proposal
about: Propose a new reusable engineering production line or extension contract
title: "[PRODUCTION-LINE] "
labels: ["production-line", "enhancement"]
---

## 1. Production-Line Identity & Scope
- Proposed ID (lowercase slug):
- Target engineering domain / lifecycle stages:
- Product-agnostic confirmation (no private single-company business logic):

## 2. Responsibilities & Deliverables
List inputs, engineering outputs, and verifiable artifacts produced.

## 3. Required Contracts, Skills & Permissions
- Required core interfaces (e.g., `production_line/v1`):
- `security_classification` (`READ_ONLY`, `CONTROLLED_WRITE`, `EXECUTION`):
- `permissions.filesystem_scope` & confirmation that `cross_product_access: false`:

## 4. License & Maintainership
- Proposed SPDX license (must be Apache-2.0 compatible):
- Proposed initial maintainer(s):

## 5. Testing & Quality Gates
Describe the self-contained test suite (`test_extension.py`) and objective acceptance criteria.
