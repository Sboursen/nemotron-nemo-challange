"""Final human-facing CoT rendering from semantic step records."""

from __future__ import annotations

from dataclasses import dataclass

from .evidence import TraceSnapshot
from .step_state import (
    GroundedCandidateSummaryRecord,
    GroundedObservationRecord,
    GroundedStepSummaryRecord,
    RewriteStepRecord,
    VisibleColumnRecord,
)


@dataclass(frozen=True)
class FinalCotStep:
    step_id: str
    trace_snapshot: TraceSnapshot
    materialized_columns: tuple[VisibleColumnRecord, ...]
    grounded_step_summary: GroundedStepSummaryRecord
    rewrite_step: RewriteStepRecord | None = None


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
    headers = [
        *(column.display_name for column in snapshot.visible_columns),
        *(column.display_name for column in snapshot.diff_columns),
    ]
    columns = [
        list(_column_values(snapshot, column.key))
        for column in [*snapshot.visible_columns, *snapshot.diff_columns]
    ]

    example_rows = [
        [column[row_index] for column in columns] for row_index in range(example_count)
    ]
    target_row = [column[example_count] for column in columns]
    return _render_table(headers, example_rows, target_row)


def _join_example_block(prefix: str, examples: tuple[str, ...]) -> str:
    if not examples:
        return f"{prefix}: none"
    return prefix + ": " + " ; ".join(examples)


def _render_observation_fallback(observation: GroundedObservationRecord) -> str:
    name = f" / {observation.name}" if observation.name else ""
    refs = ", ".join(observation.evidence_refs)
    parts = [
        f"- `{observation.entry_id}` ({observation.kind}{name}) refs [{refs}]: {observation.summary}",
        _join_example_block("Matched", observation.matched_examples),
        _join_example_block("Excluded", observation.excluded_examples),
        f"Exception analysis: {observation.exception_analysis}",
        f"Implication for search: {observation.implication_for_search}",
    ]
    return "\n".join(parts)


def _render_candidate_fallback(candidate: GroundedCandidateSummaryRecord) -> str:
    parts = [
        (
            f"- `{candidate.candidate_id}` / `{candidate.label}` -> `{candidate.expression}` "
            f"obs refs {list(candidate.observation_refs)} cand refs {list(candidate.candidate_refs)}: {candidate.summary}"
        ),
        _join_example_block("Matched", candidate.matched_examples),
        _join_example_block("Excluded", candidate.excluded_examples),
        f"Exception analysis: {candidate.exception_analysis}",
        f"Implication for search: {candidate.implication_for_search}",
    ]
    return "\n".join(parts)


def _render_observations(step: FinalCotStep) -> str:
    if step.rewrite_step is not None:
        return step.rewrite_step.observations
    if not step.grounded_step_summary.observations:
        return "No validated observation narrative was recorded for this step, so the deterministic trace and materialized columns remain the grounded source of truth."
    return "\n\n".join(
        _render_observation_fallback(observation)
        for observation in step.grounded_step_summary.observations
    )


def _render_candidate_evaluation(step: FinalCotStep) -> str:
    if step.rewrite_step is not None:
        return step.rewrite_step.candidate_evaluation
    if not step.grounded_step_summary.candidate_summaries:
        return "No validated candidate-evaluation narrative was recorded for this step, so the deterministic materialized-column summary remains the grounded source of truth."
    return "\n\n".join(
        _render_candidate_fallback(candidate)
        for candidate in step.grounded_step_summary.candidate_summaries
    )


def _render_materialization_decision(step: FinalCotStep) -> str:
    if step.rewrite_step is not None:
        return step.rewrite_step.materialization_decision

    deduction = step.grounded_step_summary.deduction_summary
    materialized_ids = ", ".join(
        f"`{candidate_id}`" for candidate_id in deduction.materialized_candidate_ids
    )
    return "\n".join(
        [
            deduction.summary,
            f"Materialized candidate ids: {materialized_ids}",
            _join_example_block("Matched", deduction.matched_examples),
            _join_example_block("Excluded", deduction.excluded_examples),
            f"Exception analysis: {deduction.exception_analysis}",
            f"Implication for search: {deduction.implication_for_search}",
        ]
    )


def _render_materialized_columns(step: FinalCotStep) -> str:
    if not step.grounded_step_summary.materialized_columns:
        return "No columns were materialized at this step."
    lines: list[str] = []
    for column in step.grounded_step_summary.materialized_columns:
        sources = ", ".join(column.source_column_ids)
        lines.append(
            (
                f"- `{column.column_id}` from `{column.candidate_id}` -> `{column.expression}` "
                f"(sources: {sources}; diff: `{column.diff_column_id}`; target value: `{column.target_value}`)"
            )
        )
    return "\n".join(lines)


def _render_step_section(step: FinalCotStep) -> str:
    sections = [
        f"### {step.step_id}",
        "#### Visible_Trace",
        _render_step_table(step),
        "#### Observations",
        _render_observations(step),
        "#### Candidate_Evaluation",
        _render_candidate_evaluation(step),
        "#### Materialization_Decision",
        _render_materialization_decision(step),
        "#### Materialized_Columns",
        _render_materialized_columns(step),
    ]
    return "\n\n".join(sections)


def _render_target_calculation(
    *,
    target_input: str,
    steps: list[FinalCotStep],
) -> str:
    lines = [
        "### Target_Calculation",
        f"Target input: `{target_input}`",
    ]
    for step in steps:
        for column in step.materialized_columns:
            lines.append(
                f"- {step.step_id} / {column.column_id}: `{column.expression}` -> `{column.rows[-1]}`"
            )
    return "\n".join(lines)


def render_final_cot(
    *,
    target_input: str,
    steps: list[FinalCotStep],
    formula_assembly: str,
    final_answer: str,
    rewritten_target_problem: str | None = None,
) -> str:
    sections = [
        "### Target_Problem",
        rewritten_target_problem
        or f"Determine the target output for input `{target_input}` by following the grounded steps below.",
    ]
    sections.extend(_render_step_section(step) for step in steps)
    sections.extend(
        [
            "### Formula_Assembly",
            formula_assembly,
            _render_target_calculation(target_input=target_input, steps=steps),
            "### Final_Answer",
            final_answer,
        ]
    )
    return "\n\n".join(sections)
