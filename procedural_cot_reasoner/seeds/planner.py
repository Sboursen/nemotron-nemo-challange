"""Seed planner and ObservationOutput assembly."""

from __future__ import annotations

from ..contracts import ids
from ..contracts.schemas import CandidateSeed, ObservationOutput
from ..observation.analysis import ObservationAnalysis
from .coverage import CoverageRequirement


def finalize_observation_output(
    analysis: ObservationAnalysis,
    requirements: list[CoverageRequirement] | None = None,
) -> ObservationOutput:
    seeds: list[CandidateSeed] = []
    for index, draft in enumerate(analysis.proposed_seeds, start=1):
        seeds.append(
            CandidateSeed(
                seed_id=ids.make_seed_id(index),
                seed_kind=draft.seed_kind,
                inclusion_basis=draft.inclusion_basis,
                hypothesis_refs=list(draft.hypothesis_refs),
                observation_refs=list(draft.observation_refs),
                operator=draft.operator,
                arity=draft.arity,
                source_column_ids=list(draft.source_column_ids),
                expression=draft.expression,
                supported_rows=list(draft.supported_rows),
                excluded_rows=list(draft.excluded_rows),
            )
        )
    observation = ObservationOutput(
        step_id=analysis.step_id,
        step_kind=analysis.step_kind,
        detector_records=analysis.detector_records,
        relation_records=analysis.relation_records,
        pattern_claims=analysis.pattern_claims,
        operation_hypotheses=analysis.operation_hypotheses,
        candidate_seeds=seeds,
    )
    if requirements:
        observation = add_coverage_seeds(observation, requirements)
    return observation


def add_coverage_seeds(
    observation: ObservationOutput,
    requirements: list[CoverageRequirement],
) -> ObservationOutput:
    existing_expressions = {seed.expression for seed in observation.candidate_seeds}
    new_seeds = list(observation.candidate_seeds)
    seed_counter = len(new_seeds) + 1
    for requirement in requirements:
        if requirement.expression in existing_expressions:
            continue
        new_seeds.append(
            CandidateSeed(
                seed_id=ids.make_seed_id(seed_counter),
                seed_kind="coverage",
                inclusion_basis="bounded_search_coverage",
                hypothesis_refs=[],
                observation_refs=[],
                operator=requirement.operator,
                arity=requirement.arity,
                source_column_ids=list(requirement.source_column_ids),
                expression=requirement.expression,
                supported_rows=[],
                excluded_rows=[],
            )
        )
        seed_counter += 1
    return ObservationOutput(
        step_id=observation.step_id,
        step_kind=observation.step_kind,
        detector_records=observation.detector_records,
        relation_records=observation.relation_records,
        pattern_claims=observation.pattern_claims,
        operation_hypotheses=observation.operation_hypotheses,
        candidate_seeds=new_seeds,
    )
