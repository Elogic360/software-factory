# Contributing to Software Factory

Thank you for your interest in contributing to **Software Factory**. This platform is designed to be a reusable, product-agnostic software engineering intelligence system.

## Contribution Boundary

Before opening a pull request, ensure your change respects the open-source core boundary:

- **Belongs in open-source core:** Generic engines (`core/`), universal production lines, reusable product profiles (`registries/`), modular prompt templates (`prompts/templates/`), platform adapters (`adapters/`), MCP servers (`mcp/`), documentation (`docs/`, `architecture/`), and tests (`tests/`).
- **Does NOT belong in open-source core:** Private product business logic, proprietary application secrets, hardcoded local machine paths (`/home/...`), or unverified third-party code without compatible licensing.

## Branch & Commit Conventions

Use descriptive topic branches:
- `feature/<short-name>`
- `fix/<short-name>`
- `refactor/<short-name>`
- `docs/<short-name>`
- `test/<short-name>`
- `security/<short-name>`

Write concise, imperative commit messages (e.g., `feat(intake): add legacy repo stack detection`).

## Local Setup & Validation

```bash
# Using uv (recommended)
uv run --with pytest --with pyyaml --with pyjwt pytest tests/ -v

# Or standard venv
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest tests/ -v
```

Run the built-in checks before submitting a PR:

```bash
python3 factory.py doctor
python3 factory.py validate
python3 factory.py self-eval
```

## Pull Request Requirements

1. Keep changes modular, reversible, and scoped to a clear objective.
2. Add or update automated tests in `tests/` using temporary directories (`tmp_path`) so running tests does not dirty tracked files.
3. Never commit secrets, `.env` files, or private tokens.
4. Update relevant documentation or ADRs (`architecture/decision-records/`) when changing contracts or architecture.
5. Verify licensing compatibility before introducing any third-party dependency or snippet.
