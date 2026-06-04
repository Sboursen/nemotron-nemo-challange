from __future__ import annotations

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
    assert materialization["operation_pattern_validation"]["result"][
        "all_observed_bits_realized"
    ] is True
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
        assert materialization["operation_introduction"][
            "linked_observation_ids"
        ] == observation_ids
        assert materialization["operation_pattern_validation_target"][
            "linked_observation_ids"
        ] == observation_ids
        assert all(
            observation["visible_sources"] == ["IN"]
            and observation["visible_target"] != materialization["column_id"]
            for observation in materialization["visible_pattern_observations"]
        )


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
