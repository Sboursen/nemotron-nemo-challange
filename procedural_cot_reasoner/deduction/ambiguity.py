"""AmbiguitySlot and DominanceComparator — shared private comparison objects.

An ambiguity slot represents a position in the shown set where two or more
candidates compete without a clear winner. The DominanceComparator determines
if one candidate strictly dominates another.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AmbiguitySlot:
    """A position in the shown set where multiple candidates compete."""

    slot_index: int
    candidate_ids: list[str]
    common_matched_rows: list[str]
    distinguishing_rows: list[str]


class DominanceComparator:
    """Determines if one candidate strictly dominates another.

    Candidate A dominates Candidate B if:
    1. A's matched rows are a strict superset of B's matched rows, OR
    2. A matches all of B's rows and also has fewer excluded rows
    """

    @staticmethod
    def dominates(
        a_matched: set[str],
        a_excluded: set[str],
        b_matched: set[str],
        b_excluded: set[str],
    ) -> bool:
        """Check if candidate A strictly dominates candidate B."""
        if a_matched > b_matched:
            return True
        if a_matched >= b_matched and a_excluded < b_excluded:
            return True
        return False

    @staticmethod
    def is_non_dominated(
        candidate_matched: set[str],
        candidate_excluded: set[str],
        all_others: list[tuple[set[str], set[str]]],
    ) -> bool:
        """Check if a candidate is not dominated by any other."""
        for other_matched, other_excluded in all_others:
            if DominanceComparator.dominates(
                other_matched,
                other_excluded,
                candidate_matched,
                candidate_excluded,
            ):
                return False
        return True
