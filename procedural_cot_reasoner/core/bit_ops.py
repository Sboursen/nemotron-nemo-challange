"""Exact 8-bit bitwise operations.

Copied from procedural_reasoner/bit_ops.py for standalone use.
"""

from __future__ import annotations

from typing import Final

WIDTH: Final = 8
VALID_OPS: Final = {"not", "shl", "shr", "rotl", "and", "or", "xor", "maj", "ch"}


def parse_bits(name: str, value: str | None) -> str:
    normalized = (value or "").strip()
    if len(normalized) != WIDTH or any(bit not in {"0", "1"} for bit in normalized):
        raise ValueError(f"{name} must be a plain 8-bit binary string like 01010101")
    return normalized


def parse_shift(op: str, value: str | None) -> int:
    normalized = (value or "").strip()
    try:
        parsed = int(normalized)
    except ValueError as exc:
        raise ValueError(f"{op} requires integer k in the range 0..7") from exc
    if parsed < 0 or parsed >= WIDTH:
        raise ValueError(f"{op} requires integer k in the range 0..7")
    return parsed


def not_bits(a: str) -> str:
    return "".join("1" if bit == "0" else "0" for bit in a)


def shl(a: str, k: int) -> str:
    return a if k == 0 else a[k:] + ("0" * k)


def shr(a: str, k: int) -> str:
    return a if k == 0 else ("0" * k) + a[: WIDTH - k]


def rotl(a: str, k: int) -> str:
    return a if k == 0 else a[k:] + a[:k]


def zip_bits(a: str, b: str, fn) -> str:
    return "".join(fn(left, right) for left, right in zip(a, b, strict=True))


def and_bits(a: str, b: str) -> str:
    return zip_bits(
        a, b, lambda left, right: "1" if left == "1" and right == "1" else "0"
    )


def or_bits(a: str, b: str) -> str:
    return zip_bits(
        a, b, lambda left, right: "1" if left == "1" or right == "1" else "0"
    )


def xor_bits(a: str, b: str) -> str:
    return zip_bits(a, b, lambda left, right: "1" if left != right else "0")


def maj_bits(a: str, b: str, c: str) -> str:
    return or_bits(or_bits(and_bits(a, b), and_bits(a, c)), and_bits(b, c))


def ch_bits(a: str, b: str, c: str) -> str:
    return or_bits(and_bits(a, b), and_bits(not_bits(a), c))


def execute_scalar_bit_op(
    *,
    op: str,
    a: str | None = None,
    b: str | None = None,
    c: str | None = None,
    k: str | None = None,
) -> str:
    if op == "not":
        return not_bits(parse_bits("a", a))
    if op == "shl":
        return shl(parse_bits("a", a), parse_shift(op, k))
    if op == "shr":
        return shr(parse_bits("a", a), parse_shift(op, k))
    if op == "rotl":
        return rotl(parse_bits("a", a), parse_shift(op, k))
    if op == "and":
        return and_bits(parse_bits("a", a), parse_bits("b", b))
    if op == "or":
        return or_bits(parse_bits("a", a), parse_bits("b", b))
    if op == "xor":
        return xor_bits(parse_bits("a", a), parse_bits("b", b))
    if op == "maj":
        return maj_bits(parse_bits("a", a), parse_bits("b", b), parse_bits("c", c))
    return ch_bits(parse_bits("a", a), parse_bits("b", b), parse_bits("c", c))


def execute_bit_op(
    *,
    op: str,
    a: str | list[str] | None = None,
    b: str | list[str] | None = None,
    c: str | list[str] | None = None,
    k: str | None = None,
) -> dict[str, object]:
    """Execute a bit operation, supporting both scalar and batch modes."""
    normalized_op = op.strip().lower()
    if normalized_op not in VALID_OPS:
        supported = ", ".join(sorted(VALID_OPS))
        raise ValueError(f"op must be one of: {supported}")

    # Determine batch vs scalar
    batch_count = 0
    for value in (a, b, c):
        if isinstance(value, list):
            batch_count = max(batch_count, len(value))

    if batch_count == 0:
        result_bits = execute_scalar_bit_op(op=normalized_op, a=a, b=b, c=c, k=k)
        return {
            "ok": True,
            "op": normalized_op,
            "width": WIDTH,
            "result": result_bits,
        }

    def _expand(name: str, value):
        if isinstance(value, list):
            if len(value) != batch_count:
                raise ValueError(
                    f"{name} batch length {len(value)} != expected {batch_count}"
                )
            return value
        return [value] * batch_count

    expanded_a = _expand("a", a)
    expanded_b = _expand("b", b)
    expanded_c = _expand("c", c)
    results = [
        execute_scalar_bit_op(
            op=normalized_op,
            a=expanded_a[i],
            b=expanded_b[i],
            c=expanded_c[i],
            k=k,
        )
        for i in range(batch_count)
    ]

    return {
        "ok": True,
        "op": normalized_op,
        "width": WIDTH,
        "batch_count": batch_count,
        "results": results,
    }
