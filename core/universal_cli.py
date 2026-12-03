"""
Software Factory — Universal Intelligence & Product Lifecycle CLI Command Handlers.

Provides clean, additive CLI subcommands integrated into `factory.py`:
  - classify      : Classify any task across 14 categories and 10 dimensions
  - route-model   : Route a task to an available model & effort tier from registry
  - kg            : Query or inspect the provenance-backed Knowledge Graph
  - context-pack  : Run the Tier 0–4 context assembly pipeline
  - intake        : Register or list universal software products
  - assess        : Run evidence-based 12-dimension / Stage 0–13 maturity assessment
  - lines         : List the 11 universal production lines & reusable product profiles
  - artifacts     : List or validate product artifact release traceability
  - harness       : Run pre-execution safety, risk, secret & approval checks
  - self-eval     : Execute real, non-fabricated factory evaluations & self-audit
"""
from __future__ import annotations

import json
from pathlib import Path

from core.artifact_manager import ArtifactManager
from core.context_pipeline import ContextAssemblyPipeline
from core.contribution_provenance import ContributionProvenanceEngine
from core.execution_harness import ExecutionHarness
from core.execution_isolation import RuntimeIsolationEngine
from core.extension_framework import ExtensionManager
from core.external_skill_manager import (
    ExternalSkillManager,
    SkillPolicyBlockedError,
    SkillSecurityError,
    SkillSourceError,
)
from core.intelligence_engine import ModelRoutingEngine, TaskClassifier
from core.runtime_permissions import PROFILE_REGISTRY
from core.knowledge_graph import KnowledgeGraph
from core.maturity_assessor import MaturityAssessor
from core.product_intake import ProductIntakeEngine
from core.production_lines import ProductionLineRegistry
from core.real_evaluator import RealFactoryEvaluator


def register_universal_subcommands(subparsers) -> None:
    p_cls = subparsers.add_parser("classify", help="Classify an engineering task across 14 categories")
    p_cls.add_argument("request", help="Task description to classify")
    p_cls.set_defaults(func=cmd_classify)

    p_rm = subparsers.add_parser("route-model", help="Select model & reasoning effort from configurable registry")
    p_rm.add_argument("request", help="Task description to route")
    p_rm.add_argument("--conserve-quota", action="store_true", help="Prefer economical models for non-critical work")
    p_rm.add_argument("--provider", help="Preferred provider (gemini or anthropic)")
    p_rm.set_defaults(func=cmd_route_model)

    p_kg = subparsers.add_parser("kg", help="Inspect or query the multi-product Knowledge Graph")
    p_kg.add_argument("action", nargs="?", default="stats", choices=["stats", "search", "audit"])
    p_kg.add_argument("--query", default="", help="Search query")
    p_kg.add_argument("--product", dest="product_id", help="Product namespace ID")
    p_kg.set_defaults(func=cmd_kg)

    p_cp = subparsers.add_parser("context-pack", help="Assemble tiered context brief (Tiers 0–4)")
    p_cp.add_argument("request", help="Task request")
    p_cp.add_argument("--product", dest="product_id", help="Product ID")
    p_cp.add_argument("--budget", type=int, default=2000, help="Heuristic token budget")
    p_cp.set_defaults(func=cmd_context_pack)

    p_in = subparsers.add_parser("intake", help="Register or list universal software products")
    p_in.add_argument("action", nargs="?", default="list", choices=["list", "register"])
    p_in.add_argument("--name", help="Product name")
    p_in.add_argument("--desc", default="", help="Product description")
    p_in.add_argument("--category", default="saas-platform", help="Product category")
    p_in.add_argument("--owner", default="engineering", help="Product owner")
    p_in.add_argument("--mode", default="BROWNFIELD", help="Intake mode (GREENFIELD..INTEGRATION)")
    p_in.add_argument("--path", default=".", help="Repository path")
    p_in.set_defaults(func=cmd_intake)

    p_as = subparsers.add_parser("assess", help="Run evidence-based 12-dimension / Stage 0–13 maturity assessment")
    p_as.add_argument("path", nargs="?", default=".", help="Path to repository to assess")
    p_as.add_argument("--claimed-stage", help="Optional claimed stage to verify against evidence")
    p_as.set_defaults(func=cmd_assess)

    p_ln = subparsers.add_parser("lines", help="Inspect the 11 universal production lines & product profiles")
    p_ln.add_argument("action", nargs="?", default="list", choices=["list", "profiles"])
    p_ln.set_defaults(func=cmd_lines)

    p_art = subparsers.add_parser("artifacts", help="List product artifacts or validate release traceability")
    p_art.add_argument("action", nargs="?", default="list", choices=["list", "trace"])
    p_art.add_argument("--product", dest="product_id", required=True, help="Product ID")
    p_art.add_argument("--release-id", help="Release artifact ID for traceability validation")
    p_art.set_defaults(func=cmd_artifacts)

    p_har = subparsers.add_parser("harness", help="Run pre-execution safety, risk, secret & approval checks")
    p_har.add_argument("--action-desc", required=True, help="Action description")
    p_har.add_argument("--command", help="Optional shell command to validate")
    p_har.set_defaults(func=cmd_harness)

    p_se = subparsers.add_parser("self-eval", help="Run real executable factory benchmarks & self-engineering audit")
    p_se.set_defaults(func=cmd_self_eval)

    p_prov = subparsers.add_parser("provenance", help="Inspect, validate, or audit contribution provenance records")
    p_prov.add_argument("action", nargs="?", default="audit", choices=["audit", "validate-dco", "history"])
    p_prov.add_argument("--message", default="", help="Commit message for DCO validation")
    p_prov.add_argument("--namespace", help="Optional namespace filter")
    p_prov.set_defaults(func=cmd_provenance)

    p_ext = subparsers.add_parser("extensions", help="Discover, validate, or list production-line extensions")
    p_ext.add_argument("action", nargs="?", default="list", choices=["list", "discover"])
    p_ext.add_argument("--dir", dest="search_dir", default="examples/extensions", help="Directory to scan for extension.yaml")
    p_ext.set_defaults(func=cmd_extensions)

    p_iso = subparsers.add_parser("isolation", help="Probe host OS isolation capabilities and runtime permission profiles")
    p_iso.add_argument("action", nargs="?", default="probe", choices=["probe", "profiles"])
    p_iso.set_defaults(func=cmd_isolation)


def cmd_classify(args) -> int:
    res = TaskClassifier().classify(args.request)
    print(json.dumps(res.to_dict(), indent=2))
    return 0


def cmd_route_model(args) -> int:
    cls = TaskClassifier().classify(args.request)
    decision = ModelRoutingEngine().route(
        cls,
        prefer_provider=args.provider,
        conserve_quota=args.conserve_quota,
    )
    print(json.dumps(decision.to_dict(), indent=2))
    return 0


def cmd_kg(args) -> int:
    kg = KnowledgeGraph()
    if args.action == "stats":
        print(json.dumps(kg.stats(product_id=args.product_id), indent=2))
    elif args.action == "search":
        print(json.dumps(kg.search(args.query, product_id=args.product_id), indent=2))
    elif args.action == "audit":
        print(json.dumps(kg.detect_stale_and_conflicts(), indent=2))
    return 0


def cmd_context_pack(args) -> int:
    brief = ContextAssemblyPipeline().assemble(
        request=args.request,
        product_id=args.product_id,
        token_budget=args.budget,
    )
    print(json.dumps(brief.to_dict(), indent=2))
    return 0


def cmd_intake(args) -> int:
    eng = ProductIntakeEngine()
    if args.action == "list":
        print(json.dumps(eng.list_products(), indent=2))
        return 0
    if not args.name:
        print("Error: --name is required for intake register")
        return 1
    reg = eng.register_product(
        product_name=args.name,
        description=args.desc or f"{args.name} software product",
        category=args.category,
        owner=args.owner,
        intake_mode=args.mode,
        repository_path=str(Path(args.path).resolve()),
    )
    print(json.dumps(reg.to_dict(), indent=2))
    return 0


def cmd_assess(args) -> int:
    res = MaturityAssessor().assess(args.path, claimed_stage=args.claimed_stage)
    print(json.dumps(res.to_dict(), indent=2))
    return 0


def cmd_lines(args) -> int:
    reg = ProductionLineRegistry()
    if args.action == "profiles":
        print(json.dumps(reg.list_profiles(), indent=2))
    else:
        print(json.dumps(reg.list_production_lines(), indent=2))
    return 0


def cmd_artifacts(args) -> int:
    mgr = ArtifactManager()
    if args.action == "trace":
        if not args.release_id:
            print("Error: --release-id is required for trace")
            return 1
        print(json.dumps(mgr.validate_release_traceability(args.product_id, args.release_id), indent=2))
    else:
        print(json.dumps(mgr.list_by_product(args.product_id), indent=2))
    return 0


def cmd_harness(args) -> int:
    res = ExecutionHarness().pre_execute_check(
        action_description=args.action_desc,
        command=args.command,
        record_audit=False,
    )
    print(json.dumps(res.to_dict(), indent=2))
    return 0 if res.allowed else 2


def cmd_self_eval(args) -> int:
    report = RealFactoryEvaluator().run_all()
    print(json.dumps(report, indent=2))
    return 0


def cmd_provenance(args) -> int:
    eng = ContributionProvenanceEngine()
    if args.action == "validate-dco":
        res = eng.validate_dco_signoff(args.message)
        print(json.dumps(res, indent=2))
        return 0 if res["signed_off"] else 1
    if args.action == "history":
        hist_path = Path(__file__).resolve().parent.parent / "provenance" / "historical_contributions.json"
        if not hist_path.exists():
            print(json.dumps({"error": "historical_contributions.json not found"}, indent=2))
            return 1
        print(hist_path.read_text(encoding="utf-8"))
        return 0
    print(json.dumps(eng.export_audit_summary(namespace=args.namespace), indent=2))
    return 0


def cmd_extensions(args) -> int:
    mgr = ExtensionManager()
    if args.action == "discover":
        found = mgr.discover_extensions(Path(args.search_dir))
        print(json.dumps(found, indent=2))
        return 0 if all(item["valid"] for item in found) else 1
    print(json.dumps(mgr.list_registered(), indent=2))
    return 0


def cmd_isolation(args) -> int:
    if args.action == "profiles":
        print(json.dumps({k: v.to_dict() for k, v in PROFILE_REGISTRY.items()}, indent=2))
        return 0
    print(json.dumps(RuntimeIsolationEngine.probe_host_capabilities(), indent=2))
    return 0


def handle_external_skills_cli(args) -> int:
    """Handles project-scoped External Skill Manager CLI operations."""
    product_root = Path(args.product_root or ".").resolve()
    mgr = ExternalSkillManager(product_root=product_root, product_id=args.product_id)
    action = args.action
    target = args.query_or_id or ""

    try:
        if action == "search":
            print(json.dumps(mgr.search(target), indent=2))
            return 0
        if action == "inspect":
            if not target:
                print(json.dumps({"error": "Source URI or registry skill_id is required for inspect"}, indent=2))
                return 1
            res = mgr.inspect_skill(target, source_type=args.source_type, pinned_revision=args.revision)
            print(json.dumps(res, indent=2))
            return 0
        if action in ("add", "install"):
            if not target:
                print(json.dumps({"error": "Source URI or registry skill_id is required for add/install"}, indent=2))
                return 1
            res = mgr.install_skill(
                source_uri=target,
                source_type=args.source_type,
                skill_id=args.skill_id,
                pinned_revision=args.revision,
                owner_approval=args.owner_approval,
            )
            print(json.dumps(res, indent=2))
            return 0
        if action == "list":
            print(json.dumps(mgr.list_installed(), indent=2))
            return 0
        if action == "update":
            res = mgr.update_skill(target, new_revision=args.revision, owner_approval=args.owner_approval)
            print(json.dumps(res, indent=2))
            return 0
        if action == "rollback":
            res = mgr.rollback_skill(target)
            print(json.dumps(res, indent=2))
            return 0
        if action == "remove":
            res = mgr.remove_skill(target)
            print(json.dumps(res, indent=2))
            return 0
        if action == "verify":
            res = mgr.verify_installed(skill_id=target or None, check_source=args.check_source)
            print(json.dumps(res, indent=2))
            return 0 if res["all_valid"] else 1
        if action == "audit":
            res = mgr.audit_workspace()
            print(json.dumps(res, indent=2))
            return 0 if res["integrity_all_valid"] else 1
        if action == "enable":
            print(json.dumps(mgr.set_enabled(target, True), indent=2))
            return 0
        if action == "disable":
            print(json.dumps(mgr.set_enabled(target, False), indent=2))
            return 0
        if action == "authorize":
            res = mgr.authorize_execution(target, approved_by=args.approved_by or "", reason=args.reason or "CLI authorization")
            print(json.dumps(res, indent=2))
            return 0
    except (SkillPolicyBlockedError, SkillSecurityError, SkillSourceError, KeyError, ValueError) as exc:
        print(json.dumps({"error": str(exc), "error_type": type(exc).__name__}, indent=2))
        return 2
    return 0
