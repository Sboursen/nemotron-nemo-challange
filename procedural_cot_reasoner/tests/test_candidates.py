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
    ObservationOutput,
    OperationHypothesis,
    ParameterHint,
    PatternClaim,
)


def _observation_with_equivalent_seeds() -> ObservationOutput:
    return ObservationOutput(
        step_id="Step_2",
        step_kind="composition",
        detector_records=[
            DetectorRecord(
                pattern_id="P1",
                pattern_type="conditional_follow_pattern",
                source_column_ids=["A", "B"],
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
                source_column_ids=["A", "B"],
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
                search_hint="instantiate XOR(A,B)",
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
                source_column_ids=["A", "B"],
                expression="XOR(B,A)",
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
                source_column_ids=["A", "B"],
                expression="XOR(A,B)",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
            ),
        ],
    )


def test_multiple_equivalent_seeds_merge() -> None:
    plans = plan_candidates(_observation_with_equivalent_seeds())
    assert len(plans) == 1
    assert plans[0].seed_refs == ["S1", "S2"]
    assert plans[0].expression == "XOR(A,B)"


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
            "A": ["00001111", "11110000"],
            "B": ["11110000", "00001111"],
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
            "A": ["00001111", "11110000", "11111111"],
            "B": ["11110000", "00001111", "00000000"],
            "OUT": ["11111111", "11111111", "?"],
        },
        example_count=2,
    )
    assert candidate_output.candidates[0].matched_rows == ["Row_0", "Row_1"]
    assert candidate_output.candidates[0].excluded_rows == []
    assert assessments[0].visible_trace_value == ("11111111", "11111111")
    assert assessments[0].target_value == xor_bits("11111111", "00000000")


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
        match=r"Failed to evaluate candidate Step_2_Cand_1 expression 'XOR\(A,B\)'",
    ):
        evaluate_candidates(
            candidate_plans=plans,
            observation=observation,
            columns={
                "IN": ["00000000", "00000000"],
                "A": ["00001111", "11110000"],
                "B": ["11110000", "00001111"],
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
