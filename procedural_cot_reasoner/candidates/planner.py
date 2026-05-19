"""Candidate planner producing private CandidatePlan records."""

from __future__ import annotations

from ..contracts import ids
from ..contracts.schemas import CandidateSeed, ObservationOutput
from ..core.expressions import normalize_expression
from ..core.step_rules import (
    parse_step_id,
    validate_expression_sources_for_step,
)
from .plan import CandidatePlan


def _row_sort_key(row_id: str) -> tuple[str, int]:
    prefix, _, suffix = row_id.partition("_")
    return (prefix, int(suffix) if suffix.isdigit() else 0)


def _seed_sort_key(seed: CandidateSeed) -> tuple[str, int]:
    return ids.sort_ref_key(seed.seed_id)


def _seed_group_rank(seeds: list[CandidateSeed]) -> int:
    ranks: list[int] = []
    for seed in seeds:
        if seed.inclusion_basis == "ambiguity_preservation":
            ranks.append(3)
        elif seed.seed_kind == "coverage":
            ranks.append(2)
        else:
            ranks.append(0)
    return min(ranks, default=4)


def _evidence_strength(seeds: list[CandidateSeed]) -> tuple[int, int, int]:
    supported_rows = {row for seed in seeds for row in seed.supported_rows}
    excluded_rows = {row for seed in seeds for row in seed.excluded_rows}
    observation_refs = {ref for seed in seeds for ref in seed.observation_refs}
    return (-len(supported_rows), len(excluded_rows), -len(observation_refs))


def _sorted_refs(refs: set[str]) -> list[str]:
    return sorted(refs, key=ids.sort_ref_key)


def plan_candidates(
    observation: ObservationOutput,
    *,
    columns: dict[str, list[str]] | None = None,
) -> list[CandidatePlan]:
    step = parse_step_id(observation.step_id)
    expression_groups: dict[str, list[CandidateSeed]] = {}
    for seed in observation.candidate_seeds:
        canonical_expression = normalize_expression(seed.expression)
        if columns is not None:
            source_errors = validate_expression_sources_for_step(
                canonical_expression,
                step,
                columns,
            )
            if source_errors:
                joined = "; ".join(source_errors)
                raise ValueError(f"Seed {seed.seed_id}: {joined}")
        expression_groups.setdefault(canonical_expression, []).append(seed)

    sorted_groups = sorted(
        expression_groups.items(),
        key=lambda item: (
            _seed_group_rank(item[1]),
            *_evidence_strength(item[1]),
            normalize_expression(item[0]),
            ids.sort_ref_key(min(item[1], key=_seed_sort_key).seed_id),
        ),
    )

    candidate_plans: list[CandidatePlan] = []
    for candidate_number, (expression, seeds) in enumerate(sorted_groups, start=1):
        ordered_seeds = sorted(seeds, key=_seed_sort_key)
        seed_refs = [seed.seed_id for seed in ordered_seeds]
        observation_refs = _sorted_refs(
            {ref for seed in ordered_seeds for ref in seed.observation_refs}
        )
        hypothesis_refs = _sorted_refs(
            {ref for seed in ordered_seeds for ref in seed.hypothesis_refs}
        )
        supported_rows = sorted(
            {row for seed in ordered_seeds for row in seed.supported_rows},
            key=_row_sort_key,
        )
        excluded_rows = sorted(
            {row for seed in ordered_seeds for row in seed.excluded_rows},
            key=_row_sort_key,
        )
        candidate_plans.append(
            CandidatePlan(
                candidate_id=ids.make_candidate_id(step.step_number, candidate_number),
                label=ids.make_candidate_label(candidate_number),
                expression=expression,
                seed_refs=seed_refs,
                observation_refs=observation_refs,
                shown_order=candidate_number,
                hypothesis_refs=hypothesis_refs,
                seed_kinds=sorted({seed.seed_kind for seed in ordered_seeds}),
                inclusion_bases=sorted(
                    {seed.inclusion_basis for seed in ordered_seeds}
                ),
                supported_rows=supported_rows,
                excluded_rows=excluded_rows,
                coverage_required=any(seed.coverage_required for seed in ordered_seeds),
            )
        )
    return candidate_plans
