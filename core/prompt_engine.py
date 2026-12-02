"""
Software Factory — Modular Prompt Engineering & Dynamic Composition Engine.

Supports versioned prompt templates across 10 categories, dynamically composes concise
9-section task prompts, detects conflicting instructions, and enforces prompt budgets.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml

MANDATORY_TASK_SECTIONS = [
    "Objective",
    "Context",
    "Scope",
    "Constraints",
    "Relevant Files",
    "Expected Deliverables",
    "Execution Steps",
    "Verification Requirements",
    "Completion Criteria",
]

CONFLICT_PAIRS = [
    (r"\bdo not modify\b|\bread[- ]only\b", r"\boverwrite\b|\bforce[- ]push\b|\bdelete all\b"),
    (r"\bno external dependencies\b", r"\binstall (?:postgres|mongodb|redis|kafka)\b"),
    (r"\bskip tests\b|\bno tests\b", r"\ball tests must pass\b|\bunit tests\b"),
]


@dataclass
class ComposedPrompt:
    template_type: str
    template_version: str
    prompt_text: str
    estimated_tokens: int
    within_budget: bool
    missing_sections: List[str]
    conflicts_detected: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class PromptComposer:
    """Loads versioned prompt templates and composes validated, budget-aware prompts."""

    def __init__(self, catalog_path: Optional[Path] = None):
        if catalog_path is None:
            catalog_path = Path(__file__).resolve().parent.parent / "prompts" / "templates" / "catalog.yaml"
        self.catalog_path = Path(catalog_path)
        self.catalog = self._load_catalog()

    def _load_catalog(self) -> Dict[str, Any]:
        if not self.catalog_path.exists():
            raise FileNotFoundError(f"Prompt template catalog not found: {self.catalog_path}")
        with open(self.catalog_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def list_templates(self) -> Dict[str, Dict[str, str]]:
        return {
            name: {"version": meta.get("version", "1.0.0"), "purpose": meta.get("purpose", "")}
            for name, meta in self.catalog.get("templates", {}).items()
        }

    def detect_conflicts(self, text: str) -> List[str]:
        lower = text.lower()
        found = []
        for pat_a, pat_b in CONFLICT_PAIRS:
            if re.search(pat_a, lower) and re.search(pat_b, lower):
                found.append(f"Conflicting instruction pair matched: ({pat_a}) vs ({pat_b})")
        return found

    def compose_task_prompt(
        self,
        objective: str,
        context: str,
        scope: str,
        constraints: List[str],
        relevant_files: List[str],
        expected_deliverables: List[str],
        execution_steps: List[str],
        verification_requirements: List[str],
        completion_criteria: List[str],
        role_metadata: Optional[Dict[str, Any]] = None,
        max_tokens: int = 3500,
    ) -> ComposedPrompt:
        """Dynamically composes a 9-section task prompt with system & optional role preamble."""
        templates = self.catalog.get("templates", {})
        sys_tpl = templates["system"]["body"].strip()
        task_tpl = templates["task"]

        parts = [f"### System Invariants (v{templates['system']['version']})\n{sys_tpl}"]

        if role_metadata:
            role_tpl = templates["agent_role"]["body"].format(
                role_title=role_metadata.get("title", role_metadata.get("role_id", "Engineer")),
                role_id=role_metadata.get("role_id", "engineer"),
                write_scope=", ".join(role_metadata.get("write_scope_patterns", [])) or "READ-ONLY",
                mcp_permission_class=role_metadata.get("mcp_permission_class", "READ_ONLY"),
                escalation_rules="; ".join(role_metadata.get("escalation_rules", [])),
            )
            parts.append(f"### Role Contract\n{role_tpl.strip()}")

        def _fmt_list(items: List[str], fallback: str = "None specified") -> str:
            return "\n".join(f"- {item}" for item in items) if items else f"- {fallback}"

        body = task_tpl["body"].format(
            objective=objective.strip(),
            context=context.strip(),
            scope=scope.strip(),
            constraints=_fmt_list(constraints),
            relevant_files=_fmt_list(relevant_files, "Discover minimally via codegraph/search"),
            expected_deliverables=_fmt_list(expected_deliverables),
            execution_steps="\n".join(f"{i}. {s}" for i, s in enumerate(execution_steps, 1)) if execution_steps else "1. Investigate, implement, verify.",
            verification_requirements=_fmt_list(verification_requirements),
            completion_criteria=_fmt_list(completion_criteria),
        )
        parts.append(body.strip())
        full_prompt = "\n\n".join(parts)

        est_tokens = max(1, len(full_prompt) // 4)
        missing = [sec for sec in MANDATORY_TASK_SECTIONS if f". {sec}" not in full_prompt]
        conflicts = self.detect_conflicts(full_prompt)

        return ComposedPrompt(
            template_type="task",
            template_version=task_tpl.get("version", "1.0.0"),
            prompt_text=full_prompt,
            estimated_tokens=est_tokens,
            within_budget=(est_tokens <= max_tokens),
            missing_sections=missing,
            conflicts_detected=conflicts,
        )

    def render_template(self, template_type: str, variables: Dict[str, Any], max_tokens: int = 2000) -> ComposedPrompt:
        templates = self.catalog.get("templates", {})
        if template_type not in templates:
            raise KeyError(f"Unknown template '{template_type}'. Available: {sorted(templates)}")
        tpl = templates[template_type]
        rendered = tpl["body"].format(**variables).strip()
        est_tokens = max(1, len(rendered) // 4)
        return ComposedPrompt(
            template_type=template_type,
            template_version=tpl.get("version", "1.0.0"),
            prompt_text=rendered,
            estimated_tokens=est_tokens,
            within_budget=(est_tokens <= max_tokens),
            missing_sections=[],
            conflicts_detected=self.detect_conflicts(rendered),
        )
