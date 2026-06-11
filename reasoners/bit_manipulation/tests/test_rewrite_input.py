from __future__ import annotations

import json
from dataclasses import fields, is_dataclass
from typing import Any

import pytest

from reasoners.bit_manipulation.dto import build_bit_manipulation_proof_dto
from reasoners.bit_manipulation.rewrite_input import (
    BitRewriteInput,
    build_bit_rewrite_input,
    serialize_bit_rewrite_input,
)

from .fixtures import (
    CANONICAL_PROBLEMS_JSONL,
    REQUIRED_FIXTURE_IDS,
    load_required_fixture_payloads,
    problem_from_fixture_payload,
)


FORBIDDEN_REWRITE_KEYS = {
    "problem_id",
    "chosen_formula",
    "formula_dag",
    "canonical_key",
    "gold_answer",
    "prediction",
    "artifact_metadata",
    "validated_correct",
    "formula_replay_error",
    "computed_column",
    "bit_calculations",
    "root_outcome",
    "natural_language_proof",
}


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_rewrite_input_packages_public_answer_context_without_problem_id(
    fixture_id: str,
) -> None:
    payload = load_required_fixture_payloads()[fixture_id]
    dto = build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))

    rewrite_input = build_bit_rewrite_input(dto)
    serialized = serialize_bit_rewrite_input(rewrite_input)

    assert isinstance(rewrite_input, BitRewriteInput)
    assert "problem_id" not in {field.name for field in fields(rewrite_input)}
    assert serialized["dto_kind"] == "public"
    assert serialized["support_rows"]
    assert serialized["query_row"]["output_value"] is None
    assert serialized["target_input"] == payload["target"]
    assert serialized["column_plan"]
    assert serialized["steps"]
    assert serialized["final_answer"] == dto.final_answer
    assert serialized["boxed_final_answer"] == dto.final_answer_path.boxed_final_answer
    assert serialized["final_answer_path"]["boxed_final_answer"] == (
        dto.final_answer_path.boxed_final_answer
    )
    assert serialized["validation_summary"]["disclosure_validated"] is True
    assert serialized["rewrite_contract"]["required_final_answer"] == dto.final_answer
    assert serialized["rewrite_contract"]["required_boxed_final_answer"] == (
        dto.final_answer_path.boxed_final_answer
    )
    assert serialized["rewrite_contract"]["required_materialization_ids"] == [
        materialization["candidate_id"]
        for step in serialized["steps"]
        for materialization in step["materializations"]
    ]
    assert _all_dto_kinds_are_public(serialized)


def test_rewrite_input_prunes_private_and_full_calculation_detail() -> None:
    payload = load_required_fixture_payloads()[REQUIRED_FIXTURE_IDS[0]]
    dto = build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))

    serialized = serialize_bit_rewrite_input(build_bit_rewrite_input(dto))

    assert not (_all_keys(serialized) & FORBIDDEN_REWRITE_KEYS)
    assert "Query_Row" in tuple(_all_scalar_strings(serialized))
    assert "OUT" not in serialized["query_row"]
    proof_payload = {
        key: value for key, value in serialized.items() if key != "rewrite_contract"
    }
    assert not any(
        "gold_answer" in value for value in _all_scalar_strings(proof_payload)
    )
    assert not any(
        "chosen_formula" in value for value in _all_scalar_strings(proof_payload)
    )


def test_rewrite_input_uses_current_root_required_comparison_role() -> None:
    payload = load_required_fixture_payloads()["00066667"]
    dto = build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))

    serialized = serialize_bit_rewrite_input(build_bit_rewrite_input(dto))
    root_materialization = next(
        materialization
        for step in serialized["steps"]
        for materialization in step["materializations"]
        if materialization["column_id"]
        == serialized["validation_summary"]["root_column_id"]
    )

    assert all(
        row["output_value"] is not None
        for row in root_materialization["computed_support_values"]
    )


def test_rewrite_input_includes_ordered_0ec17d2e_target_formula_replay() -> None:
    payload = load_required_fixture_payloads()["0ec17d2e"]
    dto = build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))

    serialized = serialize_bit_rewrite_input(build_bit_rewrite_input(dto))
    replay = serialized["target_formula_replay"]

    assert replay["dto_kind"] == "public"
    assert replay["row_id"] == "Query_Row"
    assert tuple(step["column_id"] for step in replay["steps"]) == tuple(
        node["column_id"] for node in serialized["column_plan"]
    )
    assert all("OUT" not in step["source_values"] for step in replay["steps"])
    assert replay["steps"][-1]["column_id"] == "Col_8"
    assert replay["steps"][-1]["computed_value"] == "00111111"
    assert replay["final_column_id"] == "Col_8"
    assert replay["final_answer"] == "00111111"
    assert serialized["final_answer_path"]["source"] == "target_formula_replay"
    assert serialized["boxed_final_answer"] == "\\boxed{00111111}"


def test_rewrite_input_orders_0ec17d2e_step_4_phase_13_records() -> None:
    payload = load_required_fixture_payloads()["0ec17d2e"]
    dto = build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))

    serialized = serialize_bit_rewrite_input(build_bit_rewrite_input(dto))
    step_4 = next(step for step in serialized["steps"] if step["step_id"] == "Step_4")
    materialization = next(
        item
        for item in step_4["materializations"]
        if item["column_id"] == serialized["root_column_id"]
    )

    assert materialization["phase_13_record_order"] == [
        "visible_trace_before",
        "visible_pattern_observations",
        "operation_introduction",
        "operation_pattern_validation_target",
        "materialization",
        "operation_pattern_validation",
        "root_output_validation_target",
        "root_output_validation",
        "visible_trace_delta",
    ]
    assert step_4["visible_columns_before"] == [
        "Col_1",
        "Col_2",
        "Col_3",
        "Col_4",
        "Col_5",
        "Col_6",
        "Col_7",
    ]
    assert materialization["visible_pattern_observations"]
    assert {
        observation["family"]
        for observation in materialization["visible_pattern_observations"]
    } == {"conditional_follow_pattern", "conditional_invert_pattern"}
    assert all(
        observation["visible_target"] == "OUT"
        for observation in materialization["visible_pattern_observations"]
    )
    assert materialization["operation_introduction"]["introduction_id"] == "OI_8"
    assert materialization["operation_pattern_validation_target"] is not None
    assert (
        materialization["operation_pattern_validation"]["result"][
            "all_observed_bits_realized"
        ]
        is True
    )
    assert materialization["root_output_validation_target"]["validation_scope"] == (
        "root_output_support_rows"
    )
    assert materialization["root_output_validation"]["all_support_rows_match"] is True
    assert materialization["visible_trace_delta"]["added_column_id"] == "Col_8"


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_rewrite_input_orders_and_links_step_1_phase_13_records(
    fixture_id: str,
) -> None:
    payload = load_required_fixture_payloads()[fixture_id]
    dto = build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))

    serialized = serialize_bit_rewrite_input(build_bit_rewrite_input(dto))
    step_1 = next(step for step in serialized["steps"] if step["step_id"] == "Step_1")

    for materialization in step_1["materializations"]:
        observation_ids = [
            observation["observation_id"]
            for observation in materialization["visible_pattern_observations"]
        ]
        assert materialization["phase_13_record_order"][:4] == [
            "visible_trace_before",
            "visible_pattern_observations",
            "operation_introduction",
            "operation_pattern_validation_target",
        ]
        assert materialization["visible_pattern_observations"]
        assert (
            materialization["operation_introduction"]["linked_observation_ids"]
            == observation_ids
        )
        assert (
            materialization["operation_pattern_validation_target"][
                "linked_observation_ids"
            ]
            == observation_ids
        )
        assert all(
            observation["visible_sources"] == ["IN"]
            and observation["visible_target"] != materialization["column_id"]
            for observation in materialization["visible_pattern_observations"]
        )


def test_f5d096da_rewrite_input_exposes_renderer_ready_complete_unary_table() -> None:
    rewrite_input = _rewrite_input_for_fixture("f5d096da")
    serialized = serialize_bit_rewrite_input(rewrite_input)
    materialization = serialized["steps"][0]["materializations"][0]

    table = _public_table(materialization, "unary_movement")

    assert table["evidence_status"] == "complete"
    assert table["source_ref"] == "IN"
    assert table["target_ref"] == "OUT"
    assert table["target_role"] == "support_out_check"
    assert table["support_ratio"] == {"matched": 7, "total": 7}
    assert table["mismatch_rows"] == []
    assert table["caveats"] == []
    assert table["missing_domain"] is None
    assert table["checked_bit_positions"] == [
        "b7",
        "b6",
        "b5",
        "b4",
        "b3",
        "b2",
        "b1",
        "b0",
    ]
    assert table["source_bit_positions"] == [
        "b2",
        "b1",
        "b0",
        "b7",
        "b6",
        "b5",
        "b4",
        "b3",
    ]
    row_1 = _public_row(table, "Row_1")
    assert row_1 == {
        "dto_kind": "public",
        "row_id": "Row_1",
        "checked_bit_positions": ["b7", "b6", "b5", "b4", "b3", "b2", "b1", "b0"],
        "source_bit_positions_by_ref": {
            "IN": ["b2", "b1", "b0", "b7", "b6", "b5", "b4", "b3"]
        },
        "source_bits_by_ref": {"IN": "10110101"},
        "input_bits": "10110101",
        "out_bits": "10110101",
        "expected_bits": "10110101",
        "forced_bits": None,
        "majority_bits": None,
        "selected_bits": None,
        "status": "match",
    }


def test_780bf5c8_rewrite_input_exposes_partial_unary_and_and_tables() -> None:
    rewrite_input = _rewrite_input_for_fixture("780bf5c8")
    serialized = serialize_bit_rewrite_input(rewrite_input)
    step_1 = serialized["steps"][0]
    step_2 = serialized["steps"][1]
    shr = next(
        item for item in step_1["materializations"] if item["expression"] == "SHR_7(IN)"
    )
    not_in = next(
        item for item in step_1["materializations"] if item["expression"] == "NOT(IN)"
    )
    and_root = step_2["materializations"][0]

    fixed_fill = _public_table(shr, "unary_fixed_fill")
    movement = _public_table(shr, "unary_movement")
    inversion = _public_table(not_in, "unary_inversion")
    force_zero = _public_table(and_root, "composition_force_zero")
    follow = _public_table(and_root, "composition_follow")

    assert fixed_fill["evidence_status"] == "complete"
    assert fixed_fill["support_ratio"] == {"matched": 8, "total": 8}
    assert fixed_fill["checked_bit_positions"] == [
        "b7",
        "b6",
        "b5",
        "b4",
        "b3",
        "b2",
        "b1",
    ]
    assert _public_row(fixed_fill, "Row_1")["forced_bits"] == "0000000"
    assert _public_row(fixed_fill, "Row_1")["out_bits"] == "0000000"

    assert movement["evidence_status"] == "partial"
    assert movement["support_ratio"] == {"matched": 5, "total": 8}
    assert movement["mismatch_rows"] == ["Row_1", "Row_3", "Row_5"]
    assert "partial unary evidence" in movement["caveats"]
    assert _public_row(movement, "Row_1")["source_bits_by_ref"] == {"IN": "1"}
    assert _public_row(movement, "Row_1")["out_bits"] == "0"
    assert _public_row(movement, "Row_1")["status"] == "mismatch"

    assert inversion["evidence_status"] == "partial"
    assert inversion["support_ratio"] == {"matched": 6, "total": 8}
    assert inversion["mismatch_rows"] == ["Row_2", "Row_6"]
    assert "not standalone proof" in inversion["caveats"]
    assert _public_row(inversion, "Row_2")["expected_bits"] == "1"
    assert _public_row(inversion, "Row_2")["out_bits"] == "0"

    assert force_zero["source_refs"] == ["Col_1", "Col_2"]
    assert force_zero["target_ref"] == "OUT"
    assert force_zero["evidence_status"] == "complete"
    assert force_zero["support_ratio"] == {"matched": 8, "total": 8}
    assert _public_row(force_zero, "Row_2")["forced_bits"] == "00000000"
    assert _public_row(force_zero, "Row_2")["out_bits"] == "00000000"

    assert follow["evidence_status"] == "complete"
    assert follow["support_ratio"] == {"matched": 5, "total": 5}
    assert follow["missing_domain"] is None
    assert _public_row(follow, "Row_7")["expected_bits"] == "1"
    assert _public_row(follow, "Row_7")["out_bits"] == "1"


def test_01e395d0_rewrite_input_exposes_composition_source_target_rows() -> None:
    rewrite_input = _rewrite_input_for_fixture("01e395d0")
    serialized = serialize_bit_rewrite_input(rewrite_input)
    root = next(
        item
        for step in serialized["steps"]
        for item in step["materializations"]
        if item["column_id"] == serialized["root_column_id"]
    )

    follow = _public_table(root, "composition_follow")
    force_one = _public_table(root, "composition_force_one")

    assert follow["operator"] == "OR"
    assert follow["source_refs"] == ["Col_1", "Col_4"]
    assert follow["source_ref"] == "Col_1"
    assert follow["condition_ref"] == "Col_4"
    assert follow["target_ref"] == "OUT"
    assert follow["evidence_status"] == "complete"
    assert follow["support_ratio"] == {"matched": 8, "total": 8}
    assert _public_row(follow, "Row_1")["source_bits_by_ref"] == {
        "Col_1": "00001",
        "Col_4": "00000",
    }
    assert _public_row(follow, "Row_1")["expected_bits"] == "00001"
    assert _public_row(follow, "Row_1")["out_bits"] == "00001"

    assert force_one["operator"] == "OR"
    assert force_one["source_refs"] == ["Col_1", "Col_4"]
    assert force_one["condition_ref"] == "Col_4"
    assert force_one["evidence_status"] == "complete"
    assert force_one["support_ratio"] == {"matched": 8, "total": 8}
    assert _public_row(force_one, "Row_2")["forced_bits"] == "11111"
    assert _public_row(force_one, "Row_2")["out_bits"] == "11111"
    assert "OUT" not in force_one["source_refs"]


def _all_dto_kinds_are_public(value: Any) -> bool:
    if isinstance(value, dict):
        if "dto_kind" in value and value["dto_kind"] != "public":
            return False
        return all(_all_dto_kinds_are_public(child) for child in value.values())
    if isinstance(value, list):
        return all(_all_dto_kinds_are_public(child) for child in value)
    return True


def _all_keys(value: Any) -> set[str]:
    keys: set[str] = set()
    if isinstance(value, dict):
        keys.update(value)
        for child in value.values():
            keys.update(_all_keys(child))
    elif isinstance(value, list):
        for child in value:
            keys.update(_all_keys(child))
    return keys


def _all_scalar_strings(value: Any) -> tuple[str, ...]:
    if is_dataclass(value):
        return tuple(
            item
            for field in fields(value)
            for item in _all_scalar_strings(getattr(value, field.name))
        )
    if isinstance(value, dict):
        return tuple(
            item for child in value.values() for item in _all_scalar_strings(child)
        )
    if isinstance(value, list | tuple):
        return tuple(item for child in value for item in _all_scalar_strings(child))
    if isinstance(value, str):
        return (value,)
    return ()


def _rewrite_input_for_fixture(fixture_id: str) -> BitRewriteInput:
    with CANONICAL_PROBLEMS_JSONL.open() as handle:
        for line in handle:
            payload = json.loads(line)
            if payload.get("id") == fixture_id:
                return build_bit_rewrite_input(
                    build_bit_manipulation_proof_dto(
                        problem_from_fixture_payload(payload)
                    )
                )
    raise AssertionError(f"Missing fixture id: {fixture_id}")


def _public_table(materialization: dict[str, Any], table_kind: str) -> dict[str, Any]:
    return next(
        table
        for table in materialization["public_evidence_tables"]
        if table["table_kind"] == table_kind
    )


def _public_row(table: dict[str, Any], row_id: str) -> dict[str, Any]:
    return next(row for row in table["rows"] if row["row_id"] == row_id)
