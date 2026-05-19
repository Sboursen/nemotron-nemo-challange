"""Contract and validator behavior tests."""

from __future__ import annotations

from typing import get_args

from ..contracts.schemas import (
    CandidateInputPublic,
    CandidateDecision,
    CandidateOutput,
    CandidateRecord,
    CandidateRelationRecord,
    CandidateSeed,
    DeductionOutput,
    DeductionInputPublic,
    DecisionBasis,
    DetectorPatternType,
    DetectorRecord,
    MaterializationGroup,
    ObservationInputPublic,
    ObservationOutput,
    OperationHypothesis,
    ParameterHint,
    PatternClaim,
    SymbolicJustification,
)
from ..core.bit_labels import bit_label, bit_range_label, slice_bits
from ..contracts.validator import (
    validate_candidates,
    validate_deduction,
    validate_observation,
)


def _minimal_observation() -> ObservationOutput:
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
        claim_summary="OUT looks like a leftward unary transform of IN",
        search_hint="try unary leftward operators",
    )
    hypothesis = OperationHypothesis(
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
        transformation_note="visible rows match a two-bit left shift story",
        search_hint="instantiate SHL_2(IN)",
    )
    seed = CandidateSeed(
        seed_id="S1",
        seed_kind="hypothesis_derived",
        inclusion_basis="mechanism",
        hypothesis_refs=["H1"],
        observation_refs=["C1", "H1", "P1"],
        operator="SHL_2",
        arity=1,
        source_column_ids=["IN"],
        expression="SHL_2(IN)",
        supported_rows=["Row_0", "Row_1"],
        excluded_rows=[],
    )
    detector = DetectorRecord(
        pattern_id="P1",
        pattern_type="conditional_follow_pattern",
        source_column_ids=["IN"],
        target_column_id="OUT",
        supported_rows=["Row_0", "Row_1"],
        excluded_rows=[],
        matched_examples=[],
        excluded_examples=[],
        relationship_text="OUT follows IN on the visible rows",
        mechanism_hint="follow behavior",
    )
    return ObservationOutput(
        step_id="Step_1",
        step_kind="unary",
        detector_records=[detector],
        relation_records=[],
        pattern_claims=[claim],
        operation_hypotheses=[hypothesis],
        candidate_seeds=[seed],
    )


def _minimal_candidates() -> CandidateOutput:
    candidate = CandidateRecord(
        candidate_id="Step_1_Cand_1",
        label="Candidate 1",
        expression="SHL_2(IN)",
        seed_refs=["S1"],
        observation_refs=["C1", "H1", "P1"],
        candidate_refs=["CR1"],
        matched_rows=["Row_0", "Row_1"],
        excluded_rows=[],
        matched_examples=[],
        excluded_examples=[],
        symbolic_relation="candidate behavior is compared against OUT",
        fit_explanation="matched 2/2 visible rows and excluded 0",
        materialization_value="strong_fit",
    )
    relation = CandidateRelationRecord(
        relation_id="CR1",
        candidate_id="Step_1_Cand_1",
        supported_rows=["Row_0", "Row_1"],
        excluded_rows=[],
        matched_examples=[],
        excluded_examples=[],
        relation_text="local candidate-to-OUT comparison",
    )
    return CandidateOutput(
        step_id="Step_1",
        candidate_pattern_records=[],
        candidate_relation_records=[relation],
        candidates=[candidate],
    )


def test_observation_schema_requires_public_evidence_payloads() -> None:
    observation = _minimal_observation()
    assert validate_observation(observation) == []
    assert observation.detector_records
    assert observation.relation_records == []


def test_public_input_dtos_do_not_expose_private_fields() -> None:
    observation = _minimal_observation()
    candidates = _minimal_candidates()
    observation_input = ObservationInputPublic(
        step_id="Step_1",
        columns={"IN": ["00000000", "11111111"], "OUT": ["11111111", "?"]},
        example_count=1,
    )
    candidate_input = CandidateInputPublic(
        step_id="Step_1",
        columns=observation_input.columns,
        example_count=observation_input.example_count,
        observation=observation,
    )
    deduction_input = DeductionInputPublic(
        step_id="Step_1",
        columns=observation_input.columns,
        observation=observation,
        candidate_output=candidates,
    )

    private_names = {
        "gold_answer",
        "chosen_formula",
        "on_formula",
        "private_node_id",
        "hidden_intermediate_target",
    }
    for dto in (observation_input, candidate_input, deduction_input):
        assert private_names.isdisjoint(dto.__dataclass_fields__)


def test_public_bit_label_convention() -> None:
    assert bit_label(0) == "b7"
    assert bit_label(7) == "b0"
    assert bit_range_label(0, 4) == "b7..b4"
    assert bit_range_label(4, 4) == "b3..b0"
    assert slice_bits("10110011", 0, 4) == "1011"
    assert slice_bits("10110011", 4, 4) == "0011"


def test_decision_basis_v1_values_stay_frozen() -> None:
    assert set(get_args(DecisionBasis)) == {
        "strong_fit",
        "distinct_intermediate",
        "useful_ambiguity",
        "row_failures",
        "redundant",
        "weaker_than_alternatives",
    }
    assert "sparse_coverage_fallback" not in get_args(DecisionBasis)


def test_step1_slice_detector_types_are_public_schema_values() -> None:
    assert {
        "same_slice_equality",
        "shifted_slice_equality",
        "inverted_shifted_slice_equality",
        "constant_region",
    }.issubset(set(get_args(DetectorPatternType)))


def test_validator_rejects_unknown_same_step_ref() -> None:
    observation = _minimal_observation()
    bad_seed = CandidateSeed(
        seed_id="S2",
        seed_kind="hypothesis_derived",
        inclusion_basis="mechanism",
        hypothesis_refs=["H1"],
        observation_refs=["C1", "H1", "P99"],
        operator="SHL_2",
        arity=1,
        source_column_ids=["IN"],
        expression="SHL_2(IN)",
        supported_rows=[],
        excluded_rows=[],
    )
    observation = ObservationOutput(
        step_id=observation.step_id,
        step_kind=observation.step_kind,
        detector_records=observation.detector_records,
        relation_records=observation.relation_records,
        pattern_claims=observation.pattern_claims,
        operation_hypotheses=observation.operation_hypotheses,
        candidate_seeds=[*observation.candidate_seeds, bad_seed],
    )
    errors = validate_observation(observation)
    assert any("unknown same-step observation_ref 'P99'" in error for error in errors)


def test_validator_rejects_operator_expression_mismatch() -> None:
    observation = _minimal_observation()
    bad_seed = CandidateSeed(
        seed_id="S2",
        seed_kind="hypothesis_derived",
        inclusion_basis="mechanism",
        hypothesis_refs=["H1"],
        observation_refs=["C1", "H1", "P1"],
        operator="AND",
        arity=1,
        source_column_ids=["IN"],
        expression="SHL_2(IN)",
        supported_rows=[],
        excluded_rows=[],
    )
    observation = ObservationOutput(
        step_id=observation.step_id,
        step_kind=observation.step_kind,
        detector_records=observation.detector_records,
        relation_records=observation.relation_records,
        pattern_claims=observation.pattern_claims,
        operation_hypotheses=observation.operation_hypotheses,
        candidate_seeds=[*observation.candidate_seeds, bad_seed],
    )
    errors = validate_observation(observation)
    assert any("operator/expression mismatch" in error for error in errors)


def test_candidate_schema_requires_candidate_local_payloads() -> None:
    observation = _minimal_observation()
    candidates = _minimal_candidates()
    assert validate_candidates(candidates, observation) == []


def test_validators_reject_non_public_expression_sources_with_columns() -> None:
    observation = _minimal_observation()
    bad_seed = CandidateSeed(
        seed_id="S2",
        seed_kind="hypothesis_derived",
        inclusion_basis="mechanism",
        hypothesis_refs=["H1"],
        observation_refs=["C1", "H1", "P1"],
        operator="SHL_2",
        arity=1,
        source_column_ids=["U1"],
        expression="SHL_2(U1)",
        supported_rows=[],
        excluded_rows=[],
    )
    observation = ObservationOutput(
        step_id=observation.step_id,
        step_kind=observation.step_kind,
        detector_records=observation.detector_records,
        relation_records=observation.relation_records,
        pattern_claims=observation.pattern_claims,
        operation_hypotheses=observation.operation_hypotheses,
        candidate_seeds=[bad_seed],
    )

    errors = validate_observation(
        observation,
        columns={"IN": ["00000000"], "OUT": ["11111111"]},
    )
    assert any("U1" in error for error in errors)

    candidate_output = CandidateOutput(
        step_id="Step_1",
        candidate_pattern_records=[],
        candidate_relation_records=[],
        candidates=[
            CandidateRecord(
                candidate_id="Step_1_Cand_1",
                label="Candidate 1",
                expression="SHL_2(U1)",
                seed_refs=["S2"],
                observation_refs=["C1", "H1", "P1"],
                candidate_refs=[],
                matched_rows=[],
                excluded_rows=["Row_0"],
                matched_examples=[],
                excluded_examples=[],
                symbolic_relation="candidate behavior is compared against OUT",
                fit_explanation="differs from OUT",
                materialization_value="partial_fit",
            )
        ],
    )
    errors = validate_candidates(
        candidate_output,
        observation,
        columns={"IN": ["00000000"], "OUT": ["11111111"]},
    )
    assert any("U1" in error for error in errors)


def test_candidate_validator_rejects_candidate_local_record_for_unknown_candidate() -> (
    None
):
    observation = _minimal_observation()
    candidates = CandidateOutput(
        step_id="Step_1",
        candidate_pattern_records=[],
        candidate_relation_records=[
            CandidateRelationRecord(
                relation_id="CR1",
                candidate_id="Step_1_Cand_999",
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                matched_examples=[],
                excluded_examples=[],
                relation_text="local candidate-to-OUT comparison",
            )
        ],
        candidates=_minimal_candidates().candidates,
    )
    errors = validate_candidates(candidates, observation)
    assert any("candidate_id 'Step_1_Cand_999' not found" in error for error in errors)


def test_candidate_validator_rejects_wrong_step_family_expression() -> None:
    observation = _minimal_observation()
    candidates = CandidateOutput(
        step_id="Step_1",
        candidate_pattern_records=[],
        candidate_relation_records=[
            CandidateRelationRecord(
                relation_id="CR1",
                candidate_id="Step_1_Cand_1",
                supported_rows=["Row_0"],
                excluded_rows=["Row_1"],
                matched_examples=[],
                excluded_examples=[],
                relation_text="local comparison",
            )
        ],
        candidates=[
            CandidateRecord(
                candidate_id="Step_1_Cand_1",
                label="Candidate 1",
                expression="XOR(A,B)",
                seed_refs=["S1"],
                observation_refs=["C1", "H1", "P1"],
                candidate_refs=["CR1"],
                matched_rows=["Row_0"],
                excluded_rows=["Row_1"],
                matched_examples=[],
                excluded_examples=[],
                symbolic_relation="candidate behavior is compared against OUT",
                fit_explanation="differs from OUT on Row_1",
                materialization_value="partial_fit",
            )
        ],
    )
    errors = validate_candidates(candidates, observation)
    assert any("requires unary operator" in error for error in errors)


def test_deduction_requires_real_symbolic_lineage_refs() -> None:
    observation = _minimal_observation()
    candidates = _minimal_candidates()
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
                observation_refs=["C1", "P1"],
                candidate_refs=["CR1"],
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                justification="perfect visible-row fit",
            )
        ],
        materialization_groups=[
            MaterializationGroup(
                group_id="G1",
                candidate_ids=["Step_1_Cand_1"],
                group_basis="single_best_path",
                observation_refs=["C1", "P1"],
                candidate_refs=["CR1"],
                justification="sole strongest candidate",
            )
        ],
        symbolic_justification=SymbolicJustification(
            observation_refs=["C1", "P1"],
            candidate_refs=["CR1"],
            statement="Materialized Candidate 1 from public observation and candidate-local evidence.",
        ),
    )
    assert validate_deduction(deduction, candidates, observation) == []


def test_deduction_validator_rejects_unknown_same_step_refs() -> None:
    observation = _minimal_observation()
    candidates = _minimal_candidates()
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
                observation_refs=["C1", "P999"],
                candidate_refs=["CR999"],
                supported_rows=["Row_0", "Row_1"],
                excluded_rows=[],
                justification="bad refs",
            )
        ],
        materialization_groups=[
            MaterializationGroup(
                group_id="G1",
                candidate_ids=["Step_1_Cand_1"],
                group_basis="single_best_path",
                observation_refs=["C1"],
                candidate_refs=["CR1"],
                justification="sole strongest candidate",
            )
        ],
        symbolic_justification=SymbolicJustification(
            observation_refs=["P404"],
            candidate_refs=["CR1"],
            statement="bad refs",
        ),
    )
    errors = validate_deduction(deduction, candidates, observation)
    assert any("unknown same-step observation_ref 'P999'" in error for error in errors)
    assert any("unknown same-step candidate_ref 'CR999'" in error for error in errors)
    assert any("unknown same-step observation_ref 'P404'" in error for error in errors)
