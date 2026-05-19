"""Role-aware deduction planner."""

from __future__ import annotations

from dataclasses import dataclass

from ..candidates.plan import CandidatePlan
from ..contracts import ids
from ..contracts.schemas import (
    CandidateDecision,
    CandidateRecord,
    DeductionInputPublic,
    DeductionOutput,
    MaterializationGroup,
    SymbolicJustification,
)
from ..core.expressions import parse_expression
from .ambiguity import DominanceComparator
from .trace_value import (
    VisibleTraceValue,
    find_redundant_groups,
    has_distinct_visible_trace,
)

MAX_AMBIGUITY_PER_SLOT = 2


@dataclass(frozen=True)
class PublicCandidateEvidence:
    candidate_id: str
    visible_trace_value: tuple[str, ...]
    matched_rows: tuple[str, ...]
    excluded_rows: tuple[str, ...]
    candidate_ref_ids: tuple[str, ...]
    near_rows_hamming_le_1: tuple[str, ...]
    near_rows_hamming_le_2: tuple[str, ...]
    total_matching_bits: int
    total_comparable_bits: int
    best_contiguous_equal_bit_block: int
    residual_reduction_rows: tuple[str, ...]
    solved_rows_where_visible_columns_fail: tuple[str, ...]
    distinct_visible_trace_value: bool


def _candidate_slot_key(plan: CandidatePlan) -> tuple[tuple[str, ...], str]:
    parsed = parse_expression(plan.expression)
    return tuple(sorted(parsed.arguments)), parsed.base_operator


def _matched_row_overlap(
    evidence: PublicCandidateEvidence, other_evidence: PublicCandidateEvidence
) -> bool:
    return bool(set(evidence.matched_rows) & set(other_evidence.matched_rows))


def _rank_key(
    plan: CandidatePlan, evidence: PublicCandidateEvidence
) -> tuple[int, int, int]:
    return (
        len(evidence.excluded_rows),
        -len(evidence.matched_rows),
        plan.shown_order,
    )


def _is_same_slot(
    plan: CandidatePlan,
    evidence: PublicCandidateEvidence,
    other_plan: CandidatePlan,
    other_evidence: PublicCandidateEvidence,
) -> bool:
    if _candidate_slot_key(plan) != _candidate_slot_key(other_plan):
        return False
    return _matched_row_overlap(evidence, other_evidence)


def _slot_rank_key(
    candidate_id: str,
    *,
    plan_map: dict[str, CandidatePlan],
    evidence_map: dict[str, PublicCandidateEvidence],
) -> tuple[int, int, int]:
    evidence = evidence_map[candidate_id]
    plan = plan_map[candidate_id]
    return (
        len(evidence.excluded_rows),
        -len(evidence.matched_rows),
        plan.shown_order,
    )


def _has_mandatory_visible_trace_coverage(
    evidence: PublicCandidateEvidence,
    chosen_evidence: list[PublicCandidateEvidence],
) -> bool:
    if not evidence.matched_rows:
        return False
    covered_rows = {
        row_id for chosen in chosen_evidence for row_id in chosen.matched_rows
    }
    return bool(set(evidence.matched_rows) - covered_rows)


def _sorted_slot_candidates(
    candidate_ids: list[str],
    *,
    plan_map: dict[str, CandidatePlan],
    evidence_map: dict[str, PublicCandidateEvidence],
) -> list[str]:
    return sorted(
        candidate_ids,
        key=lambda candidate_id: _rank_key(
            plan_map[candidate_id], evidence_map[candidate_id]
        ),
    )


def _as_bool(value: object) -> bool:
    return value is True


def _as_str_tuple(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(item for item in value if isinstance(item, str))


def _public_evidence_from_candidate(
    candidate: CandidateRecord,
) -> PublicCandidateEvidence:
    materialization_summary = candidate.materialization_value_summary
    redundancy_summary = candidate.redundancy_summary
    residual_summary = candidate.residual_summary
    complementarity_summary = candidate.complementarity_summary
    visible_trace_value = _as_str_tuple(
        materialization_summary.get("visible_trace_value")
    )
    return PublicCandidateEvidence(
        candidate_id=candidate.candidate_id,
        visible_trace_value=visible_trace_value,
        matched_rows=tuple(candidate.matched_rows),
        excluded_rows=tuple(candidate.excluded_rows),
        candidate_ref_ids=tuple(candidate.candidate_refs),
        near_rows_hamming_le_1=tuple(candidate.near_rows_hamming_le_1),
        near_rows_hamming_le_2=tuple(candidate.near_rows_hamming_le_2),
        total_matching_bits=candidate.total_matching_bits,
        total_comparable_bits=candidate.total_comparable_bits,
        best_contiguous_equal_bit_block=candidate.best_contiguous_equal_bit_block,
        residual_reduction_rows=_as_str_tuple(
            residual_summary.get("residual_reduction_rows")
        ),
        solved_rows_where_visible_columns_fail=_as_str_tuple(
            complementarity_summary.get("solved_rows_where_visible_columns_fail")
        ),
        distinct_visible_trace_value=_as_bool(
            redundancy_summary.get("adds_distinct_visible_trace_value")
        ),
    )


def _has_public_fit_evidence(
    candidate: CandidateRecord, evidence: PublicCandidateEvidence
) -> bool:
    return any(
        [
            bool(evidence.matched_rows),
            bool(evidence.near_rows_hamming_le_1),
            bool(evidence.near_rows_hamming_le_2),
            bool(candidate.stable_matching_slices),
            bool(evidence.residual_reduction_rows),
            bool(evidence.solved_rows_where_visible_columns_fail),
            evidence.total_matching_bits > 0,
        ]
    )


def _has_coverage_fallback_lineage(plan: CandidatePlan) -> bool:
    return (
        plan.coverage_required
        or "coverage" in plan.seed_kinds
        or "bounded_search_coverage" in plan.inclusion_bases
    )


def _is_exact_observed_out_match(evidence: PublicCandidateEvidence) -> bool:
    return bool(evidence.matched_rows) and not evidence.excluded_rows


def _has_strong_stable_partial_evidence(evidence: PublicCandidateEvidence) -> bool:
    if len(evidence.excluded_rows) > 1:
        return False
    if len(evidence.near_rows_hamming_le_1) >= max(1, len(evidence.matched_rows)):
        return True
    return evidence.best_contiguous_equal_bit_block >= 6 and bool(evidence.matched_rows)


def _has_residual_progress(evidence: PublicCandidateEvidence) -> bool:
    return bool(evidence.residual_reduction_rows) and len(evidence.excluded_rows) <= 1


def _coverage_fallback_decision(
    *,
    plan: CandidatePlan,
    evidence: PublicCandidateEvidence,
    chosen_same_slot_ids: list[str],
    materialized_public_evidence_ids: set[str],
    policy: dict[str, object],
) -> tuple[str, str, str] | None:
    if not _has_coverage_fallback_lineage(plan):
        return None
    if not evidence.visible_trace_value:
        return (
            "reject",
            "row_failures",
            f"{plan.label} has coverage lineage but no public visible-trace value",
        )
    if evidence.excluded_rows and not policy.get("allow_coverage_with_excluded_rows"):
        return (
            "reject",
            "row_failures",
            f"{plan.label} coverage lineage is deferred because it has excluded rows",
        )
    if chosen_same_slot_ids and any(
        candidate_id in materialized_public_evidence_ids
        for candidate_id in chosen_same_slot_ids
    ):
        return (
            "reject",
            "redundant",
            f"{plan.label} coverage lineage is superseded by stronger public evidence in the same slot",
        )
    if plan.coverage_required:
        return (
            "materialize",
            "strong_fit",
            f"{plan.label} advances required bounded coverage lineage without claiming observed support",
        )
    if not evidence.excluded_rows:
        return (
            "materialize",
            "strong_fit",
            f"{plan.label} advances sparse bounded coverage lineage without claiming observed support",
        )
    return None


def plan_deduction(
    deduction_input: DeductionInputPublic,
    *,
    candidate_plans: list[CandidatePlan],
) -> DeductionOutput:
    candidate_output = deduction_input.candidate_output
    policy = deduction_input.materialization_policy
    plan_map = {plan.candidate_id: plan for plan in candidate_plans}
    evidence_map = {
        candidate.candidate_id: _public_evidence_from_candidate(candidate)
        for candidate in candidate_output.candidates
    }
    trace_values = [
        VisibleTraceValue(
            candidate_id=evidence.candidate_id,
            values=evidence.visible_trace_value,
            mechanism_key=_candidate_slot_key(plan_map[evidence.candidate_id]),
            matched_rows=evidence.matched_rows,
        )
        for evidence in evidence_map.values()
    ]
    trace_value_map = {
        trace_value.candidate_id: trace_value for trace_value in trace_values
    }
    redundant_groups = find_redundant_groups(trace_values)
    redundant_with: dict[str, list[str]] = {}
    for group in redundant_groups:
        for candidate_id in group:
            redundant_with[candidate_id] = [
                other_candidate_id
                for other_candidate_id in group
                if other_candidate_id != candidate_id
                and _is_same_slot(
                    plan_map[candidate_id],
                    evidence_map[candidate_id],
                    plan_map[other_candidate_id],
                    evidence_map[other_candidate_id],
                )
            ]

    decisions: list[CandidateDecision] = []
    groups: list[MaterializationGroup] = []
    materialized_ids: list[str] = []
    rejected_ids: list[str] = []
    slot_counts: dict[tuple[tuple[str, ...], str], int] = {}
    materialized_public_evidence_ids: set[str] = set()
    decision_counter = 1
    group_counter = 1

    all_fit_pairs = {
        evidence.candidate_id: (
            set(evidence.matched_rows),
            set(evidence.excluded_rows),
            evidence.visible_trace_value,
        )
        for evidence in evidence_map.values()
    }

    for candidate in candidate_output.candidates:
        evidence = evidence_map[candidate.candidate_id]
        plan = plan_map[candidate.candidate_id]
        slot_key = _candidate_slot_key(plan)
        slot_counts.setdefault(slot_key, 0)
        matched = set(evidence.matched_rows)
        excluded = set(evidence.excluded_rows)
        slot_peer_ids = [
            other_candidate_id
            for other_candidate_id, other_plan in plan_map.items()
            if other_candidate_id != candidate.candidate_id
            and _is_same_slot(
                plan,
                evidence,
                other_plan,
                evidence_map[other_candidate_id],
            )
        ]
        others = [
            all_fit_pairs[other_candidate_id] for other_candidate_id in slot_peer_ids
        ]
        chosen_in_slot = [
            candidate_id
            for candidate_id in materialized_ids
            if _is_same_slot(
                plan,
                evidence,
                plan_map[candidate_id],
                evidence_map[candidate_id],
            )
        ]
        chosen_evidence_in_slot = [
            evidence_map[candidate_id] for candidate_id in chosen_in_slot
        ]
        chosen_same_slot_ids = [
            candidate_id
            for candidate_id in materialized_ids
            if _candidate_slot_key(plan_map[candidate_id]) == slot_key
        ]
        mandatory_coverage = _has_mandatory_visible_trace_coverage(
            evidence, chosen_evidence_in_slot
        )
        has_distinct_trace = has_distinct_visible_trace(
            trace_value_map[candidate.candidate_id],
            [trace_value_map[candidate_id] for candidate_id in chosen_in_slot],
        )
        stronger_redundant_peer = next(
            (
                candidate_id
                for candidate_id in _sorted_slot_candidates(
                    redundant_with.get(candidate.candidate_id, []),
                    plan_map=plan_map,
                    evidence_map=evidence_map,
                )
                if candidate_id in materialized_ids
            ),
            None,
        )
        has_public_evidence = _has_public_fit_evidence(candidate, evidence)
        has_coverage_fallback = _has_coverage_fallback_lineage(plan)
        basis: str
        decision: str
        justification: str

        if not has_public_evidence and not has_coverage_fallback:
            decision = "reject"
            basis = "row_failures"
            justification = (
                f"{candidate.label} has no public fit evidence or coverage lineage"
            )
        elif stronger_redundant_peer is not None:
            decision = "reject"
            basis = "redundant"
            justification = f"{candidate.label} adds no new visible-trace value beyond a stronger shown alternative"
        elif slot_counts[slot_key] >= MAX_AMBIGUITY_PER_SLOT and not mandatory_coverage:
            decision = "reject"
            basis = "weaker_than_alternatives"
            justification = (
                f"{candidate.label} falls inside an already-saturated ambiguity slot"
            )
        elif _is_exact_observed_out_match(evidence):
            decision = "materialize"
            basis = "strong_fit"
            justification = (
                f"{candidate.label} exactly matches observed OUT on all visible rows"
            )
        elif mandatory_coverage and not excluded:
            decision = "materialize"
            basis = "strong_fit"
            justification = (
                f"{candidate.label} is needed to preserve visible-trace coverage"
            )
        elif _has_residual_progress(evidence):
            decision = "materialize"
            basis = "distinct_intermediate"
            justification = f"{candidate.label} reduces residual complexity against visible diff columns"
        elif _has_strong_stable_partial_evidence(evidence):
            decision = "materialize"
            basis = "distinct_intermediate"
            justification = f"{candidate.label} has strong stable partial evidence against observed OUT"
        elif len(excluded) == 1 and has_distinct_trace:
            decision = "materialize"
            basis = "distinct_intermediate"
            justification = f"{candidate.label} keeps a distinct next-step visible trace despite one excluded row"
        elif (
            len(excluded) <= 1
            and chosen_in_slot
            and len(chosen_in_slot) < MAX_AMBIGUITY_PER_SLOT
            and slot_peer_ids
            and DominanceComparator.is_non_dominated(
                matched,
                excluded,
                evidence.visible_trace_value,
                others,
            )
            and (
                has_distinct_trace
                or bool(
                    matched
                    - {
                        row_id
                        for chosen in chosen_evidence_in_slot
                        for row_id in chosen.matched_rows
                    }
                )
            )
        ):
            decision = "materialize"
            basis = "useful_ambiguity"
            justification = f"{candidate.label} remains a non-dominated ambiguity alternative in its slot"
        elif (
            coverage_decision := _coverage_fallback_decision(
                plan=plan,
                evidence=evidence,
                chosen_same_slot_ids=chosen_same_slot_ids,
                materialized_public_evidence_ids=materialized_public_evidence_ids,
                policy=policy,
            )
        ) is not None:
            decision, basis, justification = coverage_decision
        else:
            decision = "reject"
            basis = "weaker_than_alternatives" if slot_peer_ids else "row_failures"
            justification = (
                f"{candidate.label} is weaker than same-slot alternatives"
                if basis == "weaker_than_alternatives"
                else f"{candidate.label} fails too many visible rows"
            )

        if decision == "materialize":
            materialized_ids.append(candidate.candidate_id)
            slot_counts[slot_key] += 1
            if has_public_evidence and not has_coverage_fallback:
                materialized_public_evidence_ids.add(candidate.candidate_id)
            groups.append(
                MaterializationGroup(
                    group_id=ids.make_group_id(group_counter),
                    candidate_ids=[candidate.candidate_id],
                    group_basis=(
                        "shared_visible_trace_value"
                        if basis == "distinct_intermediate"
                        else "single_best_path"
                    ),
                    observation_refs=candidate.observation_refs,
                    candidate_refs=candidate.candidate_refs,
                    justification=justification,
                )
            )
            group_counter += 1
        else:
            rejected_ids.append(candidate.candidate_id)

        decisions.append(
            CandidateDecision(
                decision_id=ids.make_decision_id(decision_counter),
                candidate_id=candidate.candidate_id,
                decision=decision,
                decision_basis=basis,
                observation_refs=candidate.observation_refs,
                candidate_refs=candidate.candidate_refs,
                supported_rows=candidate.matched_rows,
                excluded_rows=candidate.excluded_rows,
                justification=justification,
            )
        )
        decision_counter += 1

    ambiguity_groups: dict[tuple[tuple[str, ...], str], list[str]] = {}
    for candidate_id in materialized_ids:
        slot_key = _candidate_slot_key(plan_map[candidate_id])
        ambiguity_groups.setdefault(slot_key, []).append(candidate_id)
    for slot_candidates in ambiguity_groups.values():
        if len(slot_candidates) < 2:
            continue
        slot_candidates = sorted(
            slot_candidates,
            key=lambda candidate_id: _slot_rank_key(
                candidate_id,
                plan_map=plan_map,
                evidence_map=evidence_map,
            ),
        )[:MAX_AMBIGUITY_PER_SLOT]
        candidate_lookup = {
            candidate.candidate_id: candidate
            for candidate in candidate_output.candidates
        }
        groups.append(
            MaterializationGroup(
                group_id=ids.make_group_id(group_counter),
                candidate_ids=slot_candidates,
                group_basis="useful_ambiguity_set",
                observation_refs=sorted(
                    {
                        ref
                        for candidate_id in slot_candidates
                        for ref in candidate_lookup[candidate_id].observation_refs
                    },
                    key=ids.sort_ref_key,
                ),
                candidate_refs=sorted(
                    {
                        ref
                        for candidate_id in slot_candidates
                        for ref in candidate_lookup[candidate_id].candidate_refs
                    },
                    key=ids.sort_ref_key,
                ),
                justification="slot-preserving ambiguity kept deterministically",
            )
        )
        group_counter += 1

    materialized_ids = sorted(
        materialized_ids,
        key=lambda candidate_id: (
            not plan_map[candidate_id].coverage_required,
            plan_map[candidate_id].shown_order,
        ),
    )

    symbolic_observation_refs = sorted(
        {ref for decision in decisions for ref in decision.observation_refs},
        key=ids.sort_ref_key,
    )
    symbolic_candidate_refs = sorted(
        {ref for decision in decisions for ref in decision.candidate_refs},
        key=ids.sort_ref_key,
    )
    symbolic = SymbolicJustification(
        observation_refs=symbolic_observation_refs,
        candidate_refs=symbolic_candidate_refs,
        statement=(
            f"Materialized {len(materialized_ids)} candidate(s) and rejected {len(rejected_ids)} candidate(s) using visible-trace comparison and slot-based ambiguity control."
        ),
    )
    return DeductionOutput(
        step_id=candidate_output.step_id,
        materialized_candidate_ids=materialized_ids,
        rejected_candidate_ids=rejected_ids,
        candidate_decisions=decisions,
        materialization_groups=groups,
        symbolic_justification=symbolic,
    )
