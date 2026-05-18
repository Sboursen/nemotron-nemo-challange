"""Grounding sufficiency tests."""

from __future__ import annotations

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


def test_grounded_step_summary_preserves_public_lineage_and_negative_evidence() -> None:
    observation, candidate_output, deduction = _public_step_outputs()
    grounded = build_grounded_step_summary(
        observation=observation,
        candidate_output=candidate_output,
        deduction=deduction,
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
