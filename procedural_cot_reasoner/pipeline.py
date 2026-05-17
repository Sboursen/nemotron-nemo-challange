"""End-to-end pipeline orchestrator for the procedural formula-blind reasoner.

Pipeline stages:
  visible trace → observation → seed planning → ObservationOutput →
  candidate planning → candidate evaluation → deduction →
  grounding → optional rewrite
"""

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
from .seeds.planner import add_coverage_seeds


@dataclass
class StepInput:
    """Input data for a single pipeline step."""

    step_id: str
    columns: dict[str, list[str]]
    example_count: int
    pattern_records: list[dict] | None = None
    coverage_requirements: list[CoverageRequirement] = field(default_factory=list)


@dataclass
class StepResult:
    """Result of a single pipeline step."""

    observation: ObservationOutput
    candidate_output: CandidateOutput
    deduction: DeductionOutput
    grounded_summary: GroundedStepSummary
    validation_errors: list[str] = field(default_factory=list)


@dataclass
class PipelineResult:
    """Result of the full pipeline run."""

    step_results: list[StepResult]
    grounded_problem: GroundedProblemSummary
    final_text: str
    validation_errors: list[str] = field(default_factory=list)


class Pipeline:
    """End-to-end procedural formula-blind reasoner pipeline."""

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
        """Run a single step of the pipeline."""
        errors: list[str] = []

        # 1. Observation
        observation = analyze_observation(
            step_id=step_input.step_id,
            columns=step_input.columns,
            example_count=step_input.example_count,
            pattern_records=step_input.pattern_records,
        )

        # 2. Seed planning (add coverage seeds if needed)
        if step_input.coverage_requirements:
            observation = add_coverage_seeds(
                observation, step_input.coverage_requirements
            )

        # Validate observation
        if self.validate:
            obs_errors = validate_observation(observation)
            errors.extend(obs_errors)

        # 3. Candidate planning
        candidate_output, seed_map = plan_candidates(observation)

        # 4. Candidate evaluation
        candidate_output = evaluate_candidates(
            candidate_output=candidate_output,
            observation=observation,
            columns=step_input.columns,
            example_count=step_input.example_count,
            seed_map=seed_map,
        )

        # Validate candidates
        if self.validate:
            cand_errors = validate_candidates(candidate_output, observation)
            errors.extend(cand_errors)

        # 5. Deduction
        deduction = plan_deduction(
            candidate_output,
            columns=step_input.columns,
            example_count=step_input.example_count,
        )

        # Validate deduction
        if self.validate:
            ded_errors = validate_deduction(deduction, candidate_output)
            errors.extend(ded_errors)

        # 6. Grounding
        grounded = build_grounded_step_summary(
            observation=observation,
            candidate_output=candidate_output,
            deduction=deduction,
        )

        return StepResult(
            observation=observation,
            candidate_output=candidate_output,
            deduction=deduction,
            grounded_summary=grounded,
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
    ) -> PipelineResult:
        """Run the full multi-step pipeline."""
        step_results: list[StepResult] = []
        all_errors: list[str] = []

        for step_input in steps:
            result = self.run_step(step_input)
            step_results.append(result)
            all_errors.extend(result.validation_errors)

        # Build grounded problem summary
        grounded_problem = build_grounded_problem_summary(
            problem_id=problem_id,
            target_input=target_input,
            step_summaries=[r.grounded_summary for r in step_results],
            final_formula=final_formula,
            target_value=target_value,
            final_answer=final_answer,
        )

        # Rewrite
        final_text = self.rewrite_adapter.rewrite(grounded_problem)

        return PipelineResult(
            step_results=step_results,
            grounded_problem=grounded_problem,
            final_text=final_text,
            validation_errors=all_errors,
        )
