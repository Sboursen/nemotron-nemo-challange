from __future__ import annotations

from pathlib import Path

import pytest

from ollama_procedural.formula import (
    FormulaNode,
    canonicalize,
    iter_nodes,
    parse_formula,
)


# ---------------------------------------------------------------------------
# Parsing: compact syntax (SHL1 → SHL_1)
# ---------------------------------------------------------------------------
class TestParseCompactSyntax:
    def test_simple_unary(self) -> None:
        node = parse_formula("NOT(IN)")
        assert node == FormulaNode("NOT", ("IN",), None)

    def test_shift_compact(self) -> None:
        node = parse_formula("SHL1(IN)")
        assert node == FormulaNode("SHL", ("IN",), 1)

    def test_shift_canonical(self) -> None:
        node = parse_formula("SHL_1(IN)")
        assert node == FormulaNode("SHL", ("IN",), 1)

    def test_rotate_compact(self) -> None:
        node = parse_formula("ROTL6(IN)")
        assert node == FormulaNode("ROTL", ("IN",), 6)

    def test_rotate_right_compact(self) -> None:
        node = parse_formula("ROTR3(IN)")
        assert node == FormulaNode("ROTR", ("IN",), 3)

    def test_binary_xor(self) -> None:
        node = parse_formula("XOR(SHL1(IN),NOT(SHL7(IN)))")
        assert node.operator == "XOR"
        assert len(node.arguments) == 2
        assert node.arguments[0] == FormulaNode("SHL", ("IN",), 1)
        assert node.arguments[1] == FormulaNode(
            "NOT", (FormulaNode("SHL", ("IN",), 7),), None
        )

    def test_ternary_choice(self) -> None:
        node = parse_formula("CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))")
        assert node.operator == "CHOICE"
        assert len(node.arguments) == 3

    def test_maj(self) -> None:
        node = parse_formula("MAJ(SHR1(IN),SHL2(IN),ROTL6(IN))")
        assert node.operator == "MAJ"
        assert len(node.arguments) == 3

    def test_deeply_nested(self) -> None:
        node = parse_formula("OR(SHR3(IN),XOR(ROTL1(IN),NOT(SHL3(IN))))")
        assert node.operator == "OR"
        assert node.arguments[1].operator == "XOR"
        assert node.arguments[1].arguments[1].operator == "NOT"


# ---------------------------------------------------------------------------
# Parsing: top-level infix XOR
# ---------------------------------------------------------------------------
class TestParseInfixXor:
    def test_simple_infix_xor(self) -> None:
        node = parse_formula("NOT(IN) XOR SHL1(IN)")
        assert node.operator == "XOR"
        assert node.arguments[0] == FormulaNode("NOT", ("IN",), None)
        assert node.arguments[1] == FormulaNode("SHL", ("IN",), 1)

    def test_real_phase5_infix_xor(self) -> None:
        formula = (
            "AND(NOT(ROTL4(IN)),OR(ROTL1(IN),NOT(SHR3(IN)))) XOR XOR(SHL1(IN),SHR3(IN))"
        )
        node = parse_formula(formula)
        assert node.operator == "XOR"
        assert node.arguments[0].operator == "AND"
        assert node.arguments[1].operator == "XOR"


# ---------------------------------------------------------------------------
# Rejection: banned operators, bad arity, malformed
# ---------------------------------------------------------------------------
class TestParseRejection:
    def test_rejects_rev(self) -> None:
        with pytest.raises(ValueError, match="[Bb]anned|[Uu]nsupported"):
            parse_formula("REV(IN)")

    def test_rejects_zero(self) -> None:
        with pytest.raises(ValueError, match="[Bb]anned|[Uu]nsupported"):
            parse_formula("ZERO(IN)")

    def test_rejects_ones(self) -> None:
        with pytest.raises(ValueError, match="[Bb]anned|[Uu]nsupported"):
            parse_formula("ONES(IN)")

    def test_rejects_bad_arity_unary_with_two_args(self) -> None:
        with pytest.raises(ValueError, match="[Aa]rity|argument"):
            parse_formula("NOT(IN,IN)")

    def test_rejects_bad_arity_binary_with_one_arg(self) -> None:
        with pytest.raises(ValueError, match="[Aa]rity|argument"):
            parse_formula("XOR(IN)")

    def test_rejects_unknown_operator(self) -> None:
        with pytest.raises(ValueError):
            parse_formula("ADD(IN,IN)")

    def test_rejects_empty_string(self) -> None:
        with pytest.raises(ValueError):
            parse_formula("")

    def test_rejects_malformed_no_parens(self) -> None:
        with pytest.raises(ValueError):
            parse_formula("NOT IN")

    def test_rejects_shift_out_of_range(self) -> None:
        with pytest.raises(ValueError):
            parse_formula("SHL8(IN)")

    def test_rejects_negative_shift(self) -> None:
        with pytest.raises(ValueError):
            parse_formula("SHL-1(IN)")


# ---------------------------------------------------------------------------
# Canonicalization
# ---------------------------------------------------------------------------
class TestCanonicalize:
    def test_compact_becomes_underscore(self) -> None:
        node = parse_formula("SHL1(IN)")
        assert canonicalize(node) == "SHL_1(IN)"

    def test_simple_unary(self) -> None:
        node = parse_formula("NOT(IN)")
        assert canonicalize(node) == "NOT(IN)"

    def test_nested_formula(self) -> None:
        node = parse_formula("XOR(SHL1(IN),NOT(SHL7(IN)))")
        assert canonicalize(node) == "XOR(SHL_1(IN),NOT(SHL_7(IN)))"

    def test_ternary(self) -> None:
        node = parse_formula("CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))")
        assert canonicalize(node) == "CHOICE(SHL_1(IN),SHR_1(IN),ROTL_2(IN))"

    def test_infix_xor_canonicalizes_to_prefix(self) -> None:
        node = parse_formula("NOT(IN) XOR SHL1(IN)")
        assert canonicalize(node) == "XOR(NOT(IN),SHL_1(IN))"

    def test_roundtrip_determinism(self) -> None:
        formulas = [
            "ROTL6(IN)",
            "XOR(SHL3(IN),SHR2(IN))",
            "OR(SHR3(IN),XOR(ROTL1(IN),NOT(SHL3(IN))))",
        ]
        for f in formulas:
            c1 = canonicalize(parse_formula(f))
            c2 = canonicalize(parse_formula(c1))
            assert c1 == c2


# ---------------------------------------------------------------------------
# Iteration
# ---------------------------------------------------------------------------
class TestIterNodes:
    def test_post_order_traversal(self) -> None:
        node = parse_formula("XOR(SHL1(IN),NOT(IN))")
        ops = [n.operator for n in iter_nodes(node) if isinstance(n, FormulaNode)]
        # Post-order: SHL, NOT, XOR
        assert ops == ["SHL", "NOT", "XOR"]

    def test_leaves_are_strings(self) -> None:
        node = parse_formula("NOT(IN)")
        items = list(iter_nodes(node))
        assert "IN" in items
        assert any(isinstance(i, FormulaNode) for i in items)


# ---------------------------------------------------------------------------
# Integration: real formulas from investigation rows
# ---------------------------------------------------------------------------
class TestRealFormulas:
    """Parse and canonicalize all 1579 valid formulas from problems.jsonl."""

    @pytest.fixture()
    def all_formulas(self) -> list[str]:
        import json

        data_path = (
            Path(__file__).resolve().parents[2]
            / "investigations"
            / "bit_manipulation"
            / "problems.jsonl"
        )
        rows = [json.loads(line) for line in data_path.open()]
        return [
            r["chosen_formula"]
            for r in rows
            if r.get("validated_correct")
            and r.get("chosen_formula")
            and r.get("formula_replay_error") is None
        ]

    def test_all_valid_formulas_parse(self, all_formulas: list[str]) -> None:
        errors = []
        for f in all_formulas:
            try:
                parse_formula(f)
            except Exception as exc:
                errors.append((f, str(exc)))
        assert errors == [], f"Failed to parse {len(errors)} formulas: {errors[:5]}"

    def test_all_valid_formulas_canonicalize(self, all_formulas: list[str]) -> None:
        errors = []
        for f in all_formulas:
            try:
                node = parse_formula(f)
                canonical = canonicalize(node)
                assert canonical  # non-empty
            except Exception as exc:
                errors.append((f, str(exc)))
        assert errors == [], (
            f"Failed to canonicalize {len(errors)} formulas: {errors[:5]}"
        )

    def test_fixture_00066667(self) -> None:
        node = parse_formula("XOR(SHL1(IN),NOT(SHL7(IN)))")
        assert canonicalize(node) == "XOR(SHL_1(IN),NOT(SHL_7(IN)))"

    def test_fixture_000b53cf(self) -> None:
        node = parse_formula("CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))")
        assert canonicalize(node) == "CHOICE(SHL_1(IN),SHR_1(IN),ROTL_2(IN))"

    def test_fixture_0031df9c(self) -> None:
        node = parse_formula("ROTL6(IN)")
        assert canonicalize(node) == "ROTL_6(IN)"

    def test_fixture_fa3cd146(self) -> None:
        formula = (
            "AND(NOT(ROTL4(IN)),OR(ROTL1(IN),NOT(SHR3(IN)))) XOR XOR(SHL1(IN),SHR3(IN))"
        )
        node = parse_formula(formula)
        canon = canonicalize(node)
        assert (
            canon
            == "XOR(AND(NOT(ROTL_4(IN)),OR(ROTL_1(IN),NOT(SHR_3(IN)))),XOR(SHL_1(IN),SHR_3(IN)))"
        )
