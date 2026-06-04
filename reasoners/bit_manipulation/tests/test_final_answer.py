from __future__ import annotations

import re
from dataclasses import replace

import pytest

from reasoners.bit_manipulation import reasoning_bit_manipulation
from reasoners.bit_manipulation.calculation import build_bit_calculation
from reasoners.bit_manipulation.errors import BitReasonerHardFail
from reasoners.bit_manipulation.formula import replay_formula
from reasoners.bit_manipulation.input import load_investigation_problems
from reasoners.bit_manipulation.trace import build_column_trace

from .fixtures import (
    REQUIRED_FIXTURE_IDS,
    assert_exactly_one_boxed_answer,
    load_required_fixture_payloads,
    problem_from_fixture_payload,
)


EXPECTED_TARGET_ANSWERS = {
    "0031df9c": "00110100",
    "00066667": "10010111",
    "000b53cf": "01000011",
    "01d894fb": "11000000",
    "004ef7c7": "11111111",
    "01e395d0": "01011101",
    "0ec17d2e": "00111111",
}


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_calculation_materializes_every_column_over_support_and_query(
    fixture_id: str,
) -> None:
    problem = load_investigation_problems(ids=(fixture_id,))[0]

    calculation = build_bit_calculation(problem, build_column_trace(problem))

    assert tuple(column.column_id for column in calculation.computed_columns) == tuple(
        node.column_id for node in calculation.column_plan
    )
    for column in calculation.computed_columns:
        assert column.dto_kind == "public"
        assert column.computed_query_value == next(
            value.computed_value for value in column.row_values if value.is_query_row
        )
        assert re.fullmatch(r"[01]{8}", column.computed_query_value)
        assert tuple(value.row_id for value in column.row_values) == (
            *(example.row_id for example in problem.examples),
            "Query_Row",
        )
        for value in column.row_values:
            assert value.dto_kind == "public"
            assert re.fullmatch(r"[01]{8}", value.computed_value)
            assert tuple(bit.bit_label for bit in value.bit_calculations) == (
                "b7",
                "b6",
                "b5",
                "b4",
                "b3",
                "b2",
                "b1",
                "b0",
            )
            assert tuple(bit.bit for bit in value.bit_calculations) == tuple(
                range(7, -1, -1)
            )
            assert "OUT" not in value.source_values


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_root_validation_compares_support_rows_but_not_query_row(
    fixture_id: str,
) -> None:
    problem = load_investigation_problems(ids=(fixture_id,))[0]

    calculation = build_bit_calculation(problem, build_column_trace(problem))

    assert calculation.root_validation.all_support_rows_match is True
    assert calculation.root_validation.mismatched_support_rows == ()
    assert calculation.root_validation.query_row_evaluated is True
    assert calculation.root_validation.comparisons_by_row == {
        example.row_id: True for example in problem.examples
    }
    assert "Query_Row" not in calculation.root_validation.comparisons_by_row
    assert (
        calculation.final_answer_path.final_answer
        == EXPECTED_TARGET_ANSWERS[fixture_id]
    )
    assert calculation.final_answer_path.computed_query_value == (
        calculation.final_answer_path.final_answer
    )
    assert calculation.final_answer_path.boxed_final_answer == (
        f"\\boxed{{{EXPECTED_TARGET_ANSWERS[fixture_id]}}}"
    )


def test_target_formula_replay_computes_0ec17d2e_final_answer_without_query_out() -> None:
    problem = load_investigation_problems(ids=("0ec17d2e",))[0]

    calculation = build_bit_calculation(problem, build_column_trace(problem))
    replay = calculation.target_formula_replay

    assert replay.dto_kind == "public"
    assert replay.row_id == "Query_Row"
    assert tuple(step.column_id for step in replay.steps) == tuple(
        column.column_id for column in calculation.computed_columns
    )
    assert tuple(step.column_id for step in replay.steps) == tuple(
        node.column_id for node in calculation.column_plan
    )
    assert all("OUT" not in step.source_values for step in replay.steps)
    assert replay.steps[-1].column_id == "Col_8"
    assert replay.steps[-1].computed_value == "00111111"
    assert replay.final_column_id == "Col_8"
    assert replay.final_answer == "00111111"
    assert calculation.final_answer_path.source == "target_formula_replay"
    assert calculation.final_answer_path.computed_query_value == replay.final_answer
    assert calculation.final_answer_path.boxed_final_answer == "\\boxed{00111111}"


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_public_api_returns_exactly_one_boxed_final_answer(
    fixture_id: str,
) -> None:
    payload = load_required_fixture_payloads()[fixture_id]

    output = reasoning_bit_manipulation(problem_from_fixture_payload(payload))

    assert_exactly_one_boxed_answer(output, EXPECTED_TARGET_ANSWERS[fixture_id])
    assert output is not None
    assert "Answer:" not in output
    for forbidden in (
        "chosen_formula",
        "gold_answer",
        "prediction",
        "validated_correct",
        "formula_replay_error",
        "query OUT",
        "artifact",
        "node_",
        "canonical_key",
    ):
        assert forbidden not in output


def test_public_api_writes_no_artifacts_when_solving(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    payload = load_required_fixture_payloads()[REQUIRED_FIXTURE_IDS[0]]

    output = reasoning_bit_manipulation(problem_from_fixture_payload(payload))

    assert_exactly_one_boxed_answer(
        output, EXPECTED_TARGET_ANSWERS[REQUIRED_FIXTURE_IDS[0]]
    )
    assert not list(tmp_path.iterdir())


def test_replay_invalid_problem_still_hard_fails_or_returns_none() -> None:
    problem = load_investigation_problems(ids=(REQUIRED_FIXTURE_IDS[0],))[0]
    invalid_output = (
        "11111111" if problem.examples[0].output_value != "11111111" else "00000000"
    )
    broken_problem = replace(
        problem,
        examples=(
            replace(problem.examples[0], output_value=invalid_output),
            *problem.examples[1:],
        ),
    )

    with pytest.raises(BitReasonerHardFail) as hard_fail:
        replay_formula(broken_problem)

    assert hard_fail.value.failure.code == "formula_replay_mismatch"
    assert reasoning_bit_manipulation(broken_problem) is None
