# AI-Assisted Contribution Policy

Software Factory is an AI-native engineering platform that welcomes responsibly engineered human and AI-assisted contributions alike.

---

## 1. Disclosure Requirements

When submitting a pull request or extension that involved AI tools, contributors disclose in the pull request template:
1. Whether AI assistance was used (`true` / `false`).
2. AI provider, model identifier, and version (if known; otherwise `unknown` or `not_recorded`).
3. Coding agent or CLI tool versions used (where relevant).
4. Scope of AI involvement: `generated`, `modified`, `reviewed`, and/or `tested`.
5. The **named human contributor who accepts full technical and legal responsibility** for the submitted change and certifies DCO sign-off.

---

## 2. Strict Privacy & Non-Collection Rules

Software Factory **never** requires or accepts:
- Hidden model chain-of-thought or private reasoning traces.
- Confidential or proprietary raw user prompts.
- API keys, tokens, credentials, or personal data unrelated to commit attribution.

`ContributionProvenanceEngine.validate_record()` programmatically rejects records containing forbidden prompt/reasoning keys or secret patterns.

---

## 3. Mandatory Human Accountability & Review

- AI tools cannot hold copyright, sign the DCO, or approve high-risk merges.
- Every AI-generated contribution MUST pass independent human maintainer review (`human_review_status == "APPROVED"`) and all mandatory CI tests, security scans, and license checks before acceptance.
- AI-generated code volume is never used as a metric for maintainer promotion or community rankings (`GOVERNANCE.md`).
