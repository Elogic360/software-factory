"""
Software Factory — Real Executable Evaluation & Self-Engineering Benchmark Suite.

Replaces simulated/hardcoded benchmark metrics with deterministic, reproducible
evaluations of:
  1. Task classification accuracy across all 14 categories
  2. Quota-aware model routing & independent cross-provider review
  3. Multi-product Knowledge Graph isolation & retrieval precision
  4. Tiered context assembly size reduction (explicitly labeled heuristic estimate)
  5. Controlled self-engineering maturity audit of Software Factory itself
"""
from __future__ import annotations

import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.context_pipeline import ContextAssemblyPipeline
from core.intelligence_engine import ModelRoutingEngine, TaskClassifier
from core.knowledge_graph import KnowledgeGraph, NamespaceIsolationError
from core.maturity_assessor import MaturityAssessor
from core.subject_factor_adapter import SubjectFactorGateway

LABELED_CLASSIFICATION_SUITE = [
    ("What is the purpose of the capability registry?", "INFORMATIONAL"),
    ("Compare PostgreSQL pgvector vs Qdrant trade-offs for RAG", "RESEARCH"),
    ("Locate where JWT middleware is defined and list callers", "CODE_NAVIGATION"),
    ("Update README and write a developer onboarding guide", "DOCUMENTATION"),
    ("Implement a new CLI flag and add endpoint handler", "ROUTINE_IMPLEMENTATION"),
    ("Fix the broken traceback error in the login parser", "BUG_FIX"),
    ("Investigate intermittent race condition and memory leak across layers", "COMPLEX_DEBUGGING"),
    ("Design system architecture and integration contract for microservices", "ARCHITECTURE"),
    ("Create PostgreSQL schema migration and index plan with Alembic", "DATABASE_ENGINEERING"),
    ("Perform OWASP security audit for RBAC auth bypass and secret leaks", "SECURITY"),
    ("Refactor legacy monolith and extract decoupled modules", "REFACTORING"),
    ("Configure Docker Compose, Kubernetes manifests, and GitHub Actions CI/CD", "INFRASTRUCTURE"),
    ("Orchestrate parallel multi-agent swarm tracks with verifier", "MULTI_AGENT_EXECUTION"),
    ("Prepare production release candidate and rollback plan for go-live", "PRODUCTION_RELEASE"),
]


class RealFactoryEvaluator:
    """Executes verifiable, non-fabricated benchmarks across core Software Factory engines."""

    def __init__(self, factory_root: Optional[Path] = None):
        self.factory_root = Path(factory_root or Path(__file__).resolve().parent.parent).resolve()

    def eval_task_classification(self) -> Dict[str, Any]:
        clf = TaskClassifier()
        correct = 0
        details: List[Dict[str, Any]] = []
        for prompt, expected in LABELED_CLASSIFICATION_SUITE:
            res = clf.classify(prompt)
            ok = res.category == expected
            if ok:
                correct += 1
            details.append({
                "prompt": prompt,
                "expected": expected,
                "predicted": res.category,
                "effort": res.reasoning_effort,
                "passed": ok,
            })
        accuracy = round(correct / len(LABELED_CLASSIFICATION_SUITE), 4)
        return {
            "benchmark": "task_classification_14_categories",
            "total_cases": len(LABELED_CLASSIFICATION_SUITE),
            "passed": correct,
            "accuracy": accuracy,
            "details": details,
        }

    def eval_model_routing(self) -> Dict[str, Any]:
        clf = TaskClassifier()
        router = ModelRoutingEngine()
        checks: List[Dict[str, Any]] = []

        # 1. Informational task uses economical model + LOW effort
        c_info = clf.classify("What is the status of the registry?")
        r_info = router.route(c_info)
        checks.append({
            "check": "informational_economical_low_effort",
            "passed": r_info.reasoning_effort == "LOW" and r_info.selected_model_id == "gemini-4-hydrogen",
            "selected": r_info.selected_model_id,
            "effort": r_info.reasoning_effort,
        })

        # 2. Multi-agent task selects an Orchestrator model
        c_multi = clf.classify("Orchestrate parallel multi-agent swarm with verifier")
        r_multi = router.route(c_multi)
        checks.append({
            "check": "multi_agent_selects_orchestrator",
            "passed": r_multi.selected_model_id.startswith("orchestrator-"),
            "selected": r_multi.selected_model_id,
        })

        # 3. Independent review routes to a different provider than author
        c_sec = clf.classify("Security audit of JWT authentication")
        r_rev = router.route(c_sec, independent_reviewer_for_provider="gemini")
        checks.append({
            "check": "independent_review_cross_provider",
            "passed": r_rev.provider != "gemini",
            "selected": r_rev.selected_model_id,
            "provider": r_rev.provider,
        })

        # 4. Shared quota-group throttling diverts traffic to alternate quota group
        router.mark_quota_group_throttled("gemini_shared", True)
        r_diverted = router.route(clf.classify("Implement new API endpoint"))
        checks.append({
            "check": "quota_group_throttle_diverts_provider",
            "passed": r_diverted.quota_group != "gemini_shared",
            "selected": r_diverted.selected_model_id,
            "quota_group": r_diverted.quota_group,
        })

        passed = sum(1 for c in checks if c["passed"])
        return {
            "benchmark": "quota_aware_model_routing",
            "total_checks": len(checks),
            "passed": passed,
            "pass_rate": round(passed / len(checks), 4),
            "checks": checks,
            "routing_telemetry": router.get_usage_summary(),
        }

    def eval_knowledge_graph_isolation(self) -> Dict[str, Any]:
        with tempfile.TemporaryDirectory() as tmp:
            kg = KnowledgeGraph(storage_path=Path(tmp) / "eval_kg.json")
            ent_a, _ = kg.upsert_entity(
                "SERVICE", "Alpha Billing Engine", "PRODUCT:alpha",
                "Private billing ledger for product Alpha", "alpha/billing.py", "eval"
            )
            ent_b, _ = kg.upsert_entity(
                "SERVICE", "Beta Trading Engine", "PRODUCT:beta",
                "Private execution engine for product Beta", "beta/trading.py", "eval"
            )
            kg.upsert_entity(
                "RULE", "Universal Security Standard", "GLOBAL_FACTORY",
                "Never commit plaintext secrets", "policies/SECURITY_POLICY.md", "eval"
            )

            # Product Alpha search MUST NOT see Beta
            alpha_hits = kg.search("engine", product_id="alpha", include_global=True)
            alpha_ids = {h["entity"]["id"] for h in alpha_hits}
            isolation_search_ok = (ent_a.id in alpha_ids) and (ent_b.id not in alpha_ids)

            # Direct read across products MUST raise NamespaceIsolationError
            direct_read_blocked = False
            try:
                kg.get_entity(ent_b.id, requester_product_id="alpha")
            except NamespaceIsolationError:
                direct_read_blocked = True

            # Cross-product edge MUST raise NamespaceIsolationError
            cross_edge_blocked = False
            try:
                kg.add_relation(ent_a.id, ent_b.id, "DEPENDS_ON", evidence="invalid cross link")
            except NamespaceIsolationError:
                cross_edge_blocked = True

            checks = [
                {"check": "search_namespace_isolation", "passed": isolation_search_ok},
                {"check": "direct_read_cross_product_blocked", "passed": direct_read_blocked},
                {"check": "cross_product_edge_blocked", "passed": cross_edge_blocked},
            ]
            passed = sum(1 for c in checks if c["passed"])
            return {
                "benchmark": "knowledge_graph_multi_product_isolation",
                "total_checks": len(checks),
                "passed": passed,
                "pass_rate": round(passed / len(checks), 4),
                "checks": checks,
            }

    def eval_context_efficiency(self) -> Dict[str, Any]:
        with tempfile.TemporaryDirectory() as tmp:
            kg = KnowledgeGraph(storage_path=Path(tmp) / "ctx_kg.json")
            # Seed 25 unrelated + 2 relevant nodes to measure selective retrieval vs full dump
            for i in range(25):
                kg.upsert_entity(
                    "MODULE", f"Unrelated Subsystem {i}", "PRODUCT:demo",
                    f"Detailed architectural notes for unrelated module {i} covering legacy batch jobs and UI styling." * 3,
                    f"src/mod_{i}.py", "eval",
                )
            kg.upsert_entity(
                "API", "Payment Webhook API", "PRODUCT:demo",
                "Handles signed payment webhook verification and idempotent ledger updates.",
                "src/payments/webhook.py", "eval",
            )
            naive_dump_chars = sum(len(e.description) + len(e.name) for e in kg.entities.values())
            naive_est_tokens = max(1, naive_dump_chars // 4)

            pipeline = ContextAssemblyPipeline(knowledge_graph=kg)
            brief = pipeline.assemble(
                request="Fix payment webhook signature validation bug",
                product_id="demo",
                token_budget=1200,
            )
            selective_est_tokens = brief.estimated_tokens_after
            reduction_pct = round(max(0.0, (1.0 - (selective_est_tokens / naive_est_tokens)) * 100.0), 2)
            return {
                "benchmark": "tiered_context_efficiency",
                "estimation_method": brief.estimation_method,
                "naive_full_graph_est_tokens": naive_est_tokens,
                "assembled_brief_est_tokens": selective_est_tokens,
                "estimated_reduction_pct": reduction_pct,
                "within_budget": selective_est_tokens <= brief.token_budget,
                "max_tier_loaded": brief.max_tier_loaded,
            }

    def run_all(self) -> Dict[str, Any]:
        """Executes the full real evaluation & self-engineering diagnostic report."""
        t0 = time.monotonic()
        clf_res = self.eval_task_classification()
        route_res = self.eval_model_routing()
        kg_res = self.eval_knowledge_graph_isolation()
        ctx_res = self.eval_context_efficiency()
        self_maturity = MaturityAssessor().assess(self.factory_root).to_dict()
        sf_health = SubjectFactorGateway().health_report()

        return {
            "evaluation_version": "1.1.0",
            "elapsed_ms": round((time.monotonic() - t0) * 1000, 2),
            "metric_classifications": {
                "task_classification": "REAL_MEASURED",
                "model_routing": "REAL_MEASURED",
                "knowledge_graph_isolation": "REAL_MEASURED",
                "context_efficiency": "HEURISTIC_TOKEN_ESTIMATE",
                "self_engineering_assessment": "REAL_MEASURED",
                "live_provider_token_usage": "UNAVAILABLE_TELEMETRY",
                "live_antigravity_quota_percentages": "UNAVAILABLE_TELEMETRY",
            },
            "benchmarks": {
                "task_classification": clf_res,
                "model_routing": route_res,
                "knowledge_graph_isolation": kg_res,
                "context_efficiency": ctx_res,
            },
            "self_engineering_assessment": {
                "target": str(self.factory_root),
                "assigned_stage": self_maturity["assigned_stage"],
                "overall_maturity_score": self_maturity["overall_maturity_score"],
                "files_scanned": self_maturity["files_scanned"],
                "identified_risks": self_maturity["identified_risks"],
            },
            "subject_factor_adapter_status": sf_health["primary_adapter"],
        }
