"""Phase-specific rendering for procedural CoT generation."""

from __future__ import annotations

from .candidates import VisibleCandidate, format_exact_near_row_summaries
from .candidates import analyze_diff_column
from .pattern_engine import extract_patterns, render_pattern_summaries, select_patterns
from .prompts import get_operator_definition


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


def render_observation_packet(
    *,
    step_number: int,
    step_label: str,
    in_values: list[str],
    out_values: list[str],
    previous_steps: dict[str, list[str]],
    example_count: int,
) -> str:
    sections = [f"### {step_label}", "#### Current Visible Trace"]
    state_headers = ["IN", "OUT", *previous_steps.keys()]
    example_rows: list[list[str]] = []
    for row_index in range(example_count):
        row = [in_values[row_index], out_values[row_index]]
        row.extend(
            values[row_index] if row_index < len(values) else "?"
            for values in previous_steps.values()
        )
        example_rows.append(row)
    target_row = [in_values[example_count], out_values[example_count]]
    target_row.extend(
        values[example_count] if example_count < len(values) else "?"
        for values in previous_steps.values()
    )
    sections.append(_render_table(state_headers, example_rows, target_row))

    if previous_steps:
        sections.append("#### Current-State Diff Columns")
        diff_headers = [f"Diff_{name}_OUT" for name in previous_steps]
        diff_rows: list[list[str]] = []
        for row_index in range(example_count):
            diff_rows.append(
                [xor_bits(values[row_index], out_values[row_index]) for values in previous_steps.values()]
            )
        sections.append(
            _render_table(diff_headers, diff_rows, ["?" for _ in diff_headers])
        )
        for step_name, values in previous_steps.items():
            analysis = analyze_diff_column(
                [xor_bits(values[row_index], out_values[row_index]) for row_index in range(example_count)]
            )
            sections.append(
                f"- Secondary evidence for {step_name}: {format_exact_near_row_summaries(analysis)}"
            )

    patterns = select_patterns(
        extract_patterns(
            _collect_observation_columns(in_values, out_values, previous_steps),
            example_count=example_count,
        ),
        target_column="OUT",
    )
    sections.append("#### Explicit Pattern Summaries")
    pattern_lines = render_pattern_summaries(patterns)
    sections.extend(pattern_lines or ["No strong explicit pattern summaries were detected."])
    return "\n\n".join(sections)


def render_candidate_packet(
    *,
    step_number: int,
    step_label: str,
    shown_candidates: list[VisibleCandidate],
    in_values: list[str],
    out_values: list[str],
    previous_steps: dict[str, list[str]],
    previous_step_expressions: dict[str, str],
    example_count: int,
) -> str:
    sections = [f"### {step_label}"]
    for candidate in shown_candidates:
        sections.append(f"#### Candidate Expression: {candidate.expression}")
        definition = get_operator_definition(candidate.expression)
        if definition:
            sections.append(definition)
        headers = ["IN", candidate.expression]
        rows = [
            [in_values[row_index], candidate.values[row_index]] for row_index in range(example_count)
        ]
        target_row = [in_values[example_count], candidate.values[example_count]]
        sections.append(_render_table(headers, rows, target_row))

        basis = [
            name for name, expression in previous_step_expressions.items() if expression == candidate.expression
        ]
        if basis:
            sections.append(f"Basis: {', '.join(basis)}")

        columns = {
            "IN": in_values,
            "OUT": out_values,
            candidate.expression: candidate.values,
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

        diff_out = [xor_bits(candidate.values[row_index], out_values[row_index]) for row_index in range(example_count)]
        analysis = analyze_diff_column(diff_out)
        sections.append(
            f"Secondary diff evidence: {format_exact_near_row_summaries(analysis)}"
        )
    return "\n\n".join(sections)
