"""CoverageRequirement — tracks must-show candidates lacking public support."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CoverageRequirement:
    """A private requirement that a concrete candidate must remain representable
    in the shown set for frontier completeness, even if honest public mechanism
    support is incomplete.
    """

    expression: str
    operator: str
    arity: int
    source_column_ids: list[str]
    reason: str = "bounded_search_coverage"
