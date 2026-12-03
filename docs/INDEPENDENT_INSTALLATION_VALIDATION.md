# Independent Installation Validation

> **Validation Scope:** Clean public export + wheel/sdist build + fresh stripped-`HOME` `/tmp` virtual environment + independent sample product (`indep-demo-service`)  
> **Host Prerequisites Verified:** Python `>=3.11` (`/usr/bin/python3`, 3.15.2), `git`, `bwrap 0.13.1`, `prlimit 2.42.4`, `unshare 2.42.4` (optional: `podman 6.2.1`)

---

## 1. Clean Environment Isolation Guarantees

The validation ran inside `env -i PATH=... HOME=/tmp/.../clean-home` with:
- Zero access to `/home/elogic360` Antigravity configs, credentials, or proprietary skills.
- Zero access to the parent Integral Market repository.
- Clean public export generated via `scripts/prepare_public_tree.py` (`public_release_clean: true`, `29,583` files exported, `3,411` restricted/private entries excluded).

---

## 2. Packaging Fix Uncovered & Resolved During Validation

Clean-install execution initially exposed that `registries/*.yaml` and `prompts/templates/catalog.yaml` were omitted from the built wheel. Adding `registries/__init__.py`, `prompts/__init__.py`, `prompts/templates/__init__.py`, and `[tool.setuptools.package-data]` in `pyproject.toml` resolved this cleanly.

---

## 3. Observed Clean-Install Results

| Check | Result | Observed Evidence |
| :--- | :--- | :--- |
| Public export license audit | **PASSED** | `public_release_clean: true` (`0` ToS, `0` copyleft, `0` Integral Market assets) |
| Wheel archive (`software_factory-3.0.0rc1-py3-none-any.whl`) | **PASSED** | `clean: true`, `116` members, `0` blocked hits |
| Source archive (`software_factory-3.0.0rc1.tar.gz`) | **PASSED** | `clean: true`, `191` members, `0` blocked hits |
| CLI `software-factory isolation probe` | **PASSED** | `bwrap_live_verified: true`, `preferred_backend: bwrap_linux_ns` |
| CLI `software-factory lines` | **PASSED** | `11` production lines |
| CLI `software-factory extensions discover` | **PASSED** | `1` extension discovered (`docs-qa`) |
| Product intake & maturity assessment (`indep-demo-service`) | **PASSED** | Detected `Python`; assigned `STAGE_4_FOUNDATION_AND_INITIAL_IMPLEMENTATION` |
| `SecuredEngineeringPipeline` isolated `unittest` task | **PASSED** | `status: COMPLETED`, `backend_used: bwrap_linux_ns`, `filesystem_isolated: true`, `network_isolated: true`, `3` artifacts, `PROV-INDEP-TASK-001`, `PRODUCT:independent-demo-service` KG namespace |
