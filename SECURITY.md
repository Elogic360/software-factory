# Security Policy

## Reporting a Vulnerability

**Do NOT open a public GitHub issue for security vulnerabilities, credential leaks, or harness bypasses.**

Instead, report security concerns privately to the repository maintainers using GitHub's Private Vulnerability Reporting (Security Advisories tab) or direct private maintainer contact. Include:
1. A clear description of the vulnerability and affected component/file.
2. Minimal reproduction steps or proof-of-concept.
3. Potential impact and suggested remediation (if known).

## Security Invariants Enforced by Software Factory

- **Secret Protection:** `core/knowledge_graph.py`, `core/multi_neuron_memory.py`, and `core/execution_harness.py` reject plaintext credentials, private keys, and API tokens.
- **Destructive Command Blocking:** `core/constitution_guard.py` and `core/execution_harness.py` block destructive shell/SQL/git operations (`rm -rf /`, `git push --force`, `DROP DATABASE`, etc.).
- **Human Approval Gates:** Operations classified as `CRITICAL` (production deployment, secret rotation, destructive migrations) are blocked unless an explicit human `ApprovalRecord` is supplied.
- **Multi-Product Isolation:** Cross-product reads and graph edges between `PRODUCT:<a_id>` and `PRODUCT:<b_id>` raise `NamespaceIsolationError`.
- **MCP Least Privilege:** MCP servers are classified into `READ_ONLY`, `CONTROLLED_WRITE`, `EXECUTION`, and `ADMINISTRATIVE` tiers.
