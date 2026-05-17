"""Candidate planner — canonicalizes seeds into shown candidates.

Responsibilities:
- Takes ObservationOutput.candidate_seeds as sole input
- Canonicalizes expressions, merges duplicate seeds
- Assigns deterministic candidate_id, label, shown order
- Never invents new seeds
"""

from __future__ import annotations

from ..contracts import ids
from ..contracts.schemas import CandidateOutput, CandidateRecord, ObservationOutput
from ..core.step_rules import parse_step_id


def plan_candidates(
    observation: ObservationOutput,
) -> tuple[CandidateOutput, dict[str, list[str]]]:
    """Build the shown candidate list from observation seeds.

    Returns:
        (CandidateOutput, seed_map) where seed_map maps
        candidate_id → [seed_ids that merged into it].
    """
    step = parse_step_id(observation.step_id)

    # Merge seeds by canonical expression
    expression_groups: dict[str, list] = {}
    for seed in observation.candidate_seeds:
        canon = _canonicalize_expression(seed.expression)
        expression_groups.setdefault(canon, []).append(seed)

    # Deterministic ordering: sort by first seed_id in each group
    sorted_expressions = sorted(
        expression_groups.items(),
        key=lambda kv: ids.sort_ref_key(kv[1][0].seed_id),
    )

    candidates: list[CandidateRecord] = []
    seed_map: dict[str, list[str]] = {}
    cand_number = 1

    for canon_expr, group_seeds in sorted_expressions:
        cand_id = ids.make_candidate_id(step.step_number, cand_number)
        label = ids.make_candidate_label(cand_number)
        cand_number += 1

        # Merge seed refs
        all_seed_refs = [s.seed_id for s in group_seeds]
        seed_map[cand_id] = all_seed_refs

        # Merge observation refs from all seeds
        all_obs_refs: set[str] = set()
        for s in group_seeds:
            all_obs_refs.update(s.observation_refs)

        # Merge row info
        all_supported: set[str] = set()
        all_excluded: set[str] = set()
        for s in group_seeds:
            all_supported.update(s.supported_rows)
            all_excluded.update(s.excluded_rows)
        # Remove from excluded if also supported
        final_excluded = all_excluded - all_supported

        candidate = CandidateRecord(
            candidate_id=cand_id,
            label=label,
            expression=canon_expr,
            seed_refs=all_seed_refs,
            observation_refs=sorted(all_obs_refs, key=ids.sort_ref_key),
            candidate_refs=[],  # Populated by evaluator
            matched_rows=sorted(all_supported),
            excluded_rows=sorted(final_excluded),
            matched_examples=[],  # Populated by evaluator
            excluded_examples=[],  # Populated by evaluator
            symbolic_relation="",
            fit_explanation="",
            materialization_value="",
        )
        candidates.append(candidate)

    return (
        CandidateOutput(step_id=observation.step_id, candidates=candidates),
        seed_map,
    )


def _canonicalize_expression(expr: str) -> str:
    """Canonicalize an expression for deduplication.

    Normalizes whitespace and comma spacing.
    """
    # Simple canonicalization: strip, normalize commas
    expr = expr.strip()
    # Normalize spaces around commas
    parts = expr.split(",")
    return ",".join(p.strip() for p in parts)
