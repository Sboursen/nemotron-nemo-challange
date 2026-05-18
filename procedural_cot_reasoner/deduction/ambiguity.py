"""Deterministic ambiguity and dominance helpers."""

from __future__ import annotations


class DominanceComparator:
    @staticmethod
    def is_non_dominated(
        matched_rows: set[str],
        excluded_rows: set[str],
        visible_trace_value: tuple[str, ...],
        others: list[tuple[set[str], set[str], tuple[str, ...]]],
    ) -> bool:
        for other_matched, other_excluded, other_trace in others:
            if other_matched >= matched_rows and other_excluded <= excluded_rows:
                trace_not_weaker = other_trace == visible_trace_value or (
                    len(other_matched) > len(matched_rows)
                    and len(other_excluded) <= len(excluded_rows)
                )
                if (
                    other_matched > matched_rows or other_excluded < excluded_rows
                ) and trace_not_weaker:
                    return False
        return True
