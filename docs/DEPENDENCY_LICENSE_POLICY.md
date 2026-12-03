# Dependency & Third-Party Code License Policy

This policy governs all runtime dependencies, development dependencies, vendored packages, skills, prompt packs, and MCP server integrations accepted into Software Factory.

---

## 1. License Classification Matrix

| Tier | Licenses (SPDX) | Policy |
| :--- | :--- | :--- |
| **Approved (Allowlist)** | `Apache-2.0`, `MIT`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `PSF-2.0`, `0BSD`, `Unlicense` | Permitted for runtime, dev, and vendored components with attribution preserved in `THIRD_PARTY_LICENSES.md`. |
| **Review Required** | `MPL-2.0`, `LGPL-2.1-only`, `LGPL-3.0-only`, `CC-BY-4.0` (documentation/non-code prose only), `EPL-2.0` | Requires Core Maintainer + Governance Council review before merging; must remain cleanly separable and preserve attribution. |
| **Prohibited (Blocked)** | `GPL-2.0*`, `GPL-3.0*`, `AGPL-3.0*`, `SSPL-1.0`, `BSL-1.1`, proprietary/source-available licenses, or **unidentified / missing license** | **Not permitted** in the open-source core or bundled distributions. May only be referenced as optional external user-installed integrations if legally permissible. |

---

## 2. Mandatory Acceptance Checks

Before introducing any new external dependency or vendored snippet:
1. Verify its exact upstream license text and SPDX identifier.
2. Confirm compatibility with `Apache-2.0`.
3. Preserve all upstream copyright and `NOTICE` files verbatim.
4. Add an entry to `THIRD_PARTY_LICENSES.md`.
5. Never copy code from unattributed sources, private repositories, or incompatible copyleft/source-available projects.
6. Automated CI runs a dependency/license verification check on `pyproject.toml` and `THIRD_PARTY_LICENSES.md`.
