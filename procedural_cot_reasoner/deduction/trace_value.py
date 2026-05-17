"""VisibleTraceValue comparator — behavioral redundancy check.

Two candidates are behaviorally redundant if they produce the same
output bit pattern on all visible rows.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class VisibleTraceValue:
    """The visible-row output signature for a candidate."""

    candidate_id: str
    values: tuple[str, ...]

    def is_redundant_with(self, other: VisibleTraceValue) -> bool:
        """Check if two candidates produce identical visible-row output."""
        return self.values == other.values


def compute_trace_values(
    candidates: list[tuple[str, list[str]]],
) -> list[VisibleTraceValue]:
    """Compute visible trace values from (candidate_id, values) pairs."""
    return [
        VisibleTraceValue(candidate_id=cid, values=tuple(vals))
        for cid, vals in candidates
    ]


def find_redundant_groups(
    trace_values: list[VisibleTraceValue],
) -> list[list[str]]:
    """Find groups of candidates with identical visible trace values.

    Returns a list of groups, where each group has ≥2 candidate IDs.
    """
    groups: dict[tuple[str, ...], list[str]] = {}
    for tv in trace_values:
        groups.setdefault(tv.values, []).append(tv.candidate_id)

    return [cids for cids in groups.values() if len(cids) >= 2]
