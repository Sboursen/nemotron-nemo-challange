"""Runtime adapter tests."""

from __future__ import annotations

import re

from ..core.step_rules import parse_step_id
from ..investigation_loader import (
    load_investigation_problems,
    select_investigation_problems,
)
from ..runtime.adapter import build_runtime_problem_request


def _problem(problem_id: str):
    return select_investigation_problems(
        load_investigation_problems(), problem_id=problem_id
    )[0]


def _observed_out(problem):
    return [example.output_value for example in problem.examples] + ["?"]


def _assert_public_columns_only(step) -> None:
    forbidden_prefixes = ("U", "C")
    for column_id in step.columns:
        assert not (
            column_id.startswith(forbidden_prefixes)
            and not column_id.startswith("Col_")
        ), column_id
    for column_id in step.columns:
        if column_id.startswith("Col_"):
            assert f"Diff_{column_id}_X_OUT" in step.columns


def _contains_private_formula_alias(expression: str) -> bool:
    return re.search(r"\b[UC]\d+\b", expression) is not None


def test_unary_row_builds_step1_request() -> None:
    problem = _problem("0031df9c")
    request = build_runtime_problem_request(problem)
    assert request.problem_id == "0031df9c"
    assert request.target_input == "11010000"
    assert request.final_formula == ""
    assert request.target_value == ""
    assert request.final_answer == ""
    assert [step.step_id for step in request.steps] == ["Step_1"]
    assert request.steps[0].example_count == 10
    assert request.steps[0].columns["OUT"] == _observed_out(problem)
    assert request.steps[0].columns["IN"][-1] == problem.target
    assert request.steps[0].pattern_records == []
    assert request.steps[0].coverage_requirements


def test_composition_row_builds_unary_then_composition_steps() -> None:
    problem = _problem("00066667")
    request = build_runtime_problem_request(problem)
    assert [step.step_id for step in request.steps] == ["Step_1", "Step_2"]
    assert parse_step_id(request.steps[0].step_id).is_unary
    assert parse_step_id(request.steps[1].step_id).is_composition
    assert request.steps[1].coverage_requirements[0].operator == "XOR"
    assert all(step.columns["OUT"] == _observed_out(problem) for step in request.steps)
    assert all(step.columns["IN"][-1] == problem.target for step in request.steps)
    for step in request.steps:
        _assert_public_columns_only(step)


def test_nested_composition_step_ids_are_deterministic() -> None:
    problem = _problem("004ef7c7")
    request = build_runtime_problem_request(problem)
    assert [step.step_id for step in request.steps] == ["Step_1", "Step_2", "Step_3"]
    assert all(step.columns["OUT"] == _observed_out(problem) for step in request.steps)
    for step in request.steps:
        _assert_public_columns_only(step)
    assert all(
        requirement.operator in {"XOR", "OR"}
        for step in request.steps[1:]
        for requirement in step.coverage_requirements
    )


def test_composition_steps_expose_col_n_and_diff_columns_only() -> None:
    request = build_runtime_problem_request(_problem("004ef7c7"))
    step2 = request.steps[1]
    step3 = request.steps[2]

    assert any(column_id.startswith("Col_") for column_id in step2.columns)
    assert any(column_id.startswith("Diff_Col_") for column_id in step2.columns)
    assert "Col_1" in step3.columns
    assert "Diff_Col_1_X_OUT" in step3.columns
    assert all(
        not _contains_private_formula_alias(requirement.expression)
        for step in request.steps
        for requirement in step.coverage_requirements
    )


def test_01e395d0_public_trace_uses_observed_out_and_col_frontier() -> None:
    problem = _problem("01e395d0")
    request = build_runtime_problem_request(problem)

    assert [step.step_id for step in request.steps] == ["Step_1", "Step_2", "Step_3"]
    assert all(step.columns["OUT"] == _observed_out(problem) for step in request.steps)
    assert [req.expression for req in request.steps[0].coverage_requirements] == [
        "SHR_4(IN)",
        "ROTL_3(IN)",
        "NOT_SHL_7(IN)",
    ]
    assert request.steps[1].coverage_requirements[0].expression == "XOR(Col_2,Col_3)"
    assert request.steps[2].coverage_requirements[0].expression == "OR(Col_1,Col_4)"
    for step in request.steps:
        _assert_public_columns_only(step)
        assert all(
            not _contains_private_formula_alias(requirement.expression)
            for requirement in step.coverage_requirements
        )
