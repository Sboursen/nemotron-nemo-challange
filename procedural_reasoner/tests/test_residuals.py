"""Tests for residual mask propagation."""

from __future__ import annotations


from procedural_reasoner.residuals import (
    ResidualMask,
    propagate_not,
    propagate_shl,
    propagate_shr,
    propagate_rotl,
    propagate_rotr,
    propagate_xor,
    propagate_and,
    propagate_or,
    propagate_maj,
    propagate_choice,
    compute_residual,
)


class TestResidualMaskBasics:
    def test_from_known_values(self) -> None:
        mask = ResidualMask.from_bitstrings("10110001", "10110001")
        assert mask.bits == ("0", "0", "0", "0", "0", "0", "0", "0")

    def test_from_differing_values(self) -> None:
        mask = ResidualMask.from_bitstrings("10110001", "01001110")
        assert mask.bits == ("1", "1", "1", "1", "1", "1", "1", "1")

    def test_from_unknown_target(self) -> None:
        mask = ResidualMask.unknown()
        assert all(b == "?" for b in mask.bits)

    def test_all_known(self) -> None:
        mask = ResidualMask(("0", "0", "0", "0", "0", "0", "0", "0"))
        assert mask.all_known()
        mask2 = ResidualMask(("0", "?", "0", "0", "0", "0", "0", "0"))
        assert not mask2.all_known()

    def test_uncertainty_count(self) -> None:
        mask = ResidualMask(("0", "?", "1", "?", "0", "0", "?", "0"))
        assert mask.uncertainty_count() == 3

    def test_support_score(self) -> None:
        # Support = number of resolved bits (0 or 1)
        mask = ResidualMask(("0", "?", "1", "?", "0", "0", "?", "0"))
        assert mask.support_score() == 5


class TestPropagateUnary:
    def test_not_propagation(self) -> None:
        # NOT is fully invertible: if output diff is 1, input diff is 1
        residual = ResidualMask(("1", "0", "?", "1", "0", "0", "1", "0"))
        result = propagate_not(residual)
        assert result == residual  # NOT preserves residual exactly

    def test_shl_propagation(self) -> None:
        # SHL1: output diff at position i requires input diff at position i+1
        # The low bit (b0) is always zero fill → no constraint
        residual = ResidualMask(("1", "0", "1", "0", "1", "0", "1", "0"))
        result = propagate_shl(residual, 1)
        # Shifted right by 1, with ? inserted at MSB
        assert result.bits[0] == "?"  # bit lost to shift-out
        assert result.bits[1] == "1"  # was at position 0 in residual

    def test_shr_propagation(self) -> None:
        residual = ResidualMask(("0", "1", "0", "1", "0", "1", "0", "1"))
        result = propagate_shr(residual, 1)
        assert result.bits[7] == "?"  # bit lost to shift-out
        assert result.bits[6] == "1"  # was at position 7 in residual


class TestPropagateRotate:
    def test_rotl_propagation(self) -> None:
        # ROTL is fully invertible
        # ROTL_1: out[i] = in[(i+1)%8]
        # Inverse: residual[i] constrains in[(i+1)%8]
        residual = ResidualMask(("1", "0", "0", "0", "0", "0", "0", "1"))
        result = propagate_rotl(residual, 1)
        # residual[0]=1 → in[1]=1; residual[7]=1 → in[0]=1
        assert result.bits == ("1", "1", "0", "0", "0", "0", "0", "0")

    def test_rotr_propagation(self) -> None:
        # ROTR_1 = ROTL_7: out[i] = in[(i+7)%8]
        # Inverse: residual[i] constrains in[(i+7)%8]
        residual = ResidualMask(("1", "0", "0", "0", "0", "0", "0", "1"))
        result = propagate_rotr(residual, 1)
        # residual[0]=1 → in[7]=1; residual[7]=1 → in[6]=1
        assert result.bits == ("0", "0", "0", "0", "0", "0", "1", "1")


class TestPropagateBinary:
    def test_xor_propagation(self) -> None:
        # XOR is fully invertible per-bit
        residual = ResidualMask(("1", "0", "?", "1", "0", "0", "1", "0"))
        known_other = "10101010"
        result = propagate_xor(residual, known_other)
        # XOR preserves the residual mask since XOR is its own inverse
        assert result == residual

    def test_and_propagation_known_one(self) -> None:
        # AND: if other bit is 1, the residual passes through
        # If other bit is 0, output is always 0 regardless of input → ?
        residual = ResidualMask(("1", "1", "1", "1", "0", "0", "0", "0"))
        known_other = "11110000"
        result = propagate_and(residual, known_other)
        # Positions where other=1: residual passes through
        # Positions where other=0: output is always 0, can't infer input → ?
        assert result.bits[0] == "1"  # other=1, residual=1 → 1
        assert result.bits[4] == "?"  # other=0 → can't infer

    def test_or_propagation_known_zero(self) -> None:
        # OR: if other bit is 0, residual passes through
        # If other bit is 1, output always 1 → can't infer input → ?
        residual = ResidualMask(("1", "1", "1", "1", "0", "0", "0", "0"))
        known_other = "00001111"
        result = propagate_or(residual, known_other)
        assert result.bits[0] == "1"  # other=0, residual=1 → 1
        assert result.bits[4] == "?"  # other=1 → can't infer


class TestPropagateTernary:
    def test_maj_propagation_partial(self) -> None:
        # MAJ: partial inversion only possible when two inputs agree
        residual = ResidualMask(("1", "1", "1", "1", "0", "0", "0", "0"))
        result = propagate_maj(residual, "11111111", "00000000")
        # When b and c disagree everywhere, majority depends on a → passes through
        assert all(b != "?" for b in result.bits[:4])

    def test_choice_propagation(self) -> None:
        # CHOICE(s,a,b): when s=1, output=a; when s=0, output=b
        residual = ResidualMask(("1", "0", "1", "0", "1", "0", "1", "0"))
        # For s-propagation with known a and b, partial inversion may be possible
        result = propagate_choice(residual, "10101010", "01010101")
        assert isinstance(result, ResidualMask)


class TestComputeResidual:
    def test_exact_match_gives_zero_residual(self) -> None:
        mask = compute_residual("10110001", "10110001")
        assert mask.bits == ("0", "0", "0", "0", "0", "0", "0", "0")

    def test_complete_mismatch_gives_all_ones(self) -> None:
        mask = compute_residual("10110001", "01001110")
        assert mask.bits == ("1", "1", "1", "1", "1", "1", "1", "1")

    def test_unknown_gives_all_unknown(self) -> None:
        mask = compute_residual("10110001", "?")
        assert mask.bits == ("?", "?", "?", "?", "?", "?", "?", "?")
