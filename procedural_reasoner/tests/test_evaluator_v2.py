"""Tests for the exact in-process evaluator."""

from __future__ import annotations

import pytest

from procedural_reasoner.evaluator import Evaluator
from procedural_reasoner.formula import parse_formula


class TestExactEvaluatorOperators:
    """Test exact replay of every supported operator."""

    def test_not(self) -> None:
        ev = Evaluator(["10110001"])
        assert ev.evaluate_formula(parse_formula("NOT(IN)")) == ["01001110"]

    def test_shl(self) -> None:
        ev = Evaluator(["10110001"])
        assert ev.evaluate_formula(parse_formula("SHL2(IN)")) == ["11000100"]

    def test_shr(self) -> None:
        ev = Evaluator(["10110001"])
        assert ev.evaluate_formula(parse_formula("SHR2(IN)")) == ["00101100"]

    def test_rotl(self) -> None:
        ev = Evaluator(["10110001"])
        assert ev.evaluate_formula(parse_formula("ROTL3(IN)")) == ["10001101"]

    def test_rotr(self) -> None:
        ev = Evaluator(["10110001"])
        # ROTR3 == ROTL5
        assert ev.evaluate_formula(parse_formula("ROTR3(IN)")) == ["00110110"]

    def test_and(self) -> None:
        ev = Evaluator(["11110000"])
        ev.state["Step_A"] = ["00001111"]
        assert ev.evaluate_formula(parse_formula("AND(IN,Step_A)")) == ["00000000"]

    def test_or(self) -> None:
        ev = Evaluator(["11110000"])
        ev.state["Step_A"] = ["00001111"]
        assert ev.evaluate_formula(parse_formula("OR(IN,Step_A)")) == ["11111111"]

    def test_xor(self) -> None:
        ev = Evaluator(["11110000"])
        ev.state["Step_A"] = ["00001111"]
        assert ev.evaluate_formula(parse_formula("XOR(IN,Step_A)")) == ["11111111"]

    def test_maj(self) -> None:
        ev = Evaluator(["10110001"])
        ev.state["Step_A"] = ["11110000"]
        ev.state["Step_B"] = ["00001111"]
        assert ev.evaluate_formula(parse_formula("MAJ(IN,Step_A,Step_B)")) == [
            "10110001"
        ]

    def test_choice(self) -> None:
        ev = Evaluator(["10110001"])
        ev.state["Step_A"] = ["11110000"]
        ev.state["Step_B"] = ["00001111"]
        assert ev.evaluate_formula(parse_formula("CHOICE(IN,Step_A,Step_B)")) == [
            "10111110"
        ]


class TestExactEvaluatorBatch:
    def test_batch_evaluation(self) -> None:
        ev = Evaluator(["00000000", "11111111"])
        result = ev.evaluate_formula(parse_formula("NOT(IN)"))
        assert result == ["11111111", "00000000"]


class TestExactEvaluatorNested:
    def test_nested_formula(self) -> None:
        ev = Evaluator(["10110001"])
        # XOR(SHL1(IN), NOT(IN)) should compose correctly
        result = ev.evaluate_formula(parse_formula("XOR(SHL1(IN),NOT(IN))"))
        # SHL1(10110001) = 01100010
        # NOT(10110001) = 01001110
        # XOR(01100010, 01001110) = 00101100
        assert result == ["00101100"]


class TestExactEvaluatorStepLabel:
    def test_step_label_stores_result(self) -> None:
        ev = Evaluator(["00000000"])
        ev.evaluate_formula(parse_formula("NOT(IN)"), step_label="Step_A")
        assert ev.state["Step_A"] == ["11111111"]

    def test_step_references_resolve(self) -> None:
        ev = Evaluator(["10110001"])
        ev.evaluate_formula(parse_formula("SHL1(IN)"), step_label="Step_A")
        ev.evaluate_formula(parse_formula("NOT(IN)"), step_label="Step_B")
        result = ev.evaluate_formula(parse_formula("XOR(Step_A,Step_B)"))
        # SHL1(10110001) = 01100010
        # NOT(10110001) = 01001110
        # XOR(01100010, 01001110) = 00101100
        assert result == ["00101100"]


class TestExactEvaluatorUnknowns:
    def test_unknown_values_propagate(self) -> None:
        ev = Evaluator(["00000000", "?", "11111111"])
        result = ev.evaluate_formula(parse_formula("NOT(IN)"))
        assert result == ["11111111", "?", "00000000"]

    def test_all_unknowns_return_unknowns(self) -> None:
        ev = Evaluator(["?", "?"])
        result = ev.evaluate_formula(parse_formula("NOT(IN)"))
        assert result == ["?", "?"]


class TestExactEvaluatorMissingState:
    def test_missing_key_raises_key_error(self) -> None:
        ev = Evaluator(["00000000"])
        with pytest.raises(KeyError):
            ev.evaluate_formula(parse_formula("XOR(IN,Step_A)"))


class TestRealFormulaReplay:
    """Replay real validated formulas end-to-end."""

    def test_fixture_00066667(self) -> None:
        # formula: XOR(SHL1(IN),NOT(SHL7(IN)))
        # target: 00110100 → gold: 10010111
        ev = Evaluator(["00110100"])
        formula = parse_formula("XOR(SHL1(IN),NOT(SHL7(IN)))")
        result = ev.evaluate_formula(formula)
        assert result == ["10010111"]

    def test_fixture_0031df9c(self) -> None:
        # formula: ROTL6(IN)
        # target: 11010000 → gold: 00110100
        ev = Evaluator(["11010000"])
        formula = parse_formula("ROTL6(IN)")
        result = ev.evaluate_formula(formula)
        assert result == ["00110100"]

    def test_fixture_000b53cf(self) -> None:
        # formula: CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))
        # target: 11100000 → gold: 01000011
        ev = Evaluator(["11100000"])
        formula = parse_formula("CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))")
        result = ev.evaluate_formula(formula)
        assert result == ["01000011"]

    def test_fixture_fa3cd146(self) -> None:
        # formula: AND(NOT(ROTL4(IN)),OR(ROTL1(IN),NOT(SHR3(IN)))) XOR XOR(SHL1(IN),SHR3(IN))
        # target: 00111000 → gold: 00001111
        ev = Evaluator(["00111000"])
        formula = parse_formula(
            "AND(NOT(ROTL4(IN)),OR(ROTL1(IN),NOT(SHR3(IN)))) XOR XOR(SHL1(IN),SHR3(IN))"
        )
        result = ev.evaluate_formula(formula)
        assert result == ["00001111"]

    def test_fixture_00066667_all_examples(self) -> None:
        """Replay all examples, not just target."""
        examples = [
            ("01010001", "11011101"),
            ("00001001", "01101101"),
            ("00010101", "01010101"),
            ("11111111", "10000001"),
            ("10011101", "01000101"),
            ("00111011", "00001001"),
            ("10111101", "00000101"),
            ("00100110", "10110011"),
        ]
        inputs = [e[0] for e in examples]
        expected = [e[1] for e in examples]
        ev = Evaluator(inputs)
        formula = parse_formula("XOR(SHL1(IN),NOT(SHL7(IN)))")
        result = ev.evaluate_formula(formula)
        assert result == expected
