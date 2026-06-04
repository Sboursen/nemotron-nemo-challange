"""Strict 8-bit primitives for native bit-manipulation replay."""

from __future__ import annotations


def bit_not(value: str) -> str:
    value = _validate_bits(value)
    return "".join("1" if bit == "0" else "0" for bit in value)


def bit_shl(value: str, amount: int) -> str:
    value = _validate_bits(value)
    amount = _validate_amount(amount)
    if amount == 0:
        return value
    return value[amount:] + ("0" * amount)


def bit_shr(value: str, amount: int) -> str:
    value = _validate_bits(value)
    amount = _validate_amount(amount)
    if amount == 0:
        return value
    return ("0" * amount) + value[: 8 - amount]


def bit_rotl(value: str, amount: int) -> str:
    value = _validate_bits(value)
    amount = _validate_amount(amount)
    if amount == 0:
        return value
    return value[amount:] + value[:amount]


def bit_and(left: str, right: str) -> str:
    left = _validate_bits(left)
    right = _validate_bits(right)
    return "".join("1" if a == "1" and b == "1" else "0" for a, b in zip(left, right))


def bit_or(left: str, right: str) -> str:
    left = _validate_bits(left)
    right = _validate_bits(right)
    return "".join("1" if a == "1" or b == "1" else "0" for a, b in zip(left, right))


def bit_xor(left: str, right: str) -> str:
    left = _validate_bits(left)
    right = _validate_bits(right)
    return "".join("1" if a != b else "0" for a, b in zip(left, right))


def bit_maj(first: str, second: str, third: str) -> str:
    first = _validate_bits(first)
    second = _validate_bits(second)
    third = _validate_bits(third)
    return "".join(
        "1" if (a == "1") + (b == "1") + (c == "1") >= 2 else "0"
        for a, b, c in zip(first, second, third)
    )


def bit_choice(selector: str, true_source: str, false_source: str) -> str:
    selector = _validate_bits(selector)
    true_source = _validate_bits(true_source)
    false_source = _validate_bits(false_source)
    return "".join(
        when_true if select == "1" else when_false
        for select, when_true, when_false in zip(selector, true_source, false_source)
    )


def _validate_bits(value: str) -> str:
    if not isinstance(value, str) or len(value) != 8 or set(value) - {"0", "1"}:
        raise ValueError("Expected an exact 8-bit binary string.")
    return value


def _validate_amount(amount: int) -> int:
    if not isinstance(amount, int) or not 0 <= amount <= 7:
        raise ValueError("Expected shift/rotate amount in 0..7.")
    return amount
