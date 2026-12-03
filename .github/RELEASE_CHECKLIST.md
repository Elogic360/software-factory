# Software Factory Release Checklist

Complete every item before tagging a release on protected `main` (`docs/RELEASE_PROCESS.md`).

- [ ] **Version & Changelog:** Version updated in `pyproject.toml`, `CITATION.cff`, and `CHANGELOG.md` (SemVer 2.0.0).
- [ ] **Licensing & Exceptions:** `LICENSE`, `NOTICE`, and `THIRD_PARTY_LICENSES.md` verified; zero unresolved non-OSS or private-product blockers in public release tree (`docs/INTEGRAL_MARKET_BOUNDARY_PLAN.md`).
- [ ] **DCO & Provenance:** All commits since previous release are DCO signed-off and recorded in provenance audit (`python3 factory.py provenance audit`).
- [ ] **Tests & Evals:** Full CI matrix passes (`pytest tests/ examples/extensions/ -v`, `factory.py doctor`, `factory.py validate`, `factory.py self-eval`).
- [ ] **Security & Secret Scan:** Secret scan clean; zero unmitigated high/critical vulnerabilities.
- [ ] **Packaging Build:** `python -m build` produces clean wheel and sdist and installs cleanly in an isolated virtual environment.
- [ ] **Traceability:** `ArtifactManager` verifies unbroken `REQUIREMENT -> IMPLEMENTATION -> TEST -> VERIFICATION -> RELEASE` chain.
- [ ] **Human Release Approval:** Signed off by required Core Maintainers (2 approvals for major/security releases).
