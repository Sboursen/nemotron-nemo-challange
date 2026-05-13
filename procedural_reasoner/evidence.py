"""Structured visible evidence shared across prompt and CoT renderers."""

from __future__ import annotations

from dataclasses import dataclass

from .candidates import DiffColumnAnalysis, analyze_diff_column
from .step_state import StepIdentity


def _xor_bits(a: str, b: str) -> str:
    if len(a) != 8 or len(b) != 8:
        return "?"
    return "".join("0" if a[i] == b[i] else "1" for i in range(8))


@dataclass(frozen=True)
class RowDiffPattern:
    kind: str
    row_indices: tuple[int, ...]


@dataclass(frozen=True)
class VisibleColumn:
    key: str
    display_name: str
    values: tuple[str, ...]


@dataclass(frozen=True)
class DiffColumn:
    key: str
    display_name: str
    source_step_token: str
    values: tuple[str, ...]
    analysis: DiffColumnAnalysis
    exact_row_pattern: RowDiffPattern
    near_row_pattern_1: RowDiffPattern
    near_row_pattern_2: RowDiffPattern


@dataclass(frozen=True)
class TraceSnapshot:
    step: StepIdentity
    visible_columns: tuple[VisibleColumn, ...]
    diff_columns: tuple[DiffColumn, ...]
    example_count: int


def build_trace_snapshot(
    step: StepIdentity,
    *,
    in_values: list[str],
    out_values: list[str],
    previous_steps: dict[str, list[str]],
    example_count: int,
) -> TraceSnapshot:
    visible_columns = [
        VisibleColumn(key="IN", display_name="IN", values=tuple(in_values)),
        VisibleColumn(key="OUT", display_name="OUT", values=tuple(out_values)),
    ]
    visible_columns.extend(
        VisibleColumn(key=key, display_name=key, values=tuple(values))
        for key, values in previous_steps.items()
    )

    diff_columns: list[DiffColumn] = []
    for step_token, values in previous_steps.items():
        diff_values = tuple(
            _xor_bits(
                values[row_index] if row_index < len(values) else "?",
                out_values[row_index] if row_index < len(out_values) else "?",
            )
            for row_index in range(len(out_values))
        )
        analysis = analyze_diff_column(list(diff_values[:example_count]))
        diff_columns.append(
            DiffColumn(
                key=f"Diff_{step_token}_OUT",
                display_name=f"Diff_{step_token}_OUT",
                source_step_token=step_token,
                values=diff_values,
                analysis=analysis,
                exact_row_pattern=RowDiffPattern(
                    kind="exact",
                    row_indices=analysis.exact_row_indices,
                ),
                near_row_pattern_1=RowDiffPattern(
                    kind="near_1",
                    row_indices=analysis.near_row_indices_1,
                ),
                near_row_pattern_2=RowDiffPattern(
                    kind="near_2",
                    row_indices=analysis.near_row_indices_2,
                ),
            )
        )

    return TraceSnapshot(
        step=step,
        visible_columns=tuple(visible_columns),
        diff_columns=tuple(diff_columns),
        example_count=example_count,
    )
