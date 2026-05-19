"""Public bit-label helpers.

The public proof uses conventional bit labels while Python strings use left-to-right
indices. Index 0 is the leftmost/MSB bit, rendered as b7; index 7 is b0.
"""

from __future__ import annotations

from .bit_ops import WIDTH


def bit_label(index: int) -> str:
    """Return the public bit label for a zero-based string index."""

    if not 0 <= index < WIDTH:
        raise ValueError(f"bit index must be in 0..{WIDTH - 1}, got {index}")
    return f"b{WIDTH - 1 - index}"


def bit_range_label(start_index: int, width: int) -> str:
    """Return a public descending label for a contiguous string-index range."""

    if width <= 0:
        raise ValueError(f"bit range width must be positive, got {width}")
    end_index = start_index + width - 1
    if not 0 <= start_index < WIDTH or end_index >= WIDTH:
        raise ValueError(
            f"bit range {start_index}:{start_index + width} exceeds width {WIDTH}"
        )
    if width == 1:
        return bit_label(start_index)
    return f"{bit_label(start_index)}..{bit_label(end_index)}"


def slice_bits(value: str, start_index: int, width: int) -> str:
    """Slice using machine indices while preserving public bit-label convention."""

    bit_range_label(start_index, width)
    return value[start_index : start_index + width]
