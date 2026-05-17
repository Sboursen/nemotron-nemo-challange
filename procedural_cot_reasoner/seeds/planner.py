"""Seed planner — finalizes candidate_seeds before ObservationOutput.

Owns both hypothesis_derived seeds and fallback coverage seeds.
This is the only internal owner of final public candidate_seeds.
"""

from __future__ import annotations

from ..contracts import ids
from ..contracts.schemas import CandidateSeed, ObservationOutput
from .coverage import CoverageRequirement


def add_coverage_seeds(
    observation: ObservationOutput,
    requirements: list[CoverageRequirement],
) -> ObservationOutput:
    """Add coverage seeds for must-show candidates that lack hypothesis support.

    Returns a new ObservationOutput with additional coverage seeds appended.
    Coverage seeds are honest: they do not cite unsupported evidence.
    """
    existing_expressions = {s.expression for s in observation.candidate_seeds}
    new_seeds = list(observation.candidate_seeds)

    seed_counter = len(new_seeds) + 1

    for req in requirements:
        if req.expression in existing_expressions:
            continue

        seed_id = ids.make_seed_id(seed_counter)
        seed_counter += 1

        seed = CandidateSeed(
            seed_id=seed_id,
            seed_kind="coverage",
            inclusion_basis="bounded_search_coverage",
            hypothesis_refs=[],
            observation_refs=[],
            operator=req.operator,
            arity=req.arity,
            source_column_ids=list(req.source_column_ids),
            expression=req.expression,
            supported_rows=[],
            excluded_rows=[],
        )
        new_seeds.append(seed)

    return ObservationOutput(
        step_id=observation.step_id,
        step_kind=observation.step_kind,
        pattern_claims=observation.pattern_claims,
        operation_hypotheses=observation.operation_hypotheses,
        candidate_seeds=new_seeds,
    )
