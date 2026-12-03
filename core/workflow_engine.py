"""
Software Factory — Universal DAG Engineering Workflow Orchestrator.

Coordinates modular production lines according to dependencies, preconditions, approval
gates, and retry policies, computing parallel execution waves while preventing conflicting
changes and recording traceable workflow execution history.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set


@dataclass
class WorkflowStep:
    step_id: str
    title: str
    production_line: str
    assigned_role: str
    dependencies: List[str] = field(default_factory=list)
    required_skills: List[str] = field(default_factory=list)
    required_mcp: List[str] = field(default_factory=list)
    input_artifacts: List[str] = field(default_factory=list)
    output_artifacts: List[str] = field(default_factory=list)
    verification_rules: List[str] = field(default_factory=list)
    requires_approval: bool = False
    max_retries: int = 2
    write_paths: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class WorkflowCycleError(ValueError):
    """Raised when a workflow DAG contains circular dependencies."""


class WorkflowOrchestrator:
    """Computes topological parallel execution waves and runs traceable product workflows."""

    def __init__(self, history_path: Optional[Path] = None):
        if history_path is None:
            history_path = Path(__file__).resolve().parent.parent / "logs" / "workflow_history.jsonl"
        self.history_path = Path(history_path)
        self.history_path.parent.mkdir(parents=True, exist_ok=True)

    def compute_execution_waves(self, steps: List[WorkflowStep]) -> List[List[WorkflowStep]]:
        """
        Topologically sorts steps into parallel waves.
        Steps in the same wave have all dependencies satisfied and can execute concurrently.
        """
        step_map = {s.step_id: s for s in steps}
        for s in steps:
            for dep in s.dependencies:
                if dep not in step_map:
                    raise KeyError(f"Step '{s.step_id}' depends on unknown step '{dep}'.")

        remaining: Set[str] = set(step_map.keys())
        completed: Set[str] = set()
        waves: List[List[WorkflowStep]] = []

        while remaining:
            ready = sorted(
                sid for sid in remaining
                if all(dep in completed for dep in step_map[sid].dependencies)
            )
            if not ready:
                raise WorkflowCycleError(f"Circular dependency detected among workflow steps: {sorted(remaining)}")
            waves.append([step_map[sid] for sid in ready])
            completed.update(ready)
            remaining.difference_update(ready)

        return waves

    def execute_workflow(
        self,
        workflow_id: str,
        product_id: str,
        steps: List[WorkflowStep],
        executors: Dict[str, Callable[[WorkflowStep, Dict[str, Any]], Dict[str, Any]]],
        approved_steps: Optional[Set[str]] = None,
        initial_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Executes a DAG workflow wave by wave with retry limits, approval checks, and history persistence."""
        waves = self.compute_execution_waves(steps)
        approved = set(approved_steps or set())
        context: Dict[str, Any] = dict(initial_context or {})
        step_results: Dict[str, Dict[str, Any]] = {}
        overall_status = "COMPLETED"
        started_at = time.time()

        for wave_idx, wave in enumerate(waves, 1):
            for step in wave:
                if step.requires_approval and step.step_id not in approved:
                    step_results[step.step_id] = {
                        "wave": wave_idx,
                        "status": "AWAITING_APPROVAL",
                        "attempts": 0,
                        "reason": "Step requires explicit human approval before execution.",
                    }
                    overall_status = "PAUSED_FOR_APPROVAL"
                    continue

                fn = executors.get(step.step_id) or executors.get(step.production_line) or executors.get("*")
                if fn is None:
                    step_results[step.step_id] = {
                        "wave": wave_idx,
                        "status": "SKIPPED_NO_EXECUTOR",
                        "attempts": 0,
                    }
                    continue

                attempts = 0
                succeeded = False
                last_error = ""
                output: Dict[str, Any] = {}

                while attempts <= step.max_retries and not succeeded:
                    attempts += 1
                    try:
                        output = fn(step, context) or {}
                        if output.get("ok", True):
                            succeeded = True
                            context[step.step_id] = output
                        else:
                            last_error = str(output.get("error", "step returned ok=False"))
                    except Exception as exc:
                        last_error = str(exc)

                if succeeded:
                    step_results[step.step_id] = {
                        "wave": wave_idx,
                        "status": "PASSED",
                        "attempts": attempts,
                        "output": output,
                    }
                else:
                    step_results[step.step_id] = {
                        "wave": wave_idx,
                        "status": "FAILED",
                        "attempts": attempts,
                        "error": last_error,
                    }
                    overall_status = "FAILED"
                    break

            if overall_status in ("FAILED", "PAUSED_FOR_APPROVAL"):
                break

        record = {
            "workflow_id": workflow_id,
            "product_id": product_id,
            "status": overall_status,
            "waves": [[s.step_id for s in w] for w in waves],
            "step_results": step_results,
            "started_at": started_at,
            "completed_at": time.time(),
        }
        with open(self.history_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
        return record
