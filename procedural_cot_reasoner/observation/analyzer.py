"""Observation analyzer — entry point for observation phase.

Routes Step-1 through unary grouping and Step-2+ through detectors + claim builder.
Emits ObservationOutput with pattern_claims, operation_hypotheses, and candidate_seeds.
"""

from __future__ import annotations

from ..contracts.schemas import ObservationOutput
from ..core.step_rules import StepIdentity, parse_step_id
from .claim_builder import build_step2_claims
from .detectors import run_detectors
from .unary_grouping import (
    UnaryEvidence,
    build_unary_claims_and_hypotheses,
    classify_unary_evidence,
    group_unary_evidence,
)


def analyze_observation(
    *,
    step_id: str,
    columns: dict[str, list[str]],
    example_count: int,
    pattern_records: list[dict] | None = None,
) -> ObservationOutput:
    """Run the observation analyzer for a given step.

    Args:
        step_id: Step identifier (e.g. "Step_1", "Step_2")
        columns: Dict of column_name -> list of 8-bit binary string values
        example_count: Number of visible rows (excluding target)
        pattern_records: Optional raw pattern records for Step-1 unary analysis

    Returns:
        ObservationOutput with claims, hypotheses, and seeds.
    """
    step = parse_step_id(step_id)

    if step.is_unary:
        return _analyze_step1(step, columns, example_count, pattern_records or [])
    return _analyze_step2plus(step, columns, example_count)


def _analyze_step1(
    step: StepIdentity,
    columns: dict[str, list[str]],
    example_count: int,
    raw_patterns: list[dict],
) -> ObservationOutput:
    """Step-1 observation: unary transforms of IN → OUT."""
    # Convert raw patterns to UnaryEvidence
    unary_records: list[UnaryEvidence] = []
    for i, pat in enumerate(raw_patterns):
        movement, offset, polarity = classify_unary_evidence(
            operation_hint=pat.get("operation_hint", ""),
            transform_kind=pat.get("transform_kind", ""),
        )
        unary_records.append(
            UnaryEvidence(
                pattern_id=f"P{i + 1}",
                source_column=pat.get("source_column", "IN"),
                target_column=pat.get("target_column", "OUT"),
                transform_kind=pat.get("transform_kind", "same"),
                operation_hint=pat.get("operation_hint", ""),
                source_start=pat.get("source_start"),
                target_start=pat.get("target_start"),
                width=pat.get("width"),
                supported_rows=tuple(pat.get("supported_rows", ())),
                excluded_rows=tuple(pat.get("excluded_rows", ())),
                movement_family=movement,
                offset=offset,
                polarity=polarity,
            )
        )

    # Group and build
    groups = group_unary_evidence(unary_records)
    claims, hypotheses, seeds = build_unary_claims_and_hypotheses(
        groups, example_count=example_count
    )

    return ObservationOutput(
        step_id=step.step_id,
        step_kind="unary",
        pattern_claims=claims,
        operation_hypotheses=hypotheses,
        candidate_seeds=seeds,
    )


def _analyze_step2plus(
    step: StepIdentity,
    columns: dict[str, list[str]],
    example_count: int,
) -> ObservationOutput:
    """Step-2+ observation: composition detection over visible columns."""
    # Source columns = all columns except OUT
    source_cols = [c for c in columns if c != "OUT"]

    # Run the six frozen detector families
    detector_records = run_detectors(
        columns=columns,
        target_column="OUT",
        source_column_ids=source_cols,
        example_count=example_count,
    )

    # Build claims, hypotheses, and seeds from detector records
    claims, hypotheses, seeds = build_step2_claims(detector_records)

    return ObservationOutput(
        step_id=step.step_id,
        step_kind="composition",
        pattern_claims=claims,
        operation_hypotheses=hypotheses,
        candidate_seeds=seeds,
    )
