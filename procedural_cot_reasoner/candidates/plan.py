"""Private DTOs for candidate planning and evaluation."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CandidatePlan:
    candidate_id: str
    label: str
    expression: str
    seed_refs: list[str]
    observation_refs: list[str]
    shown_order: int


@dataclass(frozen=True)
class CandidateFitAssessment:
    candidate_id: str
    fit_classification: str
    visible_trace_value: tuple[str, ...]
    target_value: str | None
    matched_rows: tuple[str, ...]
    excluded_rows: tuple[str, ...]
    candidate_ref_ids: tuple[str, ...]
