"""Residual mask propagation for bit-manipulation formulas.

Residual masks track per-bit knowledge using ``0``/``1``/``?`` semantics:
- ``0`` = bits match (no diff needed)
- ``1`` = bits differ (diff required)
- ``?`` = unknown / can't determine
"""

from __future__ import annotations

from dataclasses import dataclass

WIDTH = 8


@dataclass(frozen=True)
class ResidualMask:
    """An 8-bit residual mask with per-bit 0/1/? semantics."""

    bits: tuple[str, ...]

    def __post_init__(self) -> None:
        if len(self.bits) != WIDTH:
            raise ValueError(
                f"ResidualMask must have {WIDTH} bits, got {len(self.bits)}"
            )
        for b in self.bits:
            if b not in ("0", "1", "?"):
                raise ValueError(f"Invalid residual bit: {b!r}")

    @classmethod
    def unknown(cls) -> ResidualMask:
        return cls(("?",) * WIDTH)

    @classmethod
    def from_bitstrings(cls, actual: str, expected: str) -> ResidualMask:
        """Compute residual mask from two 8-bit strings."""
        if len(actual) != WIDTH or len(expected) != WIDTH:
            raise ValueError("Both strings must be 8 bits")
        bits = tuple(
            "0" if a == e else "1" for a, e in zip(actual, expected, strict=True)
        )
        return cls(bits)

    def all_known(self) -> bool:
        return all(b != "?" for b in self.bits)

    def uncertainty_count(self) -> int:
        return sum(1 for b in self.bits if b == "?")

    def support_score(self) -> int:
        """Number of resolved bits (0 or 1)."""
        return sum(1 for b in self.bits if b != "?")


def compute_residual(actual: str, expected: str) -> ResidualMask:
    """Compute the residual mask between actual and expected bitstrings."""
    if expected == "?":
        return ResidualMask.unknown()
    return ResidualMask.from_bitstrings(actual, expected)


# ---------------------------------------------------------------------------
# Operator-specific propagation
# ---------------------------------------------------------------------------


def propagate_not(residual: ResidualMask) -> ResidualMask:
    """NOT is fully invertible: residual passes through unchanged."""
    return residual


def propagate_shl(residual: ResidualMask, k: int) -> ResidualMask:
    """SHL_k: bits shifted left by k. Low bits are zero-filled.

    To invert: shift right by k. Bits that were shifted out (MSB side)
    are unknown.
    """
    if k == 0:
        return residual
    # The top k bits of the output came from input positions k..7
    # The bottom k bits are always 0 → can't constrain input → ?
    # For the inverse: output[i] came from input[i+k]
    # So input[i] was used for output[i-k]
    bits = list("?" * WIDTH)
    for i in range(k, WIDTH):
        # output bit i came from input bit i (after shift)
        # For propagation: residual bit i constrains input bit i+k... no.
        # SHL_k: out[i] = in[i+k] for i in [0, WIDTH-k-1], out[i] = 0 for i >= WIDTH-k
        # Inverse: residual at out[i] constrains in[i+k] for i in [0, WIDTH-k-1]
        pass

    # Simpler: SHL_k maps in[j] → out[j-k] for j in [k, WIDTH-1]
    # out[i] = in[i+k] for i in [0, WIDTH-k-1]
    # out[i] = 0 for i in [WIDTH-k, WIDTH-1]
    # Inverse: residual[i] constrains in[i+k] for i in [0, WIDTH-k-1]
    # Residual[i] for i >= WIDTH-k: these are always 0, no constraint on input → ?
    bits = list("?" * WIDTH)
    for i in range(WIDTH - k):
        # output position i came from input position i + k
        # But we're propagating backwards: residual at output affects input
        # So input position (i + k) is constrained by residual[i]
        if i + k < WIDTH:
            bits[i + k] = residual.bits[i]
    # The top k input positions (0..k-1) were shifted out → unknown
    # (already set to ?)

    return ResidualMask(tuple(bits))


def propagate_shr(residual: ResidualMask, k: int) -> ResidualMask:
    """SHR_k: bits shifted right by k. High bits are zero-filled.

    SHR_k: out[i] = in[i-k] for i in [k, WIDTH-1], out[i] = 0 for i < k
    Inverse: residual[i] constrains in[i-k] for i in [k, WIDTH-1]
    """
    if k == 0:
        return residual
    bits = list("?" * WIDTH)
    for i in range(k, WIDTH):
        if i - k >= 0:
            bits[i - k] = residual.bits[i]
    return ResidualMask(tuple(bits))


def propagate_rotl(residual: ResidualMask, k: int) -> ResidualMask:
    """ROTL_k is fully invertible: inverse is ROTR_k (= ROTL_{8-k}).

    ROTL_k: out[i] = in[(i + k) % WIDTH]
    Inverse: residual[i] constrains in[(i + k) % WIDTH]
    """
    if k == 0:
        return residual
    bits = list("?" * WIDTH)
    for i in range(WIDTH):
        bits[(i + k) % WIDTH] = residual.bits[i]
    return ResidualMask(tuple(bits))


def propagate_rotr(residual: ResidualMask, k: int) -> ResidualMask:
    """ROTR_k = ROTL_{8-k}."""
    return propagate_rotl(residual, (WIDTH - k) % WIDTH)


def propagate_xor(residual: ResidualMask, known_other: str) -> ResidualMask:
    """XOR is fully invertible per-bit: residual passes through.

    XOR(a, b) = c: if we know b, then a = c XOR b.
    The residual mask structure is preserved.
    """
    return residual


def propagate_and(residual: ResidualMask, known_other: str) -> ResidualMask:
    """AND: only invertible where known_other bit is 1.

    AND(a, b): if b[i]=1, out[i]=a[i] (invertible).
    If b[i]=0, out[i]=0 always → can't infer a[i] → ?.
    """
    bits = []
    for i in range(WIDTH):
        if known_other[i] == "1":
            bits.append(residual.bits[i])
        else:
            bits.append("?")
    return ResidualMask(tuple(bits))


def propagate_or(residual: ResidualMask, known_other: str) -> ResidualMask:
    """OR: only invertible where known_other bit is 0.

    OR(a, b): if b[i]=0, out[i]=a[i] (invertible).
    If b[i]=1, out[i]=1 always → can't infer a[i] → ?.
    """
    bits = []
    for i in range(WIDTH):
        if known_other[i] == "0":
            bits.append(residual.bits[i])
        else:
            bits.append("?")
    return ResidualMask(tuple(bits))


def propagate_maj(residual: ResidualMask, known_b: str, known_c: str) -> ResidualMask:
    """MAJ(a, b, c): partial inversion.

    MAJ = majority vote. When b[i] == c[i], output is determined by b/c
    regardless of a → can't infer a → ?. When b[i] != c[i], a is the
    tiebreaker → residual passes through.
    """
    bits = []
    for i in range(WIDTH):
        if known_b[i] != known_c[i]:
            # a is the tiebreaker → invertible
            bits.append(residual.bits[i])
        else:
            # b and c agree → a doesn't matter → ?
            bits.append("?")
    return ResidualMask(tuple(bits))


def propagate_choice(
    residual: ResidualMask, known_a: str, known_b: str
) -> ResidualMask:
    """CHOICE(s, a, b): when s=1 → out=a, when s=0 → out=b.

    For s-propagation: if a[i] != b[i], changing s[i] changes the output
    → residual passes through. If a[i] == b[i], output is the same
    regardless of s → can't infer s → ?.
    """
    bits = []
    for i in range(WIDTH):
        if known_a[i] != known_b[i]:
            bits.append(residual.bits[i])
        else:
            bits.append("?")
    return ResidualMask(tuple(bits))
