"""End-to-end procedural CoT reasoner pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field

from .candidates.evaluator import evaluate_candidates
from .candidates.planner import plan_candidates
from .contracts.schemas import (
    CandidateOutput,
    DeductionOutput,
    GroundedProblemSummary,
    GroundedStepSummary,
    ObservationOutput,
)
from .contracts.validator import (
    validate_candidates,
    validate_deduction,
    validate_observation,
)
from .deduction.planner import plan_deduction
from .grounding.builder import (
    build_grounded_problem_summary,
    build_grounded_step_summary,
)
from .observation.analyzer import analyze_observation
from .rewrite.adapter import RewriteAdapter, RewriteConfig
from .seeds.coverage import CoverageRequirement
from .seeds.planner import finalize_observation_output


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
    grounded_summary: GroundedStepSummary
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
        errors: list[str] = []
        observation_analysis = analyze_observation(
            step_id=step_input.step_id,
            columns=step_input.columns,
            example_count=step_input.example_count,
            pattern_records=step_input.pattern_records,
        )
        observation = finalize_observation_output(
            observation_analysis,
            requirements=step_input.coverage_requirements,
        )
        if self.validate:
            errors.extend(validate_observation(observation))
        candidate_plans = plan_candidates(observation)
        candidate_output, fit_assessments = evaluate_candidates(
            candidate_plans=candidate_plans,
            observation=observation,
            columns=step_input.columns,
            example_count=step_input.example_count,
        )
        if self.validate:
            errors.extend(validate_candidates(candidate_output, observation))
        deduction = plan_deduction(candidate_plans, candidate_output, fit_assessments)
        if self.validate:
            errors.extend(validate_deduction(deduction, candidate_output, observation))
        grounded_summary = build_grounded_step_summary(
            observation=observation,
            candidate_output=candidate_output,
            deduction=deduction,
        )
        return StepResult(
            observation=observation,
            candidate_output=candidate_output,
            deduction=deduction,
            grounded_summary=grounded_summary,
            validation_errors=errors,
        )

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
        step_results: list[StepResult] = []
        all_errors: list[str] = []
        for step_input in steps:
            step_result = self.run_step(step_input)
            step_results.append(step_result)
            all_errors.extend(step_result.validation_errors)
        grounded_problem = build_grounded_problem_summary(
            problem_id=problem_id,
            target_input=target_input,
            step_summaries=[result.grounded_summary for result in step_results],
            final_formula=final_formula,
            target_value=target_value,
            final_answer=final_answer,
            original_prompt=original_prompt,
        )
        final_text = self.rewrite_adapter.rewrite(grounded_problem)
        return PipelineResult(
            step_results=step_results,
            grounded_problem=grounded_problem,
            final_text=final_text,
            validation_errors=all_errors,
        )
