"""
Software Factory — Bounded Engineering & Failure-Recovery Loop Controller.

Primary Engineering Loop:
  UNDERSTAND -> INVESTIGATE -> PLAN -> EXECUTE -> TEST -> REVIEW ->
  VERIFY -> DOCUMENT -> UPDATE_MEMORY -> COMPLETE

Failure Recovery Loop:
  DETECT -> CLASSIFY -> IDENTIFY_ROOT_CAUSE -> DEVELOP_CORRECTION ->
  APPLY_CORRECTION -> RETEST -> VERIFY

Enforces hard ceilings on retries, iterations, and wall-clock timeouts, and requires
explicit measurable acceptance criteria before marking any loop COMPLETE.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field, asdict
from typing import Any, Callable, Dict, List, Optional

PRIMARY_STAGES = [
    "UNDERSTAND",
    "INVESTIGATE",
    "PLAN",
    "EXECUTE",
    "TEST",
    "REVIEW",
    "VERIFY",
    "DOCUMENT",
    "UPDATE_MEMORY",
    "COMPLETE",
]

RECOVERY_STAGES = [
    "DETECT",
    "CLASSIFY",
    "IDENTIFY_ROOT_CAUSE",
    "DEVELOP_CORRECTION",
    "APPLY_CORRECTION",
    "RETEST",
    "VERIFY",
]

FAILURE_CLASSES = {
    "SYNTAX",
    "TEST_FAILURE",
    "CONTRACT_DRIFT",
    "SECURITY",
    "INFRASTRUCTURE",
    "TIMEOUT",
    "PERMISSION",
    "UNKNOWN",
}


@dataclass
class LoopPolicy:
    max_retries: int = 3
    max_iterations: int = 12
    timeout_seconds: float = 300.0
    require_acceptance_criteria: bool = True
    escalate_on_security_failure: bool = True


@dataclass
class AcceptanceCriterion:
    name: str
    passed: bool
    evidence: str


@dataclass
class LoopExecutionResult:
    loop_id: str
    status: str  # COMPLETED, ESCALATED, TIMED_OUT, FAILED_MAX_RETRIES, BLOCKED
    current_stage: str
    iterations_used: int
    retries_used: int
    elapsed_seconds: float
    acceptance_criteria: List[Dict[str, Any]]
    stage_history: List[Dict[str, Any]]
    recovery_history: List[Dict[str, Any]]
    escalation_reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class LoopController:
    """Executes bounded engineering loops with deterministic stop and recovery policies."""

    def __init__(self, policy: Optional[LoopPolicy] = None):
        self.policy = policy or LoopPolicy()

    @staticmethod
    def classify_failure(error_message: str) -> str:
        msg = (error_message or "").lower()
        if any(k in msg for k in ("syntaxerror", "indentationerror", "parse error", "yaml")):
            return "SYNTAX"
        if any(k in msg for k in ("assert", "pytest", "failed", "regression")):
            return "TEST_FAILURE"
        if any(k in msg for k in ("schema", "contract", "openapi", "drift")):
            return "CONTRACT_DRIFT"
        if any(k in msg for k in ("secret", "security", "permission denied", "unauthorized", "blocked")):
            return "SECURITY"
        if any(k in msg for k in ("timeout", "timed out")):
            return "TIMEOUT"
        if any(k in msg for k in ("connection refused", "docker", "database", "network")):
            return "INFRASTRUCTURE"
        return "UNKNOWN"

    def run_controlled_loop(
        self,
        loop_id: str,
        step_handlers: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]],
        acceptance_evaluator: Callable[[Dict[str, Any]], List[AcceptanceCriterion]],
        recovery_handler: Optional[Callable[[str, str, int, Dict[str, Any]], Dict[str, Any]]] = None,
        initial_state: Optional[Dict[str, Any]] = None,
    ) -> LoopExecutionResult:
        """
        Runs the primary 10-stage engineering loop with bounded retries and recovery.
        A tool/handler returning `ok=True` is NOT sufficient for completion unless
        `acceptance_evaluator` verifies every acceptance criterion passes.
        """
        start = time.monotonic()
        state: Dict[str, Any] = dict(initial_state or {})
        stage_history: List[Dict[str, Any]] = []
        recovery_history: List[Dict[str, Any]] = []
        iterations = 0
        retries = 0
        current_stage = PRIMARY_STAGES[0]

        for stage in PRIMARY_STAGES:
            current_stage = stage
            if stage == "COMPLETE":
                break

            elapsed = time.monotonic() - start
            if elapsed > self.policy.timeout_seconds:
                return LoopExecutionResult(
                    loop_id=loop_id,
                    status="TIMED_OUT",
                    current_stage=stage,
                    iterations_used=iterations,
                    retries_used=retries,
                    elapsed_seconds=round(elapsed, 3),
                    acceptance_criteria=[],
                    stage_history=stage_history,
                    recovery_history=recovery_history,
                    escalation_reason=f"Exceeded timeout ceiling ({self.policy.timeout_seconds}s) at stage {stage}.",
                )

            handler = step_handlers.get(stage)
            if handler is None:
                stage_history.append({"stage": stage, "status": "SKIPPED_NO_HANDLER", "timestamp": time.time()})
                continue

            stage_done = False
            while not stage_done:
                iterations += 1
                if iterations > self.policy.max_iterations:
                    return LoopExecutionResult(
                        loop_id=loop_id,
                        status="ESCALATED",
                        current_stage=stage,
                        iterations_used=iterations - 1,
                        retries_used=retries,
                        elapsed_seconds=round(time.monotonic() - start, 3),
                        acceptance_criteria=[],
                        stage_history=stage_history,
                        recovery_history=recovery_history,
                        escalation_reason=f"Exceeded max_iterations ({self.policy.max_iterations}) at stage {stage}.",
                    )

                try:
                    out = handler(state) or {}
                    ok = bool(out.get("ok", True))
                    err_msg = str(out.get("error", "")) if not ok else ""
                except Exception as exc:
                    ok = False
                    out = {"ok": False, "error": str(exc)}
                    err_msg = str(exc)

                if ok:
                    state.update(out)
                    stage_history.append({"stage": stage, "status": "PASSED", "attempt": retries + 1, "timestamp": time.time()})
                    stage_done = True
                else:
                    failure_class = self.classify_failure(err_msg)
                    stage_history.append({
                        "stage": stage,
                        "status": "FAILED",
                        "failure_class": failure_class,
                        "error": err_msg,
                        "timestamp": time.time(),
                    })

                    if failure_class == "SECURITY" and self.policy.escalate_on_security_failure:
                        return LoopExecutionResult(
                            loop_id=loop_id,
                            status="ESCALATED",
                            current_stage=stage,
                            iterations_used=iterations,
                            retries_used=retries,
                            elapsed_seconds=round(time.monotonic() - start, 3),
                            acceptance_criteria=[],
                            stage_history=stage_history,
                            recovery_history=recovery_history,
                            escalation_reason=f"Security failure at {stage} requires immediate human escalation: {err_msg}",
                        )

                    if retries >= self.policy.max_retries:
                        return LoopExecutionResult(
                            loop_id=loop_id,
                            status="FAILED_MAX_RETRIES",
                            current_stage=stage,
                            iterations_used=iterations,
                            retries_used=retries,
                            elapsed_seconds=round(time.monotonic() - start, 3),
                            acceptance_criteria=[],
                            stage_history=stage_history,
                            recovery_history=recovery_history,
                            escalation_reason=f"Exhausted max_retries ({self.policy.max_retries}) at {stage}: {err_msg}",
                        )

                    retries += 1
                    rec_trace = {
                        "retry_number": retries,
                        "stage": stage,
                        "failure_class": failure_class,
                        "error": err_msg,
                        "recovery_stages": list(RECOVERY_STAGES),
                    }
                    if recovery_handler:
                        rec_out = recovery_handler(stage, failure_class, retries, state) or {}
                        state.update(rec_out)
                        rec_trace["correction_applied"] = rec_out.get("correction", "applied")
                    else:
                        rec_trace["correction_applied"] = "no_recovery_handler_configured"
                    recovery_history.append(rec_trace)

        # Final measurable acceptance gate
        criteria = acceptance_evaluator(state)
        criteria_dicts = [asdict(c) for c in criteria]
        if self.policy.require_acceptance_criteria and (not criteria or not all(c.passed for c in criteria)):
            failed_names = [c.name for c in criteria if not c.passed] or ["no_acceptance_criteria_defined"]
            return LoopExecutionResult(
                loop_id=loop_id,
                status="BLOCKED",
                current_stage="VERIFY",
                iterations_used=iterations,
                retries_used=retries,
                elapsed_seconds=round(time.monotonic() - start, 3),
                acceptance_criteria=criteria_dicts,
                stage_history=stage_history,
                recovery_history=recovery_history,
                escalation_reason=f"Acceptance criteria not met: {failed_names}",
            )

        return LoopExecutionResult(
            loop_id=loop_id,
            status="COMPLETED",
            current_stage="COMPLETE",
            iterations_used=iterations,
            retries_used=retries,
            elapsed_seconds=round(time.monotonic() - start, 3),
            acceptance_criteria=criteria_dicts,
            stage_history=stage_history,
            recovery_history=recovery_history,
        )
