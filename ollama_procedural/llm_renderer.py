"""Renderer specifically designed for formatting wide tables for the LLM."""

from __future__ import annotations

from .candidates import (
    Candidate,
    VisibleCandidate,
    analyze_diff_column,
    format_exact_near_row_summaries,
    format_full_match_summaries,
    format_partial_block_summaries,
)
from .renderer import _render_table, xor_bits

RenderCandidate = Candidate | VisibleCandidate


def _get_match_analysis(
    diffs_per_row: list[str], example_count: int
) -> tuple[str, str]:
    del example_count
    analysis = analyze_diff_column(diffs_per_row)
    return (
        format_full_match_summaries(analysis),
        format_partial_block_summaries(analysis),
    )


def _render_llm_candidate_table(
    candidate: RenderCandidate,
    in_values: list[str],
    out_values: list[str],
    previous_steps: dict[str, list[str]],
    example_count: int,
    is_preferred: bool = False,
) -> str:
    sections = []
    title = f"#### Candidate: {candidate.label}"
    if is_preferred:
        title += " (Preferred)"
    sections.append(title)

    # Headers
    headers = ["IN", "OUT", candidate.label]
    step_names = list(previous_steps.keys())
    for step_name in step_names:
        headers.append(f"Diff_{step_name}")
    headers.append("Diff_OUT")

    rows = []
    diffs_per_column: dict[str, list[str]] = {name: [] for name in step_names}
    diffs_per_column["OUT"] = []

    # Rows
    for i in range(example_count):
        val_in = in_values[i]
        val_out = out_values[i]
        val_cand = candidate.values[i] if i < len(candidate.values) else "?"

        row_cells = [val_in, val_out, val_cand]

        for step_name in step_names:
            step_val = (
                previous_steps[step_name][i]
                if i < len(previous_steps[step_name])
                else "?"
            )
            diff_step = xor_bits(val_cand, step_val)
            row_cells.append(diff_step)
            if diff_step != "?":
                diffs_per_column[step_name].append(diff_step)

        diff_out = xor_bits(val_cand, val_out)
        row_cells.append(diff_out)
        if diff_out != "?":
            diffs_per_column["OUT"].append(diff_out)

        rows.append(row_cells)

    # Target row
    val_in_t = in_values[example_count] if example_count < len(in_values) else "?"
    val_out_t = out_values[example_count] if example_count < len(out_values) else "?"
    val_cand_t = (
        candidate.values[example_count]
        if example_count < len(candidate.values)
        else "?"
    )
    target_row = [val_in_t, val_out_t, val_cand_t]
    for _ in step_names:
        target_row.append("?")
    target_row.append("?")

    sections.append(_render_table(headers, rows, target_row))

    # Match analysis
    for step_name in step_names:
        analysis = analyze_diff_column(diffs_per_column[step_name])
        sections.append(
            f"- **{step_name} full-match summaries**: "
            f"{format_full_match_summaries(analysis)}"
        )
        sections.append(
            f"- **{step_name} maximal partial-support block summaries**: "
            f"{format_partial_block_summaries(analysis)}"
        )
        sections.append(
            f"- **{step_name} exact/near row summaries**: "
            f"{format_exact_near_row_summaries(analysis)}"
        )

    out_analysis = analyze_diff_column(diffs_per_column["OUT"])
    sections.append(
        f"- **OUT full-match summaries**: {format_full_match_summaries(out_analysis)}"
    )
    sections.append(
        f"- **OUT maximal partial-support block summaries**: "
        f"{format_partial_block_summaries(out_analysis)}"
    )
    sections.append(
        f"- **OUT exact/near row summaries**: "
        f"{format_exact_near_row_summaries(out_analysis)}"
    )

    return "\n\n".join(sections)


def render_llm_step_packet(
    *,
    step_number: int,
    step_label: str,
    preferred: RenderCandidate,
    positives: list[RenderCandidate],
    negatives: list[RenderCandidate],
    in_values: list[str],
    out_values: list[str],
    previous_steps: dict[str, list[str]],
    example_count: int,
) -> str:
    """Render a highly detailed step packet for the LLM context."""
    sections: list[str] = []

    sections.append(f"### Step {step_number}: {step_label}")

    # Current State Table
    state_headers = ["IN", "OUT"]
    step_names = list(previous_steps.keys())
    for step_name in step_names:
        state_headers.append(step_name)
        state_headers.append(f"Diff_{step_name}_OUT")

    state_example_rows: list[list[str]] = []
    for i in range(example_count):
        row = [in_values[i], out_values[i]]
        for step_name in step_names:
            step_val = (
                previous_steps[step_name][i]
                if i < len(previous_steps[step_name])
                else "?"
            )
            diff_out = xor_bits(step_val, out_values[i])
            row.append(step_val)
            row.append(diff_out)
        state_example_rows.append(row)

    state_target_row = [
        in_values[example_count] if example_count < len(in_values) else "?",
        out_values[example_count] if example_count < len(out_values) else "?",
    ]
    for step_name in step_names:
        step_val = (
            previous_steps[step_name][example_count]
            if example_count < len(previous_steps[step_name])
            else "?"
        )
        state_target_row.append(step_val)
        state_target_row.append("?")

    sections.append("#### Current State")
    sections.append(_render_table(state_headers, state_example_rows, state_target_row))

    # Candidates
    all_candidates = (
        [(preferred, True)]
        + [(p, False) for p in positives]
        + [(n, False) for n in negatives]
    )
    for cand, is_pref in all_candidates:
        sections.append(
            _render_llm_candidate_table(
                cand,
                in_values,
                out_values,
                previous_steps,
                example_count,
                is_preferred=is_pref,
            )
        )

    return "\n\n".join(sections)
