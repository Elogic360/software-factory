# Software Factory Licensing Policy

> **SPDX License Identifier:** `Apache-2.0` (Proposed for original Software Factory core; subject to owner sign-off and exception resolution in `THIRD_PARTY_LICENSES.md`).

---

## 1. Permissions & Commercial Freedom

Under the **Apache License, Version 2.0**, anyone—including individuals, researchers, startups, and commercial enterprises—is permitted to:
- Use Software Factory for personal, educational, research, internal enterprise, or commercial purposes.
- Modify, extend, and redistribute the core platform or derivative works.
- Build and keep proprietary internal production lines, product profiles, adapters, or integrations **without being required to open-source downstream commercial modifications**.
- Receive an explicit patent license grant from contributors under Section 3 of Apache-2.0.

Software Factory adds **zero** custom commercial restrictions or license addenda that contradict Apache-2.0.

---

## 2. Conditions & Notices

Redistributions in source or object form must:
1. Include a copy of `LICENSE` and `NOTICE`.
2. Preserve existing copyright, patent, trademark, and attribution notices.
3. State significant modifications made to original files.
4. Respect original licenses of any third-party components listed in `THIRD_PARTY_LICENSES.md`.

---

## 3. SPDX File Headers

New original source files authored for Software Factory should include a concise SPDX header at the top of the file:

```python
# SPDX-License-Identifier: Apache-2.0
```

Never replace or strip existing third-party SPDX or copyright headers.

---

## 4. Boundary Between Original Core, Vendored Assets & Private Extensions

- **Original Core (`core/`, `factory.py`, `mcp/`, `adapters/`, `registries/`, `schemas/`, `prompts/`, `architecture/`, `docs/`, `tests/`):** Covered by `Apache-2.0` (excluding Integral Market-specific items listed in `docs/INTEGRAL_MARKET_BOUNDARY_PLAN.md`).
- **Vendored Third-Party Packs (`integrations/`, `skills/nvidia/`):** Governed exclusively by their upstream licenses (see `THIRD_PARTY_LICENSES.md`).
- **Source-Available / Proprietary Exceptions:** Explicitly excluded from the Apache-2.0 grant and flagged for removal/extraction prior to public release.
