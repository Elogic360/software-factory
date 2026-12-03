# External Skill Migration Plan (Per-Directory Strategy)

> **Purpose:** Replaces blanket deletion with a legally rigorous, per-directory migration strategy that preserves useful capabilities through Apache-2.0 retention, project-scoped external installation, compatible open-source replacements, and owner-approved pruning of legally non-distributable files.  
> **Non-Destructive Status:** No directories have been deleted yet; execution awaits explicit owner approval.

---

## 1. Priority Order Applied to All 37 Anthropic & Mirrored Skill Directories

1. **Retain Legally Distributable Material (12 Directories — KEEP / MIGRATE TO REGISTRY):**
   - `integrations/anthropic-skills/skills/{algorithmic-art,brand-guidelines,canvas-design,claude-api,frontend-design,internal-comms,mcp-builder,skill-creator,slack-gif-creator,theme-factory,web-artifacts-builder,webapp-testing}`
   - **Verified License:** `Apache-2.0` (individual `LICENSE.txt` + `THIRD_PARTY_NOTICES.md`).
   - **Action:** Retain attribution and make installable on demand per product via `ExternalSkillManager` (`RegistryIndexSkillAdapter` / `GitRepositorySkillAdapter`) rather than duplicating them into every product.

2. **Hold Unlicensed / Unknown Directory Pending Upstream Legal Verification (1 Directory — HOLD):**
   - `integrations/anthropic-skills/skills/doc-coauthoring`
   - **Verified License:** `UNKNOWN` (no local `LICENSE.txt` in subfolder).
   - **Action:** Do NOT include in public release until upstream `anthropics/skills` confirms `Apache-2.0` applicability. If confirmed `Apache-2.0`, move to Tier 1 (installable via External Skill Manager); if not, replace with an original Apache-2.0 RFC/doc-authoring skill.

3. **Replace Prohibited ToS Document Skills & Prune on Owner Approval (24 Directories — REPLACE & PRUNE):**
   - `integrations/anthropic-skills/skills/{docx,pdf,pptx,xlsx}` (4 directories)
   - `integrations/antigravity-skills/**/skills/{docx,pdf,pptx,xlsx}-official` (20 mirrored duplicates across 5 subdirectories)
   - **Why Project-Scoped Copy Is Still Prohibited:** Verbatim `LICENSE.txt` expressly forbids *extracting*, *retaining copies outside Anthropic's Services*, *reproducing*, *modifying*, or *distributing* these files. Therefore, even automated project-scoped copying violates their terms.
   - **Preserved Capability via Compatible Alternative:**
     - Software Factory core provides `core/document_workflow_adapter.py` (`Apache-2.0` stdlib OOXML/PDF inspector + optional user-installed MIT/BSD libraries: `python-docx`, `pypdf`, `python-pptx`, `openpyxl`).
     - Users running inside Anthropic's hosted Claude Services continue to access Anthropic's native document skills directly through Anthropic's Services under their Anthropic agreement—never redistributed by Software Factory.
   - **Owner Action:** Authorize removing these 24 non-redistributable directories from the public repository tree (or exporting cleanly via `scripts/prepare_public_tree.py`).

4. **Move Permitted Non-Redistributable / Product-Specific Skills to Project-Scoped Installation:**
   - Any future third-party skill whose license permits `LOCAL_INSTALL` / `LOCAL_EXECUTE` for a specific product (e.g., private internal skills, dual-licensed skills, or Integral Market-specific `im-*`/`mt5-*` skills) is installed exclusively into `<product-root>/.software-factory/skills/` with a reproducible `skills.lock.json` and never bundled in the open-source Software Factory package.
