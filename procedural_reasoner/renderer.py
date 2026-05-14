"""Phase-specific rendering for procedural CoT generation."""

from __future__ import annotations

from .candidates import VisibleCandidate, format_exact_near_row_summaries
from .evidence import (
    CandidateEvidenceBundle,
    ObservationEvidenceBundle,
    TraceSnapshot,
    build_candidate_evidence_bundle,
    build_observation_evidence_bundle,
    build_trace_snapshot,
    render_pattern_definition_summaries,
)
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


def _render_snapshot_table(snapshot: TraceSnapshot) -> str:
    columns = [*snapshot.visible_columns, *snapshot.diff_columns]
    headers = [column.display_name for column in columns]
    example_rows = [
        [column.values[row_index] for column in columns]
        for row_index in range(snapshot.example_count)
    ]
    target_row = [column.values[snapshot.example_count] for column in columns]
    return _render_table(headers, example_rows, target_row)


def _render_diff_pattern_lines(bundle: ObservationEvidenceBundle) -> list[str]:
    return [
        f"- {relation.relation_key}: {format_exact_near_row_summaries(relation.analysis)}"
        for relation in bundle.relation_evidence
    ]


def _render_packet_heading(step_token: str) -> str:
    return f"#### {step_token}"


def _render_candidate_relation_lines(bundle: CandidateEvidenceBundle) -> list[str]:
    lines: list[str] = []
    for relation in bundle.relation_evidence:
        lines.append(
            f"- Relation {relation.relation_id} ({relation.relation_key}): "
            f"{format_exact_near_row_summaries(relation.analysis)}"
        )
    return lines


def render_observation_packet_from_record(record: ObservationRecord) -> str:
    bundle = record.evidence_bundle
    snapshot = bundle.trace_snapshot
    sections = [
        _render_packet_heading(record.step.token),
        "#### Current Visible Trace",
    ]
    sections.append(_render_snapshot_table(snapshot))
    if bundle.relation_evidence:
        sections.append("#### Current-State Diff Patterns")
        sections.extend(_render_diff_pattern_lines(bundle))
    sections.append("#### Explicit Pattern Summaries")
    sections.extend(
        render_pattern_definition_summaries(bundle.pattern_definitions)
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
    record = ObservationRecord(
        step=build_step_identity(step_number),
        target_expression=target_expression,
        evidence_bundle=build_observation_evidence_bundle(snapshot),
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
    del target_expression, out_values, previous_steps
    sections = [_render_packet_heading(step_token)]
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

        evidence_bundle = candidate.evidence_bundle
        if isinstance(evidence_bundle, CandidateEvidenceBundle):
            observation_refs = ", ".join(evidence_bundle.observation_refs) or "none"
            sections.append(f"Observation refs: {observation_refs}")
            sections.append("Candidate-local pattern definitions:")
            sections.extend(
                render_pattern_definition_summaries(
                    evidence_bundle.pattern_definitions, limit=4
                )
            )
            sections.append("Candidate-local relation evidence:")
            sections.extend(_render_candidate_relation_lines(evidence_bundle))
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
            build_candidate_record(
                candidate,
                evidence_bundle=build_candidate_evidence_bundle(
                    candidate_label=candidate.label,
                    candidate_expression=candidate.expression,
                    candidate_values=candidate.values,
                    in_values=in_values,
                    out_values=out_values,
                    previous_steps=previous_steps,
                    example_count=example_count,
                ),
            )
            for candidate in shown_candidates
        ],
        in_values=in_values,
        out_values=out_values,
        previous_steps=previous_steps,
        example_count=example_count,
    )
