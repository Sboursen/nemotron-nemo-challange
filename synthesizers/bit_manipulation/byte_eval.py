from __future__ import annotations

from .dsl import ByteExpr

N_BITS = 8


def invert(bits: str) -> str:
    return "".join("1" if b == "0" else "0" for b in bits)


def rotate_left(bits: str, k: int) -> str:
    k = k % N_BITS
    return bits[k:] + bits[:k]


def shift_left(bits: str, k: int) -> str:
    if k <= 0:
        return bits
    if k >= N_BITS:
        return "0" * N_BITS
    return bits[k:] + "0" * k


def shift_right(bits: str, k: int) -> str:
    if k <= 0:
        return bits
    if k >= N_BITS:
        return "0" * N_BITS
    return "0" * k + bits[: N_BITS - k]


def binary_apply(a: str, b: str, op: str) -> str:
    out: list[str] = []
    for x, y in zip(a, b):
        xi = x == "1"
        yi = y == "1"
        if op == "AND":
            out.append("1" if xi and yi else "0")
        elif op == "OR":
            out.append("1" if xi or yi else "0")
        elif op == "XOR":
            out.append("1" if xi != yi else "0")
        else:
            raise ValueError(f"Unsupported binary op: {op}")
    return "".join(out)


def eval_byte_expr(expr: ByteExpr, input_bits: str) -> str:
    if expr.op == "I":
        return input_bits
    if expr.op == "NOT":
        return invert(eval_byte_expr(expr.args[0], input_bits))
    if expr.op == "ROTL":
        return rotate_left(eval_byte_expr(expr.args[0], input_bits), int(expr.k))
    if expr.op == "SHL":
        return shift_left(eval_byte_expr(expr.args[0], input_bits), int(expr.k))
    if expr.op == "SHR":
        return shift_right(eval_byte_expr(expr.args[0], input_bits), int(expr.k))
    if expr.op in {"AND", "OR", "XOR"}:
        left = eval_byte_expr(expr.args[0], input_bits)
        right = eval_byte_expr(expr.args[1], input_bits)
        return binary_apply(left, right, expr.op)
    raise ValueError(f"Unsupported op: {expr.op}")


def all_inputs() -> tuple[str, ...]:
    return tuple(format(i, "08b") for i in range(256))


def full_output_table(expr: ByteExpr) -> tuple[str, ...]:
    return tuple(eval_byte_expr(expr, bits) for bits in all_inputs())
