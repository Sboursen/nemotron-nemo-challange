from __future__ import annotations

from dataclasses import dataclass
import random

BYTE_UNARY_OPS = ("NOT", "ROTL", "SHL", "SHR")
BYTE_BINARY_OPS = ("AND", "OR", "XOR")


@dataclass(frozen=True)
class ByteExpr:
    op: str
    args: tuple["ByteExpr", ...] = ()
    k: int | None = None


def expr_display(expr: ByteExpr) -> str:
    if expr.op == "I":
        return "I"
    if expr.op == "NOT":
        return f"NOT({expr_display(expr.args[0])})"
    if expr.op in {"ROTL", "SHL", "SHR"}:
        return f"{expr.op}{expr.k}({expr_display(expr.args[0])})"
    return f"{expr.op}({expr_display(expr.args[0])}, {expr_display(expr.args[1])})"


def sample_rule_expr(rng: random.Random, depth: int) -> ByteExpr:
    """Sample a byte-level AST with a max-depth budget.

    The implementation accepts arbitrary depth values; generation defaults are
    configured elsewhere.
    """
    if depth <= 0:
        return ByteExpr(op="I")

    choose_unary = rng.random() < 0.45
    if choose_unary:
        op = rng.choice(BYTE_UNARY_OPS)
        child = sample_rule_expr(rng, depth - 1)
        if op in {"ROTL", "SHL", "SHR"}:
            return ByteExpr(op=op, args=(child,), k=rng.randint(1, 7))
        return ByteExpr(op=op, args=(child,))

    op = rng.choice(BYTE_BINARY_OPS)
    left_depth = depth - 1
    right_depth = rng.randint(0, depth - 1)
    if rng.random() < 0.5:
        left_depth, right_depth = right_depth, left_depth
    left = sample_rule_expr(rng, left_depth)
    right = sample_rule_expr(rng, right_depth)
    return ByteExpr(op=op, args=(left, right))
