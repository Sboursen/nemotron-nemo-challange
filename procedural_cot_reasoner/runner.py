"""Artifact-writing runner for grounded procedural runs."""

from __future__ import annotations

from dataclasses import asdict, dataclass, is_dataclass, replace
from datetime import UTC, datetime
import json
from pathlib import Path
import traceback
from typing import Any

from .grounding.builder import (
    build_grounded_problem_summary,
    build_grounded_step_summary,
)
from .grounding.final_answer import derive_public_final_answer_path
from .pipeline import PipelineResult, StepInput, StepResult
from .private_solver import PrivateSolver
from .private_solver.solver import PrivateSolverResult
from .rewrite.adapter import RewriteAdapter, RewriteConfig
from .runtime.models import InvestigationProblem


PACKAGE_ROOT = Path(__file__).resolve().parent
DEFAULT_ARTIFACT_ROOT = PACKAGE_ROOT / ".tmp" / "procedural-cot-reasoner"
DEFAULT_LOG_ROOT = PACKAGE_ROOT / ".tmp" / "logs"


@dataclass(frozen=True)
class RunnerPaths:
    artifacts_root: Path
    logs_root: Path
    run_dir: Path
    log_file: Path


@dataclass(frozen=True)
class RunnerResult:
    pipeline_result: PipelineResult
    paths: RunnerPaths


class ArtifactWritingRunner:
    def __init__(
        self,
        *,
        rewrite_config: RewriteConfig | None = None,
        rewrite_client=None,
        validate: bool = True,
        artifacts_root: Path | None = None,
        logs_root: Path | None = None,
    ):
        self.artifacts_root = _validate_runtime_root(
            artifacts_root or DEFAULT_ARTIFACT_ROOT
        )
        self.logs_root = _validate_runtime_root(logs_root or DEFAULT_LOG_ROOT)
        self.rewrite_adapter = RewriteAdapter(
            config=rewrite_config,
            client=rewrite_client,
        )
        self.private_solver = PrivateSolver(validate=validate)

    def run(
        self,
        *,
        problem_id: str,
        target_input: str,
        steps: list[StepInput],
        final_formula: str = "",
        target_value: str = "",
        final_answer: str = "",
        original_prompt: str | None = None,
        run_id: str | None = None,
        _solver_result: PrivateSolverResult | None = None,
    ) -> RunnerResult:
        run_id = run_id or datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        run_name = (
            f"{_sanitize_path_component(run_id)}-{_sanitize_path_component(problem_id)}"
        )
        paths = RunnerPaths(
            artifacts_root=self.artifacts_root,
            logs_root=self.logs_root,
            run_dir=self.artifacts_root / run_name,
            log_file=self.logs_root / f"{run_name}.log",
        )
        paths.run_dir.mkdir(parents=True, exist_ok=False)
        paths.logs_root.mkdir(parents=True, exist_ok=True)

        started_at = datetime.now(UTC).isoformat()
        _write_json(
            paths.run_dir / "request.json",
            {
                "problem_id": problem_id,
                "target_input": target_input,
                "final_formula": final_formula,
                "target_value": target_value,
                "final_answer": final_answer,
                "original_prompt": original_prompt,
                "steps": steps,
                "rewrite_config": self.rewrite_adapter.config,
                "rewrite_client_provided": self.rewrite_adapter.client is not None,
            },
        )

        step_results: list[StepResult] = []
        all_errors: list[str] = []
        grounded_problem = None

        try:
            solver_result = _solver_result or self.private_solver.solve_steps(steps)
            self._write_private_diagnostics(paths.run_dir, solver_result)
            step_results = self._ground_step_results(solver_result)
            all_errors = solver_result.validation_errors
            final_answer_path = derive_public_final_answer_path(
                step_inputs=solver_result.step_inputs,
                step_results=solver_result.step_results,
            )
            for step_input, step_result in zip(
                solver_result.step_inputs, step_results, strict=True
            ):
                self._write_step_artifacts(paths.run_dir, step_input, step_result)

            grounded_problem = build_grounded_problem_summary(
                problem_id=problem_id,
                target_input=target_input,
                step_summaries=[
                    result.grounded_summary
                    for result in step_results
                    if result.grounded_summary is not None
                ],
                final_formula=final_formula,
                target_value=target_value,
                final_answer=final_answer,
                original_prompt=original_prompt,
                final_answer_path=final_answer_path,
            )
            _write_json(
                paths.run_dir / "grounded_problem_summary.json", grounded_problem
            )
            _write_json(
                paths.run_dir / "validation_errors.json", {"errors": all_errors}
            )

            rewrite_result = self.rewrite_adapter.rewrite_with_artifacts(
                grounded_problem
            )
            rewrite_dir = paths.run_dir / "rewrite"
            rewrite_dir.mkdir(exist_ok=True)
            _write_json(
                rewrite_dir / "rewrite_status.json",
                {
                    "mode": rewrite_result.mode,
                    "enabled": self.rewrite_adapter.config.enabled,
                    "missing_client_policy": self.rewrite_adapter.config.missing_client_policy,
                },
            )
            if rewrite_result.prompt is not None:
                (rewrite_dir / "rewrite_prompt.md").write_text(rewrite_result.prompt)
            if rewrite_result.mode == "client":
                (rewrite_dir / "rewrite_response.md").write_text(rewrite_result.output)

            (paths.run_dir / "final_markdown.md").write_text(rewrite_result.output)
            pipeline_result = PipelineResult(
                step_results=step_results,
                grounded_problem=grounded_problem,
                final_text=rewrite_result.output,
                validation_errors=all_errors,
            )
            finished_at = datetime.now(UTC).isoformat()
            _write_json(
                paths.run_dir / "status.json",
                {
                    "status": "success",
                    "started_at": started_at,
                    "finished_at": finished_at,
                    "problem_id": problem_id,
                    "run_dir": str(paths.run_dir),
                    "log_file": str(paths.log_file),
                    "rewrite_mode": rewrite_result.mode,
                    "validation_error_count": len(all_errors),
                },
            )
            self._write_log(
                paths.log_file,
                [
                    "status=success",
                    f"problem_id={problem_id}",
                    f"run_dir={paths.run_dir}",
                    f"rewrite_mode={rewrite_result.mode}",
                    f"validation_error_count={len(all_errors)}",
                ],
            )
            return RunnerResult(pipeline_result=pipeline_result, paths=paths)
        except Exception as exc:
            if grounded_problem is not None:
                _write_json(
                    paths.run_dir / "grounded_problem_summary.json", grounded_problem
                )
            _write_json(
                paths.run_dir / "validation_errors.json", {"errors": all_errors}
            )
            finished_at = datetime.now(UTC).isoformat()
            _write_json(
                paths.run_dir / "failure.json",
                {
                    "status": "failed",
                    "started_at": started_at,
                    "finished_at": finished_at,
                    "problem_id": problem_id,
                    "error_type": type(exc).__name__,
                    "error_message": str(exc),
                    "traceback": traceback.format_exc(),
                },
            )
            _write_json(
                paths.run_dir / "status.json",
                {
                    "status": "failed",
                    "started_at": started_at,
                    "finished_at": finished_at,
                    "problem_id": problem_id,
                    "run_dir": str(paths.run_dir),
                    "log_file": str(paths.log_file),
                    "validation_error_count": len(all_errors),
                },
            )
            self._write_log(
                paths.log_file,
                [
                    "status=failed",
                    f"problem_id={problem_id}",
                    f"run_dir={paths.run_dir}",
                    f"error_type={type(exc).__name__}",
                    f"error_message={exc}",
                ],
            )
            raise

    def run_problem(
        self,
        problem: InvestigationProblem,
        *,
        run_id: str | None = None,
    ) -> RunnerResult:
        solver_result = self.private_solver.solve(problem)
        return self.run(
            problem_id=problem.id,
            target_input=problem.target,
            steps=solver_result.step_inputs,
            final_formula="",
            target_value="",
            final_answer="",
            original_prompt=problem.original_prompt,
            run_id=run_id,
            _solver_result=solver_result,
        )

    def _write_step_artifacts(
        self,
        run_dir: Path,
        step_input: StepInput,
        step_result: StepResult,
    ) -> None:
        step_dir = run_dir / "steps" / step_input.step_id
        step_dir.mkdir(parents=True, exist_ok=True)
        _write_json(step_dir / "input.json", step_input)
        _write_json(step_dir / "observation.json", step_result.observation)
        _write_json(step_dir / "candidate_output.json", step_result.candidate_output)
        _write_json(step_dir / "deduction.json", step_result.deduction)
        _write_json(
            step_dir / "grounded_step_summary.json", step_result.grounded_summary
        )
        _write_json(
            step_dir / "validation_errors.json",
            {"errors": step_result.validation_errors},
        )

    def _write_private_diagnostics(
        self,
        run_dir: Path,
        solver_result: PrivateSolverResult,
    ) -> None:
        private_dir = run_dir / "private"
        private_dir.mkdir(exist_ok=True)
        _write_json(
            private_dir / "solver_diagnostics.json",
            solver_result.private_diagnostics,
        )

    def _ground_step_results(
        self,
        solver_result: PrivateSolverResult,
    ) -> list[StepResult]:
        grounded_results: list[StepResult] = []
        for step_input, step_result in zip(
            solver_result.step_inputs,
            solver_result.step_results,
            strict=True,
        ):
            grounded_results.append(
                replace(
                    step_result,
                    grounded_summary=build_grounded_step_summary(
                        observation=step_result.observation,
                        candidate_output=step_result.candidate_output,
                        deduction=step_result.deduction,
                        visible_columns=step_input.columns,
                        materialized_column_bindings=step_result.materialized_column_bindings,
                    ),
                )
            )
        return grounded_results

    def _write_log(self, log_file: Path, lines: list[str]) -> None:
        log_file.write_text("\n".join(lines) + "\n")


def _sanitize_path_component(value: str) -> str:
    safe = [char if char.isalnum() or char in {"-", "_"} else "-" for char in value]
    normalized = "".join(safe).strip("-")
    return normalized or "run"


def _validate_runtime_root(path: Path) -> Path:
    if _is_legacy_tmp_path(path):
        raise ValueError(
            "procedural_cot_reasoner must not write artifacts or logs under legacy procedural_reasoner/.tmp roots"
        )
    return path


def _is_legacy_tmp_path(path: Path) -> bool:
    parts = path.parts
    return any(
        parts[index] == "procedural_reasoner"
        and index + 1 < len(parts)
        and parts[index + 1] == ".tmp"
        for index in range(len(parts))
    )


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(_json_ready(payload), indent=2, sort_keys=True) + "\n")


def _json_ready(payload: Any) -> Any:
    if is_dataclass(payload):
        return _json_ready(asdict(payload))
    if isinstance(payload, Path):
        return str(payload)
    if isinstance(payload, dict):
        return {str(key): _json_ready(value) for key, value in payload.items()}
    if isinstance(payload, list | tuple):
        return [_json_ready(value) for value in payload]
    return payload
