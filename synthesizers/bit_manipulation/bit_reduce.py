from __future__ import annotations

from .dsl import ByteExpr
from .simplify import BitExpr, atom, make_binary, make_not, simplify

N_BITS = 8


def reduce_to_bit_formula(expr: ByteExpr, bit_index: int) -> BitExpr:
    """Project a byte-level rule onto one output bit in primitive DSL only."""
    if expr.op == "I":
        return atom(f"I{bit_index}")
    if expr.op == "C0":
        return atom("C0")
    if expr.op == "C1":
        return atom("C1")
    if expr.op == "NOT":
        return make_not(reduce_to_bit_formula(expr.args[0], bit_index))
    if expr.op == "ROTL":
        k = int(expr.k)
        mapped = (bit_index + k) % N_BITS
        return reduce_to_bit_formula(expr.args[0], mapped)
    if expr.op == "SHL":
        k = int(expr.k)
        mapped = bit_index + k
        if mapped >= N_BITS:
            return atom("C0")
        return reduce_to_bit_formula(expr.args[0], mapped)
    if expr.op == "SHR":
        k = int(expr.k)
        mapped = bit_index - k
        if mapped < 0:
            return atom("C0")
        return reduce_to_bit_formula(expr.args[0], mapped)
    if expr.op in {"AND", "OR", "XOR"}:
        left = reduce_to_bit_formula(expr.args[0], bit_index)
        right = reduce_to_bit_formula(expr.args[1], bit_index)
        return make_binary(expr.op, left, right)
    if expr.op == "CH":
        cond = reduce_to_bit_formula(expr.args[0], bit_index)
        on_true = reduce_to_bit_formula(expr.args[1], bit_index)
        on_false = reduce_to_bit_formula(expr.args[2], bit_index)
        return make_binary(
            "OR",
            make_binary("AND", cond, on_true),
            make_binary("AND", make_not(cond), on_false),
        )
    if expr.op == "MAJ":
        a = reduce_to_bit_formula(expr.args[0], bit_index)
        b = reduce_to_bit_formula(expr.args[1], bit_index)
        c = reduce_to_bit_formula(expr.args[2], bit_index)
        return make_binary(
            "OR",
            make_binary("AND", a, b),
            make_binary("OR", make_binary("AND", a, c), make_binary("AND", b, c)),
        )
    raise ValueError(f"Unsupported op: {expr.op}")


def reduced_bit_formulas(expr: ByteExpr) -> tuple[BitExpr, ...]:
    return tuple(simplify(reduce_to_bit_formula(expr, bit)) for bit in range(N_BITS))
