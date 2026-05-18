"""Deduction behavior tests."""

from __future__ import annotations

from ..candidates.plan import CandidateFitAssessment, CandidatePlan
from ..contracts.schemas import CandidateOutput, CandidateRecord
from ..deduction.planner import plan_deduction


def _build_candidate_case(
    *,
    candidate_id: str,
    label: str,
    expression: str,
    matched_rows: list[str],
    excluded_rows: list[str],
    visible_trace_value: tuple[str, ...],
    shown_order: int,
    candidate_ref: str,
) -> tuple[CandidatePlan, CandidateRecord, CandidateFitAssessment]:
    return (
        CandidatePlan(
            candidate_id=candidate_id,
            label=label,
            expression=expression,
            seed_refs=[f"S{shown_order}"],
            observation_refs=["C1", "H1", "P1"],
            shown_order=shown_order,
        ),
        CandidateRecord(
            candidate_id=candidate_id,
            label=label,
            expression=expression,
            seed_refs=[f"S{shown_order}"],
            observation_refs=["C1", "H1", "P1"],
            candidate_refs=[candidate_ref],
            matched_rows=matched_rows,
            excluded_rows=excluded_rows,
            matched_examples=[],
            excluded_examples=[],
            symbolic_relation="row comparison",
            fit_explanation="candidate behavior is summarized from visible-row agreement",
            materialization_value="would expose a grounded intermediate",
        ),
        CandidateFitAssessment(
            candidate_id=candidate_id,
            fit_classification=(
                "strong_fit"
                if not excluded_rows
                else "near_fit"
                if len(excluded_rows) == 1
                else "partial_fit"
            ),
            visible_trace_value=visible_trace_value,
            target_value=None,
            matched_rows=tuple(matched_rows),
            excluded_rows=tuple(excluded_rows),
            candidate_ref_ids=(candidate_ref,),
        ),
    )


def test_distinct_intermediate_path_exists() -> None:
    candidate_plans = [
        CandidatePlan(
            candidate_id="Step_2_Cand_1",
            label="Candidate 1",
            expression="XOR(A,B)",
            seed_refs=["S1"],
            observation_refs=["C1", "H1", "P1"],
            shown_order=1,
        )
    ]
    candidate_output = CandidateOutput(
        step_id="Step_2",
        candidate_pattern_records=[],
        candidate_relation_records=[],
        candidates=[
            CandidateRecord(
                candidate_id="Step_2_Cand_1",
                label="Candidate 1",
                expression="XOR(A,B)",
                seed_refs=["S1"],
                observation_refs=["C1", "H1", "P1"],
                candidate_refs=["CR1"],
                matched_rows=["Row_0", "Row_1"],
                excluded_rows=["Row_2"],
                matched_examples=[],
                excluded_examples=[],
                symbolic_relation="row comparison",
                fit_explanation="candidate behavior is summarized from visible-row agreement",
                materialization_value="would preserve a useful near-match for next-step comparison",
            )
        ],
    )
    assessments = [
        CandidateFitAssessment(
            candidate_id="Step_2_Cand_1",
            fit_classification="near_fit",
            visible_trace_value=("1", "0", "1"),
            target_value=None,
            matched_rows=("Row_0", "Row_1"),
            excluded_rows=("Row_2",),
            candidate_ref_ids=("CR1",),
        )
    ]
    deduction = plan_deduction(candidate_plans, candidate_output, assessments)
    assert deduction.candidate_decisions[0].decision_basis == "distinct_intermediate"
    assert deduction.materialization_groups
    assert deduction.symbolic_justification.candidate_refs == ["CR1"]


def test_strongest_candidate_rejects_dominated_alternative() -> None:
    plan1, record1, assessment1 = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_1", "Row_2"],
        excluded_rows=[],
        visible_trace_value=("1", "0", "1"),
        shown_order=1,
        candidate_ref="CR1",
    )
    plan2, record2, assessment2 = _build_candidate_case(
        candidate_id="Step_2_Cand_2",
        label="Candidate 2",
        expression="XOR(B,A)",
        matched_rows=["Row_0"],
        excluded_rows=["Row_1", "Row_2"],
        visible_trace_value=("1", "1", "0"),
        shown_order=2,
        candidate_ref="CR2",
    )
    deduction = plan_deduction(
        [plan1, plan2],
        CandidateOutput(
            step_id="Step_2",
            candidate_pattern_records=[],
            candidate_relation_records=[],
            candidates=[record1, record2],
        ),
        [assessment1, assessment2],
    )
    assert deduction.materialized_candidate_ids == ["Step_2_Cand_1"]
    assert deduction.rejected_candidate_ids == ["Step_2_Cand_2"]
    assert deduction.candidate_decisions[1].decision_basis == "weaker_than_alternatives"


def test_two_non_dominated_candidates_share_useful_ambiguity_group() -> None:
    plan1, record1, assessment1 = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_1"],
        excluded_rows=["Row_2"],
        visible_trace_value=("1", "0", "1"),
        shown_order=1,
        candidate_ref="CR1",
    )
    plan2, record2, assessment2 = _build_candidate_case(
        candidate_id="Step_2_Cand_2",
        label="Candidate 2",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_2"],
        excluded_rows=["Row_1"],
        visible_trace_value=("1", "1", "0"),
        shown_order=2,
        candidate_ref="CR2",
    )
    deduction = plan_deduction(
        [plan1, plan2],
        CandidateOutput(
            step_id="Step_2",
            candidate_pattern_records=[],
            candidate_relation_records=[],
            candidates=[record1, record2],
        ),
        [assessment1, assessment2],
    )
    assert deduction.materialized_candidate_ids == ["Step_2_Cand_1", "Step_2_Cand_2"]
    assert any(
        group.group_basis == "useful_ambiguity_set"
        for group in deduction.materialization_groups
    )


def test_redundant_candidate_with_same_visible_trace_is_rejected() -> None:
    plan1, record1, assessment1 = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_1"],
        excluded_rows=[],
        visible_trace_value=("1", "0"),
        shown_order=1,
        candidate_ref="CR1",
    )
    plan2, record2, assessment2 = _build_candidate_case(
        candidate_id="Step_2_Cand_2",
        label="Candidate 2",
        expression="XOR(A,B)",
        matched_rows=["Row_0"],
        excluded_rows=["Row_1"],
        visible_trace_value=("1", "0"),
        shown_order=2,
        candidate_ref="CR2",
    )
    deduction = plan_deduction(
        [plan1, plan2],
        CandidateOutput(
            step_id="Step_2",
            candidate_pattern_records=[],
            candidate_relation_records=[],
            candidates=[record1, record2],
        ),
        [assessment1, assessment2],
    )
    assert deduction.candidate_decisions[1].decision_basis == "redundant"


def test_contradiction_heavy_candidate_is_rejected() -> None:
    plan1, record1, assessment1 = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=["Row_0"],
        excluded_rows=["Row_1", "Row_2"],
        visible_trace_value=("1", "0", "0"),
        shown_order=1,
        candidate_ref="CR1",
    )
    deduction = plan_deduction(
        [plan1],
        CandidateOutput(
            step_id="Step_2",
            candidate_pattern_records=[],
            candidate_relation_records=[],
            candidates=[record1],
        ),
        [assessment1],
    )
    assert deduction.materialized_candidate_ids == []
    assert deduction.rejected_candidate_ids == ["Step_2_Cand_1"]


def test_deduction_group_construction_is_deterministic() -> None:
    plan1, record1, assessment1 = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_1"],
        excluded_rows=["Row_2"],
        visible_trace_value=("1", "0", "1"),
        shown_order=1,
        candidate_ref="CR1",
    )
    plan2, record2, assessment2 = _build_candidate_case(
        candidate_id="Step_2_Cand_2",
        label="Candidate 2",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_2"],
        excluded_rows=["Row_1"],
        visible_trace_value=("1", "1", "0"),
        shown_order=2,
        candidate_ref="CR2",
    )
    first = plan_deduction(
        [plan1, plan2],
        CandidateOutput(
            step_id="Step_2",
            candidate_pattern_records=[],
            candidate_relation_records=[],
            candidates=[record1, record2],
        ),
        [assessment1, assessment2],
    )
    second = plan_deduction(
        [plan1, plan2],
        CandidateOutput(
            step_id="Step_2",
            candidate_pattern_records=[],
            candidate_relation_records=[],
            candidates=[record1, record2],
        ),
        [assessment1, assessment2],
    )
    assert first.candidate_decisions == second.candidate_decisions
    assert first.materialization_groups == second.materialization_groups


def test_ambiguity_slot_caps_materialization_at_two_candidates() -> None:
    plan1, record1, assessment1 = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_1"],
        excluded_rows=[],
        visible_trace_value=("1", "0"),
        shown_order=1,
        candidate_ref="CR1",
    )
    plan2, record2, assessment2 = _build_candidate_case(
        candidate_id="Step_2_Cand_2",
        label="Candidate 2",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_1"],
        excluded_rows=["Row_2"],
        visible_trace_value=("0", "1", "1"),
        shown_order=2,
        candidate_ref="CR2",
    )
    plan3, record3, assessment3 = _build_candidate_case(
        candidate_id="Step_2_Cand_3",
        label="Candidate 3",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_1"],
        excluded_rows=["Row_3"],
        visible_trace_value=("1", "1", "0"),
        shown_order=3,
        candidate_ref="CR3",
    )
    deduction = plan_deduction(
        [plan1, plan2, plan3],
        CandidateOutput(
            step_id="Step_2",
            candidate_pattern_records=[],
            candidate_relation_records=[],
            candidates=[record1, record2, record3],
        ),
        [assessment1, assessment2, assessment3],
    )
    assert deduction.materialized_candidate_ids == ["Step_2_Cand_1", "Step_2_Cand_2"]
    assert deduction.candidate_decisions[2].decision_basis == "weaker_than_alternatives"


def test_mandatory_visible_trace_coverage_materializes_clean_same_slot_candidate() -> (
    None
):
    plan1, record1, assessment1 = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=["Row_0"],
        excluded_rows=["Row_1"],
        visible_trace_value=("1", "0"),
        shown_order=1,
        candidate_ref="CR1",
    )
    plan2, record2, assessment2 = _build_candidate_case(
        candidate_id="Step_2_Cand_2",
        label="Candidate 2",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_1"],
        excluded_rows=[],
        visible_trace_value=("1", "1"),
        shown_order=2,
        candidate_ref="CR2",
    )
    deduction = plan_deduction(
        [plan1, plan2],
        CandidateOutput(
            step_id="Step_2",
            candidate_pattern_records=[],
            candidate_relation_records=[],
            candidates=[record1, record2],
        ),
        [assessment1, assessment2],
    )
    assert deduction.materialized_candidate_ids == ["Step_2_Cand_1", "Step_2_Cand_2"]
    assert deduction.candidate_decisions[1].decision_basis == "strong_fit"
