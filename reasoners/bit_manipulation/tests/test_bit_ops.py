from __future__ import annotations

import pytest

from reasoners.bit_manipulation.bit_ops import (
    bit_and,
    bit_choice,
    bit_maj,
    bit_not,
    bit_or,
    bit_rotl,
    bit_shl,
    bit_shr,
    bit_xor,
)


def test_exact_8_bit_unary_operations() -> None:
    assert bit_not("10110000") == "01001111"
    assert bit_shl("10110000", 0) == "10110000"
    assert bit_shl("10110000", 3) == "10000000"
    assert bit_shr("10110000", 0) == "10110000"
    assert bit_shr("10110000", 3) == "00010110"
    assert bit_rotl("10110000", 0) == "10110000"
    assert bit_rotl("10110000", 3) == "10000101"


def test_exact_8_bit_binary_and_ternary_operations() -> None:
    assert bit_and("10101010", "11001100") == "10001000"
    assert bit_or("10101010", "11001100") == "11101110"
    assert bit_xor("10101010", "11001100") == "01100110"
    assert bit_maj("10101010", "11001100", "11110000") == "11101000"
    assert bit_choice("10101010", "11110000", "00001111") == "10100101"


@pytest.mark.parametrize("value", ["", "101", "101010101", "1010101x", 10101010])
def test_bit_operations_reject_invalid_bit_strings(value: object) -> None:
    with pytest.raises(ValueError, match="8-bit binary"):
        bit_not(value)  # type: ignore[arg-type]


@pytest.mark.parametrize("amount", [-1, 8, 1.5, "1", None])
def test_shift_and_rotate_operations_reject_invalid_amounts(amount: object) -> None:
    with pytest.raises(ValueError, match="0..7"):
        bit_shl("10101010", amount)  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="0..7"):
        bit_shr("10101010", amount)  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="0..7"):
        bit_rotl("10101010", amount)  # type: ignore[arg-type]
