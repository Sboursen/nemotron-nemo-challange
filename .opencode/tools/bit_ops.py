from __future__ import annotations

import argparse
import json
import sys
from typing import Final

WIDTH: Final = 8
VALID_OPS: Final = {"not", "rev", "shl", "shr", "rotl", "and", "or", "xor", "maj", "ch"}


def parse_bits(name: str, value: str | None) -> str:
    normalized = (value or "").strip().lower()
    if normalized.startswith("0b"):
        normalized = normalized[2:]
    if len(normalized) != WIDTH or any(bit not in {"0", "1"} for bit in normalized):
        raise ValueError(
            f"{name} must be an 8-bit binary string like 0b01010101 or 01010101"
        )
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


def with_prefix(bits: str) -> str:
    return f"0b{bits}"


def not_bits(a: str) -> str:
    return "".join("1" if bit == "0" else "0" for bit in a)


def rev_bits(a: str) -> str:
    return a[::-1]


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


def execute_bit_op(
    *,
    op: str,
    a: str | None = None,
    b: str | None = None,
    c: str | None = None,
    k: str | None = None,
) -> dict[str, object]:
    normalized_op = op.strip().lower()
    if normalized_op not in VALID_OPS:
        supported = ", ".join(sorted(VALID_OPS))
        raise ValueError(f"op must be one of: {supported}")

    if normalized_op == "not":
        result_bits = not_bits(parse_bits("a", a))
    elif normalized_op == "rev":
        result_bits = rev_bits(parse_bits("a", a))
    elif normalized_op == "shl":
        result_bits = shl(parse_bits("a", a), parse_shift(normalized_op, k))
    elif normalized_op == "shr":
        result_bits = shr(parse_bits("a", a), parse_shift(normalized_op, k))
    elif normalized_op == "rotl":
        result_bits = rotl(parse_bits("a", a), parse_shift(normalized_op, k))
    elif normalized_op == "and":
        result_bits = and_bits(parse_bits("a", a), parse_bits("b", b))
    elif normalized_op == "or":
        result_bits = or_bits(parse_bits("a", a), parse_bits("b", b))
    elif normalized_op == "xor":
        result_bits = xor_bits(parse_bits("a", a), parse_bits("b", b))
    elif normalized_op == "maj":
        result_bits = maj_bits(
            parse_bits("a", a), parse_bits("b", b), parse_bits("c", c)
        )
    else:
        result_bits = ch_bits(
            parse_bits("a", a), parse_bits("b", b), parse_bits("c", c)
        )

    inputs: dict[str, str] = {}
    if a:
        inputs["a"] = a
    if b:
        inputs["b"] = b
    if c:
        inputs["c"] = c
    if k is not None:
        inputs["k"] = k

    return {
        "ok": True,
        "op": normalized_op,
        "width": WIDTH,
        "inputs": inputs,
        "result": with_prefix(result_bits),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run exact primitive 8-bit bit operations"
    )
    parser.add_argument("--op", required=True)
    parser.add_argument("--a")
    parser.add_argument("--b")
    parser.add_argument("--c")
    parser.add_argument("--k")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = execute_bit_op(op=args.op, a=args.a, b=args.b, c=args.c, k=args.k)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
