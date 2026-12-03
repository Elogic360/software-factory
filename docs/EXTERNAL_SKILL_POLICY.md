# External Skill Licence & Usage Policy

> **Implementation:** `core/skill_policy_engine.py` (`SkillPolicyEngine`)  
> **Guiding Law:** Evaluate the **specific intended operation**, never assume public visibility equals open source, and never turn `UNKNOWN` into automatic approval.

---

## 1. Supported Legal Classifications (7 Classes)

1. `OPEN_SOURCE` — OSI-approved permissive or compatible open-source license (`Apache-2.0`, `MIT`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `0BSD`, `PSF-2.0`, or OSI copyleft evaluated per-operation).
2. `SOURCE_AVAILABLE` — Source code publicly viewable under non-OSI commercial/field-of-use restrictions.
3. `PROPRIETARY` — Closed or all-rights-reserved terms.
4. `CUSTOM_LICENSE` — Bespoke legal terms requiring explicit human/legal review.
5. `TOS_RESTRICTED` — Governed by vendor Terms of Service restricting extraction, retention, copying, or redistribution outside vendor services (e.g., Anthropic's `docx`/`pdf`/`pptx`/`xlsx` skills).
6. `UNLICENSED` — Explicitly missing any license grant (default all-rights-reserved under copyright law).
7. `UNKNOWN` — Ambiguous, conflicting, or unverified license state.

---

## 2. Operation-Aware Policy Outcome Matrix (8 Operations)

Outcomes: `ALLOWED`, `ALLOWED_WITH_CONDITIONS`, `REQUIRES_OWNER_APPROVAL`, `REQUIRES_LEGAL_REVIEW`, `BLOCKED`, `UNKNOWN`.

| Legal Class | `DOWNLOAD` | `LOCAL_INSTALL` | `LOCAL_EXECUTE` | `MODIFY` | `INTERNAL_COMMERCIAL_USE` | `PRODUCT_DISTRIBUTION` | `PUBLIC_REDISTRIBUTION` | `FACTORY_PACKAGE_INCLUSION` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **OPEN_SOURCE (Permissive: Apache-2.0/MIT/BSD/ISC)** | `ALLOWED` | `ALLOWED_WITH_CONDITIONS` (preserve notices) | `ALLOWED_WITH_CONDITIONS` (explicit auth) | `ALLOWED_WITH_CONDITIONS` | `ALLOWED` | `ALLOWED_WITH_CONDITIONS` | `ALLOWED_WITH_CONDITIONS` | `ALLOWED_WITH_CONDITIONS` |
| **OPEN_SOURCE (Dual: Apache/MIT + CC-BY-4.0)** | `ALLOWED` | `ALLOWED_WITH_CONDITIONS` | `ALLOWED_WITH_CONDITIONS` | `ALLOWED_WITH_CONDITIONS` | `ALLOWED_WITH_CONDITIONS` | `REQUIRES_OWNER_APPROVAL` | `REQUIRES_OWNER_APPROVAL` | `REQUIRES_LEGAL_REVIEW` |
| **OPEN_SOURCE (Strong Copyleft: GPL/AGPL)** | `ALLOWED` | `REQUIRES_OWNER_APPROVAL` | `REQUIRES_OWNER_APPROVAL` | `REQUIRES_LEGAL_REVIEW` | `REQUIRES_LEGAL_REVIEW` | `BLOCKED` | `BLOCKED` | `BLOCKED` |
| **SOURCE_AVAILABLE** | `REQUIRES_OWNER_APPROVAL` | `REQUIRES_LEGAL_REVIEW` | `REQUIRES_LEGAL_REVIEW` | `BLOCKED` | `REQUIRES_LEGAL_REVIEW` | `BLOCKED` | `BLOCKED` | `BLOCKED` |
| **PROPRIETARY** | `REQUIRES_LEGAL_REVIEW` | `REQUIRES_LEGAL_REVIEW` | `REQUIRES_LEGAL_REVIEW` | `BLOCKED` | `REQUIRES_LEGAL_REVIEW` | `BLOCKED` | `BLOCKED` | `BLOCKED` |
| **CUSTOM_LICENSE** | `REQUIRES_OWNER_APPROVAL` | `REQUIRES_LEGAL_REVIEW` | `REQUIRES_LEGAL_REVIEW` | `REQUIRES_LEGAL_REVIEW` | `REQUIRES_LEGAL_REVIEW` | `REQUIRES_LEGAL_REVIEW` | `BLOCKED` | `BLOCKED` |
| **TOS_RESTRICTED** | `BLOCKED` | `BLOCKED` | `BLOCKED` | `BLOCKED` | `REQUIRES_LEGAL_REVIEW` | `BLOCKED` | `BLOCKED` | `BLOCKED` |
| **UNLICENSED** | `REQUIRES_LEGAL_REVIEW` | `BLOCKED` | `BLOCKED` | `BLOCKED` | `BLOCKED` | `BLOCKED` | `BLOCKED` | `BLOCKED` |
| **UNKNOWN** | `UNKNOWN` | `REQUIRES_LEGAL_REVIEW` | `REQUIRES_LEGAL_REVIEW` | `BLOCKED` | `REQUIRES_LEGAL_REVIEW` | `BLOCKED` | `BLOCKED` | `BLOCKED` |

---

## 3. Mandatory Enforcement Rules

1. **No Policy Bypass:** `ExternalSkillManager.install()` refuses installation whenever `evaluate(LOCAL_INSTALL)` returns `BLOCKED`, `REQUIRES_LEGAL_REVIEW`, or `UNKNOWN` (unless a `REQUIRES_OWNER_APPROVAL` case has an explicit recorded owner approval token — `BLOCKED` and `REQUIRES_LEGAL_REVIEW` can NEVER be bypassed programmatically).
2. **Notice Preservation:** Whenever `ALLOWED_WITH_CONDITIONS` permits installation, `ExternalSkillManager` verifies all original `LICENSE*` / `NOTICE*` files are preserved verbatim inside `<product-root>/.software-factory/skills/<skill-id>/`.
3. **Private Use != Redistribution:** Permitting `LOCAL_INSTALL` inside a private product workspace NEVER implies permission for `PRODUCT_DISTRIBUTION`, `PUBLIC_REDISTRIBUTION`, or `FACTORY_PACKAGE_INCLUSION`.
