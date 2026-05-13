"""Final human-facing CoT rendering from semantic step records."""

from __future__ import annotations

from dataclasses import dataclass

from .evidence import TraceSnapshot
from .step_state import CompactionRecord, StepIdentity, build_step_identity


@dataclass(frozen=True)
class FinalCotStep:
    step: StepIdentity
    trace_snapshot: TraceSnapshot
    step_expression: str
    target_value: str
    compaction_record: CompactionRecord | None


def _render_table(
    headers: list[str],
    example_rows: list[list[str]],
    target_row: list[str],
) -> str:
    header = "| Row | " + " | ".join(headers) + " |"
    sep = "| --- | " + " | ".join(["---"] * len(headers)) + " |"
    lines = [header, sep]
    for idx, row in enumerate(example_rows):
        lines.append(f"| {idx} | " + " | ".join(row) + " |")
    lines.append("| Target | " + " | ".join(target_row) + " |")
    return "\n".join(lines)


def _column_values(snapshot: TraceSnapshot, key: str) -> tuple[str, ...]:
    for column in [*snapshot.visible_columns, *snapshot.diff_columns]:
        if column.key == key:
            return column.values
    raise ValueError(f"Trace snapshot is missing required column: {key}")


def _render_step_table(step: FinalCotStep) -> str:
    snapshot = step.trace_snapshot
    example_count = snapshot.example_count
    if step.step.step_number == 1:
        headers = ["IN", "OUT"]
        columns = [
            list(_column_values(snapshot, "IN")),
            list(_column_values(snapshot, "OUT")),
        ]
    else:
        previous_step = build_step_identity(step.step.step_number - 1)
        headers = ["IN", previous_step.token, previous_step.diff_key]
        columns = [
            list(_column_values(snapshot, "IN")),
            list(_column_values(snapshot, previous_step.token)),
            list(_column_values(snapshot, previous_step.diff_key)),
        ]

    example_rows = [
        [column[row_index] for column in columns] for row_index in range(example_count)
    ]
    target_row = [column[example_count] for column in columns]
    return _render_table(headers, example_rows, target_row)


def _render_step_section(step: FinalCotStep) -> str:
    if step.compaction_record is None:
        raise ValueError(f"Cannot render narrated step without compaction: {step.step.token}")

    compaction = step.compaction_record
    sections = [
        f"### {step.step.token}",
        _render_step_table(step),
        "#### Observations",
        compaction.observations,
        "#### Candidates",
        compaction.candidates,
        "#### Deduction",
        compaction.deduction,
        f"Chosen for {step.step.token}: `{compaction.chosen_expression}`",
    ]
    return "\n\n".join(sections)


def _render_target_calculation(
    *,
    target_input: str,
    steps: list[FinalCotStep],
) -> str:
    lines = [
        "### Target Calculation",
        f"Target input: `{target_input}`",
    ]
    for step in steps:
        lines.append(
            f"{step.step.token}: `{step.step_expression}` -> `{step.target_value}`"
        )
    return "\n".join(lines)


def render_final_cot(
    *,
    target_input: str,
    steps: list[FinalCotStep],
    final_answer: str,
) -> str:
    sections = [
        "### Target Problem",
        f"Determine the target output for input `{target_input}` by following the narrated steps below.",
    ]
    sections.extend(
        _render_step_section(step) for step in steps if step.compaction_record is not None
    )
    sections.append(_render_target_calculation(target_input=target_input, steps=steps))
    sections.append(f"\\boxed{{{final_answer}}}")
    return "\n\n".join(sections)
