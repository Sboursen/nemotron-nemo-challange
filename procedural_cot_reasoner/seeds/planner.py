"""Seed planner and ObservationOutput assembly."""

from __future__ import annotations

from dataclasses import replace

from ..contracts import ids
from ..contracts.schemas import CandidateSeed, ObservationOutput
from ..core.expressions import normalize_expression, parse_expression
from ..observation.analysis import ObservationAnalysis, SeedDraft
from .coverage import CoverageRequirement


def _row_sort_key(row_id: str) -> tuple[int, str]:
    if row_id.startswith("Row_") and row_id.removeprefix("Row_").isdigit():
        return (int(row_id.removeprefix("Row_")), row_id)
    return (10**9, row_id)


def _canonical_seed_payload(expression: str) -> tuple[str, str, list[str]]:
    canonical_expression = normalize_expression(expression)
    parsed = parse_expression(canonical_expression)
    return canonical_expression, parsed.operator, list(parsed.arguments)


def _seed_kind_rank(seed_kind: str) -> int:
    return 0 if seed_kind == "hypothesis_derived" else 1


def finalize_observation_output(
    analysis: ObservationAnalysis,
    requirements: list[CoverageRequirement] | None = None,
) -> ObservationOutput:
    seed_groups: dict[str, list[tuple[int, SeedDraft]]] = {}
    for draft_index, draft in enumerate(analysis.proposed_seeds):
        canonical_expression, _, _ = _canonical_seed_payload(draft.expression)
        seed_groups.setdefault(canonical_expression, []).append((draft_index, draft))

    seeds: list[CandidateSeed] = []
    for index, canonical_expression in enumerate(seed_groups, start=1):
        grouped_drafts = seed_groups[canonical_expression]
        representative = min(
            grouped_drafts,
            key=lambda item: (_seed_kind_rank(item[1].seed_kind), item[0]),
        )[1]
        _, operator, source_column_ids = _canonical_seed_payload(
            representative.expression
        )
        hypothesis_refs = sorted(
            {ref for _, draft in grouped_drafts for ref in draft.hypothesis_refs},
            key=ids.sort_ref_key,
        )
        observation_refs = sorted(
            {ref for _, draft in grouped_drafts for ref in draft.observation_refs},
            key=ids.sort_ref_key,
        )
        supported_rows = sorted(
            {row_id for _, draft in grouped_drafts for row_id in draft.supported_rows},
            key=_row_sort_key,
        )
        excluded_rows = sorted(
            {row_id for _, draft in grouped_drafts for row_id in draft.excluded_rows},
            key=_row_sort_key,
        )
        seeds.append(
            CandidateSeed(
                seed_id=ids.make_seed_id(index),
                seed_kind=representative.seed_kind,
                inclusion_basis=representative.inclusion_basis,
                hypothesis_refs=hypothesis_refs,
                observation_refs=observation_refs,
                operator=operator,
                arity=len(source_column_ids),
                source_column_ids=source_column_ids,
                expression=canonical_expression,
                supported_rows=supported_rows,
                excluded_rows=excluded_rows,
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
    existing_expressions = {
        normalize_expression(seed.expression): index
        for index, seed in enumerate(observation.candidate_seeds)
    }
    new_seeds = list(observation.candidate_seeds)
    seed_counter = len(new_seeds) + 1
    for requirement in requirements:
        canonical_expression, operator, source_column_ids = _canonical_seed_payload(
            requirement.expression
        )
        if canonical_expression in existing_expressions:
            existing_index = existing_expressions[canonical_expression]
            new_seeds[existing_index] = replace(
                new_seeds[existing_index], coverage_required=True
            )
            continue
        new_seeds.append(
            CandidateSeed(
                seed_id=ids.make_seed_id(seed_counter),
                seed_kind="coverage",
                inclusion_basis="bounded_search_coverage",
                hypothesis_refs=[],
                observation_refs=[],
                operator=operator,
                arity=len(source_column_ids),
                source_column_ids=source_column_ids,
                expression=canonical_expression,
                supported_rows=[],
                excluded_rows=[],
                coverage_required=True,
            )
        )
        existing_expressions[canonical_expression] = len(new_seeds) - 1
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
