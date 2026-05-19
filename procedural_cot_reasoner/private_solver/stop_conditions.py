"""Stop-condition helpers for private-solver proof loops."""

from __future__ import annotations

from dataclasses import dataclass

from ..contracts.schemas import CandidateOutput, CandidateRecord, DeductionOutput
from ..core.expressions import normalize_expression
from ..seeds.coverage import CoverageRequirement


@dataclass(frozen=True)
class PrebuiltLoopState:
    completed_steps: int
    planned_steps: int


def exhausted_prebuilt_steps(state: PrebuiltLoopState) -> bool:
    return state.completed_steps >= state.planned_steps


def visible_coverage_requirements(
    requirements: list[CoverageRequirement], columns: dict[str, list[str]]
) -> list[CoverageRequirement]:
    visible_columns = set(columns)
    return [
        requirement
        for requirement in requirements
        if set(requirement.source_column_ids).issubset(visible_columns)
    ]


def final_coverage_expression(steps: list[object]) -> str | None:
    for step in reversed(steps):
        requirements = getattr(step, "coverage_requirements", None) or []
        if requirements:
            return requirements[-1].expression
    return None


def materialized_root_expression(
    *,
    candidate_output: CandidateOutput,
    deduction: DeductionOutput,
    root_expression: str | None,
) -> bool:
    if root_expression is None:
        return False
    root = normalize_expression(root_expression)
    return any(
        normalize_expression(candidate.expression) == root
        for candidate in _materialized_candidates(candidate_output, deduction)
    )


def materialized_exact_observed_out_candidate(
    *,
    candidate_output: CandidateOutput,
    deduction: DeductionOutput,
    example_count: int,
) -> bool:
    expected_rows = {f"Row_{row_index}" for row_index in range(example_count)}
    if not expected_rows:
        return False
    return any(
        not candidate.excluded_rows
        and expected_rows.issubset(set(candidate.matched_rows))
        for candidate in _materialized_candidates(candidate_output, deduction)
    )


def no_materialization_and_no_visible_coverage(
    *,
    deduction: DeductionOutput,
    next_coverage_requirements: list[CoverageRequirement],
    columns: dict[str, list[str]],
) -> bool:
    return (
        not deduction.materialized_candidate_ids
        and not visible_coverage_requirements(next_coverage_requirements, columns)
    )


def stop_reason_after_step(
    *,
    candidate_output: CandidateOutput,
    deduction: DeductionOutput,
    example_count: int,
    completed_steps: int,
    planned_steps: int,
    root_expression: str | None,
    next_coverage_requirements: list[CoverageRequirement],
    columns: dict[str, list[str]],
) -> str | None:
    if materialized_root_expression(
        candidate_output=candidate_output,
        deduction=deduction,
        root_expression=root_expression,
    ):
        return "root_materialized"
    remaining_visible_coverage = visible_coverage_requirements(
        next_coverage_requirements, columns
    )
    no_private_frontier = (
        completed_steps >= planned_steps or not remaining_visible_coverage
    )
    if no_private_frontier and materialized_exact_observed_out_candidate(
        candidate_output=candidate_output,
        deduction=deduction,
        example_count=example_count,
    ):
        return "observed_out_materialized_no_frontier"
    if not deduction.materialized_candidate_ids and not remaining_visible_coverage:
        return "no_materialization_no_visible_coverage"
    return None


def _materialized_candidates(
    candidate_output: CandidateOutput, deduction: DeductionOutput
) -> list[CandidateRecord]:
    materialized_ids = set(deduction.materialized_candidate_ids)
    return [
        candidate
        for candidate in candidate_output.candidates
        if candidate.candidate_id in materialized_ids
    ]
