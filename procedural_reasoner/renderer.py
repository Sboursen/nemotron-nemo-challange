"""Phase-specific rendering for procedural CoT generation."""

from __future__ import annotations

from .candidates import VisibleCandidate, analyze_diff_column
from .candidates import format_exact_near_row_summaries
from .evidence import TraceSnapshot, build_trace_snapshot
from .pattern_engine import extract_patterns, render_pattern_summaries, select_patterns
from .prompts import get_operator_definitions_by_keys
from .step_state import CandidateRecord, ObservationRecord, build_candidate_record
from .step_state import build_step_identity


def xor_bits(a: str, b: str) -> str:
    if len(a) != 8 or len(b) != 8:
        return "?"
    return "".join("0" if a[i] == b[i] else "1" for i in range(8))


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


def _collect_observation_columns(
    in_values: list[str],
    out_values: list[str],
    previous_steps: dict[str, list[str]],
) -> dict[str, list[str]]:
    columns = {"IN": in_values, "OUT": out_values}
    columns.update(previous_steps)
    return columns


def _snapshot_columns(snapshot: TraceSnapshot) -> dict[str, list[str]]:
    columns = {column.key: list(column.values) for column in snapshot.visible_columns}
    columns.update(
        {column.key: list(column.values) for column in snapshot.diff_columns}
    )
    return columns


def _render_snapshot_table(snapshot: TraceSnapshot) -> str:
    columns = [*snapshot.visible_columns, *snapshot.diff_columns]
    headers = [column.display_name for column in columns]
    example_rows = [
        [column.values[row_index] for column in columns]
        for row_index in range(snapshot.example_count)
    ]
    target_row = [column.values[snapshot.example_count] for column in columns]
    return _render_table(headers, example_rows, target_row)


def _render_diff_pattern_lines(snapshot: TraceSnapshot) -> list[str]:
    return [
        f"- {column.key}: {format_exact_near_row_summaries(column.analysis)}"
        for column in snapshot.diff_columns
    ]


def _render_packet_heading(step_token: str) -> str:
    return f"#### {step_token}"


def _render_target_metadata(step_token: str, target_expression: str) -> str:
    return "\n".join(
        [
            "#### Active Target Metadata",
            f"Target step label: `{step_token}`",
            f"Target step expression: `{target_expression}`",
        ]
    )


def render_observation_packet_from_record(record: ObservationRecord) -> str:
    sections = [
        _render_packet_heading(record.step.token),
        _render_target_metadata(record.step.token, record.target_expression),
        "#### Current Visible Trace",
    ]
    sections.append(_render_snapshot_table(record.trace_snapshot))
    if record.trace_snapshot.diff_columns:
        sections.append("#### Current-State Diff Patterns")
        sections.extend(_render_diff_pattern_lines(record.trace_snapshot))
    sections.append("#### Explicit Pattern Summaries")
    sections.extend(
        record.pattern_summaries
        or ["No strong explicit pattern summaries were detected."]
    )
    return "\n\n".join(sections)


def render_observation_packet(
    *,
    step_number: int,
    step_label: str,
    in_values: list[str],
    out_values: list[str],
    previous_steps: dict[str, list[str]],
    example_count: int,
    target_expression: str = "OUT",
) -> str:
    step_identity = build_step_identity(step_number)
    snapshot = build_trace_snapshot(
        step_identity,
        in_values=in_values,
        out_values=out_values,
        previous_steps=previous_steps,
        example_count=example_count,
    )
    patterns = select_patterns(
        extract_patterns(_snapshot_columns(snapshot), example_count=example_count),
        target_column="OUT",
    )
    record = ObservationRecord(
        step=build_step_identity(step_number),
        target_expression=target_expression,
        trace_snapshot=snapshot,
        pattern_summaries=tuple(render_pattern_summaries(patterns)),
    )
    return render_observation_packet_from_record(record)


def render_candidate_packet_from_records(
    *,
    step_token: str,
    target_expression: str,
    shown_candidates: list[CandidateRecord],
    in_values: list[str],
    out_values: list[str],
    previous_steps: dict[str, list[str]],
    example_count: int,
) -> str:
    sections = [
        _render_packet_heading(step_token),
        _render_target_metadata(step_token, target_expression),
    ]
    for candidate in shown_candidates:
        sections.append(f"#### Candidate Label: `{candidate.label}`")
        sections.append(f"Expression: `{candidate.expression}`")
        definition = get_operator_definitions_by_keys(candidate.definition_keys)
        if definition:
            sections.append(definition)
        headers = ["IN", candidate.expression]
        rows = [
            [in_values[row_index], candidate.values[row_index]]
            for row_index in range(example_count)
        ]
        target_row = [in_values[example_count], candidate.values[example_count]]
        sections.append(_render_table(headers, rows, target_row))

        columns = {
            "IN": in_values,
            "OUT": out_values,
            candidate.expression: list(candidate.values),
            **previous_steps,
        }
        all_patterns = extract_patterns(columns, example_count=example_count)
        patterns = select_patterns(
            all_patterns,
            required_columns={candidate.expression},
            target_column="OUT",
        )
        if not patterns:
            patterns = select_patterns(
                all_patterns,
                required_columns={candidate.expression},
            )
        sections.extend(render_pattern_summaries(patterns, limit=4))

        diff_out = [
            xor_bits(candidate.values[row_index], out_values[row_index])
            for row_index in range(example_count)
        ]
        analysis = analyze_diff_column(diff_out)
        sections.append(
            f"Current-state delta patterns: {format_exact_near_row_summaries(analysis)}"
        )
    return "\n\n".join(sections)


def render_candidate_packet(
    *,
    step_number: int,
    step_label: str,
    shown_candidates: list[VisibleCandidate],
    in_values: list[str],
    out_values: list[str],
    previous_steps: dict[str, list[str]],
    example_count: int,
    target_expression: str | None = None,
) -> str:
    return render_candidate_packet_from_records(
        step_token=build_step_identity(step_number).token,
        target_expression=(
            target_expression
            or (shown_candidates[0].expression if shown_candidates else "OUT")
        ),
        shown_candidates=[
            build_candidate_record(candidate) for candidate in shown_candidates
        ],
        in_values=in_values,
        out_values=out_values,
        previous_steps=previous_steps,
        example_count=example_count,
    )
