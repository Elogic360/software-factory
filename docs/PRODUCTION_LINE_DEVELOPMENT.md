# Production-Line & Extension Development Guide

Software Factory is designed so external developers, specialist teams, and enterprises can contribute or maintain reusable production lines, product profiles, adapters, skills, MCP servers, and evaluators **without modifying the Software Factory core engine**.

---

## 1. Supported Extension Types (12 Contracts)

1. `production_line`
2. `product_profile`
3. `agent_role`
4. `skill`
5. `prompt_template`
6. `model_adapter`
7. `tool_adapter`
8. `mcp_server`
9. `evaluation_suite`
10. `workflow_stage`
11. `infrastructure_provider`
12. `artifact_type`

---

## 2. Minimal Extension Structure

See the working reference implementation in `examples/extensions/docs-qa-line/`:

```text
my-extension/
├── extension.yaml      # Formal manifest validated against schemas/extension_manifest_schema.json
├── handler.py          # Extension logic (least-privilege, workspace-scoped)
└── test_extension.py   # Reproducible pytest suite
```

---

## 3. Mandatory Manifest Requirements & Security Boundaries

Every `extension.yaml` MUST declare:
- Identity: `id` (lowercase slug), `name`, `version` (SemVer), `extension_type`, `maintainer`, `description`.
- Contract: `capabilities`, `required_interfaces`, `dependencies`, `compatibility_range` (e.g., `>=3.0.0,<4.0.0`).
- Verification: `test_suite` (must exist on disk).
- Legal & Attribution: `license` (must be in the `Apache-2.0` compatible allowlist) and `provenance` (`origin_classification`, `author_identity`, `ai_assistance_used`).
- Security & Isolation:
  - `security_classification`: `READ_ONLY`, `CONTROLLED_WRITE`, `EXECUTION`, or `ADMINISTRATIVE` (`ADMINISTRATIVE` is blocked by default without explicit Core Maintainer authorization).
  - `permissions.cross_product_access`: MUST be `false`. Extensions can never read or write another product's isolated memory namespace.
  - `permissions.filesystem_scope`: `none`, `read_only_workspace`, or `scoped_output_only`.

---

## 4. Local Validation & Testing

```bash
# Discover and validate extensions in examples/
python3 factory.py extensions discover --dir examples/extensions

# Run the reference extension test
uv run --extra dev pytest examples/extensions/docs-qa-line/test_extension.py -v
```

---

## 5. Submitting Your Extension

1. Follow `CONTRIBUTING.md` (use `git commit -s` for DCO sign-off).
2. Open a Production-Line Proposal (`.github/ISSUE_TEMPLATE/production_line_proposal.md`) for new production lines.
3. Ensure CI extension contract checks, license checks, secret scans, and tests pass.
