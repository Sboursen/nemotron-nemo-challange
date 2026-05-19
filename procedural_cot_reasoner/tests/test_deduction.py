"""Deduction behavior tests."""

from __future__ import annotations

from ..candidates.plan import CandidatePlan
from ..contracts.schemas import (
    CandidateOutput,
    CandidateRecord,
    DeductionInputPublic,
    ObservationOutput,
)
from ..deduction.planner import plan_deduction


def _deduction_input(candidate_output: CandidateOutput) -> DeductionInputPublic:
    return DeductionInputPublic(
        step_id=candidate_output.step_id,
        columns={"IN": [], "OUT": []},
        observation=ObservationOutput(
            step_id=candidate_output.step_id,
            step_kind="composition",
            detector_records=[],
            relation_records=[],
            pattern_claims=[],
            operation_hypotheses=[],
            candidate_seeds=[],
        ),
        candidate_output=candidate_output,
    )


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
    seed_kinds: list[str] | None = None,
    inclusion_bases: list[str] | None = None,
    near_rows_hamming_le_1: list[str] | None = None,
    near_rows_hamming_le_2: list[str] | None = None,
    residual_reduction_rows: list[str] | None = None,
    solved_rows_where_visible_columns_fail: list[str] | None = None,
    stable_matching_slices: list[dict[str, object]] | None = None,
    total_matching_bits: int | None = None,
    best_contiguous_equal_bit_block: int | None = None,
    adds_distinct_visible_trace_value: bool = True,
    coverage_required: bool = False,
) -> tuple[CandidatePlan, CandidateRecord]:
    near_rows_hamming_le_1 = near_rows_hamming_le_1 or matched_rows
    near_rows_hamming_le_2 = near_rows_hamming_le_2 or matched_rows
    residual_reduction_rows = residual_reduction_rows or []
    solved_rows_where_visible_columns_fail = (
        solved_rows_where_visible_columns_fail or matched_rows
    )
    total_matching_bits = (
        len(matched_rows) * 8 if total_matching_bits is None else total_matching_bits
    )
    best_contiguous_equal_bit_block = (
        (8 if matched_rows else 0)
        if best_contiguous_equal_bit_block is None
        else best_contiguous_equal_bit_block
    )
    return (
        CandidatePlan(
            candidate_id=candidate_id,
            label=label,
            expression=expression,
            seed_refs=[f"S{shown_order}"],
            observation_refs=["C1", "H1", "P1"],
            shown_order=shown_order,
            seed_kinds=seed_kinds or ["hypothesis_derived"],
            inclusion_bases=inclusion_bases or ["mechanism"],
            coverage_required=coverage_required,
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
            near_rows_hamming_le_1=near_rows_hamming_le_1,
            near_rows_hamming_le_2=near_rows_hamming_le_2,
            total_matching_bits=total_matching_bits,
            total_comparable_bits=(len(matched_rows) + len(excluded_rows)) * 8,
            best_contiguous_equal_bit_block=best_contiguous_equal_bit_block,
            stable_matching_slices=stable_matching_slices or [],
            residual_summary={"residual_reduction_rows": residual_reduction_rows},
            redundancy_summary={
                "adds_distinct_visible_trace_value": adds_distinct_visible_trace_value
            },
            complementarity_summary={
                "solved_rows_where_visible_columns_fail": solved_rows_where_visible_columns_fail
            },
            materialization_value_summary={
                "visible_trace_value": list(visible_trace_value),
                "adds_distinct_visible_trace_value": adds_distinct_visible_trace_value,
            },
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
    deduction = plan_deduction(
        _deduction_input(candidate_output),
        candidate_plans=candidate_plans,
    )
    assert deduction.candidate_decisions[0].decision_basis == "distinct_intermediate"
    assert deduction.materialization_groups
    assert deduction.symbolic_justification.candidate_refs == ["CR1"]


def test_strongest_candidate_rejects_dominated_alternative() -> None:
    plan1, record1 = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_1", "Row_2"],
        excluded_rows=[],
        visible_trace_value=("1", "0", "1"),
        shown_order=1,
        candidate_ref="CR1",
    )
    plan2, record2 = _build_candidate_case(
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
        _deduction_input(
            CandidateOutput(
                step_id="Step_2",
                candidate_pattern_records=[],
                candidate_relation_records=[],
                candidates=[record1, record2],
            )
        ),
        candidate_plans=[plan1, plan2],
    )
    assert deduction.materialized_candidate_ids == ["Step_2_Cand_1"]
    assert deduction.rejected_candidate_ids == ["Step_2_Cand_2"]
    assert deduction.candidate_decisions[1].decision_basis == "weaker_than_alternatives"


def test_two_non_dominated_candidates_share_useful_ambiguity_group() -> None:
    plan1, record1 = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_1"],
        excluded_rows=["Row_2"],
        visible_trace_value=("1", "0", "1"),
        shown_order=1,
        candidate_ref="CR1",
    )
    plan2, record2 = _build_candidate_case(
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
        _deduction_input(
            CandidateOutput(
                step_id="Step_2",
                candidate_pattern_records=[],
                candidate_relation_records=[],
                candidates=[record1, record2],
            )
        ),
        candidate_plans=[plan1, plan2],
    )
    assert deduction.materialized_candidate_ids == ["Step_2_Cand_1", "Step_2_Cand_2"]
    assert any(
        group.group_basis == "useful_ambiguity_set"
        for group in deduction.materialization_groups
    )


def test_redundant_candidate_with_same_visible_trace_is_rejected() -> None:
    plan1, record1 = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_1"],
        excluded_rows=[],
        visible_trace_value=("1", "0"),
        shown_order=1,
        candidate_ref="CR1",
    )
    plan2, record2 = _build_candidate_case(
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
        _deduction_input(
            CandidateOutput(
                step_id="Step_2",
                candidate_pattern_records=[],
                candidate_relation_records=[],
                candidates=[record1, record2],
            )
        ),
        candidate_plans=[plan1, plan2],
    )
    assert deduction.candidate_decisions[1].decision_basis == "redundant"


def test_contradiction_heavy_candidate_is_rejected() -> None:
    plan1, record1 = _build_candidate_case(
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
        _deduction_input(
            CandidateOutput(
                step_id="Step_2",
                candidate_pattern_records=[],
                candidate_relation_records=[],
                candidates=[record1],
            )
        ),
        candidate_plans=[plan1],
    )
    assert deduction.materialized_candidate_ids == []
    assert deduction.rejected_candidate_ids == ["Step_2_Cand_1"]


def test_deduction_group_construction_is_deterministic() -> None:
    plan1, record1 = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_1"],
        excluded_rows=["Row_2"],
        visible_trace_value=("1", "0", "1"),
        shown_order=1,
        candidate_ref="CR1",
    )
    plan2, record2 = _build_candidate_case(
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
        _deduction_input(
            CandidateOutput(
                step_id="Step_2",
                candidate_pattern_records=[],
                candidate_relation_records=[],
                candidates=[record1, record2],
            )
        ),
        candidate_plans=[plan1, plan2],
    )
    second = plan_deduction(
        _deduction_input(
            CandidateOutput(
                step_id="Step_2",
                candidate_pattern_records=[],
                candidate_relation_records=[],
                candidates=[record1, record2],
            )
        ),
        candidate_plans=[plan1, plan2],
    )
    assert first.candidate_decisions == second.candidate_decisions
    assert first.materialization_groups == second.materialization_groups


def test_ambiguity_slot_caps_materialization_at_two_candidates() -> None:
    plan1, record1 = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_1"],
        excluded_rows=[],
        visible_trace_value=("1", "0"),
        shown_order=1,
        candidate_ref="CR1",
    )
    plan2, record2 = _build_candidate_case(
        candidate_id="Step_2_Cand_2",
        label="Candidate 2",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_1"],
        excluded_rows=["Row_2"],
        visible_trace_value=("0", "1", "1"),
        shown_order=2,
        candidate_ref="CR2",
    )
    plan3, record3 = _build_candidate_case(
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
        _deduction_input(
            CandidateOutput(
                step_id="Step_2",
                candidate_pattern_records=[],
                candidate_relation_records=[],
                candidates=[record1, record2, record3],
            )
        ),
        candidate_plans=[plan1, plan2, plan3],
    )
    assert deduction.materialized_candidate_ids == ["Step_2_Cand_1", "Step_2_Cand_2"]
    assert deduction.candidate_decisions[2].decision_basis == "weaker_than_alternatives"


def test_mandatory_visible_trace_coverage_materializes_clean_same_slot_candidate() -> (
    None
):
    plan1, record1 = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=["Row_0"],
        excluded_rows=["Row_1"],
        visible_trace_value=("1", "0"),
        shown_order=1,
        candidate_ref="CR1",
    )
    plan2, record2 = _build_candidate_case(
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
        _deduction_input(
            CandidateOutput(
                step_id="Step_2",
                candidate_pattern_records=[],
                candidate_relation_records=[],
                candidates=[record1, record2],
            )
        ),
        candidate_plans=[plan1, plan2],
    )
    assert deduction.materialized_candidate_ids == ["Step_2_Cand_1", "Step_2_Cand_2"]
    assert deduction.candidate_decisions[1].decision_basis == "strong_fit"


def test_residual_progress_materializes_from_public_candidate_evidence() -> None:
    plan, record = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=[],
        excluded_rows=["Row_0"],
        visible_trace_value=("1", "0"),
        shown_order=1,
        candidate_ref="CR1",
        near_rows_hamming_le_1=[],
        near_rows_hamming_le_2=[],
        residual_reduction_rows=["Row_0"],
        solved_rows_where_visible_columns_fail=[],
        total_matching_bits=0,
        best_contiguous_equal_bit_block=0,
    )

    deduction = plan_deduction(
        _deduction_input(
            CandidateOutput(
                step_id="Step_2",
                candidate_pattern_records=[],
                candidate_relation_records=[],
                candidates=[record],
            )
        ),
        candidate_plans=[plan],
    )

    assert deduction.materialized_candidate_ids == ["Step_2_Cand_1"]
    assert deduction.candidate_decisions[0].decision_basis == "distinct_intermediate"
    assert "residual complexity" in deduction.candidate_decisions[0].justification


def test_coverage_only_materialization_uses_sparse_lineage_explanation() -> None:
    plan, record = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=[],
        excluded_rows=[],
        visible_trace_value=("1", "0"),
        shown_order=1,
        candidate_ref="CR1",
        seed_kinds=["coverage"],
        inclusion_bases=["bounded_search_coverage"],
        near_rows_hamming_le_1=[],
        near_rows_hamming_le_2=[],
        solved_rows_where_visible_columns_fail=[],
        total_matching_bits=0,
        best_contiguous_equal_bit_block=0,
    )

    deduction = plan_deduction(
        _deduction_input(
            CandidateOutput(
                step_id="Step_2",
                candidate_pattern_records=[],
                candidate_relation_records=[],
                candidates=[record],
            )
        ),
        candidate_plans=[plan],
    )

    assert deduction.materialized_candidate_ids == ["Step_2_Cand_1"]
    assert deduction.candidate_decisions[0].decision_basis == "strong_fit"
    assert (
        "sparse bounded coverage lineage"
        in deduction.candidate_decisions[0].justification
    )


def test_coverage_fallback_is_rejected_when_same_slot_public_evidence_wins() -> None:
    public_plan, public_record = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=["Row_0", "Row_1"],
        excluded_rows=[],
        visible_trace_value=("1", "0"),
        shown_order=1,
        candidate_ref="CR1",
    )
    coverage_plan, coverage_record = _build_candidate_case(
        candidate_id="Step_2_Cand_2",
        label="Candidate 2",
        expression="XOR(B,A)",
        matched_rows=[],
        excluded_rows=[],
        visible_trace_value=("0", "1"),
        shown_order=2,
        candidate_ref="CR2",
        seed_kinds=["coverage"],
        inclusion_bases=["bounded_search_coverage"],
        near_rows_hamming_le_1=[],
        near_rows_hamming_le_2=[],
        solved_rows_where_visible_columns_fail=[],
        total_matching_bits=0,
        best_contiguous_equal_bit_block=0,
        coverage_required=True,
    )

    deduction = plan_deduction(
        _deduction_input(
            CandidateOutput(
                step_id="Step_2",
                candidate_pattern_records=[],
                candidate_relation_records=[],
                candidates=[public_record, coverage_record],
            )
        ),
        candidate_plans=[public_plan, coverage_plan],
    )

    assert deduction.materialized_candidate_ids == ["Step_2_Cand_1"]
    assert deduction.rejected_candidate_ids == ["Step_2_Cand_2"]
    assert deduction.candidate_decisions[1].decision_basis == "redundant"


def test_required_coverage_lineage_with_exclusions_is_deferred_by_default() -> None:
    plan, record = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=[],
        excluded_rows=["Row_0", "Row_1"],
        visible_trace_value=("1", "0"),
        shown_order=1,
        candidate_ref="CR1",
        near_rows_hamming_le_1=[],
        near_rows_hamming_le_2=[],
        solved_rows_where_visible_columns_fail=[],
        total_matching_bits=4,
        best_contiguous_equal_bit_block=2,
        coverage_required=True,
    )

    deduction = plan_deduction(
        _deduction_input(
            CandidateOutput(
                step_id="Step_2",
                candidate_pattern_records=[],
                candidate_relation_records=[],
                candidates=[record],
            )
        ),
        candidate_plans=[plan],
    )

    assert deduction.materialized_candidate_ids == []
    assert deduction.rejected_candidate_ids == ["Step_2_Cand_1"]
    assert deduction.candidate_decisions[0].decision_basis == "row_failures"
    assert "deferred" in deduction.candidate_decisions[0].justification


def test_required_coverage_materializations_are_ordered_before_optional_matches() -> (
    None
):
    optional_plan, optional_record = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="CHOICE(A,B,C)",
        matched_rows=["Row_0", "Row_1"],
        excluded_rows=[],
        visible_trace_value=("1", "0"),
        shown_order=1,
        candidate_ref="CR1",
    )
    required_plan, required_record = _build_candidate_case(
        candidate_id="Step_2_Cand_2",
        label="Candidate 2",
        expression="XOR(B,C)",
        matched_rows=[],
        excluded_rows=[],
        visible_trace_value=("0", "1"),
        shown_order=2,
        candidate_ref="CR2",
        total_matching_bits=4,
        coverage_required=True,
    )

    deduction = plan_deduction(
        _deduction_input(
            CandidateOutput(
                step_id="Step_2",
                candidate_pattern_records=[],
                candidate_relation_records=[],
                candidates=[optional_record, required_record],
            )
        ),
        candidate_plans=[optional_plan, required_plan],
    )

    assert deduction.materialized_candidate_ids == [
        "Step_2_Cand_2",
        "Step_2_Cand_1",
    ]
    assert [decision.candidate_id for decision in deduction.candidate_decisions] == [
        "Step_2_Cand_1",
        "Step_2_Cand_2",
    ]


def test_candidate_with_no_public_evidence_or_coverage_is_rejected() -> None:
    plan, record = _build_candidate_case(
        candidate_id="Step_2_Cand_1",
        label="Candidate 1",
        expression="XOR(A,B)",
        matched_rows=[],
        excluded_rows=[],
        visible_trace_value=("1", "0"),
        shown_order=1,
        candidate_ref="CR1",
        near_rows_hamming_le_1=[],
        near_rows_hamming_le_2=[],
        solved_rows_where_visible_columns_fail=[],
        total_matching_bits=0,
        best_contiguous_equal_bit_block=0,
    )

    deduction = plan_deduction(
        _deduction_input(
            CandidateOutput(
                step_id="Step_2",
                candidate_pattern_records=[],
                candidate_relation_records=[],
                candidates=[record],
            )
        ),
        candidate_plans=[plan],
    )

    assert deduction.materialized_candidate_ids == []
    assert deduction.rejected_candidate_ids == ["Step_2_Cand_1"]
    assert deduction.candidate_decisions[0].decision_basis == "row_failures"
