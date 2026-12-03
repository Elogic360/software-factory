# SPDX-License-Identifier: Apache-2.0
"""
Software Factory — Unified Secured Engineering Pipeline.

Connects the OS-level RuntimeIsolationEngine and ExternalSkillManager coherently with
the full Software Factory architecture without bypassing any orchestration or governance layer:

  TaskClassifier -> ModelRoutingEngine -> ContextAssemblyPipeline -> PromptComposer ->
  AgentOrchestrator -> ExecutionHarness -> ExternalSkillManager -> RuntimeIsolationEngine ->
  LoopController -> ArtifactManager + ContributionProvenanceEngine + KnowledgeGraph
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.agent_orchestrator import AgentOrchestrator
from core.artifact_manager import ArtifactManager
from core.context_pipeline import ContextAssemblyPipeline
from core.contribution_provenance import ContributionProvenanceEngine, ContributionProvenanceRecord
from core.execution_harness import ApprovalRecord, ExecutionHarness
from core.execution_isolation import RuntimeIsolationEngine
from core.external_skill_manager import ExternalSkillManager
from core.intelligence_engine import ModelRoutingEngine, TaskClassifier
from core.knowledge_graph import KnowledgeGraph
from core.loop_controller import AcceptanceCriterion, LoopController, LoopPolicy
from core.prompt_engine import PromptComposer


class SecuredEngineeringPipeline:
    """Coherent end-to-end orchestration integrating runtime OS isolation and provenance."""

    def __init__(
        self,
        product_root: Path | str,
        product_id: str,
        state_dir: Optional[Path] = None,
    ):
        self.product_root = Path(product_root).resolve()
        self.product_id = product_id
        self.state_dir = Path(state_dir or (self.product_root / ".software-factory" / "pipeline-state"))
        self.state_dir.mkdir(parents=True, exist_ok=True)

        self.classifier = TaskClassifier()
        self.router = ModelRoutingEngine()
        self.kg = KnowledgeGraph(storage_path=self.state_dir / "knowledge_graph.json")
        self.context_pipeline = ContextAssemblyPipeline(knowledge_graph=self.kg, classifier=self.classifier)
        self.prompt_composer = PromptComposer()
        self.orchestrator = AgentOrchestrator(classifier=self.classifier, router=self.router)
        self.harness = ExecutionHarness(
            workspace_root=self.product_root,
            audit_log_path=self.state_dir / "harness_audit.jsonl",
        )
        self.skill_manager = ExternalSkillManager(product_root=self.product_root, product_id=product_id)
        self.isolation = RuntimeIsolationEngine(audit_log_path=self.state_dir / "runtime_isolation_audit.jsonl")
        self.artifacts = ArtifactManager(storage_path=self.state_dir / "artifacts_ledger.json")
        self.provenance = ContributionProvenanceEngine(ledger_path=self.state_dir / "provenance_events.jsonl")

    def execute_secured_task(
        self,
        task_id: str,
        request: str,
        command: str,
        profile_id: str = "READ_ONLY",
        required_skill_id: Optional[str] = None,
        author_identity: str = "developer <dev@example.org>",
        reviewer_identities: Optional[List[str]] = None,
        human_approval: Optional[ApprovalRecord] = None,
        max_retries: int = 1,
        timeout_seconds: float = 10.0,
        recovery_command: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Runs a complete, auditable, OS-isolated engineering task through every core layer:
          1. Classify task & select quota-aware model
          2. Assemble tiered context & compose validated 9-section prompt
          3. Plan agent orchestration & enforce ExecutionHarness pre-checks
          4. Verify required external skill authorization (if specified)
          5. Execute inside OS RuntimeIsolationEngine within bounded LoopController
          6. Record traceable ArtifactManager + ContributionProvenance + KnowledgeGraph nodes
        """
        # 1. Classify & Route
        cls = self.classifier.classify(request)
        routing = self.router.route(cls)

        # 2. Tiered Context & Modular Prompt
        brief = self.context_pipeline.assemble(
            request=request,
            product_id=self.product_id,
            project_root=self.product_root,
        )
        composed = self.prompt_composer.compose_task_prompt(
            objective=request,
            context=brief.assembled_prompt_context,
            scope=str(self.product_root.name),
            constraints=[f"RuntimeProfile={profile_id}", "OS-level isolation enforced"],
            relevant_files=brief.relevant_files,
            expected_deliverables=[f"Verified execution output for {task_id}"],
            execution_steps=["Pre-check harness", "Execute inside OS sandbox", "Verify output", "Record provenance"],
            verification_requirements=cls.verification_requirements,
            completion_criteria=["Exit code 0 inside isolated sandbox", "Artifacts and provenance recorded"],
        )

        # 3. Orchestration Plan & Harness Pre-Check
        orch_plan = self.orchestrator.plan_orchestration(request, enforce_isolation=False)
        pre = self.harness.pre_execute_check(
            action_description=request,
            command=command,
            approval=human_approval,
        )
        if not pre.allowed:
            return {
                "task_id": task_id,
                "status": "BLOCKED_BY_HARNESS",
                "classification": cls.to_dict(),
                "routing": routing.to_dict(),
                "harness_check": pre.to_dict(),
            }

        # 4. Bounded Loop Execution inside real OS Isolation Boundary
        active_cmd = {"cmd": command}
        iso_results: List[Dict[str, Any]] = []

        def _run_step(st: Dict[str, Any]) -> Dict[str, Any]:
            if required_skill_id:
                res = self.skill_manager.execute_skill_check(
                    required_skill_id,
                    active_cmd["cmd"],
                    timeout_seconds=timeout_seconds,
                    profile_id=profile_id,
                    human_approval_by=(human_approval.approved_by if human_approval else None),
                )
                iso_results.append(res)
                return {"ok": bool(res["passed"]), "error": res.get("stderr", "") or "skill check failed", "last_exec": res}

            res_obj = self.isolation.execute_isolated(
                command=active_cmd["cmd"],
                workspace_root=self.product_root,
                profile_id=profile_id,
                timeout_seconds=timeout_seconds,
                human_approval_by=(human_approval.approved_by if human_approval else None),
            )
            res = res_obj.to_dict()
            iso_results.append(res)
            if not res_obj.allowed:
                return {"ok": False, "error": f"security blocked: {res_obj.refusal_reason}", "last_exec": res}
            return {"ok": bool(res_obj.passed), "error": res_obj.stderr or "non-zero exit", "last_exec": res}

        def _recover(stage: str, failure_class: str, retry_num: int, st: Dict[str, Any]) -> Dict[str, Any]:
            if recovery_command:
                active_cmd["cmd"] = recovery_command
                return {"correction": f"Switched to recovery command on retry {retry_num}"}
            return {"correction": "No recovery command configured"}

        ctrl = LoopController(LoopPolicy(max_retries=max_retries, max_iterations=10, timeout_seconds=max(timeout_seconds * 3, 15.0)))
        loop_res = ctrl.run_controlled_loop(
            loop_id=task_id,
            step_handlers={
                "UNDERSTAND": lambda s: {"ok": True},
                "PLAN": lambda s: {"ok": True},
                "EXECUTE": _run_step,
            },
            recovery_handler=_recover,
            acceptance_evaluator=lambda s: [
                AcceptanceCriterion(
                    name="isolated_execution_passed",
                    passed=bool(s.get("last_exec", {}).get("passed", False)),
                    evidence=f"backend={s.get('last_exec', {}).get('backend_used', 'unknown')}, rc={s.get('last_exec', {}).get('returncode')}",
                )
            ],
        )

        # 5. Record Traceable Artifacts, Provenance & Isolated KnowledgeGraph Node
        req_id = f"REQ-{task_id}"
        impl_id = f"IMPL-{task_id}"
        ver_id = f"VER-{task_id}"
        self.artifacts.register_or_update(
            req_id, self.product_id, "product-discovery", "REQUIREMENT", request[:80], "pipeline", author_identity,
            status="VERIFIED", verification_status="VERIFIED",
        )
        self.artifacts.register_or_update(
            impl_id, self.product_id, "backend-engineering", "IMPLEMENTATION", f"Execution {task_id}",
            str(self.product_root.name), author_identity, dependencies=[req_id],
            status="VERIFIED" if loop_res.status == "COMPLETED" else "DRAFT",
            verification_status="VERIFIED" if loop_res.status == "COMPLETED" else "FAILED",
        )
        self.artifacts.register_or_update(
            ver_id, self.product_id, "testing-qa", "VERIFICATION", f"Isolated Verification {task_id}",
            str(self.state_dir / "runtime_isolation_audit.jsonl"), author_identity, dependencies=[impl_id],
            status="VERIFIED" if loop_res.status == "COMPLETED" else "DRAFT",
            verification_status="VERIFIED" if loop_res.status == "COMPLETED" else "FAILED",
        )

        prov_rec = ContributionProvenanceRecord(
            contribution_id=f"PROV-{task_id}",
            repository_id=self.product_id,
            commit_sha="working-tree",
            author_identity=author_identity,
            reviewer_identities=list(reviewer_identities or []),
            production_line=orch_plan["assignments"][0]["role_id"] if orch_plan["assignments"] else "core",
            feature_id=task_id,
            artifact_ids=[req_id, impl_id, ver_id],
            origin_classification="AI_ASSISTED_HUMAN",
            ai_assistance_used=True,
            ai_provider=routing.provider,
            model_identifier=routing.selected_model_id,
            model_version="registry-configured",
            ai_roles=["tested"],
            responsible_human=author_identity,
            human_review_status="APPROVED" if reviewer_identities else "PENDING",
            test_results={"loop_status": loop_res.status, "retries_used": loop_res.retries_used},
            security_scan_results={"profile_id": profile_id, "isolated": True},
            risk_tier=cls.risk,
            dco_signed_off=True,
            namespace=f"PRODUCT:{self.product_id}",
        )
        self.provenance.record_event(prov_rec)
        kg_sync = self.provenance.sync_to_knowledge_graph(prov_rec, self.kg)

        return {
            "task_id": task_id,
            "status": loop_res.status,
            "classification": cls.to_dict(),
            "routing": routing.to_dict(),
            "prompt_tokens_est": composed.estimated_tokens,
            "orchestration_mode": orch_plan["execution_mode"],
            "isolation_runs": iso_results,
            "loop_result": loop_res.to_dict(),
            "artifact_ids": [req_id, impl_id, ver_id],
            "provenance_id": prov_rec.contribution_id,
            "knowledge_graph_sync": kg_sync,
        }
