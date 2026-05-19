"""Visible trace update helpers owned by the private solver."""

from __future__ import annotations

from ..contracts.schemas import CandidateOutput, CandidateRecord, DeductionOutput
from ..core.bit_ops import xor_bits


def diff_column_name(column_id: str) -> str:
    return f"Diff_{column_id}_X_OUT"


def diff_values(
    column_values: list[str], observed_out: list[str], example_count: int
) -> list[str]:
    return [
        xor_bits(column_values[row_index], observed_out[row_index])
        for row_index in range(example_count)
    ] + ["?"]


def next_column_name(columns: dict[str, list[str]]) -> str:
    existing = [
        int(column_id.removeprefix("Col_"))
        for column_id in columns
        if column_id.startswith("Col_") and column_id.removeprefix("Col_").isdigit()
    ]
    return f"Col_{max(existing, default=0) + 1}"


def materialized_candidate_values(
    candidate: CandidateRecord, *, example_count: int
) -> list[str]:
    summary = candidate.materialization_value_summary
    visible_values = summary.get("visible_trace_value")
    if not isinstance(visible_values, list) or len(visible_values) < example_count:
        raise ValueError(
            f"Candidate {candidate.candidate_id} is missing public visible trace values"
        )
    values = [
        value for value in visible_values[:example_count] if isinstance(value, str)
    ]
    if len(values) != example_count:
        raise ValueError(
            f"Candidate {candidate.candidate_id} has non-string visible trace values"
        )
    target_value = summary.get("candidate_target_value")
    values.append(target_value if isinstance(target_value, str) else "?")
    return values


def apply_materialized_candidates(
    *,
    columns: dict[str, list[str]],
    candidate_output: CandidateOutput,
    deduction: DeductionOutput,
    example_count: int,
) -> dict[str, list[str]]:
    updated = {column_id: list(values) for column_id, values in columns.items()}
    observed_out = updated.get("OUT")
    if observed_out is None:
        raise ValueError("Visible trace is missing public OUT column")
    candidate_map = {
        candidate.candidate_id: candidate for candidate in candidate_output.candidates
    }
    for candidate_id in deduction.materialized_candidate_ids:
        candidate = candidate_map[candidate_id]
        column_id = next_column_name(updated)
        values = materialized_candidate_values(candidate, example_count=example_count)
        updated[column_id] = values
        updated[diff_column_name(column_id)] = diff_values(
            values, observed_out, example_count
        )
    return updated
