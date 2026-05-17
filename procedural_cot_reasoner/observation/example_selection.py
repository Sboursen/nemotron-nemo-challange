"""Deterministic strongest-example selection.

Frozen example-count guidance from companion_spec.md:
- observation matched_examples: up to 3
- observation excluded_examples: up to 2
- candidate matched_examples: up to 3
- candidate excluded_examples: up to 2
"""

from __future__ import annotations


MAX_MATCHED_EXAMPLES = 3
MAX_EXCLUDED_EXAMPLES = 2


def select_strongest_matched(
    row_ids: list[str],
    *,
    max_count: int = MAX_MATCHED_EXAMPLES,
) -> list[str]:
    """Select the strongest matched example row IDs.

    Strongest-example policy:
    1. Prefer rows that appear first in the provided order (strongest first)
    2. Break ties by lower row index
    """
    sorted_rows = sorted(row_ids, key=_row_sort_key)
    return sorted_rows[:max_count]


def select_strongest_excluded(
    row_ids: list[str],
    *,
    max_count: int = MAX_EXCLUDED_EXAMPLES,
) -> list[str]:
    """Select the strongest excluded example row IDs.

    Policy: prefer clearest contradictions, then by lower row index.
    """
    sorted_rows = sorted(row_ids, key=_row_sort_key)
    return sorted_rows[:max_count]


def _row_sort_key(row_id: str) -> int:
    """Extract numeric index from Row_N for stable sorting."""
    if row_id.startswith("Row_"):
        try:
            return int(row_id[4:])
        except ValueError:
            pass
    return 999
