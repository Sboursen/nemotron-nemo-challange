"""Shared normalization and step legality tests."""

from __future__ import annotations

from ..core.expressions import normalize_expression, parse_expression
from ..core.formula import FormulaNode, canonicalize, parse_formula
from ..core.step_rules import (
    StepIdentity,
    normalize_rotr,
    parse_step_id,
    validate_expression_for_step,
)


def test_fused_negated_unary_parses() -> None:
    parsed = parse_expression("NOT_SHL_2(IN)")
    assert parsed.negated is True
    assert parsed.base_operator == "SHL"
    assert parsed.operator == "NOT_SHL_2"


def test_rotr_normalization_works() -> None:
    assert normalize_expression("ROTR_3(IN)") == "ROTL_5(IN)"
    assert normalize_rotr("ROTR", 3) == ("ROTL", 5)


def test_commutative_canonicalization_works() -> None:
    assert normalize_expression("XOR(B,A)") == "XOR(A,B)"
    node = parse_formula("MAJ(C,A,B)")
    assert canonicalize(node) == "MAJ(A,B,C)"


def test_choice_preserves_operand_order() -> None:
    assert normalize_expression("CHOICE(S,T,F)") == "CHOICE(S,T,F)"
    node = FormulaNode("CHOICE", ("S", "T", "F"))
    assert canonicalize(node) == "CHOICE(S,T,F)"


def test_validator_rejects_noncanonical_expression() -> None:
    step = StepIdentity(step_number=2)
    errors = validate_expression_for_step("XOR(B,A)", step)
    assert any("Expression must be canonical" in error for error in errors)


def test_parse_step_id_still_maps_step_kind() -> None:
    assert parse_step_id("Step_1").step_kind == "unary"
    assert parse_step_id("Step_3").step_kind == "composition"
