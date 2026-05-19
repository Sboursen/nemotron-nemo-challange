"""Candidate planning and evaluation tests."""

from __future__ import annotations

import pytest

from ..contracts.validator import validate_candidates
from ..core.bit_ops import shl, xor_bits
from ..candidates.evaluator import evaluate_candidates
from ..candidates.planner import plan_candidates
from ..contracts.schemas import (
    CandidateOutput,
    CandidateSeed,
    DetectorRecord,
    InclusionBasis,
    ObservationOutput,
    OperationHypothesis,
    ParameterHint,
    PatternClaim,
    SeedKind,
)


def _candidate_seed(
    *,
    seed_id: str,
    expression: str,
    seed_kind: SeedKind = "hypothesis_derived",
    inclusion_basis: InclusionBasis = "mechanism",
    hypothesis_refs: list[str] | None = None,
    observation_refs: list[str] | None = None,
    supported_rows: list[str] | None = None,
    excluded_rows: list[str] | None = None,
    coverage_required: bool = False,
) -> CandidateSeed:
    operator = expression.split("(", maxsplit=1)[0]
    return CandidateSeed(
        seed_id=seed_id,
        seed_kind=seed_kind,
        inclusion_basis=inclusion_basis,
        hypothesis_refs=list(hypothesis_refs or []),
        observation_refs=list(observation_refs or []),
        operator=operator,
        arity=expression.count(",") + 1,
        source_column_ids=["Col_1", "Col_2"],
        expression=expression,
        supported_rows=list(supported_rows or []),
        excluded_rows=list(excluded_rows or []),
        coverage_required=coverage_required,
    )


def _observation_with_equivalent_seeds() -> ObservationOutput:
    return ObservationOutput(
        step_id="Step_2",
        step_kind="composition",
        detector_records=[
            DetectorRecord(
                pattern_id="P1",
                pattern_type="conditional_follow_pattern",
                source_column_ids=["Col_1", "Col_2"],
                target_column_id="OUT",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                matched_examples=[],
                excluded_examples=[],
                relationship_text="follow behavior",
                mechanism_hint="follow behavior",
            )
        ],
        relation_records=[],
        pattern_claims=[
            PatternClaim(
                claim_id="C1",
                claim_kind="interaction_pattern",
                evidence_refs=["P1"],
                source_column_ids=["Col_1", "Col_2"],
                target_column_id="OUT",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                matched_examples=[],
                excluded_examples=[],
                claim_summary="interaction pattern",
                search_hint="try XOR-like compositions",
            )
        ],
        operation_hypotheses=[
            OperationHypothesis(
                hypothesis_id="H1",
                anchor_claim_id="C1",
                name="xor-like",
                primary_family="xor",
                qualifiers=["controlled_flip"],
                parameter_hint=None,
                evidence_refs=["P1"],
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                matched_examples=[],
                excluded_examples=[],
                transformation_note="xor-like behavior",
                search_hint="instantiate XOR(Col_1,Col_2)",
            )
        ],
        candidate_seeds=[
            CandidateSeed(
                seed_id="S1",
                seed_kind="hypothesis_derived",
                inclusion_basis="mechanism",
                hypothesis_refs=["H1"],
                observation_refs=["C1", "H1", "P1"],
                operator="XOR",
                arity=2,
                source_column_ids=["Col_1", "Col_2"],
                expression="XOR(Col_2,Col_1)",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
            ),
            CandidateSeed(
                seed_id="S2",
                seed_kind="hypothesis_derived",
                inclusion_basis="mechanism",
                hypothesis_refs=["H1"],
                observation_refs=["C1", "H1", "P1"],
                operator="XOR",
                arity=2,
                source_column_ids=["Col_1", "Col_2"],
                expression="XOR(Col_1,Col_2)",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
            ),
        ],
    )


def _composition_observation(expression: str) -> ObservationOutput:
    return ObservationOutput(
        step_id="Step_2",
        step_kind="composition",
        detector_records=[],
        relation_records=[],
        pattern_claims=[],
        operation_hypotheses=[],
        candidate_seeds=[
            CandidateSeed(
                seed_id="S1",
                seed_kind="coverage",
                inclusion_basis="bounded_search_coverage",
                hypothesis_refs=[],
                observation_refs=[],
                operator=expression.split("(", maxsplit=1)[0],
                arity=2,
                source_column_ids=["Col_1", "Col_2"],
                expression=expression,
                supported_rows=[],
                excluded_rows=[],
            )
        ],
    )


def test_multiple_equivalent_seeds_merge() -> None:
    plans = plan_candidates(_observation_with_equivalent_seeds())
    assert len(plans) == 1
    assert plans[0].seed_refs == ["S1", "S2"]
    assert plans[0].expression == "XOR(Col_1,Col_2)"
    assert plans[0].hypothesis_refs == ["H1"]
    assert plans[0].observation_refs == ["C1", "H1", "P1"]
    assert plans[0].supported_rows == ["Row_0", "Row_1"]
    assert plans[0].coverage_required is False


def test_candidate_planning_sorts_seed_groups_deterministically() -> None:
    observation = ObservationOutput(
        step_id="Step_2",
        step_kind="composition",
        detector_records=[],
        relation_records=[],
        pattern_claims=[],
        operation_hypotheses=[],
        candidate_seeds=[
            _candidate_seed(
                seed_id="S4",
                expression="OR(Col_2,Col_1)",
                inclusion_basis="ambiguity_preservation",
                observation_refs=["P4"],
                supported_rows=["Row_0", "Row_1", "Row_2", "Row_3"],
            ),
            _candidate_seed(
                seed_id="S3",
                expression="AND(Col_1,Col_2)",
                seed_kind="coverage",
                inclusion_basis="bounded_search_coverage",
                coverage_required=True,
            ),
            _candidate_seed(
                seed_id="S2",
                expression="XOR(Col_1,Col_3)",
                observation_refs=["P2"],
                supported_rows=["Row_0"],
            ),
            _candidate_seed(
                seed_id="S1",
                expression="XOR(Col_2,Col_1)",
                observation_refs=["P1", "C1", "H1"],
                supported_rows=["Row_0", "Row_1", "Row_2"],
            ),
        ],
    )

    plans = plan_candidates(observation)

    assert [plan.candidate_id for plan in plans] == [
        "Step_2_Cand_1",
        "Step_2_Cand_2",
        "Step_2_Cand_3",
        "Step_2_Cand_4",
    ]
    assert [plan.expression for plan in plans] == [
        "XOR(Col_1,Col_2)",
        "XOR(Col_1,Col_3)",
        "AND(Col_1,Col_2)",
        "OR(Col_1,Col_2)",
    ]
    assert plans[0].seed_refs == ["S1"]
    assert plans[2].seed_kinds == ["coverage"]
    assert plans[2].coverage_required is True
    assert plans[3].inclusion_bases == ["ambiguity_preservation"]


def test_candidate_planning_does_not_invent_candidates_without_seeds() -> None:
    observation = ObservationOutput(
        step_id="Step_2",
        step_kind="composition",
        detector_records=[],
        relation_records=[],
        pattern_claims=[],
        operation_hypotheses=[],
        candidate_seeds=[],
    )

    assert plan_candidates(observation) == []


def test_candidate_planning_rejects_non_public_seed_sources() -> None:
    observation = _composition_observation("XOR(U1,Col_1)")

    with pytest.raises(ValueError, match="Seed S1"):
        plan_candidates(
            observation,
            columns={
                "IN": ["00000000"],
                "OUT": ["11111111"],
                "Col_1": ["10101010"],
            },
        )


def test_planning_does_not_emit_fit_text() -> None:
    plan = plan_candidates(_observation_with_equivalent_seeds())[0]
    assert not hasattr(plan, "fit_explanation")


def test_candidate_evaluation_remains_role_blind() -> None:
    observation = _observation_with_equivalent_seeds()
    plans = plan_candidates(observation)
    candidate_output, assessments = evaluate_candidates(
        candidate_plans=plans,
        observation=observation,
        columns={
            "IN": ["00000000", "00000000"],
            "Col_1": ["00001111", "11110000"],
            "Col_2": ["11110000", "00001111"],
            "OUT": ["11111111", "11111111"],
        },
        example_count=2,
    )
    assert "materialize" not in candidate_output.candidates[0].fit_explanation
    assert assessments[0].fit_classification == "strong_fit"
    assert candidate_output.candidate_relation_records
    assert candidate_output.candidate_pattern_records
    assert candidate_output.candidates[0].materialization_value == (
        "would preserve a clean visible-row match"
    )


def test_candidate_evaluation_rejects_private_alias_sources() -> None:
    observation = _composition_observation("XOR(U1,Col_1)")
    plans = plan_candidates(observation)

    with pytest.raises(ValueError, match="Candidate Step_2_Cand_1"):
        evaluate_candidates(
            candidate_plans=plans,
            observation=observation,
            columns={
                "IN": ["00000000", "00000000"],
                "Col_1": ["00001111", "11110000"],
                "OUT": ["11111111", "11111111"],
            },
            example_count=1,
        )


def test_candidate_evaluation_preserves_xor_target_row_value_without_scoring_it() -> (
    None
):
    observation = _observation_with_equivalent_seeds()
    plans = plan_candidates(observation)
    candidate_output, assessments = evaluate_candidates(
        candidate_plans=plans,
        observation=observation,
        columns={
            "IN": ["00000000", "00000000", "00000000"],
            "Col_1": ["00001111", "11110000", "11111111"],
            "Col_2": ["11110000", "00001111", "00000000"],
            "OUT": ["11111111", "11111111", "?"],
        },
        example_count=2,
    )
    assert candidate_output.candidates[0].matched_rows == ["Row_0", "Row_1"]
    assert candidate_output.candidates[0].excluded_rows == []
    assert assessments[0].visible_trace_value == ("11111111", "11111111")
    assert assessments[0].candidate_target_value == xor_bits("11111111", "00000000")


def test_candidate_evaluation_projects_observed_out_evidence_features() -> None:
    observation = _composition_observation("XOR(Col_1,Col_2)")
    plans = plan_candidates(observation)
    candidate_output, assessments = evaluate_candidates(
        candidate_plans=plans,
        observation=observation,
        columns={
            "IN": ["00000000", "00000000", "00000000", "00000000"],
            "Col_1": ["10101010", "10101010", "10101010", "00000000"],
            "Col_2": ["01010101", "01010100", "01011010", "11110000"],
            "Diff_Col_1_X_OUT": ["01010101", "01010101", "01010101", "?"],
            "OUT": ["11111111", "11111111", "11111111", "?"],
        },
        example_count=3,
    )

    candidate = candidate_output.candidates[0]
    assert candidate.matched_rows == ["Row_0"]
    assert candidate.excluded_rows == ["Row_1", "Row_2"]
    assert candidate.near_rows_hamming_le_1 == ["Row_0", "Row_1"]
    assert candidate.near_rows_hamming_le_2 == ["Row_0", "Row_1"]
    assert candidate.total_matching_bits == 19
    assert candidate.total_comparable_bits == 24
    assert candidate.best_contiguous_equal_bit_block == 8
    assert candidate.summed_contiguous_equal_bit_blocks == 19
    assert candidate.candidate_xor_diff_rows == [
        {"row_id": "Row_0", "xor_diff": "00000000"},
        {"row_id": "Row_1", "xor_diff": "00000001"},
        {"row_id": "Row_2", "xor_diff": "00001111"},
    ]
    assert candidate.stable_matching_slices[0]["bit_labels"] == "b7..b1"
    assert candidate.stable_matching_slices[0]["supported_rows"] == [
        "Row_0",
        "Row_1",
    ]
    assert candidate.residual_summary == {
        "candidate_residual_bit_count": 5,
        "best_visible_diff_column": "Diff_Col_1_X_OUT",
        "best_visible_residual_bit_count": 12,
        "residual_reduction_rows": ["Row_0", "Row_1"],
    }
    assert assessments[0].near_rows_hamming_le_1 == ("Row_0", "Row_1")
    assert assessments[0].total_matching_bits == 19
    assert assessments[0].residual_reduction_rows == ("Row_0", "Row_1")


def test_candidate_evaluation_projects_redundancy_and_complementarity_features() -> (
    None
):
    observation = _composition_observation("XOR(Col_1,Col_2)")
    plans = plan_candidates(observation)
    candidate_output, assessments = evaluate_candidates(
        candidate_plans=plans,
        observation=observation,
        columns={
            "IN": ["00000000", "00000000", "00000000"],
            "Col_1": ["00001111", "11110000", "11110000"],
            "Col_2": ["11110000", "11110000", "00001111"],
            "Col_3": ["11111111", "11111111", "11111111"],
            "OUT": ["11111111", "00000000", "?"],
        },
        example_count=2,
    )

    candidate = candidate_output.candidates[0]
    assert candidate.redundancy_summary == {
        "redundant_with_columns": [],
        "adds_distinct_visible_trace_value": True,
    }
    assert candidate.complementarity_summary[
        "solved_rows_where_visible_columns_fail"
    ] == ["Row_1"]
    assert (
        candidate.complementarity_summary["solved_slices_where_visible_columns_fail"][
            0
        ]["bit_labels"]
        == "b7..b4"
    )
    assert candidate.materialization_value_summary == {
        "visible_trace_value": ["11111111", "00000000"],
        "candidate_target_value": "11111111",
        "adds_distinct_visible_trace_value": True,
    }
    assert assessments[0].solved_rows_where_visible_columns_fail == ("Row_1",)
    assert assessments[0].distinct_visible_trace_value is True


def test_candidate_evaluation_fails_loudly_on_runtime_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observation = _observation_with_equivalent_seeds()
    plans = plan_candidates(observation)

    def fail_evaluate(self, expr: str, step_label=None) -> list[str]:
        raise RuntimeError("boom")

    monkeypatch.setattr(
        "procedural_cot_reasoner.core.evaluator.Evaluator.evaluate",
        fail_evaluate,
    )

    with pytest.raises(
        RuntimeError,
        match=r"Failed to evaluate candidate Step_2_Cand_1 expression 'XOR\(Col_1,Col_2\)'",
    ):
        evaluate_candidates(
            candidate_plans=plans,
            observation=observation,
            columns={
                "IN": ["00000000", "00000000"],
                "Col_1": ["00001111", "11110000"],
                "Col_2": ["11110000", "00001111"],
                "OUT": ["11111111", "11111111"],
            },
            example_count=2,
        )


def _step1_attachment_observation() -> ObservationOutput:
    return ObservationOutput(
        step_id="Step_1",
        step_kind="unary",
        detector_records=[
            DetectorRecord(
                pattern_id="P1",
                pattern_type="conditional_follow_pattern",
                source_column_ids=["IN"],
                target_column_id="OUT",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                matched_examples=[],
                excluded_examples=[],
                relationship_text="primary evidence",
                mechanism_hint="primary evidence",
            ),
            DetectorRecord(
                pattern_id="P2",
                pattern_type="conditional_follow_pattern",
                source_column_ids=["IN"],
                target_column_id="OUT",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                matched_examples=[],
                excluded_examples=[],
                relationship_text="row-overlap compatible claim evidence",
                mechanism_hint="compatible claim evidence",
            ),
            DetectorRecord(
                pattern_id="P3",
                pattern_type="conditional_follow_pattern",
                source_column_ids=["IN"],
                target_column_id="OUT",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                matched_examples=[],
                excluded_examples=[],
                relationship_text="parameter-mismatch hypothesis evidence",
                mechanism_hint="parameter mismatch evidence",
            ),
            DetectorRecord(
                pattern_id="P4",
                pattern_type="conditional_follow_pattern",
                source_column_ids=["IN"],
                target_column_id="OUT",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                matched_examples=[],
                excluded_examples=[],
                relationship_text="family-mismatch claim evidence",
                mechanism_hint="family mismatch claim evidence",
            ),
            DetectorRecord(
                pattern_id="P5",
                pattern_type="conditional_follow_pattern",
                source_column_ids=["IN"],
                target_column_id="OUT",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                matched_examples=[],
                excluded_examples=[],
                relationship_text="family-mismatch hypothesis evidence",
                mechanism_hint="family mismatch hypothesis evidence",
            ),
        ],
        relation_records=[],
        pattern_claims=[
            PatternClaim(
                claim_id="C1",
                claim_kind="unary_transform",
                evidence_refs=["P1"],
                source_column_ids=["IN"],
                target_column_id="OUT",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                matched_examples=[],
                excluded_examples=[],
                claim_summary="anchor claim",
                search_hint="prefer SHL-like transforms",
            ),
            PatternClaim(
                claim_id="C2",
                claim_kind="unary_transform",
                evidence_refs=["P2"],
                source_column_ids=["IN"],
                target_column_id="OUT",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                matched_examples=[],
                excluded_examples=[],
                claim_summary="same-family reinforcing claim",
                search_hint="still leftward",
            ),
            PatternClaim(
                claim_id="C3",
                claim_kind="unary_transform",
                evidence_refs=["P4"],
                source_column_ids=["IN"],
                target_column_id="OUT",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                matched_examples=[],
                excluded_examples=[],
                claim_summary="different-family reinforcing claim",
                search_hint="some other unary family",
            ),
        ],
        operation_hypotheses=[
            OperationHypothesis(
                hypothesis_id="H1",
                anchor_claim_id="C1",
                name="shift-left-1-like",
                primary_family="shift_left",
                qualifiers=[],
                parameter_hint=None,
                evidence_refs=["P1"],
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                matched_examples=[],
                excluded_examples=[],
                transformation_note="anchor mechanism",
                search_hint="instantiate SHL_1(IN)",
            ),
            OperationHypothesis(
                hypothesis_id="H2",
                anchor_claim_id="C2",
                name="shift-left-2-like",
                primary_family="shift_left",
                qualifiers=[],
                parameter_hint=ParameterHint(kind="exact", value=2),
                evidence_refs=["P3"],
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                matched_examples=[],
                excluded_examples=[],
                transformation_note="parameter mismatch hypothesis",
                search_hint="instantiate SHL_2(IN)",
            ),
            OperationHypothesis(
                hypothesis_id="H3",
                anchor_claim_id="C3",
                name="rotate-left-1-like",
                primary_family="rotate_left",
                qualifiers=["wraparound"],
                parameter_hint=None,
                evidence_refs=["P5"],
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                matched_examples=[],
                excluded_examples=[],
                transformation_note="family mismatch hypothesis",
                search_hint="instantiate ROTL_1(IN)",
            ),
        ],
        candidate_seeds=[
            CandidateSeed(
                seed_id="S1",
                seed_kind="hypothesis_derived",
                inclusion_basis="mechanism",
                hypothesis_refs=["H1"],
                observation_refs=["C1", "H1", "P1"],
                operator="SHL_1",
                arity=1,
                source_column_ids=["IN"],
                expression="SHL_1(IN)",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
            )
        ],
    )


def _step1_columns() -> dict[str, list[str]]:
    in_values = ["00000001", "00000010"]
    return {
        "IN": in_values,
        "OUT": [shl(value, 1) for value in in_values],
    }


def test_seed_first_attachment_preserves_anchor_claims_and_chain_gates() -> None:
    observation = _step1_attachment_observation()
    plans = plan_candidates(observation)
    candidate_output, _ = evaluate_candidates(
        candidate_plans=plans,
        observation=observation,
        columns=_step1_columns(),
        example_count=2,
    )
    candidate = candidate_output.candidates[0]
    assert candidate.seed_refs == ["S1"]
    assert {"P1", "C1", "H1"}.issubset(candidate.observation_refs)
    assert "C2" not in candidate.observation_refs
    assert "P2" not in candidate.observation_refs
    assert "H2" not in candidate.observation_refs
    assert "P3" not in candidate.observation_refs
    assert "C3" not in candidate.observation_refs
    assert "P4" not in candidate.observation_refs
    assert "H3" not in candidate.observation_refs
    assert "P5" not in candidate.observation_refs
    assert validate_candidates(candidate_output, observation) == []


def test_coverage_seed_keeps_honest_empty_observation_refs() -> None:
    observation = ObservationOutput(
        step_id="Step_1",
        step_kind="unary",
        detector_records=[],
        relation_records=[],
        pattern_claims=[],
        operation_hypotheses=[],
        candidate_seeds=[
            CandidateSeed(
                seed_id="S1",
                seed_kind="coverage",
                inclusion_basis="bounded_search_coverage",
                hypothesis_refs=[],
                observation_refs=[],
                operator="SHL_1",
                arity=1,
                source_column_ids=["IN"],
                expression="SHL_1(IN)",
                supported_rows=[],
                excluded_rows=[],
            )
        ],
    )
    plans = plan_candidates(observation)
    candidate_output, _ = evaluate_candidates(
        candidate_plans=plans,
        observation=observation,
        columns=_step1_columns(),
        example_count=2,
    )
    assert candidate_output.candidates[0].seed_refs == ["S1"]
    assert candidate_output.candidates[0].observation_refs == []


def test_candidate_local_refs_are_deterministic_across_runs() -> None:
    observation = _step1_attachment_observation()
    plans = plan_candidates(observation)
    first_output, _ = evaluate_candidates(
        candidate_plans=plans,
        observation=observation,
        columns=_step1_columns(),
        example_count=2,
    )
    second_output, _ = evaluate_candidates(
        candidate_plans=plans,
        observation=observation,
        columns=_step1_columns(),
        example_count=2,
    )
    assert (
        first_output.candidates[0].candidate_refs
        == second_output.candidates[0].candidate_refs
    )
    assert [record.pattern_id for record in first_output.candidate_pattern_records] == [
        record.pattern_id for record in second_output.candidate_pattern_records
    ]
    assert [
        record.relation_id for record in first_output.candidate_relation_records
    ] == [record.relation_id for record in second_output.candidate_relation_records]


def test_candidate_validator_rejects_cross_candidate_local_refs() -> None:
    observation = _step1_attachment_observation()
    plans = plan_candidates(observation)
    candidate_output, _ = evaluate_candidates(
        candidate_plans=plans,
        observation=observation,
        columns=_step1_columns(),
        example_count=2,
    )
    bad_record = candidate_output.candidate_relation_records[0]
    broken_output = CandidateOutput(
        step_id=candidate_output.step_id,
        candidate_pattern_records=candidate_output.candidate_pattern_records,
        candidate_relation_records=candidate_output.candidate_relation_records,
        candidates=[
            candidate_output.candidates[0].__class__(
                candidate_id=candidate_output.candidates[0].candidate_id,
                label=candidate_output.candidates[0].label,
                expression=candidate_output.candidates[0].expression,
                seed_refs=candidate_output.candidates[0].seed_refs,
                observation_refs=candidate_output.candidates[0].observation_refs,
                candidate_refs=[bad_record.relation_id],
                matched_rows=candidate_output.candidates[0].matched_rows,
                excluded_rows=candidate_output.candidates[0].excluded_rows,
                matched_examples=candidate_output.candidates[0].matched_examples,
                excluded_examples=candidate_output.candidates[0].excluded_examples,
                symbolic_relation=candidate_output.candidates[0].symbolic_relation,
                fit_explanation=candidate_output.candidates[0].fit_explanation,
                materialization_value=candidate_output.candidates[
                    0
                ].materialization_value,
            )
        ],
    )
    broken_output = CandidateOutput(
        step_id=broken_output.step_id,
        candidate_pattern_records=broken_output.candidate_pattern_records,
        candidate_relation_records=[
            candidate_output.candidate_relation_records[0].__class__(
                relation_id=bad_record.relation_id,
                candidate_id="Step_1_Cand_999",
                supported_rows=bad_record.supported_rows,
                excluded_rows=bad_record.excluded_rows,
                matched_examples=bad_record.matched_examples,
                excluded_examples=bad_record.excluded_examples,
                relation_text=bad_record.relation_text,
            )
        ],
        candidates=broken_output.candidates,
    )
    errors = validate_candidates(broken_output, observation)
    assert any("belongs to" in error for error in errors)
