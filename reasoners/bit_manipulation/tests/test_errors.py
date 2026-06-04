from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from reasoners.bit_manipulation import reasoning_bit_manipulation
from reasoners.bit_manipulation.errors import BitReasonerHardFail
from reasoners.bit_manipulation.input import load_investigation_problems

from .fixtures import load_required_fixture_payloads, problem_from_fixture_payload


def _jsonl_path(tmp_path: Path, payload: dict[str, Any]) -> Path:
    path = tmp_path / "problems.jsonl"
    path.write_text(json.dumps(payload) + "\n")
    return path


@pytest.fixture
def valid_payload() -> Iterator[dict[str, Any]]:
    yield dict(load_required_fixture_payloads()["0031df9c"])


@pytest.mark.parametrize(
    ("mutation", "expected_code"),
    [
        (lambda payload: payload.pop("chosen_formula"), "formula_missing"),
        (lambda payload: payload.update(chosen_formula=""), "formula_missing"),
        (lambda payload: payload.update(target="101"), "input_schema_invalid"),
        (
            lambda payload: payload["examples"][0].update(input_value="1010101x"),
            "input_schema_invalid",
        ),
        (
            lambda payload: payload["examples"][0].update(output_value="1010101x"),
            "input_schema_invalid",
        ),
        (
            lambda payload: payload.update(formula_replay_error="mismatch"),
            "input_not_validated_correct",
        ),
        (
            lambda payload: payload.pop("formula_replay_error"),
            "input_not_validated_correct",
        ),
        (
            lambda payload: payload.update(validated_correct=False),
            "input_not_validated_correct",
        ),
        (lambda payload: payload.update(correct=False), "input_not_validated_correct"),
        (lambda payload: payload.update(correct=0), "input_not_validated_correct"),
        (lambda payload: payload.update(correct="true"), "input_not_validated_correct"),
    ],
)
def test_malformed_rows_hard_fail_with_typed_failure(
    tmp_path: Path,
    valid_payload: dict[str, Any],
    mutation: Any,
    expected_code: str,
) -> None:
    mutation(valid_payload)
    path = _jsonl_path(tmp_path, valid_payload)

    with pytest.raises(BitReasonerHardFail) as hard_fail:
        load_investigation_problems(path=path)

    assert hard_fail.value.failure.problem_id == valid_payload.get("id")
    assert hard_fail.value.failure.code == expected_code
    assert hard_fail.value.failure.stage == "input_normalize"
    assert hard_fail.value.failure.details


def test_missing_input_file_hard_fails_with_typed_failure(tmp_path: Path) -> None:
    with pytest.raises(BitReasonerHardFail) as hard_fail:
        load_investigation_problems(path=tmp_path / "missing.jsonl")

    assert hard_fail.value.failure.problem_id is None
    assert hard_fail.value.failure.code == "input_file_missing"
    assert hard_fail.value.failure.stage == "input_load"


def test_invalid_json_hard_fails_with_typed_failure(tmp_path: Path) -> None:
    path = tmp_path / "problems.jsonl"
    path.write_text("not-json\n")

    with pytest.raises(BitReasonerHardFail) as hard_fail:
        load_investigation_problems(path=path)

    assert hard_fail.value.failure.problem_id is None
    assert hard_fail.value.failure.code == "input_json_invalid"
    assert hard_fail.value.failure.stage == "input_load"


def test_public_api_catches_input_hard_failures() -> None:
    problem = problem_from_fixture_payload(load_required_fixture_payloads()["0031df9c"])
    problem.id = "missing-canonical-id"

    assert reasoning_bit_manipulation(problem) is None
