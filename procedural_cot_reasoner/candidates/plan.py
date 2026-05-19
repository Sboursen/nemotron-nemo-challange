"""Private DTOs for candidate planning and evaluation."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CandidatePlan:
    candidate_id: str
    label: str
    expression: str
    seed_refs: list[str]
    observation_refs: list[str]
    shown_order: int
    hypothesis_refs: list[str] = field(default_factory=list)
    seed_kinds: list[str] = field(default_factory=list)
    inclusion_bases: list[str] = field(default_factory=list)
    supported_rows: list[str] = field(default_factory=list)
    excluded_rows: list[str] = field(default_factory=list)
    coverage_required: bool = False


@dataclass(frozen=True)
class CandidateFitAssessment:
    candidate_id: str
    fit_classification: str
    visible_trace_value: tuple[str, ...]
    candidate_target_value: str | None
    matched_rows: tuple[str, ...]
    excluded_rows: tuple[str, ...]
    candidate_ref_ids: tuple[str, ...]
    near_rows_hamming_le_1: tuple[str, ...] = ()
    near_rows_hamming_le_2: tuple[str, ...] = ()
    total_matching_bits: int = 0
    total_comparable_bits: int = 0
    best_contiguous_equal_bit_block: int = 0
    residual_reduction_rows: tuple[str, ...] = ()
    solved_rows_where_visible_columns_fail: tuple[str, ...] = ()
    distinct_visible_trace_value: bool = False
