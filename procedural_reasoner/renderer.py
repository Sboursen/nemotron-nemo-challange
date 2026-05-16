"""Phase-specific rendering for procedural CoT generation."""

from __future__ import annotations

from dataclasses import asdict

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
from .prompts import get_operator_definition, get_operator_definitions_by_keys
from .step_state import (
    CandidateRecord,
    ObservationRecord,
    VisibleColumnRecord,
    build_candidate_record,
    build_step_identity,
)


_OBSERVATION_PATTERN_TYPES_EXCLUDED_FROM_PROMPT = {"duplicate_column"}
_CANDIDATE_PATTERN_TYPES_EXCLUDED_FROM_PROMPT = {
    "constant_region",
    "duplicate_column",
}
_OBSERVATION_PATTERN_TYPE_CAPS = {
    "same_position_slice_equality": 10,
    "inverted_shifted_slice_equality": 10,
    "constant_region": 5,
}
_CANDIDATE_PATTERN_TYPE_CAPS = {
    "same_position_slice_equality": 3,
    "inverted_shifted_slice_equality": 3,
}
_PATTERN_EXAMPLE_CAP = 2
_CANDIDATE_RELATION_CAP = 4


def xor_bits(a: str, b: str) -> str:
    if len(a) != 8 or len(b) != 8:
        return "?"
    return "".join("0" if a[i] == b[i] else "1" for i in range(8))


def _render_table(
    headers: list[str],
    example_rows: list[list[str]],
    target_row: list[str],
) -> str:
    header = "| Row ID | " + " | ".join(headers) + " |"
    sep = "| --- | " + " | ".join(["---"] * len(headers)) + " |"
    lines = [header, sep]
    for idx, row in enumerate(example_rows):
        lines.append(f"| Row_{idx} | " + " | ".join(row) + " |")
    lines.append("| Row_target | " + " | ".join(target_row) + " |")
    return "\n".join(lines)


def _row_id(row_index: int, example_count: int) -> str:
    return f"Row_{row_index}" if row_index < example_count else "Row_target"


def _collect_observation_columns(
    in_values: list[str],
    out_values: list[str],
    materialized_columns: list[VisibleColumnRecord],
) -> dict[str, list[str]]:
    columns = {"IN": in_values, "OUT": out_values}
    columns.update({col.column_id: list(col.rows) for col in materialized_columns})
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


def _snapshot_rows(snapshot: TraceSnapshot) -> list[dict[str, object]]:
    columns = [*snapshot.visible_columns, *snapshot.diff_columns]
    row_count = (
        len(snapshot.visible_columns[0].values) if snapshot.visible_columns else 0
    )
    rows: list[dict[str, object]] = []
    for row_index in range(row_count):
        rows.append(
            {
                "row_id": _row_id(row_index, snapshot.example_count),
                "kind": "example" if row_index < snapshot.example_count else "target",
                "cells": {column.key: column.values[row_index] for column in columns},
            }
        )
    return rows


def build_observation_phase_input(record: ObservationRecord) -> dict[str, object]:
    bundle = record.evidence_bundle
    snapshot = bundle.trace_snapshot
    return {
        "step_id": record.step.token,
        "visible_columns": [
            {
                "column_id": column.key,
                "kind": getattr(column, "kind", "diff"),
            }
            for column in [*snapshot.visible_columns, *snapshot.diff_columns]
        ],
        "rows": _snapshot_rows(snapshot),
        "pattern_definitions": [
            asdict(pattern) for pattern in bundle.pattern_definitions
        ],
        "relation_evidence": [
            asdict(relation) for relation in bundle.relation_evidence
        ],
    }


def _candidate_row_payload(
    *,
    candidate: CandidateRecord,
    in_values: list[str],
    out_values: list[str],
    materialized_columns: list[VisibleColumnRecord],
    example_count: int,
) -> list[dict[str, object]]:
    source_columns = {"IN": in_values, "OUT": out_values}
    source_columns.update(
        {col.column_id: list(col.rows) for col in materialized_columns}
    )
    rows: list[dict[str, object]] = []
    for row_index in range(len(candidate.rows)):
        row_id = _row_id(row_index, example_count)
        rows.append(
            {
                "row_id": row_id,
                "kind": "example" if row_id != "Row_target" else "target",
                "cells": {
                    **{
                        source_column_id: source_columns.get(
                            source_column_id,
                            ["?"] * len(candidate.rows),
                        )[row_index]
                        for source_column_id in candidate.source_labels
                    },
                    "OUT": out_values[row_index],
                    candidate.expression: candidate.rows[row_index],
                },
            }
        )
    return rows


def build_candidate_phase_input(
    *,
    step_id: str,
    observation_output: dict | None,
    shown_candidates: list[CandidateRecord],
    in_values: list[str],
    out_values: list[str],
    materialized_columns: list[VisibleColumnRecord],
    example_count: int,
) -> dict[str, object]:
    candidates: list[dict[str, object]] = []
    for candidate in shown_candidates:
        evidence_bundle = candidate.evidence_bundle
        if not isinstance(evidence_bundle, CandidateEvidenceBundle):
            raise ValueError(
                f"candidate {candidate.candidate_id} is missing a candidate evidence bundle"
            )
        candidates.append(
            {
                "candidate_id": candidate.candidate_id,
                "label": candidate.label,
                "expression": candidate.expression,
                "source_column_ids": list(candidate.source_labels),
                "rows": _candidate_row_payload(
                    candidate=candidate,
                    in_values=in_values,
                    out_values=out_values,
                    materialized_columns=materialized_columns,
                    example_count=example_count,
                ),
                "observation_refs": list(evidence_bundle.observation_refs),
                "pattern_definitions": [
                    asdict(pattern) for pattern in evidence_bundle.pattern_definitions
                ],
                "relation_evidence": [
                    asdict(relation) for relation in evidence_bundle.relation_evidence
                ],
            }
        )
    return {
        "step_id": step_id,
        "observation_output": observation_output,
        "candidates": candidates,
    }


def build_deduction_phase_input(
    *,
    step_id: str,
    is_final_step: bool,
    observation_output: dict | None,
    candidate_output: dict | None,
    candidates: list[dict[str, object]],
    eligible_candidate_ids: list[str],
    non_eligible_contrast_candidate_id: str | None,
) -> dict[str, object]:
    eligible_ids = set(eligible_candidate_ids)
    role_labeled_candidates: list[dict[str, object]] = []
    for candidate in candidates:
        candidate_id = candidate.get("candidate_id")
        expression = candidate.get("expression")
        if not isinstance(candidate_id, str) or not isinstance(expression, str):
            continue
        if candidate_id in eligible_ids:
            role = "eligible"
        elif candidate_id == non_eligible_contrast_candidate_id:
            role = "non_eligible_contrast"
        else:
            continue
        role_labeled_candidates.append(
            {
                "candidate_id": candidate_id,
                "expression": expression,
                "role": role,
            }
        )
    return {
        "step_id": step_id,
        "is_final_step": is_final_step,
        "observation_output": observation_output,
        "candidate_output": candidate_output,
        "candidates": role_labeled_candidates,
        "eligible_candidate_ids": eligible_candidate_ids,
        "non_eligible_contrast_candidate_id": non_eligible_contrast_candidate_id,
    }


def _project_pattern_examples_for_prompt(
    examples: object,
) -> list[object]:
    if not isinstance(examples, list | tuple):
        return []
    return [
        dict(example) if isinstance(example, dict) else example
        for example in examples[:_PATTERN_EXAMPLE_CAP]
    ]


def _project_pattern_definition_for_prompt(
    pattern_definition: dict[str, object],
) -> dict[str, object]:
    projected = dict(pattern_definition)
    projected["matched_examples"] = _project_pattern_examples_for_prompt(
        projected.get("matched_examples")
    )
    projected["excluded_examples"] = _project_pattern_examples_for_prompt(
        projected.get("excluded_examples")
    )
    return projected


def _pattern_novelty_key(pattern_definition: dict[str, object]) -> tuple[object, ...]:
    supported_rows = pattern_definition.get("supported_rows", ())
    if not isinstance(supported_rows, list | tuple):
        supported_rows = ()
    return (
        pattern_definition.get("source_column"),
        pattern_definition.get("target_column"),
        pattern_definition.get("source_bits"),
        pattern_definition.get("target_bits"),
        pattern_definition.get("operation_hint"),
        tuple(supported_rows),
    )


def _select_pattern_bucket_for_prompt(
    pattern_definitions: list[dict[str, object]], cap: int
) -> set[int]:
    kept_indices: list[int] = []
    seen_novelty_keys: set[tuple[object, ...]] = set()
    for index, pattern_definition in enumerate(pattern_definitions):
        novelty_key = _pattern_novelty_key(pattern_definition)
        if novelty_key in seen_novelty_keys:
            continue
        kept_indices.append(index)
        seen_novelty_keys.add(novelty_key)
        if len(kept_indices) >= cap:
            return set(kept_indices)
    for index in range(len(pattern_definitions)):
        if index in kept_indices:
            continue
        kept_indices.append(index)
        if len(kept_indices) >= cap:
            break
    return set(kept_indices)


def _project_pattern_definitions_for_prompt(
    pattern_definitions: object,
    *,
    pattern_type_caps: dict[str, int],
    excluded_pattern_types: set[str],
) -> list[dict[str, object]]:
    if not isinstance(pattern_definitions, list):
        return []
    surviving_pattern_definitions = [
        pattern_definition
        for pattern_definition in pattern_definitions
        if isinstance(pattern_definition, dict)
        and pattern_definition.get("pattern_type") not in excluded_pattern_types
    ]
    bucketed_patterns: dict[str, list[tuple[int, dict[str, object]]]] = {}
    for index, pattern_definition in enumerate(surviving_pattern_definitions):
        pattern_type = pattern_definition.get("pattern_type")
        if not isinstance(pattern_type, str):
            continue
        bucketed_patterns.setdefault(pattern_type, []).append(
            (index, pattern_definition)
        )

    selected_indices: set[int] = set()
    for pattern_type, bucket in bucketed_patterns.items():
        cap = pattern_type_caps.get(pattern_type)
        if cap is None:
            selected_indices.update(index for index, _ in bucket)
            continue
        chosen_bucket_indices = _select_pattern_bucket_for_prompt(
            [pattern_definition for _, pattern_definition in bucket],
            cap,
        )
        selected_indices.update(
            bucket[bucket_index][0] for bucket_index in chosen_bucket_indices
        )

    return [
        _project_pattern_definition_for_prompt(pattern_definition)
        for index, pattern_definition in enumerate(surviving_pattern_definitions)
        if index in selected_indices
    ]


def _relation_row_coverage(relation_evidence: dict[str, object]) -> set[int]:
    row_coverage: set[int] = set()
    for field_name in ("exact_rows", "near_rows_1", "near_rows_2"):
        field_value = relation_evidence.get(field_name)
        if isinstance(field_value, list | tuple):
            row_coverage.update(
                row_index for row_index in field_value if isinstance(row_index, int)
            )
    return row_coverage


def _relation_bit_coverage(relation_evidence: dict[str, object]) -> set[str]:
    bit_coverage: set[str] = set()
    for zero_block in relation_evidence.get("max_zero_blocks", []):
        if not isinstance(zero_block, dict):
            continue
        bit_labels = zero_block.get("bit_labels")
        if isinstance(bit_labels, list | tuple):
            bit_coverage.update(
                bit_label for bit_label in bit_labels if isinstance(bit_label, str)
            )
    return bit_coverage


def _relation_zero_block_signatures(
    relation_evidence: dict[str, object],
) -> set[tuple[tuple[int, ...], tuple[str, ...]]]:
    zero_block_signatures: set[tuple[tuple[int, ...], tuple[str, ...]]] = set()
    for zero_block in relation_evidence.get("max_zero_blocks", []):
        if not isinstance(zero_block, dict):
            continue
        row_indices = zero_block.get("row_indices")
        bit_labels = zero_block.get("bit_labels")
        if not isinstance(row_indices, list | tuple) or not isinstance(
            bit_labels, list | tuple
        ):
            continue
        zero_block_signatures.add(
            (
                tuple(
                    row_index for row_index in row_indices if isinstance(row_index, int)
                ),
                tuple(
                    bit_label for bit_label in bit_labels if isinstance(bit_label, str)
                ),
            )
        )
    return zero_block_signatures


def _empty_relation_anchor() -> dict[str, set[object]]:
    return {"rows": set(), "bits": set(), "zero_blocks": set()}


def _update_relation_anchor(
    anchor: dict[str, set[object]], relation_evidence: dict[str, object]
) -> None:
    anchor["rows"].update(_relation_row_coverage(relation_evidence))
    anchor["bits"].update(_relation_bit_coverage(relation_evidence))
    anchor["zero_blocks"].update(_relation_zero_block_signatures(relation_evidence))


def _relation_adds_prompt_novelty(
    relation_evidence: dict[str, object], anchor: dict[str, set[object]]
) -> bool:
    rows = _relation_row_coverage(relation_evidence)
    bits = _relation_bit_coverage(relation_evidence)
    zero_blocks = _relation_zero_block_signatures(relation_evidence)
    return bool(
        rows - anchor["rows"]
        or bits - anchor["bits"]
        or zero_blocks - anchor["zero_blocks"]
    )


def _relation_has_combine_hint_proxy(
    relation_evidence: dict[str, object], anchor: dict[str, set[object]]
) -> bool:
    rows = _relation_row_coverage(relation_evidence)
    bits = _relation_bit_coverage(relation_evidence)
    overlaps_anchor = bool(rows & anchor["rows"] or bits & anchor["bits"])
    return overlaps_anchor and _relation_adds_prompt_novelty(relation_evidence, anchor)


def _project_relation_evidence_entry_for_prompt(
    relation_evidence: dict[str, object],
) -> dict[str, object]:
    projected = dict(relation_evidence)
    projected.pop("analysis", None)
    return projected


def _project_observation_relation_evidence_for_prompt(
    relation_evidence: object,
) -> list[dict[str, object]]:
    if not isinstance(relation_evidence, list):
        return []
    return [
        _project_relation_evidence_entry_for_prompt(relation)
        for relation in relation_evidence
        if isinstance(relation, dict)
    ]


def _project_candidate_relation_evidence_for_prompt(
    relation_evidence: object,
) -> list[dict[str, object]]:
    if not isinstance(relation_evidence, list):
        return []
    relations = [
        relation for relation in relation_evidence if isinstance(relation, dict)
    ]
    kept_cr_plus_ids: set[str] = set()
    anchor = _empty_relation_anchor()
    cr1_relation = next(
        (
            relation
            for relation in relations
            if isinstance(relation.get("relation_id"), str)
            and relation.get("relation_id") == "CR1"
        ),
        None,
    )
    if cr1_relation is not None:
        _update_relation_anchor(anchor, cr1_relation)
    cr_plus_relations = [
        relation
        for relation in relations
        if isinstance(relation.get("relation_id"), str)
        and relation.get("relation_id") != "CR1"
    ]
    for require_combine_hint in (True, False):
        for relation in cr_plus_relations:
            relation_id = relation.get("relation_id")
            if not isinstance(relation_id, str) or relation_id in kept_cr_plus_ids:
                continue
            adds_novelty = _relation_adds_prompt_novelty(relation, anchor)
            if not adds_novelty:
                continue
            if require_combine_hint and not _relation_has_combine_hint_proxy(
                relation, anchor
            ):
                continue
            kept_cr_plus_ids.add(relation_id)
            _update_relation_anchor(anchor, relation)
            if len(kept_cr_plus_ids) >= _CANDIDATE_RELATION_CAP:
                break
        if len(kept_cr_plus_ids) >= _CANDIDATE_RELATION_CAP:
            break
    return [
        _project_relation_evidence_entry_for_prompt(relation)
        for relation in relations
        if relation.get("relation_id") == "CR1"
        or relation.get("relation_id") in kept_cr_plus_ids
    ]


def project_observation_input_for_prompt(
    observation_input: dict[str, object],
) -> dict[str, object]:
    projected = dict(observation_input)
    projected["pattern_definitions"] = _project_pattern_definitions_for_prompt(
        observation_input.get("pattern_definitions"),
        pattern_type_caps=_OBSERVATION_PATTERN_TYPE_CAPS,
        excluded_pattern_types=_OBSERVATION_PATTERN_TYPES_EXCLUDED_FROM_PROMPT,
    )
    projected["relation_evidence"] = _project_observation_relation_evidence_for_prompt(
        observation_input.get("relation_evidence")
    )
    return projected


def project_candidate_input_for_prompt(
    candidate_input: dict[str, object],
) -> dict[str, object]:
    projected = dict(candidate_input)
    candidates = candidate_input.get("candidates")
    if not isinstance(candidates, list):
        projected["candidates"] = []
        return projected
    projected_candidates: list[dict[str, object]] = []
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        projected_candidate = dict(candidate)
        projected_candidate["pattern_definitions"] = (
            _project_pattern_definitions_for_prompt(
                candidate.get("pattern_definitions"),
                pattern_type_caps=_CANDIDATE_PATTERN_TYPE_CAPS,
                excluded_pattern_types=_CANDIDATE_PATTERN_TYPES_EXCLUDED_FROM_PROMPT,
            )
        )
        projected_candidate["relation_evidence"] = (
            _project_candidate_relation_evidence_for_prompt(
                candidate.get("relation_evidence")
            )
        )
        projected_candidates.append(projected_candidate)
    projected["candidates"] = projected_candidates
    return projected


def _render_rows_from_dto(
    rows: list[dict[str, object]],
    *,
    ordered_columns: list[str],
) -> str:
    example_rows: list[list[str]] = []
    target_row: list[str] | None = None
    for row in rows:
        cells = row.get("cells", {}) if isinstance(row, dict) else {}
        values = [str(cells.get(column, "")) for column in ordered_columns]
        if row.get("row_id") == "Row_target":
            target_row = values
        else:
            example_rows.append(values)
    if target_row is None:
        raise ValueError("row payload must include Row_target")
    return _render_table(ordered_columns, example_rows, target_row)


def _render_pattern_definition_lines(
    pattern_definitions: list[dict[str, object]], *, limit: int = 6
) -> list[str]:
    lines: list[str] = []
    for pattern in pattern_definitions[:limit]:
        pattern_id = pattern.get("pattern_id", "unknown")
        relationship_text = pattern.get("relationship_text") or pattern.get(
            "operation_hint", ""
        )
        bit_mapping = pattern.get("bit_mapping") or pattern.get("target_bits", "")
        matched_examples = pattern.get("matched_examples", [])
        example = "no concrete match example"
        if isinstance(matched_examples, list) and matched_examples:
            first = matched_examples[0]
            if isinstance(first, dict):
                example = (
                    f"{first.get('row_id', 'unknown')}: "
                    f"{first.get('source_value', first.get('source_bits', ''))} -> "
                    f"{first.get('observed_bits', first.get('target_bits', ''))}"
                )
        lines.append(
            f"- Pattern {pattern_id}: {relationship_text} Mapping: {bit_mapping}. Example: {example}."
        )
    return lines


def _render_relation_evidence_lines(
    relation_evidence: list[dict[str, object]], *, limit: int = 6
) -> list[str]:
    lines: list[str] = []
    for relation in relation_evidence[:limit]:
        relation_id = relation.get("relation_id", "unknown")
        relation_key = relation.get("relation_key", "")
        matched_examples = relation.get("matched_examples", [])
        example = "no concrete match example"
        if isinstance(matched_examples, list) and matched_examples:
            first = matched_examples[0]
            if isinstance(first, dict):
                example = (
                    f"{first.get('row_id', 'unknown')}: "
                    f"{first.get('source_value', first.get('left_value', ''))} vs "
                    f"{first.get('target_value', first.get('right_value', ''))} -> "
                    f"{first.get('observed_bits', first.get('relation_value', ''))}"
                )
        lines.append(f"- Relation {relation_id} ({relation_key}): {example}.")
    return lines


def render_observation_packet_from_input(observation_input: dict[str, object]) -> str:
    visible_columns = observation_input.get("visible_columns", [])
    rows = observation_input.get("rows", [])
    pattern_definitions = observation_input.get("pattern_definitions", [])
    relation_evidence = observation_input.get("relation_evidence", [])
    step_id = observation_input.get("step_id", "Step_?")
    ordered_columns = [
        column["column_id"]
        for column in visible_columns
        if isinstance(column, dict) and isinstance(column.get("column_id"), str)
    ]
    sections = [f"#### {step_id}", "#### Current Visible Trace"]
    if isinstance(rows, list) and ordered_columns:
        sections.append(_render_rows_from_dto(rows, ordered_columns=ordered_columns))
    if isinstance(pattern_definitions, list):
        sections.append("#### Step-Shared Pattern Definitions")
        sections.extend(
            _render_pattern_definition_lines(pattern_definitions)
            or ["No strong explicit pattern summaries were detected."]
        )
    if isinstance(relation_evidence, list):
        sections.append("#### Step-Shared Relation Evidence")
        sections.extend(
            _render_relation_evidence_lines(relation_evidence)
            or ["No strong diff relation evidence was detected."]
        )
    return "\n\n".join(sections)


def _observation_evidence_map_from_input(
    observation_input: dict[str, object] | None,
) -> dict[str, dict[str, object]]:
    if not isinstance(observation_input, dict):
        return {}
    evidence: dict[str, dict[str, object]] = {}
    for pattern in observation_input.get("pattern_definitions", []):
        if isinstance(pattern, dict) and isinstance(pattern.get("pattern_id"), str):
            evidence[pattern["pattern_id"]] = pattern
    for relation in observation_input.get("relation_evidence", []):
        if isinstance(relation, dict) and isinstance(relation.get("relation_id"), str):
            evidence[relation["relation_id"]] = relation
    return evidence


def render_candidate_packet_from_input(
    candidate_input: dict[str, object],
    *,
    observation_input: dict[str, object] | None = None,
) -> str:
    sections = [f"#### {candidate_input.get('step_id', 'Step_?')}"]
    observation_output = candidate_input.get("observation_output")
    observation_evidence = _observation_evidence_map_from_input(observation_input)
    for candidate in candidate_input.get("candidates", []):
        if not isinstance(candidate, dict):
            continue
        candidate_id = candidate.get("candidate_id", "unknown")
        label = candidate.get("label", "")
        expression = candidate.get("expression", "")
        source_column_ids = candidate.get("source_column_ids", [])
        rows = candidate.get("rows", [])
        sections.append(f"#### Candidate ID: `{candidate_id}`")
        if label:
            sections.append(f"Label: `{label}`")
        sections.append(f"Expression: `{expression}`")
        definition = get_operator_definition(str(expression))
        if definition:
            sections.append(definition)
        ordered_columns = [
            *[
                column_id
                for column_id in source_column_ids
                if isinstance(column_id, str)
            ],
            "OUT",
            str(expression),
        ]
        sections.append("#### Candidate Rows")
        sections.append(_render_rows_from_dto(rows, ordered_columns=ordered_columns))

        observation_refs = [
            ref for ref in candidate.get("observation_refs", []) if isinstance(ref, str)
        ]
        sections.append(
            "Observation refs: "
            + (", ".join(observation_refs) if observation_refs else "none")
        )
        if observation_refs:
            sections.append("Referenced observation synthesis:")
            sections.extend(
                _render_observation_entry_lines(
                    observation_refs=tuple(observation_refs),
                    observation_output=observation_output
                    if isinstance(observation_output, dict)
                    else None,
                )
            )
            sections.append("Referenced observation evidence:")
            for ref in observation_refs:
                if ref not in observation_evidence:
                    continue
                item = observation_evidence[ref]
                if "relation_id" in item:
                    sections.extend(_render_relation_evidence_lines([item], limit=1))
                else:
                    sections.extend(_render_pattern_definition_lines([item], limit=1))

        sections.append("Candidate-local pattern definitions:")
        sections.extend(
            _render_pattern_definition_lines(
                [
                    pattern
                    for pattern in candidate.get("pattern_definitions", [])
                    if isinstance(pattern, dict)
                ],
                limit=4,
            )
            or ["No candidate-local pattern definitions were supplied."]
        )
        sections.append("Candidate-local relation evidence:")
        sections.extend(
            _render_relation_evidence_lines(
                [
                    relation
                    for relation in candidate.get("relation_evidence", [])
                    if isinstance(relation, dict)
                ],
                limit=4,
            )
            or ["No candidate-local relation evidence was supplied."]
        )
    return "\n\n".join(sections)


def _candidate_input_map(
    candidate_input: dict[str, object] | None,
) -> dict[str, dict[str, object]]:
    if not isinstance(candidate_input, dict):
        return {}
    mapping: dict[str, dict[str, object]] = {}
    for candidate in candidate_input.get("candidates", []):
        if isinstance(candidate, dict) and isinstance(
            candidate.get("candidate_id"), str
        ):
            mapping[candidate["candidate_id"]] = candidate
    return mapping


def _render_candidate_examples(
    examples: list[dict[str, object]],
    *,
    reason_field: str,
) -> list[str]:
    lines: list[str] = []
    for example in examples[:3]:
        if not isinstance(example, dict):
            continue
        lines.append(
            f"- {example.get('row_id', 'unknown')}: candidate={example.get('candidate_value', '')}, "
            f"OUT={example.get('target_value', '')}. {example.get(reason_field, '')}"
        )
    return lines


def render_deduction_packet_from_input(
    deduction_input: dict[str, object],
    *,
    candidate_input: dict[str, object] | None = None,
    observation_input: dict[str, object] | None = None,
) -> str:
    sections = [
        f"#### {deduction_input.get('step_id', 'Step_?')}",
        "#### Candidate Roles",
    ]
    for candidate in deduction_input.get("candidates", []):
        if not isinstance(candidate, dict):
            continue
        sections.append(
            f"- `{candidate.get('candidate_id', 'unknown')}` -> `{candidate.get('expression', '')}` role=`{candidate.get('role', '')}`"
        )

    observation_output = deduction_input.get("observation_output")
    observation_evidence = _observation_evidence_map_from_input(observation_input)
    candidate_input_by_id = _candidate_input_map(candidate_input)
    candidate_output = deduction_input.get("candidate_output")
    if not isinstance(candidate_output, dict):
        return "\n\n".join(sections)
    for evaluation in candidate_output.get("candidates", []):
        if not isinstance(evaluation, dict):
            continue
        candidate_id = evaluation.get("candidate_id", "unknown")
        role = next(
            (
                candidate.get("role")
                for candidate in deduction_input.get("candidates", [])
                if isinstance(candidate, dict)
                and candidate.get("candidate_id") == candidate_id
            ),
            "unknown",
        )
        sections.append(f"#### Candidate Evaluation: `{candidate_id}`")
        sections.append(f"Expression: `{evaluation.get('expression', '')}`")
        sections.append(f"Role: `{role}`")
        sections.append(f"Summary: {evaluation.get('summary', '')}")
        matched_lines = _render_candidate_examples(
            [
                example
                for example in evaluation.get("matched_examples", [])
                if isinstance(example, dict)
            ],
            reason_field="why_it_matches",
        )
        if matched_lines:
            sections.append("Concrete matched examples:")
            sections.extend(matched_lines)
        excluded_lines = _render_candidate_examples(
            [
                example
                for example in evaluation.get("excluded_examples", [])
                if isinstance(example, dict)
            ],
            reason_field="why_it_fails",
        )
        if excluded_lines:
            sections.append("Concrete excluded examples:")
            sections.extend(excluded_lines)

        observation_refs = [
            ref
            for ref in evaluation.get("observation_refs", [])
            if isinstance(ref, str)
        ]
        if observation_refs:
            sections.append("Referenced observation synthesis:")
            sections.extend(
                _render_observation_entry_lines(
                    observation_refs=tuple(observation_refs),
                    observation_output=observation_output
                    if isinstance(observation_output, dict)
                    else None,
                )
            )
            sections.append("Referenced observation evidence:")
            for ref in observation_refs:
                if ref not in observation_evidence:
                    continue
                item = observation_evidence[ref]
                if "relation_id" in item:
                    sections.extend(_render_relation_evidence_lines([item], limit=1))
                else:
                    sections.extend(_render_pattern_definition_lines([item], limit=1))

        source_candidate = candidate_input_by_id.get(str(candidate_id), {})
        candidate_local_items = {
            **{
                pattern["pattern_id"]: pattern
                for pattern in source_candidate.get("pattern_definitions", [])
                if isinstance(pattern, dict)
                and isinstance(pattern.get("pattern_id"), str)
            },
            **{
                relation["relation_id"]: relation
                for relation in source_candidate.get("relation_evidence", [])
                if isinstance(relation, dict)
                and isinstance(relation.get("relation_id"), str)
            },
        }
        candidate_refs = [
            ref for ref in evaluation.get("candidate_refs", []) if isinstance(ref, str)
        ]
        if candidate_refs:
            sections.append("Referenced candidate-local evidence:")
            for ref in candidate_refs:
                item = candidate_local_items.get(ref)
                if item is None:
                    continue
                if "relation_id" in item:
                    sections.extend(_render_relation_evidence_lines([item], limit=1))
                else:
                    sections.extend(_render_pattern_definition_lines([item], limit=1))
    return "\n\n".join(sections)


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


def _observation_entry_map(
    observation_output: dict | None,
) -> dict[str, dict[str, object]]:
    if not isinstance(observation_output, dict):
        return {}
    observations = observation_output.get("observations")
    if not isinstance(observations, dict):
        return {}

    entries: dict[str, dict[str, object]] = {}
    for claim in observations.get("pattern_claims", []):
        if isinstance(claim, dict) and isinstance(claim.get("claim_id"), str):
            entries[claim["claim_id"]] = claim
    for hypothesis in observations.get("operation_hypotheses", []):
        if isinstance(hypothesis, dict) and isinstance(
            hypothesis.get("hypothesis_id"), str
        ):
            entries[hypothesis["hypothesis_id"]] = hypothesis
    return entries


def _observation_evidence_map(
    bundle: ObservationEvidenceBundle | None,
) -> dict[str, object]:
    if bundle is None:
        return {}
    evidence: dict[str, object] = {}
    evidence.update(
        {pattern.pattern_id: pattern for pattern in bundle.pattern_definitions}
    )
    evidence.update(
        {relation.relation_id: relation for relation in bundle.relation_evidence}
    )
    return evidence


def _render_observation_entry_lines(
    *,
    observation_refs: tuple[str, ...],
    observation_output: dict | None,
) -> list[str]:
    if not observation_refs:
        return []
    entries = _observation_entry_map(observation_output)
    lines: list[str] = []
    for ref in observation_refs:
        if ref.startswith(("P", "R")):
            continue
        entry = entries.get(ref)
        if entry is None:
            raise ValueError(f"missing referenced observation entry: {ref}")
        if "claim_id" in entry:
            lines.append(f"- Observation claim {ref}: {entry['summary']}")
        else:
            summary = entry.get("summary") or entry.get(
                "transformation_description", ""
            )
            lines.append(f"- Observation hypothesis {ref}: {summary}")
    return lines


def _render_observation_evidence_lines(
    *,
    observation_refs: tuple[str, ...],
    observation_output: dict | None,
    observation_evidence_bundle: ObservationEvidenceBundle | None,
) -> list[str]:
    if not observation_refs:
        return []
    entries = _observation_entry_map(observation_output)
    evidence = _observation_evidence_map(observation_evidence_bundle)
    evidence_refs: list[str] = []
    for ref in observation_refs:
        if ref.startswith(("P", "R")):
            if ref not in evidence_refs:
                evidence_refs.append(ref)
            continue
        entry = entries.get(ref)
        if entry is None:
            raise ValueError(f"missing referenced observation entry: {ref}")
        for evidence_ref in entry.get("evidence_refs", []):
            if (
                isinstance(evidence_ref, str)
                and evidence_ref.startswith(("P", "R"))
                and evidence_ref not in evidence_refs
            ):
                evidence_refs.append(evidence_ref)

    lines: list[str] = []
    for evidence_ref in evidence_refs:
        item = evidence.get(evidence_ref)
        if item is None:
            raise ValueError(f"missing referenced observation evidence: {evidence_ref}")
        if hasattr(item, "relationship_text"):
            lines.append(f"- Evidence {evidence_ref}: {item.relationship_text}")
        else:
            lines.append(
                f"- Evidence {evidence_ref}: {format_exact_near_row_summaries(item.analysis)}"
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
    materialized_columns: list[VisibleColumnRecord],
    example_count: int,
) -> str:
    step_identity = build_step_identity(step_number)
    snapshot = build_trace_snapshot(
        step_identity,
        in_values=in_values,
        out_values=out_values,
        materialized_columns=materialized_columns,
        example_count=example_count,
    )
    record = ObservationRecord(
        step=build_step_identity(step_number),
        evidence_bundle=build_observation_evidence_bundle(snapshot),
    )
    return render_observation_packet_from_record(record)


def render_candidate_packet_from_records(
    *,
    step_token: str,
    shown_candidates: list[CandidateRecord],
    in_values: list[str],
    out_values: list[str],
    materialized_columns: list["VisibleColumnRecord"],
    example_count: int,
    observation_output: dict | None = None,
    observation_evidence_bundle: ObservationEvidenceBundle | None = None,
) -> str:
    sections = [_render_packet_heading(step_token)]
    for candidate in shown_candidates:
        sections.append(f"#### Candidate ID: `{candidate.candidate_id}`")
        sections.append(f"Label: `{candidate.label}`")
        sections.append(f"Expression: `{candidate.expression}`")
        definition = get_operator_definitions_by_keys(candidate.definition_keys)
        if definition:
            sections.append(definition)
        # Include candidate expression and any specific source columns if mapped
        source_cols = candidate.source_labels if candidate.source_labels else ()

        headers = ["IN"]
        for src in source_cols:
            if src != "IN":
                headers.append(src)
        headers.append(candidate.expression)

        # We need to extract values for each source column
        # To do this safely, we will build rows dynamically
        # We assume materialized_columns can provide the data for source_cols
        # Actually renderer doesn't have previous_steps easily mapped by source_cols directly here
        # Let's just keep IN and expression for now, but include source_labels explicitly if we can.
        # Wait, materialized_columns is available, we can find source columns.

        source_col_data = []
        for src in source_cols:
            if src == "IN":
                source_col_data.append(in_values)
            else:
                col_found = False
                for mc in materialized_columns:
                    if mc.column_id == src:
                        source_col_data.append(mc.rows)
                        col_found = True
                        break
                if not col_found:
                    # Fallback if somehow not found
                    source_col_data.append(["?" for _ in in_values])

        rows = []
        for row_index in range(example_count):
            row_vals = [in_values[row_index]]
            for src_data in source_col_data:
                if headers[len(row_vals)] != "IN":  # Skip if we already added IN
                    row_vals.append(src_data[row_index])
            row_vals.append(candidate.rows[row_index])
            rows.append(row_vals)

        target_row_vals = [in_values[example_count]]
        for src_data in source_col_data:
            if headers[len(target_row_vals)] != "IN":
                target_row_vals.append(src_data[example_count])
        target_row_vals.append(candidate.rows[example_count])

        sections.append(_render_table(headers, rows, target_row_vals))

        evidence_bundle = candidate.evidence_bundle
        if isinstance(evidence_bundle, CandidateEvidenceBundle):
            observation_refs = ", ".join(evidence_bundle.observation_refs) or "none"
            sections.append(f"Observation refs: {observation_refs}")
            if evidence_bundle.observation_refs:
                sections.append("Referenced observation synthesis:")
                sections.extend(
                    _render_observation_entry_lines(
                        observation_refs=evidence_bundle.observation_refs,
                        observation_output=observation_output,
                    )
                )
                sections.append("Referenced observation evidence:")
                sections.extend(
                    _render_observation_evidence_lines(
                        observation_refs=evidence_bundle.observation_refs,
                        observation_output=observation_output,
                        observation_evidence_bundle=observation_evidence_bundle,
                    )
                )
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
    materialized_columns: list["VisibleColumnRecord"],
    example_count: int,
) -> str:
    return render_candidate_packet_from_records(
        step_token=build_step_identity(step_number).token,
        shown_candidates=[
            build_candidate_record(
                candidate,
                candidate_id=f"Step_{step_number}_Cand_{i + 1}",
                evidence_bundle=build_candidate_evidence_bundle(
                    candidate_label=candidate.label,
                    candidate_expression=candidate.expression,
                    candidate_values=candidate.rows,
                    in_values=in_values,
                    out_values=out_values,
                    materialized_columns=materialized_columns,
                    example_count=example_count,
                ),
            )
            for i, candidate in enumerate(shown_candidates)
        ],
        in_values=in_values,
        out_values=out_values,
        materialized_columns=materialized_columns,
        example_count=example_count,
    )
