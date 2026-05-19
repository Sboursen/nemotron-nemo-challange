"""Private frontier audit helpers for coverage fallback requests."""

from __future__ import annotations

from ..core.expressions import OPERATOR_ARITY, parse_expression
from ..core.step_rules import parse_step_id, validate_expression_sources_for_step
from ..pipeline import StepInput
from ..seeds.coverage import CoverageRequirement
from .stop_conditions import visible_coverage_requirements


def coverage_fallback_requests(
    step_input: StepInput,
    *,
    public_observation_completed: bool = False,
) -> list[CoverageRequirement]:
    """Return translated public fallback tasks prepared by private replay.

    Private replay can only teacher/audit/probe the frontier. Its discoveries do
    not influence public evidence until the public observation phase has already
    searched for recomputable evidence and the remaining requirement can be
    expressed as a flat public candidate over the current visible trace.
    """

    if not public_observation_completed:
        return []

    return [
        requirement
        for requirement in visible_coverage_requirements(
            step_input.coverage_requirements, step_input.columns
        )
        if is_public_observable_search_task(
            requirement,
            step_input.columns,
            step_id=step_input.step_id,
        )
    ]


def is_public_observable_search_task(
    requirement: CoverageRequirement,
    columns: dict[str, list[str]],
    *,
    step_id: str = "Step_1",
) -> bool:
    """Return whether a private requirement is safe as a public search task."""

    try:
        parsed = parse_expression(requirement.expression)
    except ValueError:
        return False

    if parsed.operator != requirement.operator:
        return False
    if requirement.arity != OPERATOR_ARITY[parsed.base_operator]:
        return False
    if list(parsed.arguments) != list(requirement.source_column_ids):
        return False
    return not validate_expression_sources_for_step(
        requirement.expression,
        parse_step_id(step_id),
        columns,
    )
