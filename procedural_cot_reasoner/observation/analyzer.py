"""Observation analysis entry point."""

from __future__ import annotations

from dataclasses import replace

from ..contracts import ids
from ..contracts.schemas import DetectorRecord, PatternClaim, RelationRecord
from ..core.bit_labels import bit_range_label
from ..core.step_rules import StepIdentity, parse_step_id
from .analysis import ObservationAnalysis
from .claim_builder import build_step2_claims
from .detectors import run_detectors
from .example_selection import build_observation_examples
from .slice_patterns import detect_step1_slice_patterns
from .unary_grouping import (
    UnaryEvidence,
    build_unary_claims_and_hypotheses,
    classify_unary_evidence,
    group_unary_evidence,
)


def analyze_observation(
    *,
    step_id: str,
    columns: dict[str, list[str]],
    example_count: int,
    pattern_records: list[dict] | None = None,
) -> ObservationAnalysis:
    step = parse_step_id(step_id)
    if step.is_unary:
        return _analyze_step1(step, columns, example_count, pattern_records or [])
    return _analyze_step2plus(step, columns, example_count)


def _attach_observation_examples(claims, hypotheses, columns):
    updated_claims = []
    for claim in claims:
        matched, excluded = build_observation_examples(
            source_column_ids=claim.source_column_ids,
            target_column_id=claim.target_column_id,
            supported_rows=claim.supported_rows,
            excluded_rows=claim.excluded_rows,
            columns=columns,
            note=claim.claim_summary,
        )
        updated_claims.append(
            PatternClaim(
                claim_id=claim.claim_id,
                claim_kind=claim.claim_kind,
                evidence_refs=claim.evidence_refs,
                source_column_ids=claim.source_column_ids,
                target_column_id=claim.target_column_id,
                supported_rows=claim.supported_rows,
                excluded_rows=claim.excluded_rows,
                matched_examples=matched,
                excluded_examples=excluded,
                claim_summary=claim.claim_summary,
                search_hint=claim.search_hint,
            )
        )
    claim_source_columns = {
        claim.claim_id: claim.source_column_ids for claim in updated_claims
    }
    updated_hypotheses = []
    for hypothesis in hypotheses:
        matched, excluded = build_observation_examples(
            source_column_ids=claim_source_columns.get(
                hypothesis.anchor_claim_id, ["IN"]
            ),
            target_column_id="OUT",
            supported_rows=hypothesis.supported_rows,
            excluded_rows=hypothesis.excluded_rows,
            columns=columns,
            note=hypothesis.transformation_note,
        )
        updated_hypotheses.append(
            hypothesis.__class__(
                hypothesis_id=hypothesis.hypothesis_id,
                anchor_claim_id=hypothesis.anchor_claim_id,
                name=hypothesis.name,
                primary_family=hypothesis.primary_family,
                qualifiers=hypothesis.qualifiers,
                parameter_hint=hypothesis.parameter_hint,
                evidence_refs=hypothesis.evidence_refs,
                supported_rows=hypothesis.supported_rows,
                excluded_rows=hypothesis.excluded_rows,
                matched_examples=matched,
                excluded_examples=excluded,
                transformation_note=hypothesis.transformation_note,
                search_hint=hypothesis.search_hint,
            )
        )
    return updated_claims, updated_hypotheses


def _analyze_step1(
    step: StepIdentity,
    columns: dict[str, list[str]],
    example_count: int,
    raw_patterns: list[dict],
) -> ObservationAnalysis:
    unary_records: list[UnaryEvidence] = []
    detector_records: list[DetectorRecord] = []
    if not raw_patterns:
        detector_records, unary_records = detect_step1_slice_patterns(
            columns=columns,
            example_count=example_count,
        )
    for index, pattern in enumerate(raw_patterns):
        pattern_id = f"P{index + 1}"
        operation_hint = pattern.get("operation_hint", "")
        transform_kind = pattern.get("transform_kind", "")
        movement, offset, polarity = classify_unary_evidence(
            operation_hint=operation_hint,
            transform_kind=transform_kind,
        )
        source_column = pattern.get("source_column", "IN")
        target_column = pattern.get("target_column", "OUT")
        supported_rows = [f"Row_{row}" for row in pattern.get("supported_rows", ())]
        excluded_rows = [f"Row_{row}" for row in pattern.get("excluded_rows", ())]
        matched_examples, excluded_examples = build_observation_examples(
            source_column_ids=[source_column],
            target_column_id=target_column,
            supported_rows=supported_rows,
            excluded_rows=excluded_rows,
            columns=columns,
            note=pattern.get("operation_hint", "unary detector evidence"),
        )
        detector_records.append(
            DetectorRecord(
                pattern_id=pattern_id,
                pattern_type=_raw_step1_pattern_type(pattern, movement, polarity),
                source_column_ids=[source_column],
                target_column_id=target_column,
                supported_rows=supported_rows,
                excluded_rows=excluded_rows,
                matched_examples=matched_examples,
                excluded_examples=excluded_examples,
                relationship_text=pattern.get(
                    "operation_hint", "unary detector evidence"
                ),
                mechanism_hint=pattern.get("operation_hint", "unary detector evidence"),
                source_range=_raw_range_payload(
                    pattern.get("source_start"), pattern.get("width")
                ),
                target_range=_raw_range_payload(
                    pattern.get("target_start"), pattern.get("width")
                ),
            )
        )
        unary_records.append(
            UnaryEvidence(
                pattern_id=pattern_id,
                source_column=source_column,
                target_column=target_column,
                transform_kind=pattern.get("transform_kind", "same"),
                operation_hint=pattern.get("operation_hint", ""),
                source_start=pattern.get("source_start"),
                target_start=pattern.get("target_start"),
                width=pattern.get("width"),
                supported_rows=tuple(pattern.get("supported_rows", ())),
                excluded_rows=tuple(pattern.get("excluded_rows", ())),
                movement_family=movement,
                offset=offset,
                polarity=polarity,
                constant_value=pattern.get("constant_value")
                or _constant_value_from_hint(operation_hint),
            )
        )
    groups = group_unary_evidence(unary_records)
    claims, hypotheses, seed_templates = build_unary_claims_and_hypotheses(
        groups,
        example_count=example_count,
    )
    claims, hypotheses = _attach_observation_examples(claims, hypotheses, columns)
    return ObservationAnalysis(
        step_id=step.step_id,
        step_kind="unary",
        detector_records=detector_records,
        relation_records=[],
        pattern_claims=claims,
        operation_hypotheses=hypotheses,
        proposed_seeds=seed_templates,
    )


def _raw_step1_pattern_type(
    pattern: dict,
    movement: str,
    polarity: str,
) -> str:
    if movement == "constant":
        return "constant_region"
    if polarity == "negated":
        return "inverted_shifted_slice_equality"
    if pattern.get("source_start") == pattern.get("target_start"):
        return "same_slice_equality"
    if movement == "no_movement" and pattern.get("source_start") is None:
        return "same_slice_equality"
    return "shifted_slice_equality"


def _constant_value_from_hint(operation_hint: str) -> str | None:
    prefix = "constant-"
    normalized = operation_hint.strip().lower()
    if not normalized.startswith(prefix):
        return None
    value = normalized.removeprefix(prefix).split()[0]
    return value if value and set(value) in ({"0"}, {"1"}) else None


def _raw_range_payload(start: object, width: object) -> dict[str, object] | None:
    if not isinstance(start, int) or not isinstance(width, int) or width <= 0:
        return None
    return {
        "start_index": start,
        "width": width,
        "end_index_exclusive": start + width,
        "machine_indices": list(range(start, start + width)),
        "machine_slice": f"value[{start}:{start + width}]",
        "bit_labels": bit_range_label(start, width),
    }


def _build_relation_records(detector_records, columns) -> list[RelationRecord]:
    relations: list[RelationRecord] = []
    grouped: dict[tuple[tuple[str, ...], str], list] = {}
    for detector in detector_records:
        key = (tuple(sorted(detector.source_column_ids)), detector.target_column_id)
        grouped.setdefault(key, []).append(detector)
    relation_counter = 1
    for (source_column_ids, target_column_id), records in grouped.items():
        if len(records) < 2:
            continue
        supported_rows = sorted(
            {row_id for record in records for row_id in record.supported_rows}
        )
        excluded_rows = sorted(
            {row_id for record in records for row_id in record.excluded_rows}
            - set(supported_rows)
        )
        matched, excluded = build_observation_examples(
            source_column_ids=list(source_column_ids),
            target_column_id=target_column_id,
            supported_rows=supported_rows,
            excluded_rows=excluded_rows,
            columns=columns,
            note="combined detector sharpening",
        )
        relations.append(
            RelationRecord(
                relation_id=ids.make_relation_id(relation_counter),
                relation_type="mechanism_sharpening",
                source_column_ids=list(source_column_ids),
                target_column_id=target_column_id,
                supported_rows=supported_rows,
                excluded_rows=excluded_rows,
                matched_examples=matched,
                excluded_examples=excluded,
                relation_text="multiple detector families support the same grouped mechanism",
                anchor_pattern_ids=sorted(
                    [record.pattern_id for record in records], key=ids.sort_ref_key
                ),
                sharpening_note="grouped detector evidence sharpens the visible mechanism story",
            )
        )
        relation_counter += 1
    return relations


def _composition_source_columns(columns: dict[str, list[str]]) -> list[str]:
    """Return public materialized columns eligible for Step-2+ detectors."""

    def sort_key(column_id: str) -> tuple[int, str]:
        suffix = column_id.removeprefix("Col_")
        return (int(suffix), column_id) if suffix.isdigit() else (10**9, column_id)

    return sorted(
        [
            column_id
            for column_id in columns
            if column_id.startswith("Col_") and column_id.removeprefix("Col_").isdigit()
        ],
        key=sort_key,
    )


def _attach_detector_examples(
    detector_records: list[DetectorRecord], columns: dict[str, list[str]]
) -> list[DetectorRecord]:
    updated: list[DetectorRecord] = []
    for detector in detector_records:
        matched, excluded = build_observation_examples(
            source_column_ids=detector.source_column_ids,
            target_column_id=detector.target_column_id,
            supported_rows=detector.supported_rows,
            excluded_rows=detector.excluded_rows,
            columns=columns,
            note=detector.relationship_text,
        )
        updated.append(
            replace(
                detector,
                matched_examples=matched,
                excluded_examples=excluded,
            )
        )
    return updated


def _analyze_step2plus(
    step: StepIdentity,
    columns: dict[str, list[str]],
    example_count: int,
) -> ObservationAnalysis:
    source_cols = _composition_source_columns(columns)
    detector_records = run_detectors(
        columns=columns,
        target_column="OUT",
        source_column_ids=source_cols,
        example_count=example_count,
    )
    detector_records = _attach_detector_examples(detector_records, columns)
    relation_records = _build_relation_records(detector_records, columns)
    claims, hypotheses, seed_templates = build_step2_claims(
        detector_records,
        relation_records=relation_records,
    )
    claims, hypotheses = _attach_observation_examples(claims, hypotheses, columns)
    return ObservationAnalysis(
        step_id=step.step_id,
        step_kind="composition",
        detector_records=detector_records,
        relation_records=relation_records,
        pattern_claims=claims,
        operation_hypotheses=hypotheses,
        proposed_seeds=seed_templates,
    )
