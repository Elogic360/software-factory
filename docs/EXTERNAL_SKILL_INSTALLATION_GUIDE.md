# External Skill Installation & Operations Guide

Use the **Software Factory External Skill Manager** to inspect, install, pin, verify, update, roll back, and remove third-party skills strictly inside a product workspace (`<product-root>/.software-factory/skills/`) without polluting the Software Factory core repository or leaking skills across products.

---

## 1. Quick-Start CLI Workflow

All commands remain backward-compatible with legacy `factory.py skills list` when `--product-root` is omitted. Pass `--product-root <path>` to target a specific product workspace:

```bash
# 1. Search configured external skill registry
python3 factory.py skills search "mcp" --product-root /path/to/my-product

# 2. Inspect publisher, license, permissions & 8-operation policy verdicts BEFORE installing
python3 factory.py skills inspect anthropic-mcp-builder --source-type registry_index
python3 factory.py skills inspect anthropic-docx-tos --source-type registry_index

# 3. Install a permitted skill into the product workspace only (defaults to authorized_to_execute=false)
python3 factory.py skills add anthropic-mcp-builder \
  --source-type registry_index \
  --product-root /path/to/my-product \
  --product-id my-product

# 4. List installed skills & lockfile state for that product
python3 factory.py skills list --product-root /path/to/my-product

# 5. Explicitly authorize execution after security review
python3 factory.py skills authorize anthropic-mcp-builder \
  --product-root /path/to/my-product \
  --approved-by "lead-engineer" \
  --reason "Verified Apache-2.0 license and clean static scan"

# 6. Verify SHA-256 integrity, notices & optional upstream source availability
python3 factory.py skills verify --product-root /path/to/my-product --check-source

# 7. Audit workspace security & licensing posture
python3 factory.py skills audit --product-root /path/to/my-product

# 8. Enable, disable, update, roll back, or remove
python3 factory.py skills disable anthropic-mcp-builder --product-root /path/to/my-product
python3 factory.py skills enable anthropic-mcp-builder --product-root /path/to/my-product
python3 factory.py skills update anthropic-mcp-builder --product-root /path/to/my-product
python3 factory.py skills rollback anthropic-mcp-builder --product-root /path/to/my-product
python3 factory.py skills remove anthropic-mcp-builder --product-root /path/to/my-product
```

---

## 2. Installing From a Pinned Git Repository

```bash
python3 factory.py skills add "https://github.com/example/skill-repo.git#skills/my-skill" \
  --source-type git_repository \
  --revision <40-char-commit-sha> \
  --product-root /path/to/my-product
```

---

## 3. Policy Enforcement Behavior

- **`ALLOWED` / `ALLOWED_WITH_CONDITIONS`:** Installed into `<product-root>/.software-factory/skills/<id>/` with original `LICENSE*`/`NOTICE*` preserved verbatim and recorded in `<product-root>/.software-factory/skills.lock.json`.
- **`REQUIRES_OWNER_APPROVAL`:** Refused unless `--owner-approval "<identity>"` is explicitly supplied and logged in `skills-provenance.jsonl`.
- **`BLOCKED` / `REQUIRES_LEGAL_REVIEW` / `UNKNOWN`:** Installation is strictly refused (no bypass flag exists). For ToS-restricted Anthropic document skills (`docx`, `pdf`, `pptx`, `xlsx`), use `core/document_workflow_adapter.py` (`Apache-2.0`) with optional MIT/BSD Python libraries (`python-docx`, `pypdf`, `python-pptx`, `openpyxl`).
