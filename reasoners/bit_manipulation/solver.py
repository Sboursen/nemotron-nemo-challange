"""Public boundary for bit-manipulation reasoning."""

from __future__ import annotations

from reasoners.bit_manipulation.dto import build_bit_manipulation_proof_dto
from reasoners.bit_manipulation.errors import BitReasonerHardFail
from reasoners.bit_manipulation.rewrite_input import (
    build_bit_rewrite_input,
    render_validated_fallback,
)


def reasoning_bit_manipulation(problem: object) -> str | None:
    """Return solved proof text when available, or ``None`` on hard fail.

    Solved output is validated deterministic fallback markdown built only from public proof
    data. Hard-failed proof or rewrite packaging returns ``None``.
    """
    try:
        dto = build_bit_manipulation_proof_dto(problem)
        rewrite_input = build_bit_rewrite_input(dto)
        return render_validated_fallback(rewrite_input)
    except (BitReasonerHardFail, ValueError):
        return None
