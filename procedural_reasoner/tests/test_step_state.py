from __future__ import annotations

from dataclasses import asdict

from procedural_reasoner.candidates import VisibleCandidate
from procedural_reasoner.step_state import (
    build_candidate_record,
    build_step_identity,
)


def test_step_identity_serializes_cleanly() -> None:
    identity = build_step_identity(2)

    assert asdict(identity) == {
        "step_number": 2,
        "token": "Step_2",
        "display_label": "Step 2",
    }


def test_step_identity_handles_large_numbers() -> None:
    assert build_step_identity(26).token == "Step_26"
    assert build_step_identity(27).token == "Step_27"
    assert build_step_identity(28).token == "Step_28"


def test_candidate_record_carries_column_sources_for_direct_candidates() -> None:
    candidate = VisibleCandidate(
        label="SHR_2",
        expression="SHR_2(Col_1)",
        rows=["00101100", "00001111", "?"],
        operator="SHR",
        amount=2,
        is_on_formula=True,
        consumed_node_ids=(3,),
        source_node_ids=(3,),
        raw_expression="SHR_2(SHL_1(IN))",
    )

    record = build_candidate_record(candidate, candidate_id="Step_2_Cand_1")

    assert record.candidate_id == "Step_2_Cand_1"
    assert record.base_operator == "SHR"
    assert record.amount == 2
    assert record.is_negated is False
    assert record.definition_key == "SHR_2"
    assert record.definition_keys == ("SHR_2",)
    assert record.raw_expression == "SHR_2(SHL_1(IN))"
    assert record.source_labels == ("Col_1",)
    assert record.source_expressions == ("Col_1",)


def test_candidate_record_carries_definition_identity_for_fused_unary_forms() -> None:
    candidate = VisibleCandidate(
        label="NOT_SHL_7",
        expression="NOT_SHL_7(IN)",
        rows=["10101110", "00010010", "?"],
        operator="NOT_SHL",
        amount=7,
        is_on_formula=True,
        consumed_node_ids=(2, 3),
        source_node_ids=(2, 3),
        raw_expression="NOT_SHL_7(IN)",
    )

    record = build_candidate_record(candidate, candidate_id="Step_1_Cand_1")

    assert record.base_operator == "SHL"
    assert record.amount == 7
    assert record.is_negated is True
    assert record.definition_key == "NOT_SHL_7"
    assert record.definition_keys == ("NOT_SHL_7",)
    assert record.raw_expression == "NOT_SHL_7(IN)"
    assert record.source_labels == ("IN",)
    assert record.source_expressions == ("IN",)


def test_candidate_record_preserves_multi_source_order() -> None:
    candidate = VisibleCandidate(
        label="XOR",
        expression="XOR(Col_2,Col_1)",
        rows=["00110011", "01010101", "?"],
        operator="XOR",
        amount=None,
        is_on_formula=True,
        consumed_node_ids=(4, 5),
        source_node_ids=(4, 5),
        raw_expression="XOR(Col_2,Col_1)",
    )

    record = build_candidate_record(candidate, candidate_id="Step_3_Cand_1")

    assert record.source_labels == ("Col_2", "Col_1")
    assert record.source_expressions == ("Col_2", "Col_1")
