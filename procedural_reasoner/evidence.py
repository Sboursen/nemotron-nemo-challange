"""Structured visible evidence shared across prompt and CoT renderers."""

from __future__ import annotations

from dataclasses import dataclass

from .candidates import DiffColumnAnalysis, ZeroDiffBlock, analyze_diff_column
from .pattern_engine import extract_patterns, select_patterns
from .step_state import StepIdentity, VisibleColumnRecord


def _xor_bits(a: str, b: str) -> str:
    if len(a) != 8 or len(b) != 8:
        return "?"
    return "".join("0" if a[i] == b[i] else "1" for i in range(8))


def _bit_label(index: int) -> str:
    return f"b{7 - index}"


def _slice_label(start: int, end: int) -> str:
    return (
        _bit_label(start) if start == end else f"{_bit_label(start)}..{_bit_label(end)}"
    )


def _format_pattern_bits(start: int | None, width: int | None) -> str:
    if start is None or width is None:
        return "all bits"
    return _slice_label(start, start + width - 1)


@dataclass(frozen=True)
class RowDiffPattern:
    kind: str
    row_indices: tuple[int, ...]


@dataclass(frozen=True)
class VisibleColumn:
    key: str
    display_name: str
    values: tuple[str, ...]
    kind: str


@dataclass(frozen=True)
class DiffColumn:
    key: str
    display_name: str
    source_column_id: str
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


@dataclass(frozen=True)
class EvidenceExample:
    row_id: str
    source_value: str
    target_value: str
    observed_bits: str


@dataclass(frozen=True)
class PatternDefinition:
    pattern_id: str
    pattern_type: str
    short_pattern_name: str
    source_column: str
    target_column: str
    source_bits: str
    target_bits: str
    transform_kind: str
    relationship_text: str
    bit_mapping: str
    operation_hint: str
    supported_rows: tuple[int, ...]
    excluded_rows: tuple[int, ...]
    matched_examples: tuple[EvidenceExample, ...]
    excluded_examples: tuple[EvidenceExample, ...]


@dataclass(frozen=True)
class RelationEvidence:
    relation_id: str
    relation_key: str
    source_column: str
    target_column: str
    comparison: str
    exact_rows: tuple[int, ...]
    near_rows_1: tuple[int, ...]
    near_rows_2: tuple[int, ...]
    max_zero_blocks: tuple[ZeroDiffBlock, ...]
    matched_examples: tuple[EvidenceExample, ...]
    excluded_examples: tuple[EvidenceExample, ...]
    analysis: DiffColumnAnalysis


@dataclass(frozen=True)
class ObservationEvidenceBundle:
    trace_snapshot: TraceSnapshot
    pattern_definitions: tuple[PatternDefinition, ...]
    relation_evidence: tuple[RelationEvidence, ...]


@dataclass(frozen=True)
class CandidateEvidenceBundle:
    candidate_label: str
    candidate_expression: str
    pattern_definitions: tuple[PatternDefinition, ...]
    relation_evidence: tuple[RelationEvidence, ...]
    observation_refs: tuple[str, ...] = ()


def build_trace_snapshot(
    step: StepIdentity,
    *,
    in_values: list[str],
    out_values: list[str],
    materialized_columns: list[VisibleColumnRecord],
    example_count: int,
) -> TraceSnapshot:
    visible_columns = [
        VisibleColumn(
            key="IN", display_name="IN", values=tuple(in_values), kind="input"
        ),
        VisibleColumn(
            key="OUT", display_name="OUT", values=tuple(out_values), kind="output"
        ),
    ]
    visible_columns.extend(
        VisibleColumn(
            key=col.column_id,
            display_name=col.column_id,
            values=col.rows,
            kind="derived",
        )
        for col in materialized_columns
    )

    diff_columns: list[DiffColumn] = []
    for col in materialized_columns:
        diff_values = tuple(
            _xor_bits(
                col.rows[row_index] if row_index < len(col.rows) else "?",
                out_values[row_index] if row_index < len(out_values) else "?",
            )
            for row_index in range(len(out_values))
        )
        analysis = analyze_diff_column(list(diff_values[:example_count]))
        diff_key = f"Diff_{col.column_id}_X_OUT"
        diff_columns.append(
            DiffColumn(
                key=diff_key,
                display_name=diff_key,
                source_column_id=col.column_id,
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


def _visible_column_map(snapshot: TraceSnapshot) -> dict[str, tuple[str, ...]]:
    return {column.key: column.values for column in snapshot.visible_columns}


def _pattern_example(
    *,
    source_column: str,
    target_column: str,
    source_value: str,
    target_value: str,
    source_start: int | None,
    target_start: int | None,
    width: int | None,
    row_index: int,
    example_count: int,
) -> EvidenceExample:
    if source_start is None or width is None:
        source_bits = source_value
    else:
        source_bits = source_value[source_start : source_start + width]
    if target_start is None or width is None:
        target_bits = target_value
    else:
        target_bits = target_value[target_start : target_start + width]
    del source_column, target_column
    row_id = f"Row_{row_index}" if row_index < example_count else "Row_target"
    return EvidenceExample(
        row_id=row_id,
        source_value=source_value,
        target_value=target_value,
        observed_bits=f"{source_bits} -> {target_bits}",
    )


def _pattern_definition(
    *,
    pattern_id: str,
    pattern,
    columns: dict[str, tuple[str, ...]],
) -> PatternDefinition:
    return PatternDefinition(
        pattern_id=pattern_id,
        pattern_type=pattern.pattern_type,
        short_pattern_name=pattern.short_pattern_name,
        source_column=pattern.source_column,
        target_column=pattern.target_column,
        source_bits=_format_pattern_bits(pattern.source_start, pattern.width),
        target_bits=_format_pattern_bits(pattern.target_start, pattern.width),
        transform_kind=pattern.transform_kind,
        relationship_text=pattern.relationship_text,
        bit_mapping=pattern.bit_mapping,
        operation_hint=pattern.operation_hint,
        supported_rows=pattern.support_rows,
        excluded_rows=pattern.exception_rows,
        matched_examples=tuple(
            _pattern_example(
                source_column=pattern.source_column,
                target_column=pattern.target_column,
                source_value=columns[pattern.source_column][row_index],
                target_value=columns[pattern.target_column][row_index],
                source_start=pattern.source_start,
                target_start=pattern.target_start,
                width=pattern.width,
                row_index=row_index,
                example_count=len(columns["OUT"]) - 1,
            )
            for row_index in pattern.support_rows
        ),
        excluded_examples=tuple(
            _pattern_example(
                source_column=pattern.source_column,
                target_column=pattern.target_column,
                source_value=columns[pattern.source_column][row_index],
                target_value=columns[pattern.target_column][row_index],
                source_start=pattern.source_start,
                target_start=pattern.target_start,
                width=pattern.width,
                row_index=row_index,
                example_count=len(columns["OUT"]) - 1,
            )
            for row_index in pattern.exception_rows
        ),
    )


def render_pattern_definition_summaries(
    pattern_definitions: tuple[PatternDefinition, ...], *, limit: int = 6
) -> list[str]:
    rendered: list[str] = []
    for pattern in pattern_definitions[:limit]:
        support_rows = ", ".join(f"Row_{row}" for row in pattern.supported_rows)
        exception_rows = (
            ", ".join(f"Row_{row}" for row in pattern.excluded_rows)
            if pattern.excluded_rows
            else "none"
        )
        example = (
            "{row}: {source} maps to {observed} in {target}".format(
                row=pattern.matched_examples[0].row_id,
                source=pattern.matched_examples[0].source_value,
                observed=pattern.matched_examples[0].observed_bits,
                target=pattern.matched_examples[0].target_value,
            )
            if pattern.matched_examples
            else "no concrete match example"
        )
        rendered.append(
            "Pattern {pattern_id}: {name}. {text} Mapping: {mapping}. Support rows: {support}. "
            "Exception rows: {exceptions}. Example: {example}.".format(
                pattern_id=pattern.pattern_id,
                name=pattern.short_pattern_name,
                text=pattern.relationship_text,
                mapping=pattern.bit_mapping,
                support=support_rows,
                exceptions=exception_rows,
                example=example,
            )
        )
    return rendered


def _relation_examples(
    *,
    source_values: tuple[str, ...],
    target_values: tuple[str, ...],
    diff_values: tuple[str, ...],
    analysis: DiffColumnAnalysis,
) -> tuple[tuple[EvidenceExample, ...], tuple[EvidenceExample, ...]]:
    matched_rows = (
        *analysis.exact_row_indices,
        *analysis.near_row_indices_1,
        *analysis.near_row_indices_2,
    )
    matched_examples = tuple(
        EvidenceExample(
            row_id=f"Row_{row_index}"
            if row_index < analysis.example_count
            else "Row_target",
            source_value=source_values[row_index],
            target_value=target_values[row_index],
            observed_bits=diff_values[row_index],
        )
        for row_index in matched_rows
    )
    excluded_examples = tuple(
        EvidenceExample(
            row_id=f"Row_{row_index}"
            if row_index < analysis.example_count
            else "Row_target",
            source_value=source_values[row_index],
            target_value=target_values[row_index],
            observed_bits=diff_values[row_index],
        )
        for row_index in range(analysis.example_count)
        if row_index not in matched_rows
    )
    return matched_examples, excluded_examples


def _build_relation_evidence(
    *,
    relation_id: str,
    relation_key: str,
    source_column: str,
    source_values: tuple[str, ...],
    target_column: str,
    target_values: tuple[str, ...],
    example_count: int,
    analysis: DiffColumnAnalysis | None = None,
    diff_values: tuple[str, ...] | None = None,
) -> RelationEvidence:
    if diff_values is None:
        diff_values = tuple(
            _xor_bits(source_values[row_index], target_values[row_index])
            for row_index in range(len(target_values))
        )
    if analysis is None:
        analysis = analyze_diff_column(list(diff_values[:example_count]))
    matched_examples, excluded_examples = _relation_examples(
        source_values=source_values,
        target_values=target_values,
        diff_values=diff_values,
        analysis=analysis,
    )
    return RelationEvidence(
        relation_id=relation_id,
        relation_key=relation_key,
        source_column=source_column,
        target_column=target_column,
        comparison="xor_zero_match",
        exact_rows=analysis.exact_row_indices,
        near_rows_1=analysis.near_row_indices_1,
        near_rows_2=analysis.near_row_indices_2,
        max_zero_blocks=analysis.maximal_zero_diff_blocks,
        matched_examples=matched_examples,
        excluded_examples=excluded_examples,
        analysis=analysis,
    )


def build_observation_evidence_bundle(
    snapshot: TraceSnapshot,
) -> ObservationEvidenceBundle:
    visible_columns = _visible_column_map(snapshot)
    patterns = select_patterns(
        extract_patterns(
            {name: list(values) for name, values in visible_columns.items()},
            example_count=snapshot.example_count,
        ),
        target_column="OUT",
    )
    pattern_definitions = tuple(
        _pattern_definition(
            pattern_id=f"P{index}",
            pattern=pattern,
            columns=visible_columns,
        )
        for index, pattern in enumerate(patterns, start=1)
    )
    relation_evidence = tuple(
        _build_relation_evidence(
            relation_id=f"R{index}",
            relation_key=diff_column.key,
            source_column=diff_column.source_column_id,
            source_values=visible_columns[diff_column.source_column_id],
            target_column="OUT",
            target_values=visible_columns["OUT"],
            example_count=snapshot.example_count,
            analysis=diff_column.analysis,
            diff_values=diff_column.values,
        )
        for index, diff_column in enumerate(snapshot.diff_columns, start=1)
    )
    return ObservationEvidenceBundle(
        trace_snapshot=snapshot,
        pattern_definitions=pattern_definitions,
        relation_evidence=relation_evidence,
    )


def _sort_ref_key(ref: str) -> tuple[str, int | str]:
    prefix = ref[:1]
    suffix = ref[1:]
    return prefix, int(suffix) if suffix.isdigit() else suffix


def _collect_observation_refs(
    *,
    pattern_definitions: tuple[PatternDefinition, ...],
    relation_evidence: tuple[RelationEvidence, ...],
    observation_bundle: ObservationEvidenceBundle | None,
) -> tuple[str, ...]:
    if observation_bundle is None:
        return ()

    refs: set[str] = set()
    for candidate_pattern in pattern_definitions:
        candidate_rows = set(candidate_pattern.supported_rows)
        if not candidate_rows:
            continue
        for observation_pattern in observation_bundle.pattern_definitions:
            if candidate_pattern.target_column != observation_pattern.target_column:
                continue
            if candidate_rows & set(observation_pattern.supported_rows):
                refs.add(observation_pattern.pattern_id)

    for candidate_relation in relation_evidence:
        candidate_rows = (
            set(candidate_relation.exact_rows)
            | set(candidate_relation.near_rows_1)
            | set(candidate_relation.near_rows_2)
        )
        if not candidate_rows:
            continue
        for observation_relation in observation_bundle.relation_evidence:
            observation_rows = (
                set(observation_relation.exact_rows)
                | set(observation_relation.near_rows_1)
                | set(observation_relation.near_rows_2)
            )
            if candidate_rows & observation_rows:
                refs.add(observation_relation.relation_id)

    return tuple(sorted(refs, key=_sort_ref_key))


def build_candidate_evidence_bundle(
    *,
    candidate_label: str,
    candidate_expression: str,
    candidate_values: list[str],
    in_values: list[str],
    out_values: list[str],
    materialized_columns: list[VisibleColumnRecord],
    example_count: int,
    observation_bundle: ObservationEvidenceBundle | None = None,
) -> CandidateEvidenceBundle:
    candidate_columns = {
        "IN": tuple(in_values),
        "OUT": tuple(out_values),
        candidate_expression: tuple(candidate_values),
        **{col.column_id: col.rows for col in materialized_columns},
    }
    all_patterns = extract_patterns(
        {name: list(values) for name, values in candidate_columns.items()},
        example_count=example_count,
    )
    patterns = select_patterns(
        all_patterns,
        required_columns={candidate_expression},
        target_column="OUT",
    )
    if not patterns:
        patterns = select_patterns(
            all_patterns,
            required_columns={candidate_expression},
        )
    pattern_definitions = tuple(
        _pattern_definition(
            pattern_id=f"CP{index}",
            pattern=pattern,
            columns=candidate_columns,
        )
        for index, pattern in enumerate(patterns, start=1)
    )

    relation_evidence = [
        _build_relation_evidence(
            relation_id="CR1",
            relation_key=f"Diff_{candidate_label}_OUT",
            source_column=candidate_expression,
            source_values=tuple(candidate_values),
            target_column="OUT",
            target_values=tuple(out_values),
            example_count=example_count,
        )
    ]
    for index, col in enumerate(
        sorted(materialized_columns, key=lambda c: c.creation_index), start=2
    ):
        relation_evidence.append(
            _build_relation_evidence(
                relation_id=f"CR{index}",
                relation_key=f"Diff_{candidate_label}_{col.column_id}",
                source_column=candidate_expression,
                source_values=tuple(candidate_values),
                target_column=col.column_id,
                target_values=col.rows,
                example_count=example_count,
            )
        )

    relation_evidence_tuple = tuple(relation_evidence)
    return CandidateEvidenceBundle(
        candidate_label=candidate_label,
        candidate_expression=candidate_expression,
        pattern_definitions=pattern_definitions,
        relation_evidence=relation_evidence_tuple,
        observation_refs=_collect_observation_refs(
            pattern_definitions=pattern_definitions,
            relation_evidence=relation_evidence_tuple,
            observation_bundle=observation_bundle,
        ),
    )
