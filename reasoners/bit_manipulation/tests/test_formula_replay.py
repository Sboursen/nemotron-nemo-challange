from __future__ import annotations

import pytest

from reasoners.bit_manipulation import reasoning_bit_manipulation
from reasoners.bit_manipulation.errors import BitReasonerHardFail
from reasoners.bit_manipulation.formula import (
    evaluate_formula,
    parse_formula,
    public_formula,
    replay_formula,
)
from reasoners.bit_manipulation.input import load_investigation_problems

from .fixtures import (
    REQUIRED_FIXTURE_IDS,
    assert_exactly_one_boxed_answer,
    load_required_fixture_payloads,
    problem_from_fixture_payload,
)


EXPECTED_ROOTS = {
    "0031df9c": "ROTL_6(IN)",
    "00066667": "XOR(SHL_1(IN),NOT_SHL_7(IN))",
    "000b53cf": "CHOICE(SHL_1(IN),SHR_1(IN),ROTL_2(IN))",
    "01d894fb": "AND(SHL_2(IN),ROTL_3(IN))",
    "004ef7c7": "OR(SHR_3(IN),XOR(ROTL_1(IN),NOT_SHL_3(IN)))",
    "01e395d0": "OR(SHR_4(IN),XOR(ROTL_3(IN),NOT_SHL_7(IN)))",
    "0ec17d2e": "XOR(AND(NOT_SHL_4(IN),OR(ROTL_2(IN),NOT_SHR_1(IN))),XOR(SHR_1(IN),ROTL_2(IN)))",
}

EXPECTED_TARGET_ANSWERS = {
    "0031df9c": "00110100",
    "00066667": "10010111",
    "000b53cf": "01000011",
    "01d894fb": "11000000",
    "004ef7c7": "11111111",
    "01e395d0": "01011101",
    "0ec17d2e": "00111111",
}


def test_parser_normalizes_supported_surface_forms() -> None:
    assert public_formula(parse_formula("SHL1(IN)")) == "SHL_1(IN)"
    assert public_formula(parse_formula("SHL_1(IN)")) == "SHL_1(IN)"
    assert public_formula(parse_formula("ROTR3(IN)")) == "ROTL_5(IN)"
    assert public_formula(parse_formula("CH(IN,SHL1(IN),SHR1(IN))")) == (
        "CHOICE(IN,SHL_1(IN),SHR_1(IN))"
    )
    assert public_formula(parse_formula("SHL1(IN) XOR SHR1(IN)")) == (
        "XOR(SHL_1(IN),SHR_1(IN))"
    )
    assert public_formula(parse_formula("NOT(SHL7(IN))")) == "NOT_SHL_7(IN)"


@pytest.mark.parametrize("formula", ["IN", "10101010", "SHL8(IN)", "XOR(IN)"])
def test_parser_rejects_unsupported_v1_formula_shapes(formula: str) -> None:
    with pytest.raises(BitReasonerHardFail) as hard_fail:
        parse_formula(formula)

    assert hard_fail.value.failure.code in {
        "formula_parse_error",
        "unsupported_formula_shape",
    }
    assert hard_fail.value.failure.stage == "formula_parse"


@pytest.mark.parametrize(
    "formula",
    [
        "SHL1(XOR(IN,IN))",
        "SHL1(SHR1(IN))",
        "NOT(NOT(IN))",
    ],
)
def test_parser_rejects_unary_over_unsupported_nested_shapes(formula: str) -> None:
    with pytest.raises(BitReasonerHardFail) as hard_fail:
        parse_formula(formula)

    assert hard_fail.value.failure.code == "unsupported_formula_shape"
    assert hard_fail.value.failure.stage == "formula_parse"


@pytest.mark.parametrize(
    ("formula", "normalized"),
    [
        ("NOT(IN)", "NOT(IN)"),
        ("NOT(SHL7(IN))", "NOT_SHL_7(IN)"),
        ("XOR(SHL1(IN),NOT(SHL7(IN)))", "XOR(SHL_1(IN),NOT_SHL_7(IN))"),
    ],
)
def test_parser_accepts_v1_unary_leaves_and_flat_compositions(
    formula: str, normalized: str
) -> None:
    assert public_formula(parse_formula(formula)) == normalized


def test_required_fixture_formulas_replay_privately_over_support_and_target() -> None:
    problems = load_investigation_problems(ids=REQUIRED_FIXTURE_IDS)

    for problem in problems:
        replay = replay_formula(problem)

        assert public_formula(replay.root) == EXPECTED_ROOTS[problem.id]
        assert replay.support_outputs == tuple(
            example.output_value for example in problem.examples
        )
        assert replay.target_output == EXPECTED_TARGET_ANSWERS[problem.id]


def test_fixture_formula_anchors_are_preserved_in_normalized_roots() -> None:
    problems = {
        problem.id: problem
        for problem in load_investigation_problems(ids=REQUIRED_FIXTURE_IDS)
    }

    assert public_formula(
        parse_formula(problems["0031df9c"].chosen_formula)
    ).startswith("ROTL_6")
    assert "XOR(SHL_1(IN),NOT_SHL_7(IN))" == public_formula(
        parse_formula(problems["00066667"].chosen_formula)
    )
    assert public_formula(
        parse_formula(problems["000b53cf"].chosen_formula)
    ).startswith("CHOICE(")
    assert "AND(SHL_2(IN),ROTL_3(IN))" == public_formula(
        parse_formula(problems["01d894fb"].chosen_formula)
    )
    assert public_formula(
        parse_formula(problems["004ef7c7"].chosen_formula)
    ).startswith("OR(SHR_3(IN),XOR(")
    assert all(
        anchor in public_formula(parse_formula(problems["01e395d0"].chosen_formula))
        for anchor in ("SHR_4(IN)", "ROTL_3(IN)", "NOT_SHL_7(IN)", "XOR(", "OR(")
    )
    assert (
        public_formula(parse_formula(problems["0ec17d2e"].chosen_formula))
        == EXPECTED_ROOTS["0ec17d2e"]
    )


def test_public_api_solves_required_fixtures_after_private_replay() -> None:
    payloads = load_required_fixture_payloads()

    for fixture_id in REQUIRED_FIXTURE_IDS:
        problem = problem_from_fixture_payload(payloads[fixture_id])

        assert_exactly_one_boxed_answer(
            reasoning_bit_manipulation(problem), EXPECTED_TARGET_ANSWERS[fixture_id]
        )


def test_formula_evaluator_keeps_replay_private_to_requested_input() -> None:
    root = parse_formula("XOR(SHL1(IN),NOT(SHL7(IN)))")

    assert evaluate_formula(root, "00110100") == "10010111"
