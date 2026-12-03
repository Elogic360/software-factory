# Release & Compatibility Governance Process

Software Factory follows **Semantic Versioning 2.0.0** (`MAJOR.MINOR.PATCH` plus pre-release tags `-alpha.N`, `-beta.N`, `-rc.N`).

---

## 1. Release Channels & Compatibility Guarantees

| Channel | Tag Example | Policy |
| :--- | :--- | :--- |
| **Alpha / Beta** | `v3.0.0-alpha.1`, `v3.0.0-beta.1` | Core contracts stabilizing; breaking refinements documented in `CHANGELOG.md`. |
| **Release Candidate** | `v3.0.0-rc.1` | Feature-frozen; full CI, security, license, extension, and package build validation required. |
| **Stable Release** | `v3.0.0` | Public APIs, CLI flags, `schemas/*.json`, and extension contracts remain backward-compatible within the same `MAJOR` version. |
| **Security Patch** | `v3.0.1` | Fast-tracked minimal fix for verified vulnerabilities with security advisory notes. |

---

## 2. Breaking Changes & Deprecation Policy

- Breaking changes to public interfaces (`core/` public classes, `schemas/*.json`, `extension.yaml` contracts, or CLI commands) require a `MAJOR` version bump, an approved Architecture Proposal / ADR, and a migration guide.
- Deprecated interfaces remain functional with documented warnings for at least one `MINOR` release cycle before removal in the next `MAJOR` release.

---

## 3. Traceable Release Verification

Every release MUST be traceable through:
1. Clean Git tag on protected `main` linked to DCO-signed commits.
2. Updated `CHANGELOG.md` and release notes acknowledging verified contributors.
3. Passing GitHub Actions CI (`tests`, `doctor`, `validate`, `self-eval`, `extensions`, `license/dependency check`, `secret scan`, `build` sdist/wheel verification).
4. Verified `ArtifactManager` release lineage (`REQUIREMENT -> IMPLEMENTATION -> TEST -> VERIFICATION -> RELEASE`) and `ContributionProvenanceEngine` audit summary.
5. Completion of `.github/RELEASE_CHECKLIST.md`.
