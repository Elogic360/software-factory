# External Skill Ecosystem Architecture

Software Factory treats third-party skills as **external, versioned, independently governed, project-scoped dependencies**—never forcing every third-party skill into the open-source Software Factory repository or package distribution.

---

## 1. Architecture Overview

```mermaid
flowchart TB
    subgraph Sources["External Skill Sources (Pluggable Adapters)"]
        REG["RegistryIndexSkillAdapter\n(YAML/JSON Skill Catalogs)"]
        GIT["GitRepositorySkillAdapter\n(Pinned Commit SHA via git)"]
        LOC["LocalDirectorySkillAdapter\n(Verified Local / Publisher Bundles)"]
    end

    subgraph Core["Software Factory Core (Apache-2.0, Product-Agnostic)"]
        MGR["ExternalSkillManager\n(core/external_skill_manager.py)"]
        POL["SkillPolicyEngine\n(7 Legal Classes x 8 Operations)"]
        SEC["Execution & Isolation Guard\n(Installed != Authorized, Sanitized Env, Timeouts)"]
    end

    subgraph ProductA["Product A (e.g., IntegralMarket)"]
        SFA[".software-factory/\n├── skills/<skill-id>/\n├── skills.lock.json\n├── skills-provenance.jsonl\n└── skill-snapshots/"]
    end

    subgraph ProductB["Product B (Isolated Workspace)"]
        SFB[".software-factory/\n├── skills/<skill-id>/\n├── skills.lock.json\n└── skills-provenance.jsonl"]
    end

    Sources --> MGR
    MGR --> POL
    MGR --> SEC
    MGR -->|Isolated Copy, Zero Symlinks| ProductA
    MGR -->|Isolated Copy, Zero Symlinks| ProductB
```

---

## 2. Project-Scoped Isolation Model

Validated against existing workspace conventions (no parent `.software-factory/` collision):

```text
<product-root>/
└── .software-factory/
    ├── skills/
    │   └── <skill-id>/          # Physical copy (symlinks rejected!), original LICENSE/NOTICE preserved
    │       ├── SKILL.md
    │       ├── LICENSE.txt
    │       └── .sf-skill-manifest.json
    ├── skills.lock.json         # Reproducible lockfile pinned to version + revision + SHA-256
    ├── skills-provenance.jsonl  # Append-only per-product audit & installation history
    └── skill-snapshots/         # Versioned rollback snapshots per skill
```

### Hard Isolation Invariants
1. **Zero Core Pollution:** Installing a skill for Product A never writes into `software-factory/skills/` or `pyproject.toml` distributions.
2. **Zero Cross-Product Sharing:** Product B cannot read Product A's `.software-factory/skills/` or lockfile.
3. **No Escaping Symlinks:** Any symlink inside a skill archive/source pointing outside the skill root is rejected at installation and integrity verification time.
4. **Installed != Authorized to Execute:** Installing a skill places its files in `.software-factory/skills/<id>/` with `authorized_to_execute: false` by default until explicitly authorized by an operator.

---

## 3. Packaging Separation Guarantee

The public `software-factory` Python package (`uv build` wheel & sdist) ships ONLY:
- `core/skill_policy_engine.py`, `core/external_skill_manager.py`, `core/document_workflow_adapter.py`, `core/license_auditor.py`
- `schemas/external_skill_manifest_schema.json`, `schemas/external_skill_lockfile_schema.json`
- CLI entrypoints, docs, tests, and legally distributable reference examples

It NEVER bundles `integrations/`, proprietary ToS skills, or any product's `.software-factory/skills/` directory.
