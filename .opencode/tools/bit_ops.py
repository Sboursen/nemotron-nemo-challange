from __future__ import annotations

import argparse
import json
import sys
from typing import Final

WIDTH: Final = 8
VALID_OPS: Final = {"not", "rev", "shl", "shr", "rotl", "and", "or", "xor", "maj", "ch"}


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


def parse_bits_or_list(
    name: str, value: str | list[str] | None
) -> str | list[str] | None:
    if value is None:
        return None
    if isinstance(value, list):
        return [parse_bits(name, item) for item in value]

    stripped = value.strip()
    if not stripped.startswith("["):
        return parse_bits(name, stripped)

    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"{name} must be a plain 8-bit binary string or a JSON array of plain 8-bit binary strings"
        ) from exc
    if not isinstance(parsed, list):
        raise ValueError(
            f"{name} must be a plain 8-bit binary string or a JSON array of plain 8-bit binary strings"
        )
    return [parse_bits(name, str(item)) for item in parsed]


def format_input_value(parsed: str | list[str] | None) -> object:
    if parsed is None:
        return None
    return parsed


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
    if op == "rev":
        return rev_bits(parse_bits("a", a))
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


def expand_batch_operand(
    name: str, value: str | list[str] | None, batch_count: int
) -> list[str | None]:
    if isinstance(value, list):
        if len(value) != batch_count:
            raise ValueError(
                f"{name} batch length {len(value)} does not match expected batch length {batch_count}"
            )
        return value
    return [value] * batch_count


def execute_bit_op(
    *,
    op: str,
    a: str | list[str] | None = None,
    b: str | list[str] | None = None,
    c: str | list[str] | None = None,
    k: str | None = None,
) -> dict[str, object]:
    normalized_op = op.strip().lower()
    if normalized_op not in VALID_OPS:
        supported = ", ".join(sorted(VALID_OPS))
        raise ValueError(f"op must be one of: {supported}")

    parsed_a = parse_bits_or_list("a", a)
    parsed_b = parse_bits_or_list("b", b)
    parsed_c = parse_bits_or_list("c", c)
    batch_count = max(
        [
            len(value)
            for value in (parsed_a, parsed_b, parsed_c)
            if isinstance(value, list)
        ],
        default=0,
    )

    inputs: dict[str, object] = {}
    formatted_a = format_input_value(parsed_a)
    formatted_b = format_input_value(parsed_b)
    formatted_c = format_input_value(parsed_c)
    if formatted_a is not None:
        inputs["a"] = formatted_a
    if formatted_b is not None:
        inputs["b"] = formatted_b
    if formatted_c is not None:
        inputs["c"] = formatted_c
    if k is not None:
        inputs["k"] = k

    if batch_count == 0:
        result_bits = execute_scalar_bit_op(
            op=normalized_op,
            a=parsed_a,
            b=parsed_b,
            c=parsed_c,
            k=k,
        )
        return {
            "ok": True,
            "op": normalized_op,
            "width": WIDTH,
            "inputs": inputs,
            "result": result_bits,
        }

    expanded_a = expand_batch_operand("a", parsed_a, batch_count)
    expanded_b = expand_batch_operand("b", parsed_b, batch_count)
    expanded_c = expand_batch_operand("c", parsed_c, batch_count)
    results = [
        execute_scalar_bit_op(
            op=normalized_op,
            a=expanded_a[index],
            b=expanded_b[index],
            c=expanded_c[index],
            k=k,
        )
        for index in range(batch_count)
    ]

    return {
        "ok": True,
        "op": normalized_op,
        "width": WIDTH,
        "inputs": inputs,
        "batch_count": batch_count,
        "results": results,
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
