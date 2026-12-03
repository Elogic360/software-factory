## Summary
- Briefly describe what this pull request changes and link any related issue or RFC (`Closes #<id>`).

## Risk Classification
Select the highest applicable risk tier (see `SECURITY.md` & `GOVERNANCE.md`):
- [ ] `LOW` — Docs, isolated non-sensitive tests (1 human maintainer approval)
- [ ] `MEDIUM` — Ordinary feature, bug fix, or extension (1 subsystem maintainer approval)
- [ ] `HIGH` — Auth/RBAC, data handling, public APIs/contracts, multi-subsystem change (2 independent approvals)
- [ ] `CRITICAL` — Security boundaries, isolation, harness, licensing, governance (2 Core Maintainer approvals)

## AI-Assisted Contribution Disclosure (`docs/AI_CONTRIBUTION_POLICY.md`)
*(Never paste private prompts, hidden chain-of-thought, or credentials.)*
- **AI Assistance Used:** `yes` / `no`
- **AI Provider & Model (if applicable):** `<provider / model or unknown>`
- **Coding Agent / Tool Versions (if applicable):** `<tool version or not_applicable>`
- **AI Role(s):** `[ ] generated` `[ ] modified` `[ ] reviewed` `[ ] tested` `[ ] not_applicable`
- **Responsible Human Author:** `<Name / @handle>`

## DCO & Licensing Verification
- [ ] All commits are signed off with `git commit -s` (`Signed-off-by: Name <email>`) certifying DCO 1.1 (`CONTRIBUTING.md`).
- [ ] Any new dependencies or third-party code comply with `docs/DEPENDENCY_LICENSE_POLICY.md` and are documented in `THIRD_PARTY_LICENSES.md`.
- [ ] Zero private product logic, hardcoded local paths, or secrets included.

## Validation Evidence
- [ ] `uv run --extra dev pytest tests/ examples/extensions/ -v` passes
- [ ] `python3 factory.py doctor` passes
- [ ] `python3 factory.py validate` passes
- [ ] `python3 factory.py self-eval` passes
- [ ] `python3 factory.py extensions discover --dir examples/extensions` passes

## Known Limitations
Document any deferred work, edge cases, or follow-up items honestly.
