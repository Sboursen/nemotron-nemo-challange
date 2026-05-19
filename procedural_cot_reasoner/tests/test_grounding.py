"""Grounding sufficiency tests."""

from __future__ import annotations

from dataclasses import replace

import pytest

from ..contracts.schemas import (
    CandidateDecision,
    CandidateOutput,
    CandidateRecord,
    CandidateRelationRecord,
    DeductionOutput,
    MaterializationGroup,
    ObservationOutput,
    OperationHypothesis,
    PatternClaim,
    SymbolicJustification,
)
from ..grounding.builder import (
    build_grounded_problem_summary,
    build_grounded_step_summary,
)
from ..grounding.final_answer import derive_public_final_answer_path
from ..pipeline import StepInput, StepResult
from ..rewrite.adapter import RewriteAdapter, RewriteConfig


def _public_step_outputs() -> tuple[
    ObservationOutput, CandidateOutput, DeductionOutput
]:
    observation = ObservationOutput(
        step_id="Step_1",
        step_kind="unary",
        detector_records=[],
        relation_records=[],
        pattern_claims=[
            PatternClaim(
                claim_id="C1",
                claim_kind="unary_transform",
                evidence_refs=["P1", "R1"],
                source_column_ids=["IN"],
                target_column_id="OUT",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=["Row_2"],
                matched_examples=[],
                excluded_examples=[],
                claim_summary="OUT behaves like a leftward unary transform of IN",
                search_hint="prefer SHL-like transforms",
            )
        ],
        operation_hypotheses=[
            OperationHypothesis(
                hypothesis_id="H1",
                anchor_claim_id="C1",
                name="shift-left-like",
                primary_family="shift_left",
                qualifiers=[],
                parameter_hint=None,
                evidence_refs=["P1", "R1"],
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=["Row_2"],
                matched_examples=[],
                excluded_examples=[],
                transformation_note="supported rows match a shift-left story",
                search_hint="instantiate SHL_1(IN)",
            )
        ],
        candidate_seeds=[],
    )
    candidate_output = CandidateOutput(
        step_id="Step_1",
        candidate_pattern_records=[],
        candidate_relation_records=[
            CandidateRelationRecord(
                relation_id="CR1",
                candidate_id="Step_1_Cand_1",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=["Row_2"],
                matched_examples=[],
                excluded_examples=[],
                relation_text="candidate output is compared directly against OUT",
            )
        ],
        candidates=[
            CandidateRecord(
                candidate_id="Step_1_Cand_1",
                label="Candidate 1",
                expression="SHL_1(IN)",
                seed_refs=["S1"],
                observation_refs=["P1", "R1", "C1", "H1"],
                candidate_refs=["CR1"],
                matched_rows=["Row_0", "Row_1"],
                excluded_rows=["Row_2"],
                matched_examples=[],
                excluded_examples=[],
                symbolic_relation="candidate behavior is compared row-by-row against OUT",
                fit_explanation="matched 2/3 visible rows and excluded 1",
                materialization_value="near_fit",
                near_rows_hamming_le_1=["Row_0", "Row_1"],
                near_rows_hamming_le_2=["Row_0", "Row_1", "Row_2"],
                total_matching_bits=20,
                total_comparable_bits=24,
                best_contiguous_equal_bit_block=6,
                summed_contiguous_equal_bit_blocks=18,
                stable_matching_slices=[
                    {
                        "bit_label": "b7..b5",
                        "start_index": 0,
                        "end_index": 3,
                        "supported_rows": ["Row_0", "Row_1"],
                        "excluded_rows": ["Row_2"],
                    }
                ],
                candidate_xor_diff_rows=[{"row_id": "Row_2", "xor_diff": "00001111"}],
                residual_summary={"residual_reduction_rows": ["Row_0"]},
                redundancy_summary={"duplicates_visible_column": False},
                complementarity_summary={
                    "solved_rows_where_visible_columns_fail": ["Row_1"]
                },
                materialization_value_summary={
                    "visible_trace_value": [
                        "11100000",
                        "00000000",
                        "00110000",
                    ],
                    "candidate_target_value": "11100000",
                },
            )
        ],
    )
    deduction = DeductionOutput(
        step_id="Step_1",
        materialized_candidate_ids=["Step_1_Cand_1"],
        rejected_candidate_ids=[],
        candidate_decisions=[
            CandidateDecision(
                decision_id="D1",
                candidate_id="Step_1_Cand_1",
                decision="materialize",
                decision_basis="distinct_intermediate",
                observation_refs=["P1", "R1", "C1", "H1"],
                candidate_refs=["CR1"],
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=["Row_2"],
                justification="Candidate 1 keeps a useful visible intermediate.",
            )
        ],
        materialization_groups=[
            MaterializationGroup(
                group_id="G1",
                candidate_ids=["Step_1_Cand_1"],
                group_basis="shared_visible_trace_value",
                observation_refs=["P1", "R1", "C1", "H1"],
                candidate_refs=["CR1"],
                justification="Candidate 1 should be retained for the next visible trace.",
            )
        ],
        symbolic_justification=SymbolicJustification(
            observation_refs=["P1", "R1", "C1", "H1"],
            candidate_refs=["CR1"],
            statement="Materialized 1 candidate using public observation and candidate-local lineage.",
        ),
    )
    return observation, candidate_output, deduction


def _public_final_answer_path(
    observation: ObservationOutput,
    candidate_output: CandidateOutput,
    deduction: DeductionOutput,
) -> dict[str, object]:
    step_input = StepInput(
        step_id="Step_1",
        columns={
            "IN": ["11110000", "00000000", "10011000", "11110000"],
            "OUT": ["11100000", "00000000", "00110000", "?"],
        },
        example_count=3,
    )
    step_result = StepResult(
        observation=observation,
        candidate_output=candidate_output,
        deduction=deduction,
    )
    return derive_public_final_answer_path(
        step_inputs=[step_input],
        step_results=[step_result],
    )


def test_grounded_step_summary_preserves_public_lineage_and_negative_evidence() -> None:
    observation, candidate_output, deduction = _public_step_outputs()
    visible_columns = {
        "IN": ["11110000", "00000000", "10011000", "11110000"],
        "OUT": ["11100000", "00000000", "00110000", "?"],
        "Col_1": ["11100000", "00000000", "00110000", "11100000"],
        "Diff_Col_1_X_OUT": ["00000000", "00000000", "00000000", "?"],
    }
    grounded = build_grounded_step_summary(
        observation=observation,
        candidate_output=candidate_output,
        deduction=deduction,
        visible_columns=visible_columns,
    )
    assert grounded.observations[0].evidence_refs == ["P1", "R1"]
    assert grounded.candidate_summaries[0].observation_refs == ["P1", "R1", "C1", "H1"]
    assert grounded.candidate_summaries[0].candidate_refs == ["CR1"]
    assert grounded.candidate_summaries[0].matched_rows == ["Row_0", "Row_1"]
    assert grounded.candidate_summaries[0].excluded_rows == ["Row_2"]
    assert grounded.deduction_summary.group_summaries == [
        "Candidate 1 should be retained for the next visible trace."
    ]
    assert grounded.deduction_summary.groups == [
        {
            "group_id": "G1",
            "group_basis": "shared_visible_trace_value",
            "candidate_ids": ["Step_1_Cand_1"],
            "observation_refs": ["P1", "R1", "C1", "H1"],
            "candidate_refs": ["CR1"],
            "justification": "Candidate 1 should be retained for the next visible trace.",
        }
    ]
    assert grounded.visible_columns == visible_columns
    assert grounded.visible_columns is not visible_columns
    assert grounded.observation_output["pattern_claims"][0]["evidence_refs"] == [
        "P1",
        "R1",
    ]
    assert (
        grounded.observation_output["operation_hypotheses"][0]["search_hint"]
        == "instantiate SHL_1(IN)"
    )
    assert (
        grounded.candidate_output["candidate_relation_records"][0]["relation_id"]
        == "CR1"
    )
    grounded_candidate = grounded.candidate_output["candidates"][0]
    assert grounded_candidate["matched_rows"] == ["Row_0", "Row_1"]
    assert grounded_candidate["excluded_rows"] == ["Row_2"]
    assert grounded_candidate["stable_matching_slices"][0]["bit_label"] == "b7..b5"
    assert grounded_candidate["residual_summary"] == {
        "residual_reduction_rows": ["Row_0"]
    }
    assert grounded_candidate["redundancy_summary"] == {
        "duplicates_visible_column": False
    }
    assert grounded_candidate["complementarity_summary"] == {
        "solved_rows_where_visible_columns_fail": ["Row_1"]
    }
    assert (
        grounded_candidate["materialization_value_summary"]["candidate_target_value"]
        == "11100000"
    )
    assert (
        grounded.deduction_output["candidate_decisions"][0]["decision_basis"]
        == "distinct_intermediate"
    )


def test_grounded_problem_summary_is_sufficient_for_editorial_rewrite() -> None:
    observation, candidate_output, deduction = _public_step_outputs()
    grounded_step = build_grounded_step_summary(
        observation=observation,
        candidate_output=candidate_output,
        deduction=deduction,
    )
    grounded_problem = build_grounded_problem_summary(
        problem_id="grounding-step",
        target_input="11110000",
        step_summaries=[grounded_step],
        final_formula="SHL_1(IN)",
        target_value="11100000",
        final_answer="11100000",
        original_prompt="sample prompt",
        final_answer_path=_public_final_answer_path(
            observation,
            candidate_output,
            deduction,
        ),
    )
    text = RewriteAdapter(RewriteConfig(enabled=False)).rewrite(grounded_problem)
    assert grounded_problem.original_prompt == "sample prompt"
    assert "OUT behaves like a leftward unary transform of IN" in text
    assert "supported rows match a shift-left story" in text
    assert "Seed ids:" in text
    assert "Candidate 1 `SHL_1(IN)`" in text
    assert "Observation refs: P1, R1, C1, H1" in text
    assert "Candidate refs: CR1" in text
    assert (
        "Symbolic relation: candidate behavior is compared row-by-row against OUT"
        in text
    )
    assert "Group G1 (shared_visible_trace_value): Step_1_Cand_1" in text
    assert "Materialized columns: SHL_1(IN)" in text
    assert '"final_formula_summary": "SHL_1(IN)"' in text
    assert "Answer: 11100000" in text


def test_grounded_problem_summary_requires_public_final_answer_path() -> None:
    observation, candidate_output, deduction = _public_step_outputs()
    grounded_step = build_grounded_step_summary(
        observation=observation,
        candidate_output=candidate_output,
        deduction=deduction,
    )

    with pytest.raises(ValueError, match="public final_answer_path"):
        build_grounded_problem_summary(
            problem_id="grounding-step",
            target_input="11110000",
            step_summaries=[grounded_step],
            final_formula="PRIVATE_FORMULA_SHOULD_NOT_WIN",
            target_value="PRIVATE_GOLD_SHOULD_NOT_WIN",
            final_answer="PRIVATE_GOLD_SHOULD_NOT_WIN",
        )


def test_grounded_problem_final_answer_uses_public_materialized_path() -> None:
    observation, candidate_output, deduction = _public_step_outputs()
    step_input = StepInput(
        step_id="Step_1",
        columns={
            "IN": ["11110000", "00000000", "10011000", "11110000"],
            "OUT": ["11100000", "00000000", "00110000", "?"],
        },
        example_count=3,
    )
    step_result = StepResult(
        observation=observation,
        candidate_output=candidate_output,
        deduction=deduction,
        grounded_summary=build_grounded_step_summary(
            observation=observation,
            candidate_output=candidate_output,
            deduction=deduction,
        ),
    )
    final_answer_path = derive_public_final_answer_path(
        step_inputs=[step_input],
        step_results=[step_result],
    )

    grounded_problem = build_grounded_problem_summary(
        problem_id="grounding-final-answer",
        target_input="11110000",
        step_summaries=[step_result.grounded_summary],
        final_formula="PRIVATE_FORMULA_SHOULD_NOT_WIN",
        target_value="PRIVATE_GOLD_SHOULD_NOT_WIN",
        final_answer="PRIVATE_GOLD_SHOULD_NOT_WIN",
        final_answer_path=final_answer_path,
    )

    assert final_answer_path == {
        "source": "materialized_public_column",
        "step_id": "Step_1",
        "column_id": "Col_1",
        "candidate_id": "Step_1_Cand_1",
        "expression": "SHL_1(IN)",
        "target_row_index": 3,
        "final_answer": "11100000",
        "seed_refs": ["S1"],
        "observation_refs": ["P1", "R1", "C1", "H1"],
        "candidate_refs": ["CR1"],
    }
    assert grounded_problem.final_answer == "11100000"
    assert grounded_problem.final_formula_summary == "SHL_1(IN)"
    assert (
        "Public column Col_1 from Step_1" in grounded_problem.target_evaluation_summary
    )
    assert "PRIVATE" not in grounded_problem.target_evaluation_summary


def test_final_answer_path_uses_first_binding_in_latest_materializing_step() -> None:
    observation, candidate_output, deduction = _public_step_outputs()
    grounded_summary = build_grounded_step_summary(
        observation=observation,
        candidate_output=candidate_output,
        deduction=deduction,
    )
    candidate_output = replace(
        candidate_output,
        candidates=[
            candidate_output.candidates[0],
            replace(
                candidate_output.candidates[0],
                candidate_id="Step_1_Cand_2",
                expression="CHOICE(Col_1,Col_2,Col_3)",
                materialization_value_summary={
                    "visible_trace_value": [
                        "11100000",
                        "00000000",
                        "00110000",
                    ],
                    "candidate_target_value": "00000001",
                },
            ),
        ],
    )
    deduction = replace(
        deduction,
        materialized_candidate_ids=["Step_1_Cand_1", "Step_1_Cand_2"],
    )
    step_input = StepInput(
        step_id="Step_1",
        columns={
            "IN": ["11110000", "00000000", "10011000", "11110000"],
            "OUT": ["11100000", "00000000", "00110000", "?"],
        },
        example_count=3,
    )
    step_result = StepResult(
        observation=observation,
        candidate_output=candidate_output,
        deduction=deduction,
        grounded_summary=grounded_summary,
    )

    final_answer_path = derive_public_final_answer_path(
        step_inputs=[step_input],
        step_results=[step_result],
    )

    assert final_answer_path["column_id"] == "Col_1"
    assert final_answer_path["candidate_id"] == "Step_1_Cand_1"
    assert final_answer_path["final_answer"] == "11100000"
