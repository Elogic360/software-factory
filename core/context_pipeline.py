"""
Software Factory — Tiered Context Assembly Pipeline (Tiers 0–4).

Implements the 10-stage context engineering workflow:
  USER REQUEST -> TASK CLASSIFICATION -> PROJECT IDENTIFICATION ->
  KNOWLEDGE GRAPH RETRIEVAL -> RELEVANT RULES -> RELEVANT SKILLS ->
  SOURCE FILE DISCOVERY -> TOOL SELECTION -> TIERED CONTEXT ASSEMBLY -> EXECUTION BRIEF

Never preloads an entire repository. Uses summaries, provenance references, and
strict per-tier heuristic token budgets (explicitly labeled as heuristic estimates,
never fabricated provider telemetry).
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.bundle_router import BundleRouter
from core.context_optimizer import ContextOptimizer
from core.intelligence_engine import TaskClassification, TaskClassifier
from core.knowledge_graph import KnowledgeGraph
from core.subject_factor_adapter import SubjectFactorGateway

TIER_BUDGET_DEFAULTS = {
    0: 400,    # TIER 0: Minimal identity & safety rules
    1: 900,    # TIER 1: Project identity & architecture summary
    2: 1800,   # TIER 2: Relevant subsystem knowledge (KG + rules + skills)
    3: 3200,   # TIER 3: Relevant source references, APIs, DB schemas
    4: 5000,   # TIER 4: Detailed implementation context when justified
}


@dataclass
class AssembledContextBrief:
    request: str
    product_id: Optional[str]
    classification: Dict[str, Any]
    max_tier_loaded: int
    token_budget: int
    estimated_tokens_before: int
    estimated_tokens_after: int
    estimation_method: str
    tiers: Dict[str, List[Dict[str, Any]]]
    selected_skills: List[str]
    selected_tools: List[str]
    relevant_files: List[str]
    external_adapter_notes: List[str]
    assembled_prompt_context: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ContextAssemblyPipeline:
    """Assembles minimal, tiered, namespace-isolated context for a specific engineering task."""

    def __init__(
        self,
        knowledge_graph: Optional[KnowledgeGraph] = None,
        classifier: Optional[TaskClassifier] = None,
        bundle_router: Optional[BundleRouter] = None,
        optimizer: Optional[ContextOptimizer] = None,
        subject_factor_gateway: Optional[SubjectFactorGateway] = None,
    ):
        self.kg = knowledge_graph or KnowledgeGraph()
        self.classifier = classifier or TaskClassifier()
        self.bundle_router = bundle_router or BundleRouter()
        self.optimizer = optimizer or ContextOptimizer()
        self.sf_gateway = subject_factor_gateway or SubjectFactorGateway()

    def assemble(
        self,
        request: str,
        product_id: Optional[str] = None,
        project_root: Optional[Path] = None,
        candidate_files: Optional[List[str]] = None,
        token_budget: Optional[int] = None,
        classification: Optional[TaskClassification] = None,
    ) -> AssembledContextBrief:
        # 1. Task Classification
        cls = classification or self.classifier.classify(request, affected_files=candidate_files)
        max_tier = cls.context_tier_max
        budget = token_budget or TIER_BUDGET_DEFAULTS.get(max_tier, 2400)

        tiers: Dict[str, List[Dict[str, Any]]] = {f"TIER_{i}": [] for i in range(max_tier + 1)}
        context_sources: List[Dict[str, Any]] = []

        # TIER 0 — Minimal identity & safety rules
        tier0_item = {
            "title": "TIER 0: Safety & Execution Invariants",
            "content": (
                "Preserve existing functionality and uncommitted user changes. "
                "Enforce namespace isolation, never expose secrets, never run destructive or "
                "production-deploy actions without explicit approval, and verify changes with tests."
            ),
            "priority": 10.0,
        }
        tiers["TIER_0"].append(tier0_item)
        context_sources.append(tier0_item)

        # TIER 1 — Project identity & architecture summary
        if max_tier >= 1:
            proj_nodes = self.kg.search(
                query=product_id or "project architecture",
                product_id=product_id,
                entity_types=["PROJECT", "REPOSITORY", "APPLICATION"],
                limit=3,
            )
            if proj_nodes:
                summary_lines = [
                    f"- [{n['entity']['entity_type']}] {n['entity']['name']}: {n['entity']['description']} "
                    f"(source: {n['entity']['source_location']})"
                    for n in proj_nodes
                ]
                t1_content = "\n".join(summary_lines)
            else:
                t1_content = f"Product workspace: {product_id or 'unregistered'} (root: {project_root or 'unspecified'})."
            t1_item = {"title": "TIER 1: Project Identity & Architecture Summary", "content": t1_content, "priority": 8.0}
            tiers["TIER_1"].append(t1_item)
            context_sources.append(t1_item)

        # TIER 2 — Relevant subsystem knowledge, rules, and skill/tool routing
        bundles = self.bundle_router.route_query(request, top_k=2)
        selected_skills: List[str] = []
        selected_tools: List[str] = list(cls.tool_requirements)
        for b in bundles:
            for sk in b.get("skills", []):
                if sk not in selected_skills:
                    selected_skills.append(sk)
            for tl in b.get("tools", []):
                if tl not in selected_tools:
                    selected_tools.append(tl)

        external_notes: List[str] = []
        if max_tier >= 2:
            kg_hits = self.kg.search(
                query=request,
                product_id=product_id,
                entity_types=["MODULE", "SERVICE", "DECISION", "RULE", "API", "DATABASE", "ISSUE", "RESOURCE"],
                limit=6,
            )
            if kg_hits:
                lines = [
                    f"- [{h['entity']['entity_type']}] {h['entity']['name']} ({h['entity']['freshness_status']}): "
                    f"{h['entity']['description']} [src: {h['entity']['source_location']}]"
                    for h in kg_hits
                ]
                t2_item = {"title": "TIER 2: Subsystem Knowledge Graph Matches", "content": "\n".join(lines), "priority": 7.0}
                tiers["TIER_2"].append(t2_item)
                context_sources.append(t2_item)

            # Query external read-only / Subject Factor adapter contract gracefully
            sf_ns = f"PRODUCT:{product_id}" if product_id else "GLOBAL_FACTORY"
            sf_resp = self.sf_gateway.retrieve_context(request, namespace=sf_ns, limit=4)
            external_notes.extend(sf_resp.get("degraded_notes", []))
            if sf_resp.get("items"):
                sf_lines = [f"- [{it['source_adapter']}] {it['subject']}: {it['summary']} ({it['source_uri']})" for it in sf_resp["items"]]
                sf_item = {"title": "TIER 2: External Adapter Context", "content": "\n".join(sf_lines), "priority": 6.5}
                tiers["TIER_2"].append(sf_item)
                context_sources.append(sf_item)

            skill_item = {
                "title": "TIER 2: Selected Skills & Tool Scope",
                "content": f"Skills: {', '.join(selected_skills[:6])}\nTools: {', '.join(selected_tools[:8])}",
                "priority": 6.0,
            }
            tiers["TIER_2"].append(skill_item)
            context_sources.append(skill_item)

        # TIER 3 — Relevant source file references (metadata/headers, not full repo dumps)
        relevant_files = list(candidate_files or [])
        if max_tier >= 3 and relevant_files:
            file_summaries = []
            for fp in relevant_files[:8]:
                p = Path(fp)
                if not p.is_absolute() and project_root:
                    p = Path(project_root) / fp
                if p.exists() and p.is_file():
                    try:
                        size_bytes = p.stat().st_size
                        first_lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()[:8]
                        preview = " | ".join(line.strip() for line in first_lines if line.strip())[:160]
                        file_summaries.append(f"- {fp} ({size_bytes} B): {preview}")
                    except Exception:
                        file_summaries.append(f"- {fp}")
                else:
                    file_summaries.append(f"- {fp} (reference)")
            t3_item = {"title": "TIER 3: Relevant Source References", "content": "\n".join(file_summaries), "priority": 5.5}
            tiers["TIER_3"].append(t3_item)
            context_sources.append(t3_item)

        # TIER 4 — Detailed implementation excerpts ONLY for high-complexity/risk tasks
        if max_tier >= 4 and relevant_files and project_root:
            excerpts = []
            for fp in relevant_files[:3]:
                p = Path(fp) if Path(fp).is_absolute() else (Path(project_root) / fp)
                if p.exists() and p.is_file():
                    try:
                        snippet = "\n".join(p.read_text(encoding="utf-8", errors="ignore").splitlines()[:40])
                        excerpts.append(f"File: {fp}\n{snippet}")
                    except Exception:
                        continue
            if excerpts:
                t4_item = {"title": "TIER 4: Targeted Implementation Excerpts", "content": "\n\n".join(excerpts), "priority": 4.0}
                tiers["TIER_4"].append(t4_item)
                context_sources.append(t4_item)

        optimized = self.optimizer.optimize_context(request, context_sources, token_budget=budget)
        metrics = optimized["metrics"]

        return AssembledContextBrief(
            request=request,
            product_id=product_id,
            classification=cls.to_dict(),
            max_tier_loaded=max_tier,
            token_budget=budget,
            estimated_tokens_before=metrics["tokens_before"],
            estimated_tokens_after=metrics["tokens_after"],
            estimation_method="heuristic_chars_div_4 (not live provider tokenizer)",
            tiers=tiers,
            selected_skills=selected_skills[:6],
            selected_tools=selected_tools[:10],
            relevant_files=relevant_files[:10],
            external_adapter_notes=external_notes,
            assembled_prompt_context=optimized["optimized_context"],
        )
