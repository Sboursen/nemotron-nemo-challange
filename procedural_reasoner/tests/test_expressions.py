from __future__ import annotations

import pytest

from procedural_reasoner.expressions import (
    ParsedExpression,
    SUPPORTED_BASE_OPERATORS,
    get_definition_key,
    is_supported_expression,
    lower_expression,
    parse_expression,
)


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        ("NOT(IN)", ParsedExpression("NOT", ("IN",), None)),
        ("XOR(Step A,Step B)", ParsedExpression("XOR", ("Step A", "Step B"), None)),
        (
            "CHOICE(IN,Step A,Step B)",
            ParsedExpression("CHOICE", ("IN", "Step A", "Step B"), None),
        ),
        ("SHL_3(IN)", ParsedExpression("SHL_3", ("IN",), "3")),
    ],
)
def test_parse_expression_supports_unary_binary_ternary_and_shift_forms(
    expr: str, expected: ParsedExpression
) -> None:
    assert parse_expression(expr) == expected


@pytest.mark.parametrize(
    "expr",
    [
        "NOT(IN)",
        "SHL_1(IN)",
        "SHR_7(IN)",
        "ROTL_4(IN)",
        "ROTR_2(IN)",
        "AND(IN,Step A)",
        "OR(IN,Step A)",
        "XOR(IN,Step A)",
        "MAJ(IN,Step A,Step B)",
        "CH(IN,Step A,Step B)",
        "CHOICE(IN,Step A,Step B)",
    ],
)
def test_is_supported_expression_accepts_all_canonical_supported_operators(
    expr: str,
) -> None:
    assert is_supported_expression(expr)


@pytest.mark.parametrize(
    ("expr", "runtime_op", "runtime_k"),
    [
        ("SHL_3(IN)", "shl", "3"),
        ("SHR_2(IN)", "shr", "2"),
        ("ROTL_5(IN)", "rotl", "5"),
        ("ROTR_3(IN)", "rotl", "5"),
        ("CHOICE(IN,Step A,Step B)", "ch", None),
        ("CH(IN,Step A,Step B)", "ch", None),
    ],
)
def test_lower_expression_maps_runtime_compatibility_rules(
    expr: str, runtime_op: str, runtime_k: str | None
) -> None:
    lowered = lower_expression(expr)

    assert lowered.operator == parse_expression(expr).operator
    assert lowered.arguments == parse_expression(expr).arguments
    assert lowered.runtime_op == runtime_op
    assert lowered.runtime_k == runtime_k


@pytest.mark.parametrize(
    ("expr", "expected_key"),
    [
        ("NOT(IN)", "NOT"),
        ("SHL_1(IN)", "SHL_1"),
        ("ROTR_3(IN)", "ROTR_3"),
        ("CHOICE(IN,Step A,Step B)", "CHOICE"),
        ("CH(IN,Step A,Step B)", "CHOICE"),
    ],
)
def test_get_definition_key_matches_prompt_doc_lookup_contract(
    expr: str, expected_key: str
) -> None:
    assert get_definition_key(expr) == expected_key


def test_removed_phase01_operators_are_not_supported_base_operators() -> None:
    assert {"REV", "ZERO", "ONES"}.isdisjoint(SUPPORTED_BASE_OPERATORS)


@pytest.mark.parametrize(
    "expr",
    [
        "NOT IN",
        "XOR(IN)",
        "MAJ(IN,Step A)",
        "ROTL_8(IN)",
        "NOT_1(IN)",
        "SHL_1_2(IN)",
        "ADD(IN,Step A)",
    ],
)
def test_parse_expression_raises_value_error_for_malformed_or_unsupported_forms(
    expr: str,
) -> None:
    with pytest.raises(ValueError):
        parse_expression(expr)


@pytest.mark.parametrize("expr", ["ADD(IN,Step A)", "NOT IN", "ROTL_8(IN)"])
def test_is_supported_expression_returns_false_for_invalid_or_unsupported_forms(
    expr: str,
) -> None:
    assert not is_supported_expression(expr)


@pytest.mark.parametrize("expr", ["REV(IN)", "ZERO()", "ONES()"])
def test_removed_phase01_operators_are_rejected_explicitly(expr: str) -> None:
    with pytest.raises(ValueError):
        parse_expression(expr)
    assert not is_supported_expression(expr)
    assert get_definition_key(expr) is None
