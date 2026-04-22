from __future__ import annotations

import hashlib

from .simplify import BitExpr


def eval_bit_expr(expr: BitExpr, input_bits: str) -> int:
    if expr.op == "ATOM":
        if expr.atom == "C0":
            return 0
        if expr.atom == "C1":
            return 1
        if expr.atom.startswith("I") and expr.atom[1:].isdigit():
            idx = int(expr.atom[1:])
            return 1 if input_bits[idx] == "1" else 0
        raise ValueError(f"Unsupported atom: {expr.atom}")

    if expr.op == "NOT":
        return 1 - eval_bit_expr(expr.args[0], input_bits)

    left = eval_bit_expr(expr.args[0], input_bits)
    right = eval_bit_expr(expr.args[1], input_bits)
    if expr.op == "AND":
        return left & right
    if expr.op == "OR":
        return left | right
    if expr.op == "XOR":
        return left ^ right
    raise ValueError(f"Unsupported op: {expr.op}")


def bit_signature_256(expr: BitExpr) -> str:
    return "".join(str(eval_bit_expr(expr, format(i, "08b"))) for i in range(256))


def byte_signature(output_table: tuple[str, ...]) -> str:
    payload = "|".join(output_table).encode()
    return hashlib.sha256(payload).hexdigest()
