"""
Unit and integration tests for Software Factory Intelligence, Model Routing,
Provenance Knowledge Graph, Subject Factor Adapters, Context Pipeline, Resources,
Prompt Engineering, Multi-Agent Orchestration, Execution Harness, and Bounded Loops.
"""
from __future__ import annotations

import sqlite3
import time
from pathlib import Path
import pytest

from core.agent_orchestrator import AgentOrchestrator, WriteConflictError
from core.context_pipeline import ContextAssemblyPipeline
from core.execution_harness import ApprovalRecord, ExecutionHarness
from core.intelligence_engine import ModelRoutingEngine, TaskClassifier
from core.knowledge_graph import KnowledgeGraph, NamespaceIsolationError, SecretViolationError
from core.loop_controller import AcceptanceCriterion, LoopController, LoopPolicy
from core.prompt_engine import PromptComposer
from core.resource_registry import ResourceRegistry
from core.subject_factor_adapter import (
    CodeGraphReadOnlyAdapter,
    GraphifyReadOnlyAdapter,
    SubjectFactorGateway,
    UnavailableSubjectFactorAdapter,
)


def test_task_classifier_covers_all_14_categories():
    clf = TaskClassifier()
    cases = [
        ("What is the status overview of this project?", "INFORMATIONAL"),
        ("Research and compare caching alternatives", "RESEARCH"),
        ("Locate where auth middleware is defined and list callers", "CODE_NAVIGATION"),
        ("Write README and contributing guide documentation", "DOCUMENTATION"),
        ("Implement a new CLI option and add feature handler", "ROUTINE_IMPLEMENTATION"),
        ("Fix broken login exception traceback", "BUG_FIX"),
        ("Debug intermittent race condition and memory leak", "COMPLEX_DEBUGGING"),
        ("Design microservice architecture and integration contract", "ARCHITECTURE"),
        ("Create PostgreSQL migration and index schema", "DATABASE_ENGINEERING"),
        ("Run OWASP security audit for RBAC and secret leaks", "SECURITY"),
        ("Refactor legacy monolith and extract module", "REFACTORING"),
        ("Configure Docker Compose and Kubernetes CI/CD", "INFRASTRUCTURE"),
        ("Orchestrate multi-agent swarm parallel tracks", "MULTI_AGENT_EXECUTION"),
        ("Prepare production release candidate and rollback plan", "PRODUCTION_RELEASE"),
    ]
    for prompt, expected in cases:
        res = clf.classify(prompt)
        assert res.category == expected, f"Expected {expected}, got {res.category} for '{prompt}'"
        assert res.reasoning_effort in ("LOW", "MEDIUM", "HIGH", "EXTRA_HIGH")
        assert 0 <= res.context_tier_max <= 4


def test_model_router_quota_groups_and_independent_review():
    clf = TaskClassifier()
    router = ModelRoutingEngine()

    # Observed inventory loaded dynamically
    model_ids = {m["model_id"] for m in router.list_models()}
    assert {"gemini-4-neon", "gemini-4-carbon", "gemini-4-hydrogen", "orchestrator-neon", "claude-opus-5.5", "claude-sonnet-5.5"}.issubset(model_ids)

    # Simple task uses economical model + LOW effort
    r_info = router.route(clf.classify("What is this module?"))
    assert r_info.selected_model_id == "gemini-4-hydrogen"
    assert r_info.reasoning_effort == "LOW"

    # Multi-agent uses Orchestrator
    r_swarm = router.route(clf.classify("Orchestrate parallel multi-agent swarm"))
    assert r_swarm.selected_model_id.startswith("orchestrator-")

    # Cross-provider independent review
    r_review = router.route(clf.classify("Security audit of auth tokens"), independent_reviewer_for_provider="gemini")
    assert r_review.provider == "anthropic"

    # Shared quota group throttling diverts away from gemini_shared
    router.mark_quota_group_throttled("gemini_shared", True)
    r_diverted = router.route(clf.classify("Implement a new endpoint"))
    assert r_diverted.quota_group == "claude_shared"

    # Disabling a model falls back cleanly
    router.mark_quota_group_throttled("gemini_shared", False)
    router.set_model_availability("gemini-4-hydrogen", False)
    r_fb = router.route(clf.classify("What is this module?"))
    assert r_fb.selected_model_id != "gemini-4-hydrogen"


def test_knowledge_graph_provenance_isolation_conflicts_and_secrets(tmp_path: Path):
    kg = KnowledgeGraph(storage_path=tmp_path / "kg.json")

    e_a, act1 = kg.upsert_entity("SERVICE", "Auth Service", "PRODUCT:alpha", "Handles JWT auth", "alpha/auth.py", "discovery")
    assert act1 == "CREATED"

    # Duplicate content returns UNCHANGED
    _, act2 = kg.upsert_entity("SERVICE", "Auth Service", "PRODUCT:alpha", "Handles JWT auth", "alpha/auth.py", "discovery")
    assert act2 == "UNCHANGED"

    # Competing definition triggers CONFLICT_DETECTED
    e_a_conflict, act3 = kg.upsert_entity("SERVICE", "Auth Service", "PRODUCT:alpha", "Handles OAuth2 only", "alpha/auth_v2.py", "audit")
    assert act3 == "CONFLICT_DETECTED"
    assert e_a_conflict.freshness_status == "CONFLICTED"

    # Superseding marks old node SUPERSEDED
    kg.add_relation(e_a_conflict.id, e_a.id, "SUPERSEDES", evidence="ADR update")
    assert kg.entities[e_a.id].freshness_status == "SUPERSEDED"

    # Secret blocking
    with pytest.raises(SecretViolationError):
        kg.upsert_entity("DECISION", "Bad Note", "PRODUCT:alpha", "token=ghp_123456789012345678901234567890123456", "x.md", "test")

    # Multi-product isolation
    e_b, _ = kg.upsert_entity("SERVICE", "Payments", "PRODUCT:beta", "Beta billing", "beta/pay.py", "discovery")
    e_g, _ = kg.upsert_entity("RULE", "Global Law", "GLOBAL_FACTORY", "Always test", "CONSTITUTION.md", "factory")

    alpha_hits = kg.search("payments", product_id="alpha")
    assert all(h["entity"]["namespace"] != "PRODUCT:beta" for h in alpha_hits)

    with pytest.raises(NamespaceIsolationError):
        kg.get_entity(e_b.id, requester_product_id="alpha")

    with pytest.raises(NamespaceIsolationError):
        kg.add_relation(e_a_conflict.id, e_b.id, "DEPENDS_ON", evidence="illegal")

    # Valid intra-product + global traversal
    kg.add_relation(e_a_conflict.id, e_g.id, "GOVERNED_BY", evidence="rule check")
    trav = kg.traverse(e_a_conflict.id, product_id="alpha", max_depth=2)
    assert len(trav["nodes"]) >= 2

    # Stale detection with missing file
    audit = kg.detect_stale_and_conflicts(max_age_days=30, verify_source_paths=True, base_dir=tmp_path)
    assert audit["stale_count"] >= 1


def test_subject_factor_adapters_graceful_degradation_and_readonly(tmp_path: Path):
    # Unbound primary degrades safely
    gw = SubjectFactorGateway(primary_adapter=UnavailableSubjectFactorAdapter())
    health = gw.health_report()
    assert health["primary_adapter"]["status"] == "UNAVAILABLE"

    # Read-only SQLite CodeGraph adapter
    db_path = tmp_path / "codegraph.db"
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE symbols (name TEXT, file_path TEXT)")
    conn.execute("INSERT INTO symbols VALUES ('PaymentGateway', 'src/payments.py')")
    conn.commit()
    conn.close()

    cg_adapter = CodeGraphReadOnlyAdapter(db_path)
    assert cg_adapter.health_check().status == "HEALTHY"
    items = cg_adapter.retrieve_context("Payment", namespace="PRODUCT:demo")
    assert len(items) == 1 and items[0].subject == "PaymentGateway"

    # Read-only Graphify adapter
    gdir = tmp_path / "graphify-out"
    gdir.mkdir()
    (gdir / ".graphify_detect.json").write_text('{"files": 42}', encoding="utf-8")
    gf_adapter = GraphifyReadOnlyAdapter(gdir)
    assert gf_adapter.health_check().status == "HEALTHY"
    gw2 = SubjectFactorGateway(primary_adapter=UnavailableSubjectFactorAdapter(), fallback_adapters=[cg_adapter, gf_adapter])
    ctx = gw2.retrieve_context("Payment", namespace="PRODUCT:demo")
    assert len(ctx["items"]) >= 1
    assert ctx["primary_status"] == "UNAVAILABLE"


def test_context_pipeline_resources_and_prompt_composer(tmp_path: Path):
    kg = KnowledgeGraph(storage_path=tmp_path / "kg.json")
    kg.upsert_entity("PROJECT", "DemoApp", "PRODUCT:demo", "A demo REST API", "README.md", "intake")
    kg.upsert_entity("API", "Orders API", "PRODUCT:demo", "Order lifecycle endpoints", "src/orders.py", "discovery")

    sample_file = tmp_path / "src_orders.py"
    sample_file.write_text("def create_order():\n    return {'ok': True}\n", encoding="utf-8")

    pipeline = ContextAssemblyPipeline(knowledge_graph=kg)
    brief = pipeline.assemble(
        request="Fix bug in Orders API validation",
        product_id="demo",
        project_root=tmp_path,
        candidate_files=[str(sample_file)],
        token_budget=1500,
    )
    assert brief.max_tier_loaded >= 3
    assert brief.estimated_tokens_after <= 1500
    assert "TIER_0" in brief.tiers

    # Resource registry prioritizes OFFICIAL
    res_reg = ResourceRegistry()
    results = res_reg.search("postgresql")
    assert results and results[0]["trust_level"] == "OFFICIAL"

    # Prompt composer validates 9 sections & conflict detection
    composer = PromptComposer()
    assert len(composer.list_templates()) == 10
    composed = composer.compose_task_prompt(
        objective="Implement order validator",
        context=brief.assembled_prompt_context,
        scope="src/orders.py",
        constraints=["Preserve v1 API"],
        relevant_files=["src/orders.py"],
        expected_deliverables=["Updated validator + unit tests"],
        execution_steps=["Write failing test", "Implement fix", "Run pytest"],
        verification_requirements=["pytest tests/"],
        completion_criteria=["All tests pass"],
    )
    assert composed.missing_sections == []
    assert composed.conflicts_detected == []
    assert composed.within_budget is True

    # Conflict detector catches contradictory instructions
    bad = composer.detect_conflicts("Read-only exploration; overwrite and force-push all branches.")
    assert len(bad) >= 1


def test_agent_orchestrator_write_isolation_and_harness_and_loops(tmp_path: Path):
    orch = AgentOrchestrator()
    assert len(orch.list_roles()) == 13

    # Overlapping write paths raise WriteConflictError
    with pytest.raises(WriteConflictError):
        orch.plan_orchestration(
            "Parallel implementation",
            custom_tracks=[
                {"role_id": "backend-engineer", "task_title": "A", "write_paths": ["core/shared.py"]},
                {"role_id": "database-engineer", "task_title": "B", "write_paths": ["core/*"]},
            ],
        )

    # Disjoint write paths succeed
    plan = orch.plan_orchestration(
        "Parallel implementation",
        custom_tracks=[
            {"role_id": "backend-engineer", "task_title": "API", "write_paths": ["backend/*"]},
            {"role_id": "frontend-engineer", "task_title": "UI", "write_paths": ["frontend/*"]},
            {"role_id": "code-reviewer", "task_title": "Review", "write_paths": []},
        ],
    )
    assert plan["write_isolation"]["isolated"] is True

    # Execution Harness: blocks destructive command, path traversal, secrets, and unapproved CRITICAL ops
    harness = ExecutionHarness(workspace_root=tmp_path, audit_log_path=tmp_path / "audit.jsonl")
    assert harness.pre_execute_check("Delete everything", command="rm -rf /").allowed is False
    assert harness.pre_execute_check("Escape workspace", target_files=["../etc/passwd"]).allowed is False
    assert harness.pre_execute_check("Write secret", payload_text="API_KEY='supersecret12345'").allowed is False

    crit_blocked = harness.pre_execute_check("Production deploy release", explicit_risk="CRITICAL")
    assert crit_blocked.allowed is False and crit_blocked.requires_human_approval is True

    crit_approved = harness.pre_execute_check(
        "Production deploy release",
        explicit_risk="CRITICAL",
        approval=ApprovalRecord(approved_by="lead-engineer", reason="Release signed off", scope="v1.0"),
    )
    assert crit_approved.allowed is True

    # Bounded Loop Controller: recovers from transient test failure and enforces acceptance criteria
    ctrl = LoopController(LoopPolicy(max_retries=2, max_iterations=15, timeout_seconds=10.0))
    attempts = {"test": 0}

    def test_step(st):
        attempts["test"] += 1
        if attempts["test"] == 1:
            return {"ok": False, "error": "pytest assertion failed"}
        return {"ok": True, "tests_green": True}

    res = ctrl.run_controlled_loop(
        loop_id="loop-1",
        step_handlers={"UNDERSTAND": lambda s: {"ok": True}, "EXECUTE": lambda s: {"ok": True}, "TEST": test_step},
        recovery_handler=lambda stage, fcls, retry, s: {"correction": f"fixed {fcls}"},
        acceptance_evaluator=lambda s: [AcceptanceCriterion("tests_green", bool(s.get("tests_green")), "pytest passed")],
    )
    assert res.status == "COMPLETED"
    assert res.retries_used == 1

    # Fails cleanly if acceptance criteria fail despite handler returning ok=True
    res_blocked = ctrl.run_controlled_loop(
        loop_id="loop-2",
        step_handlers={"EXECUTE": lambda s: {"ok": True}},
        acceptance_evaluator=lambda s: [AcceptanceCriterion("verified", False, "missing proof")],
    )
    assert res_blocked.status == "BLOCKED"

    # Security failure escalates immediately without retrying
    res_sec = ctrl.run_controlled_loop(
        loop_id="loop-sec",
        step_handlers={"EXECUTE": lambda s: {"ok": False, "error": "secret leak blocked"}},
        acceptance_evaluator=lambda s: [],
    )
    assert res_sec.status == "ESCALATED"
    assert res_sec.retries_used == 0
