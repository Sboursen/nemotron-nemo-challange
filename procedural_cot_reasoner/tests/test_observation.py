"""Observation and seed boundary tests."""

from __future__ import annotations

from ..contracts.schemas import OperationHypothesis, PatternClaim
from ..contracts.schemas import DetectorRecord
from ..observation.analyzer import _attach_observation_examples
from ..observation.analyzer import analyze_observation
from ..observation.claim_builder import build_step2_claims
from ..seeds.planner import finalize_observation_output


def test_unary_ambiguity_groups_into_one_claim_with_multiple_hypotheses() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={
            "IN": ["00000001", "00000010", "00000100"],
            "OUT": ["00000010", "00000100", "00001000"],
        },
        example_count=3,
        pattern_records=[
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "same",
                "operation_hint": "left-by-1 slice movement",
                "supported_rows": (0, 1, 2),
                "excluded_rows": (),
            }
        ],
    )
    assert len(analysis.pattern_claims) == 1
    assert len(analysis.operation_hypotheses) == 2
    observation = finalize_observation_output(analysis)
    assert len(observation.candidate_seeds) == 2


def test_observation_examples_are_populated_deterministically() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={
            "IN": ["00000001", "00000010", "00000100"],
            "OUT": ["00000010", "00000100", "00001000"],
        },
        example_count=3,
        pattern_records=[
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "same",
                "operation_hint": "left-by-1 slice movement",
                "supported_rows": (0, 1, 2),
                "excluded_rows": (),
            }
        ],
    )
    claim = analysis.pattern_claims[0]
    assert [example.row_id for example in claim.matched_examples] == [
        "Row_0",
        "Row_1",
        "Row_2",
    ]


def test_hypothesis_examples_anchor_to_their_own_claim_source_columns() -> None:
    claims = [
        PatternClaim(
            claim_id="C1",
            claim_kind="unary_transform",
            evidence_refs=["P1"],
            source_column_ids=["A"],
            target_column_id="OUT",
            supported_rows=["Row_0"],
            excluded_rows=[],
            matched_examples=[],
            excluded_examples=[],
            claim_summary="claim on A",
            search_hint="hint A",
        ),
        PatternClaim(
            claim_id="C2",
            claim_kind="unary_transform",
            evidence_refs=["P2"],
            source_column_ids=["B"],
            target_column_id="OUT",
            supported_rows=["Row_1"],
            excluded_rows=[],
            matched_examples=[],
            excluded_examples=[],
            claim_summary="claim on B",
            search_hint="hint B",
        ),
    ]
    hypotheses = [
        OperationHypothesis(
            hypothesis_id="H1",
            anchor_claim_id="C1",
            name="hyp A",
            primary_family="shift_left",
            qualifiers=[],
            parameter_hint=None,
            evidence_refs=["P1"],
            supported_rows=["Row_0"],
            excluded_rows=[],
            matched_examples=[],
            excluded_examples=[],
            transformation_note="hypothesis on A",
            search_hint="search A",
        ),
        OperationHypothesis(
            hypothesis_id="H2",
            anchor_claim_id="C2",
            name="hyp B",
            primary_family="shift_left",
            qualifiers=[],
            parameter_hint=None,
            evidence_refs=["P2"],
            supported_rows=["Row_1"],
            excluded_rows=[],
            matched_examples=[],
            excluded_examples=[],
            transformation_note="hypothesis on B",
            search_hint="search B",
        ),
    ]
    _, updated_hypotheses = _attach_observation_examples(
        claims,
        hypotheses,
        columns={
            "A": ["10101010", "11110000"],
            "B": ["00001111", "01010101"],
            "OUT": ["10101010", "01010101"],
        },
    )
    assert updated_hypotheses[0].matched_examples[0].source_values == {"A": "10101010"}
    assert updated_hypotheses[1].matched_examples[0].source_values == {"B": "01010101"}


def test_candidate_planner_only_sees_finalized_public_seeds() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={"IN": ["00000001", "00000010"], "OUT": ["00000010", "00000100"]},
        example_count=2,
        pattern_records=[
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "same",
                "operation_hint": "left-by-1 slice movement",
                "supported_rows": (0, 1),
                "excluded_rows": (),
            }
        ],
    )
    assert analysis.proposed_seeds
    observation = finalize_observation_output(analysis)
    assert [seed.seed_id for seed in observation.candidate_seeds] == ["S1", "S2"]


def test_seed_planner_owns_final_public_seed_ids_and_unary_operator_tokens() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={"IN": ["00000001", "00000010"], "OUT": ["00000010", "00000100"]},
        example_count=2,
        pattern_records=[
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "same",
                "operation_hint": "left-by-1 slice movement",
                "supported_rows": (0, 1),
                "excluded_rows": (),
            }
        ],
    )
    assert all(not hasattr(seed, "seed_id") for seed in analysis.proposed_seeds)
    observation = finalize_observation_output(analysis)
    assert [seed.operator for seed in observation.candidate_seeds] == [
        "SHL_1",
        "ROTL_1",
    ]


def test_grouped_step2_claim_rows_are_recomputed_not_naively_union_merged() -> None:
    detectors = [
        DetectorRecord(
            pattern_id="P1",
            pattern_type="conditional_follow_pattern",
            source_column_ids=["A", "B"],
            target_column_id="OUT",
            supported_rows=["Row_0", "Row_1"],
            excluded_rows=["Row_2"],
            matched_examples=[],
            excluded_examples=[],
            relationship_text="follow branch",
            mechanism_hint="follow branch",
            condition_column_id="B",
            condition_value=0,
            reference_column_id="A",
        ),
        DetectorRecord(
            pattern_id="P2",
            pattern_type="conditional_invert_pattern",
            source_column_ids=["A", "B"],
            target_column_id="OUT",
            supported_rows=["Row_2"],
            excluded_rows=["Row_1"],
            matched_examples=[],
            excluded_examples=[],
            relationship_text="invert branch",
            mechanism_hint="invert branch",
            condition_column_id="B",
            condition_value=1,
            reference_column_id="A",
        ),
    ]
    claims, _, _ = build_step2_claims(detectors)
    assert claims[0].supported_rows == ["Row_0"]
    assert claims[0].excluded_rows == []
