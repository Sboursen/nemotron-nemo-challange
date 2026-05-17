"""Tests for contracts/validator.py."""

from __future__ import annotations

from ..contracts.schemas import (
    CandidateOutput,
    CandidateRecord,
    CandidateSeed,
    DeductionOutput,
    CandidateDecision,
    MaterializationGroup,
    ObservationOutput,
    OperationHypothesis,
    ParameterHint,
    PatternClaim,
    SymbolicJustification,
)
from ..contracts.validator import (
    validate_candidates,
    validate_deduction,
    validate_observation,
)


def _minimal_observation() -> ObservationOutput:
    """Build a minimal valid ObservationOutput for testing."""
    claim = PatternClaim(
        claim_id="C1",
        claim_kind="unary_transform",
        evidence_refs=["P1"],
        source_column_ids=["IN"],
        target_column_id="OUT",
        supported_rows=["Row_0", "Row_1"],
        excluded_rows=[],
        matched_examples=[],
        excluded_examples=[],
        claim_summary="test claim",
        search_hint="test",
    )
    hyp = OperationHypothesis(
        hypothesis_id="H1",
        anchor_claim_id="C1",
        name="shift-left-like",
        primary_family="shift_left",
        qualifiers=[],
        parameter_hint=ParameterHint(kind="exact", value=2),
        evidence_refs=["P1"],
        supported_rows=["Row_0", "Row_1"],
        excluded_rows=[],
        matched_examples=[],
        excluded_examples=[],
        transformation_note="test",
        search_hint="test",
    )
    seed = CandidateSeed(
        seed_id="S1",
        seed_kind="hypothesis_derived",
        inclusion_basis="mechanism",
        hypothesis_refs=["H1"],
        observation_refs=["C1", "H1", "P1"],
        operator="SHL",
        arity=1,
        source_column_ids=["IN"],
        expression="SHL_2(IN)",
        supported_rows=["Row_0", "Row_1"],
        excluded_rows=[],
    )
    return ObservationOutput(
        step_id="Step_1",
        step_kind="unary",
        pattern_claims=[claim],
        operation_hypotheses=[hyp],
        candidate_seeds=[seed],
    )


class TestValidateObservation:
    def test_valid_observation(self):
        obs = _minimal_observation()
        errors = validate_observation(obs)
        assert errors == []

    def test_invalid_step_id(self):
        obs = _minimal_observation()
        obs = ObservationOutput(
            step_id="invalid",
            step_kind="unary",
            pattern_claims=obs.pattern_claims,
            operation_hypotheses=obs.operation_hypotheses,
            candidate_seeds=obs.candidate_seeds,
        )
        errors = validate_observation(obs)
        assert any("Invalid step_id" in e for e in errors)

    def test_mismatched_step_kind(self):
        obs = _minimal_observation()
        obs = ObservationOutput(
            step_id="Step_1",
            step_kind="composition",
            pattern_claims=obs.pattern_claims,
            operation_hypotheses=obs.operation_hypotheses,
            candidate_seeds=obs.candidate_seeds,
        )
        errors = validate_observation(obs)
        assert any("step_kind" in e for e in errors)

    def test_hypothesis_orphaned_claim(self):
        obs = _minimal_observation()
        bad_hyp = OperationHypothesis(
            hypothesis_id="H99",
            anchor_claim_id="C99",  # non-existent
            name="test",
            primary_family="shift_left",
            qualifiers=[],
            parameter_hint=None,
            evidence_refs=[],
            supported_rows=[],
            excluded_rows=[],
            matched_examples=[],
            excluded_examples=[],
            transformation_note="",
            search_hint="",
        )
        obs = ObservationOutput(
            step_id="Step_1",
            step_kind="unary",
            pattern_claims=obs.pattern_claims,
            operation_hypotheses=[*obs.operation_hypotheses, bad_hyp],
            candidate_seeds=obs.candidate_seeds,
        )
        errors = validate_observation(obs)
        assert any("anchor_claim_id" in e and "C99" in e for e in errors)


class TestValidateCandidates:
    def test_valid_candidates(self):
        obs = _minimal_observation()
        cand_output = CandidateOutput(
            step_id="Step_1",
            candidates=[
                CandidateRecord(
                    candidate_id="Step_1_Cand_1",
                    label="Candidate 1",
                    expression="SHL_2(IN)",
                    seed_refs=["S1"],
                    observation_refs=["C1", "H1"],
                    candidate_refs=["CR1"],
                    matched_rows=["Row_0", "Row_1"],
                    excluded_rows=[],
                    matched_examples=[],
                    excluded_examples=[],
                    symbolic_relation="",
                    fit_explanation="perfect",
                    materialization_value="strong",
                ),
            ],
        )
        errors = validate_candidates(cand_output, obs)
        assert errors == []


class TestValidateDeduction:
    def test_valid_deduction(self):
        cand_output = CandidateOutput(
            step_id="Step_1",
            candidates=[
                CandidateRecord(
                    candidate_id="Step_1_Cand_1",
                    label="Candidate 1",
                    expression="SHL_2(IN)",
                    seed_refs=["S1"],
                    observation_refs=[],
                    candidate_refs=[],
                    matched_rows=[],
                    excluded_rows=[],
                    matched_examples=[],
                    excluded_examples=[],
                    symbolic_relation="",
                    fit_explanation="",
                    materialization_value="",
                ),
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
                    decision_basis="strong_fit",
                    observation_refs=[],
                    candidate_refs=[],
                    supported_rows=[],
                    excluded_rows=[],
                    justification="perfect fit",
                ),
            ],
            materialization_groups=[
                MaterializationGroup(
                    group_id="G1",
                    candidate_ids=["Step_1_Cand_1"],
                    group_basis="single_best_path",
                    observation_refs=[],
                    candidate_refs=[],
                    justification="sole candidate",
                ),
            ],
            symbolic_justification=SymbolicJustification(
                observation_refs=[],
                candidate_refs=[],
                statement="Materialized: Candidate 1",
            ),
        )
        errors = validate_deduction(deduction, cand_output)
        assert errors == []
