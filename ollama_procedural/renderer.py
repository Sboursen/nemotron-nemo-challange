"""Step-packet rendering for procedural CoT generation."""

from __future__ import annotations

from dataclasses import dataclass

from .candidates import (
    Candidate,
    VisibleCandidate,
    analyze_diff_column,
    format_exact_near_row_summaries,
    format_full_match_summaries,
    format_partial_block_summaries,
)

RenderCandidate = Candidate | VisibleCandidate


@dataclass
class StepPacket:
    """A fully rendered step packet."""

    step_number: int
    step_label: str
    rendered: str


def _render_table(
    headers: list[str],
    example_rows: list[list[str]],
    target_row: list[str],
) -> str:
    """Render a compact markdown table."""
    header = "| Row | " + " | ".join(headers) + " |"
    sep = "| --- | " + " | ".join(["---"] * len(headers)) + " |"
    lines = [header, sep]
    for idx, row in enumerate(example_rows):
        lines.append(f"| {idx} | " + " | ".join(row) + " |")
    lines.append("| Target | " + " | ".join(target_row) + " |")
    return "\n".join(lines)


def xor_bits(a: str, b: str) -> str:
    """Return XOR of two 8-bit strings, or '?' if invalid."""
    if len(a) != 8 or len(b) != 8:
        return "?"
    return "".join("0" if a[i] == b[i] else "1" for i in range(8))


def _render_candidate_table(
    candidate: RenderCandidate,
    in_values: list[str],
    out_values: list[str],
    example_count: int,
    is_preferred: bool = False,
) -> str:
    sections = []
    title = f"#### Candidate: {candidate.label}"
    if is_preferred:
        title += " (Preferred)"
    sections.append(title)

    headers = ["IN", "OUT", candidate.label, "Diff_OUT", "Matching Bits"]
    rows = []

    diffs_per_row = []

    for i in range(example_count):
        val_in = in_values[i]
        val_out = out_values[i]
        val_cand = candidate.values[i] if i < len(candidate.values) else "?"
        diff_out = xor_bits(val_cand, val_out)

        matching_bits = []
        if diff_out != "?":
            diffs_per_row.append(diff_out)
            for b_idx in range(8):
                if diff_out[b_idx] == "0":
                    matching_bits.append(f"b{7 - b_idx}")

        match_str = ", ".join(matching_bits) if matching_bits else "-"
        rows.append([val_in, val_out, val_cand, diff_out, match_str])

    val_in_t = in_values[example_count] if example_count < len(in_values) else "?"
    val_out_t = out_values[example_count] if example_count < len(out_values) else "?"
    val_cand_t = (
        candidate.values[example_count]
        if example_count < len(candidate.values)
        else "?"
    )

    target_row = [val_in_t, val_out_t, val_cand_t, "?", "?"]

    sections.append(_render_table(headers, rows, target_row))

    if diffs_per_row:
        analysis = analyze_diff_column(diffs_per_row)
        sections.append(
            f"- **Full-match summaries**: {format_full_match_summaries(analysis)}"
        )
        sections.append(
            "- **Maximal partial-support block summaries**: "
            f"{format_partial_block_summaries(analysis)}"
        )
        sections.append(
            f"- **Exact/near row summaries**: {format_exact_near_row_summaries(analysis)}"
        )

    return "\n\n".join(sections)


def render_step_packet(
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
) -> StepPacket:
    """Render a full step packet with multi-table layout."""
    sections: list[str] = []

    # --- Header ---
    sections.append(f"### Step {step_number}: {step_label}")

    # --- Current State Table ---
    state_headers = ["IN", "OUT"]
    state_example_rows: list[list[str]] = []
    state_target_row: list[str] = []

    for step_name in previous_steps.keys():
        state_headers.append(step_name)

    for i in range(example_count):
        row = [in_values[i], out_values[i]]
        for step_vals in previous_steps.values():
            row.append(step_vals[i] if i < len(step_vals) else "?")
        state_example_rows.append(row)

    state_target_row = [
        in_values[example_count] if example_count < len(in_values) else "?",
        out_values[example_count] if example_count < len(out_values) else "?",
    ]
    for step_vals in previous_steps.values():
        state_target_row.append(
            step_vals[example_count] if example_count < len(step_vals) else "?"
        )

    sections.append("#### Current State")
    sections.append(_render_table(state_headers, state_example_rows, state_target_row))

    # --- Candidates ---
    all_candidates = (
        [(preferred, True)]
        + [(p, False) for p in positives]
        + [(n, False) for n in negatives]
    )
    for cand, is_pref in all_candidates:
        sections.append(
            _render_candidate_table(
                cand,
                in_values,
                out_values,
                example_count,
                is_preferred=is_pref,
            )
        )

    return StepPacket(
        step_number=step_number,
        step_label=step_label,
        rendered="\n\n".join(sections),
    )
