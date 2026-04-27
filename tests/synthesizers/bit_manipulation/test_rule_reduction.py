from __future__ import annotations

import random
import re
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from synthesizers.bit_manipulation.bit_reduce import reduced_bit_formulas
from synthesizers.bit_manipulation.byte_simplify import simplify_byte
from synthesizers.bit_manipulation.byte_eval import full_output_table
from synthesizers.bit_manipulation.config import GenerationConfig
from synthesizers.bit_manipulation.dsl import (
    ByteExpr,
    expr_display as byte_expr_display,
    sample_rule_expr,
)
from synthesizers.bit_manipulation.rule_bank import build_rule_bank
from synthesizers.bit_manipulation.semantics import eval_bit_expr
from synthesizers.bit_manipulation.simplify import BitExpr, expr_display

N_BITS = 8


def _assert_primitive_only(expr: BitExpr) -> None:
    if expr.op == "ATOM":
        if expr.atom in {"C0", "C1"}:
            return
        assert expr.atom.startswith("I")
        assert expr.atom[1:].isdigit()
        idx = int(expr.atom[1:])
        assert 0 <= idx < N_BITS
        return

    if expr.op == "NOT":
        _assert_primitive_only(expr.args[0])
        return

    assert expr.op in {"AND", "OR", "XOR"}
    _assert_primitive_only(expr.args[0])
    _assert_primitive_only(expr.args[1])


def _assert_formulas_match_byte_rule(
    bit_exprs: tuple[BitExpr, ...], table: tuple[str, ...]
) -> None:
    assert len(bit_exprs) == N_BITS
    assert len(table) == 256
    for value in range(256):
        input_bits = format(value, "08b")
        expected = table[value]
        got = "".join(
            str(eval_bit_expr(bit_exprs[bit], input_bits)) for bit in range(N_BITS)
        )
        assert got == expected, (
            f"mismatch for input {input_bits}: expected={expected} got={got} "
            f"reduced={[expr_display(x) for x in bit_exprs]}"
        )


def test_reduced_formulas_are_primitive_only() -> None:
    rng = random.Random(123)
    for depth in (1, 2, 3, 4):
        for _ in range(12):
            expr = sample_rule_expr(rng, depth)
            bit_exprs = reduced_bit_formulas(expr)
            for bit_expr in bit_exprs:
                _assert_primitive_only(bit_expr)


def test_reduced_formulas_match_byte_rule_full_domain() -> None:
    rng = random.Random(321)
    for depth in (1, 2, 3):
        for _ in range(10):
            expr = sample_rule_expr(rng, depth)
            table = full_output_table(expr)
            bit_exprs = reduced_bit_formulas(expr)
            _assert_formulas_match_byte_rule(bit_exprs, table)


def test_rule_bank_exports_primitive_only_strings() -> None:
    config = GenerationConfig(
        seed=7,
        num_rules=12,
        problems_per_rule=1,
        min_depth=1,
        max_depth=2,
        include_hardness=False,
    )
    bundles = build_rule_bank(config)
    assert len(bundles) == 12

    forbidden = {"ROTL", "SHL", "SHR", "MAJ", "CH", "AND-NOT", "OR-NOT", "XOR-NOT"}
    token_re = re.compile(r"[A-Z-]+[0-9]*")
    for bundle in bundles:
        for formula in bundle.bit_formulas:
            tokens = token_re.findall(formula)
            for token in tokens:
                if token.startswith("I") or token in {"C0", "C1"}:
                    continue
                assert token in {"NOT", "AND", "OR", "XOR"}
                assert token not in forbidden


def test_byte_simplifier_collapses_obvious_redundant_rules() -> None:
    expr = ByteExpr(
        op="XOR",
        args=(
            ByteExpr(op="AND", args=(ByteExpr(op="I"), ByteExpr(op="I"))),
            ByteExpr(op="SHL", args=(ByteExpr(op="I"),), k=2),
        ),
    )
    simplified = simplify_byte(expr)
    assert byte_expr_display(simplified) == "XOR(I, SHL2(I))"
