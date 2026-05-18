"""Role-aware deduction planner."""

from __future__ import annotations

from ..candidates.plan import CandidateFitAssessment, CandidatePlan
from ..contracts import ids
from ..contracts.schemas import (
    CandidateDecision,
    CandidateOutput,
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


def _candidate_slot_key(plan: CandidatePlan) -> tuple[tuple[str, ...], str]:
    parsed = parse_expression(plan.expression)
    return tuple(sorted(parsed.arguments)), parsed.base_operator


def _matched_row_overlap(
    assessment: CandidateFitAssessment, other_assessment: CandidateFitAssessment
) -> bool:
    return bool(set(assessment.matched_rows) & set(other_assessment.matched_rows))


def _rank_key(
    plan: CandidatePlan, assessment: CandidateFitAssessment
) -> tuple[int, int, int]:
    return (
        len(assessment.excluded_rows),
        -len(assessment.matched_rows),
        plan.shown_order,
    )


def _is_same_slot(
    plan: CandidatePlan,
    assessment: CandidateFitAssessment,
    other_plan: CandidatePlan,
    other_assessment: CandidateFitAssessment,
) -> bool:
    if _candidate_slot_key(plan) != _candidate_slot_key(other_plan):
        return False
    return _matched_row_overlap(assessment, other_assessment)


def _slot_rank_key(
    candidate_id: str,
    *,
    plan_map: dict[str, CandidatePlan],
    assessment_map: dict[str, CandidateFitAssessment],
) -> tuple[int, int, int]:
    assessment = assessment_map[candidate_id]
    plan = plan_map[candidate_id]
    return (
        len(assessment.excluded_rows),
        -len(assessment.matched_rows),
        plan.shown_order,
    )


def _has_mandatory_visible_trace_coverage(
    assessment: CandidateFitAssessment,
    chosen_assessments: list[CandidateFitAssessment],
) -> bool:
    if not assessment.matched_rows:
        return False
    covered_rows = {
        row_id for chosen in chosen_assessments for row_id in chosen.matched_rows
    }
    return bool(set(assessment.matched_rows) - covered_rows)


def _sorted_slot_candidates(
    candidate_ids: list[str],
    *,
    plan_map: dict[str, CandidatePlan],
    assessment_map: dict[str, CandidateFitAssessment],
) -> list[str]:
    return sorted(
        candidate_ids,
        key=lambda candidate_id: _rank_key(
            plan_map[candidate_id], assessment_map[candidate_id]
        ),
    )


def plan_deduction(
    candidate_plans: list[CandidatePlan],
    candidate_output: CandidateOutput,
    fit_assessments: list[CandidateFitAssessment],
) -> DeductionOutput:
    assessment_map = {
        assessment.candidate_id: assessment for assessment in fit_assessments
    }
    plan_map = {plan.candidate_id: plan for plan in candidate_plans}
    trace_values = [
        VisibleTraceValue(
            candidate_id=assessment.candidate_id,
            values=assessment.visible_trace_value,
            mechanism_key=_candidate_slot_key(plan_map[assessment.candidate_id]),
            matched_rows=assessment.matched_rows,
        )
        for assessment in fit_assessments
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
                    assessment_map[candidate_id],
                    plan_map[other_candidate_id],
                    assessment_map[other_candidate_id],
                )
            ]

    decisions: list[CandidateDecision] = []
    groups: list[MaterializationGroup] = []
    materialized_ids: list[str] = []
    rejected_ids: list[str] = []
    slot_counts: dict[tuple[tuple[str, ...], str], int] = {}
    decision_counter = 1
    group_counter = 1

    all_fit_pairs = {
        assessment.candidate_id: (
            set(assessment.matched_rows),
            set(assessment.excluded_rows),
            assessment.visible_trace_value,
        )
        for assessment in fit_assessments
    }

    for candidate in candidate_output.candidates:
        assessment = assessment_map[candidate.candidate_id]
        plan = plan_map[candidate.candidate_id]
        slot_key = _candidate_slot_key(plan)
        slot_counts.setdefault(slot_key, 0)
        matched = set(assessment.matched_rows)
        excluded = set(assessment.excluded_rows)
        slot_peer_ids = [
            other_candidate_id
            for other_candidate_id, other_plan in plan_map.items()
            if other_candidate_id != candidate.candidate_id
            and _is_same_slot(
                plan,
                assessment,
                other_plan,
                assessment_map[other_candidate_id],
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
                assessment,
                plan_map[candidate_id],
                assessment_map[candidate_id],
            )
        ]
        chosen_assessments_in_slot = [
            assessment_map[candidate_id] for candidate_id in chosen_in_slot
        ]
        mandatory_coverage = _has_mandatory_visible_trace_coverage(
            assessment, chosen_assessments_in_slot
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
                    assessment_map=assessment_map,
                )
                if candidate_id in materialized_ids
            ),
            None,
        )
        basis: str
        decision: str
        justification: str

        if stronger_redundant_peer is not None:
            decision = "reject"
            basis = "redundant"
            justification = f"{candidate.label} adds no new visible-trace value beyond a stronger shown alternative"
        elif slot_counts[slot_key] >= MAX_AMBIGUITY_PER_SLOT and not mandatory_coverage:
            decision = "reject"
            basis = "weaker_than_alternatives"
            justification = (
                f"{candidate.label} falls inside an already-saturated ambiguity slot"
            )
        elif mandatory_coverage and not excluded:
            decision = "materialize"
            basis = "strong_fit"
            justification = (
                f"{candidate.label} is needed to preserve visible-trace coverage"
            )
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
                assessment.visible_trace_value,
                others,
            )
            and (
                has_distinct_trace
                or bool(
                    matched
                    - {
                        row_id
                        for chosen in chosen_assessments_in_slot
                        for row_id in chosen.matched_rows
                    }
                )
            )
        ):
            decision = "materialize"
            basis = "useful_ambiguity"
            justification = f"{candidate.label} remains a non-dominated ambiguity alternative in its slot"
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
                assessment_map=assessment_map,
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
