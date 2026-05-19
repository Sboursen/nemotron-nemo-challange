"""End-to-end procedural CoT reasoner pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from .contracts.schemas import (
    CandidateOutput,
    DeductionOutput,
    GroundedProblemSummary,
    GroundedStepSummary,
    ObservationOutput,
)
from .grounding.builder import (
    build_grounded_problem_summary,
    build_grounded_step_summary,
)
from .rewrite.adapter import RewriteAdapter, RewriteConfig
from .seeds.coverage import CoverageRequirement


@dataclass
class StepInput:
    step_id: str
    columns: dict[str, list[str]]
    example_count: int
    pattern_records: list[dict] | None = None
    coverage_requirements: list[CoverageRequirement] = field(default_factory=list)


@dataclass
class StepResult:
    observation: ObservationOutput
    candidate_output: CandidateOutput
    deduction: DeductionOutput
    grounded_summary: GroundedStepSummary | None = None
    materialized_column_bindings: list[dict[str, object]] = field(default_factory=list)
    validation_errors: list[str] = field(default_factory=list)


@dataclass
class PipelineResult:
    step_results: list[StepResult]
    grounded_problem: GroundedProblemSummary
    final_text: str
    validation_errors: list[str] = field(default_factory=list)


class Pipeline:
    def __init__(
        self,
        *,
        rewrite_config: RewriteConfig | None = None,
        rewrite_client=None,
        validate: bool = True,
    ):
        self.rewrite_adapter = RewriteAdapter(
            config=rewrite_config, client=rewrite_client
        )
        self.validate = validate

    def run_step(self, step_input: StepInput) -> StepResult:
        from .private_solver import PrivateSolver

        return PrivateSolver(validate=self.validate).run_step(step_input)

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
    ) -> PipelineResult:
        from .grounding.final_answer import derive_public_final_answer_path
        from .private_solver import PrivateSolver

        solver_result = PrivateSolver(validate=self.validate).solve_steps(steps)
        step_results: list[StepResult] = []
        for step_input, step_result in zip(
            solver_result.step_inputs,
            solver_result.step_results,
            strict=True,
        ):
            step_results.append(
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
        final_answer_path = derive_public_final_answer_path(
            step_inputs=solver_result.step_inputs,
            step_results=solver_result.step_results,
        )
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
        final_text = self.rewrite_adapter.rewrite(grounded_problem)
        return PipelineResult(
            step_results=step_results,
            grounded_problem=grounded_problem,
            final_text=final_text,
            validation_errors=solver_result.validation_errors,
        )
