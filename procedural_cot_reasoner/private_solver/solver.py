"""Private step-loop engine for public reasoning phases."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Callable

from ..candidates.evaluator import evaluate_candidates as _evaluate_candidates
from ..candidates.planner import plan_candidates as _plan_candidates
from ..contracts.validator import (
    validate_candidates,
    validate_deduction,
    validate_observation,
)
from ..deduction.planner import plan_deduction as _plan_deduction
from ..grounding.final_answer import materialized_column_bindings
from ..observation.analyzer import analyze_observation as _analyze_observation
from ..pipeline import StepInput, StepResult
from ..runtime.models import InvestigationProblem
from ..seeds.planner import finalize_observation_output as _finalize_observation_output
from .formula_replay import build_visible_trace
from .frontier_audit import coverage_fallback_requests
from .public_input_builder import (
    build_candidate_input,
    build_deduction_input,
    build_observation_input,
)
from .stop_conditions import (
    PrebuiltLoopState,
    exhausted_prebuilt_steps,
    final_coverage_expression,
    stop_reason_after_step,
)
from .trace_updater import apply_materialized_candidates


@dataclass(frozen=True)
class PrivateSolverConfig:
    validate: bool = True


@dataclass(frozen=True)
class PublicLayerBundle:
    analyze_observation: Callable[..., object] = _analyze_observation
    finalize_observation_output: Callable[..., object] = _finalize_observation_output
    plan_candidates: Callable[..., object] = _plan_candidates
    evaluate_candidates: Callable[..., object] = _evaluate_candidates
    plan_deduction: Callable[..., object] = _plan_deduction


@dataclass(frozen=True)
class PrivateSolverResult:
    step_inputs: list[StepInput]
    step_results: list[StepResult]
    validation_errors: list[str]
    private_diagnostics: dict[str, object] = field(default_factory=dict)


class PrivateSolver:
    def __init__(
        self,
        *,
        validate: bool | None = None,
        config: PrivateSolverConfig | None = None,
        public_layers: PublicLayerBundle | None = None,
    ):
        self.config = config or PrivateSolverConfig(
            validate=True if validate is None else validate
        )
        self.validate = self.config.validate
        self.public_layers = public_layers or PublicLayerBundle()

    def solve(self, problem: InvestigationProblem) -> PrivateSolverResult:
        trace = build_visible_trace(problem)
        steps = [
            StepInput(
                step_id=step.step_id,
                columns=step.columns,
                example_count=step.example_count,
                pattern_records=step.pattern_records,
                coverage_requirements=list(step.coverage_requirements or []),
            )
            for step in trace.steps
        ]
        if not steps:
            raise ValueError(
                f"Investigation problem {problem.id} produced no runtime steps"
            )
        return self.solve_steps(steps)

    def solve_steps(self, steps: list[StepInput]) -> PrivateSolverResult:
        if not steps:
            raise ValueError(
                "PrivateSolver.solve_steps requires at least one public step"
            )
        current_columns = {
            key: list(values) for key, values in steps[0].columns.items()
        }
        executed_inputs: list[StepInput] = []
        step_results: list[StepResult] = []
        all_errors: list[str] = []
        planned_steps = len(steps)
        root_expression = final_coverage_expression(steps)
        stop_reason = "prebuilt_steps_exhausted"
        for completed_steps, planned_step in enumerate(steps):
            if exhausted_prebuilt_steps(
                PrebuiltLoopState(
                    completed_steps=completed_steps,
                    planned_steps=planned_steps,
                )
            ):
                break
            step_input = StepInput(
                step_id=planned_step.step_id,
                columns={
                    column_id: list(values)
                    for column_id, values in current_columns.items()
                },
                example_count=planned_step.example_count,
                pattern_records=planned_step.pattern_records,
                coverage_requirements=list(planned_step.coverage_requirements or []),
            )
            step_result = self.run_step(step_input)
            bindings = materialized_column_bindings(
                step_input=step_input,
                step_result=step_result,
            )
            step_result = replace(
                step_result,
                materialized_column_bindings=bindings,
            )
            executed_inputs.append(step_input)
            step_results.append(step_result)
            all_errors.extend(step_result.validation_errors)
            current_columns = apply_materialized_candidates(
                columns=step_input.columns,
                candidate_output=step_result.candidate_output,
                deduction=step_result.deduction,
                example_count=step_input.example_count,
            )
            completed_step_count = completed_steps + 1
            next_step = (
                steps[completed_step_count]
                if completed_step_count < planned_steps
                else None
            )
            reason = stop_reason_after_step(
                candidate_output=step_result.candidate_output,
                deduction=step_result.deduction,
                example_count=step_input.example_count,
                completed_steps=completed_step_count,
                planned_steps=planned_steps,
                root_expression=root_expression,
                next_coverage_requirements=(
                    list(next_step.coverage_requirements or [])
                    if next_step is not None
                    else []
                ),
                columns=current_columns,
            )
            if reason is not None:
                stop_reason = reason
                break
        return PrivateSolverResult(
            step_inputs=executed_inputs,
            step_results=step_results,
            validation_errors=all_errors,
            private_diagnostics={
                "planned_steps": planned_steps,
                "executed_steps": len(step_results),
                "stop_reason": stop_reason,
            },
        )

    def run_step(self, step_input: StepInput) -> StepResult:
        errors: list[str] = []
        observation_input = build_observation_input(step_input)
        observation_analysis = self.public_layers.analyze_observation(
            step_id=observation_input.step_id,
            columns=observation_input.columns,
            example_count=observation_input.example_count,
            pattern_records=observation_input.pattern_records,
        )
        observation = self.public_layers.finalize_observation_output(
            observation_analysis,
            requirements=coverage_fallback_requests(
                step_input,
                public_observation_completed=True,
            ),
        )
        if self.validate:
            errors.extend(validate_observation(observation, columns=step_input.columns))

        candidate_input = build_candidate_input(step_input, observation)
        candidate_plans = self.public_layers.plan_candidates(
            candidate_input.observation,
            columns=candidate_input.columns,
        )
        candidate_output, _fit_assessments = self.public_layers.evaluate_candidates(
            candidate_plans=candidate_plans,
            observation=candidate_input.observation,
            columns=candidate_input.columns,
            example_count=candidate_input.example_count,
        )
        if self.validate:
            errors.extend(
                validate_candidates(
                    candidate_output,
                    observation,
                    columns=candidate_input.columns,
                )
            )

        deduction_input = build_deduction_input(
            step_input,
            observation,
            candidate_output,
        )
        deduction = self.public_layers.plan_deduction(
            deduction_input,
            candidate_plans=candidate_plans,
        )
        if self.validate:
            errors.extend(
                validate_deduction(
                    deduction,
                    deduction_input.candidate_output,
                    deduction_input.observation,
                )
            )

        return StepResult(
            observation=observation,
            candidate_output=candidate_output,
            deduction=deduction,
            validation_errors=errors,
        )
