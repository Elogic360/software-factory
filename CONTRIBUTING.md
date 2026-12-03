# Contributing to Software Factory

Software Factory welcomes contributions from individual developers, independent teams, researchers, enterprises, and specialist engineering communities worldwide. No organization membership is required to participate.

---

## 1. Accepted Contribution Types (20 Areas)

1. Bug fixes
2. New core features
3. New production lines
4. Production-line improvements
5. Product profiles
6. Agent roles
7. Model-provider adapters
8. MCP servers and integrations
9. Skills and reusable engineering workflows
10. Prompt templates
11. Knowledge graph schemas and relationships
12. Memory and context-engine improvements
13. Harness and evaluation improvements
14. Security improvements
15. Infrastructure and CI integrations
16. Documentation and tutorials
17. Test suites and real benchmarks
18. Performance optimizations
19. Accessibility improvements
20. Localization and community resources

---

## 2. Contribution Lifecycle

```text
Discover -> Discuss -> Propose -> Develop -> Validate -> Review -> Approve -> Merge -> Release -> Attribute
```

1. **Discover:** Browse open issues, `good first issue` labels, production-line roadmaps, and `MAINTAINERS.md` areas seeking stewardship.
2. **Discuss:** Clarify scope and boundaries on an issue before large implementations.
3. **Propose (Lightweight RFC):** Required for major architecture changes, public contract changes, or new production lines (use `.github/ISSUE_TEMPLATE/architecture_proposal.md` or `production_line_proposal.md`). **Not required** for isolated bug fixes or documentation updates.
4. **Develop:** Fork the repository, create a topic branch (`feature/`, `fix/`, `refactor/`, `docs/`, `test/`, `security/`), keep commits small and reviewable, and sign off every commit with `git commit -s`.
5. **Validate:** Run local verification before opening a pull request:
   ```bash
   uv run --extra dev pytest tests/ -v
   python3 factory.py doctor
   python3 factory.py validate
   python3 factory.py self-eval
   python3 factory.py extensions discover --dir examples/extensions
   ```
6. **Review:** Independent human maintainer review (1 maintainer for `LOW`/`MEDIUM`; 2 independent maintainers for `HIGH`/`CRITICAL`, security, licensing, governance, or multi-subsystem changes). Self-approval as sole reviewer is prohibited.
7. **Approve & Merge:** Protected branches with required status checks, retaining original contributor attribution. No force-pushes to protected branches.
8. **Release & Attribute:** Accepted changes are recorded in `CHANGELOG.md`, release notes, Git history, and the machine-readable contribution provenance ledger (`core/contribution_provenance.py`).

---

## 3. Developer Certificate of Origin (DCO) & Contributor Rights

Software Factory uses the **Developer Certificate of Origin (DCO 1.1)** (`https://developercertificate.org/`) rather than a copyright-assignment CLA:

- **You retain copyright** in your original contributions.
- You license your contribution to the project under **Apache-2.0** (matching `LICENSE`).
- By signing off each commit, you certify that you created the contribution (or have the legal right to submit it under Apache-2.0), that third-party notices are preserved, and that you have disclosed any relevant employer or ownership restrictions.

Sign off every commit with:
```bash
git commit -s -m "feat(lines): add docs quality assurance line"
```
This appends:
```text
Signed-off-by: Your Real Name <your.email@example.com>
```

Verify locally with:
```bash
python3 factory.py provenance validate-dco --message "$(git log -1 --pretty=%B)"
```

---

## 4. AI-Assisted Contribution Disclosure

AI-assisted and AI-generated contributions are welcome when responsibly reviewed and disclosed per `docs/AI_CONTRIBUTION_POLICY.md`:
- Disclose in the PR template whether AI assistance was used, provider/model/tool versions (if known), whether AI generated/modified/reviewed/tested code, and which **human contributor accepts responsibility**.
- **Never** submit private prompts, hidden chain-of-thought, API keys, credentials, or unreviewed AI output.
- Every AI-generated contribution requires independent human review before merge.

---

## 5. Open-Source Core Boundary

Keep core contributions 100% product-agnostic:
- Never introduce private product logic (including Integral Market-specific business code), hardcoded local paths, live `.env` files, or incompatible third-party licenses (`docs/DEPENDENCY_LICENSE_POLICY.md`).
- All new unit tests must isolate filesystem writes inside `tmp_path` so running `pytest` leaves the repository clean.
