"""Candidate planner producing private CandidatePlan records."""

from __future__ import annotations

from ..contracts import ids
from ..contracts.schemas import ObservationOutput
from ..core.expressions import normalize_expression
from ..core.step_rules import parse_step_id
from .plan import CandidatePlan


def plan_candidates(observation: ObservationOutput) -> list[CandidatePlan]:
    step = parse_step_id(observation.step_id)
    expression_groups: dict[str, list] = {}
    for seed in observation.candidate_seeds:
        canonical_expression = normalize_expression(seed.expression)
        expression_groups.setdefault(canonical_expression, []).append(seed)

    sorted_groups = sorted(
        expression_groups.items(),
        key=lambda item: ids.sort_ref_key(item[1][0].seed_id),
    )

    candidate_plans: list[CandidatePlan] = []
    for candidate_number, (expression, seeds) in enumerate(sorted_groups, start=1):
        observation_refs = sorted(
            {ref for seed in seeds for ref in seed.observation_refs},
            key=ids.sort_ref_key,
        )
        candidate_plans.append(
            CandidatePlan(
                candidate_id=ids.make_candidate_id(step.step_number, candidate_number),
                label=ids.make_candidate_label(candidate_number),
                expression=expression,
                seed_refs=[seed.seed_id for seed in seeds],
                observation_refs=observation_refs,
                shown_order=candidate_number,
            )
        )
    return candidate_plans
