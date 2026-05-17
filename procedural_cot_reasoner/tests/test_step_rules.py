"""Tests for core/step_rules.py."""

from __future__ import annotations

import pytest

from ..core.step_rules import (
    StepIdentity,
    is_legal_operator_for_step,
    normalize_rotr,
    parse_step_id,
    validate_expression_for_step,
)


class TestParseStepId:
    def test_step_1(self):
        step = parse_step_id("Step_1")
        assert step.step_number == 1
        assert step.step_id == "Step_1"
        assert step.step_kind == "unary"
        assert step.is_unary
        assert not step.is_composition

    def test_step_2(self):
        step = parse_step_id("Step_2")
        assert step.step_number == 2
        assert step.step_kind == "composition"
        assert step.is_composition
        assert not step.is_unary

    def test_step_5(self):
        step = parse_step_id("Step_5")
        assert step.step_number == 5
        assert step.is_composition

    def test_invalid_format(self):
        with pytest.raises(ValueError, match="Invalid step_id"):
            parse_step_id("step_1")

    def test_invalid_number(self):
        with pytest.raises(ValueError, match="Step number must be"):
            parse_step_id("Step_0")


class TestLegalOperator:
    def test_unary_legal(self):
        step = StepIdentity(step_number=1)
        assert is_legal_operator_for_step("SHL", step)
        assert is_legal_operator_for_step("SHR", step)
        assert is_legal_operator_for_step("ROTL", step)
        assert is_legal_operator_for_step("NOT", step)
        assert is_legal_operator_for_step("SHL_3", step)

    def test_unary_illegal(self):
        step = StepIdentity(step_number=1)
        assert not is_legal_operator_for_step("XOR", step)
        assert not is_legal_operator_for_step("AND", step)

    def test_composition_legal(self):
        step = StepIdentity(step_number=2)
        assert is_legal_operator_for_step("XOR", step)
        assert is_legal_operator_for_step("AND", step)
        assert is_legal_operator_for_step("OR", step)
        assert is_legal_operator_for_step("MAJ", step)
        assert is_legal_operator_for_step("CHOICE", step)

    def test_composition_illegal(self):
        step = StepIdentity(step_number=2)
        assert not is_legal_operator_for_step("SHL", step)
        assert not is_legal_operator_for_step("NOT", step)


class TestNormalizeRotr:
    def test_rotr_to_rotl(self):
        op, amt = normalize_rotr("ROTR", 3)
        assert op == "ROTL"
        assert amt == 5

    def test_rotr_0(self):
        op, amt = normalize_rotr("ROTR", 0)
        assert op == "ROTL"
        assert amt == 0

    def test_non_rotr_passthrough(self):
        op, amt = normalize_rotr("SHL", 3)
        assert op == "SHL"
        assert amt == 3


class TestValidateExpression:
    def test_valid_unary(self):
        step = StepIdentity(step_number=1)
        errors = validate_expression_for_step("SHL_2(IN)", step)
        assert errors == []

    def test_invalid_unary(self):
        step = StepIdentity(step_number=1)
        errors = validate_expression_for_step("XOR(IN,Step_1_Cand_1)", step)
        assert len(errors) == 1
        assert "requires unary" in errors[0]

    def test_valid_composition(self):
        step = StepIdentity(step_number=2)
        errors = validate_expression_for_step("XOR(A,B)", step)
        assert errors == []
