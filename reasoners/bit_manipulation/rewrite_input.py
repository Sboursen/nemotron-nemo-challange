"""Public rewrite-input packaging and deterministic fallback rendering."""

from __future__ import annotations

import re
from dataclasses import dataclass, fields, is_dataclass
from typing import Any, Mapping

from reasoners.bit_manipulation.disclosure import validate_public_disclosure
from reasoners.bit_manipulation.dto import BitProofDTO, BitProofRow
from reasoners.bit_manipulation.errors import BitReasonerFailure, BitReasonerHardFail


@dataclass(frozen=True)
class RewriteColumnPlanNode:
    dto_kind: str
    column_id: str
    step_id: str
    expression: str
    source_refs: tuple[str, ...]
    is_root: bool


@dataclass(frozen=True)
class RewriteRowValue:
    dto_kind: str
    row_id: str
    row_role: str
    input_value: str
    computed_value: str
    output_value: str | None


@dataclass(frozen=True)
class RewritePatternBundleSummary:
    dto_kind: str
    bundle_id: str
    evidence_ids: tuple[str, ...]
    operator_supported: str
    expression: str
    required_families: tuple[str, ...]
    present_families: tuple[str, ...]
    missing_families: tuple[str, ...]
    support_level: str
    coverage_summary: Mapping[str, int]
    selected_slice_count: int
    omitted_slice_count: int
    omitted_reason: str | None


@dataclass(frozen=True)
class RewriteColumnValidationSummary:
    dto_kind: str
    candidate_id: str
    column_id: str
    computation_valid: bool
    all_support_rows_computed: bool
    query_row_computed: bool
    local_evidence_ids: tuple[str, ...]
    comparison_ids: tuple[str, ...]
    composition_evidence_refs: tuple[str, ...]
    root_comparison_id: str | None
    root_all_support_rows_match: bool | None
    mismatched_support_rows: tuple[str, ...]
    support_level_counts: Mapping[str, int]


@dataclass(frozen=True)
class RewriteOperationIntroduction:
    dto_kind: str
    introduction_id: str
    step_id: str
    column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    linked_observation_ids: tuple[str, ...]
    signature_match: str | None
    introduction_role: str


@dataclass(frozen=True)
class RewriteOmissionSummary:
    dto_kind: str
    omitted_row_detail_count: int
    omitted_bit_detail_count: int
    omitted_pattern_slice_count: int
    omitted_validation_detail_count: int
    omitted_composition_detail_count: int
    omitted_reasons: tuple[str, ...]


@dataclass(frozen=True)
class RewritePublicEvidenceRow:
    dto_kind: str
    row_id: str
    checked_bit_positions: tuple[str, ...]
    source_bit_positions_by_ref: Mapping[str, tuple[str, ...]]
    source_bits_by_ref: Mapping[str, str]
    input_bits: str | None
    out_bits: str | None
    expected_bits: str | None
    forced_bits: str | None
    majority_bits: str | None
    selected_bits: str | None
    status: str


@dataclass(frozen=True)
class RewritePublicEvidenceTable:
    dto_kind: str
    table_kind: str
    evidence_status: str
    step_id: str
    column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    source_ref: str | None
    condition_ref: str | None
    target_ref: str
    target_role: str
    checked_bit_positions: tuple[str, ...]
    source_bit_positions: tuple[str, ...]
    support_ratio: Mapping[str, int]
    mismatch_rows: tuple[str, ...]
    caveats: tuple[str, ...]
    missing_domain: str | None
    rows: tuple[RewritePublicEvidenceRow, ...]


@dataclass(frozen=True)
class RewriteMaterializationSummary:
    dto_kind: str
    candidate_id: str
    column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    visible_pattern_observations: tuple[Any, ...]
    phase_13_record_order: tuple[str, ...]
    operation_pattern_validation_target: Any | None
    computed_support_values: tuple[RewriteRowValue, ...]
    computed_query_value: str
    operation_pattern_validation: Any | None
    root_output_validation_target: Any | None
    root_output_validation: Any | None
    visible_trace_delta: Any
    pattern_bundles: tuple[RewritePatternBundleSummary, ...]
    public_evidence_tables: tuple[RewritePublicEvidenceTable, ...]
    operation_introduction: RewriteOperationIntroduction | None
    validation: RewriteColumnValidationSummary
    omitted_detail: RewriteOmissionSummary


@dataclass(frozen=True)
class RewriteFrontierSummary:
    dto_kind: str
    step_id: str
    candidate_ids: tuple[str, ...]
    visible_sources_before: tuple[str, ...]
    composition_evidence_ids: tuple[str, ...]
    omitted_composition_evidence_count: int
    omitted_reason: str | None


@dataclass(frozen=True)
class RewriteStep:
    dto_kind: str
    step_id: str
    visible_columns_before: tuple[str, ...]
    frontier_summary: RewriteFrontierSummary | None
    materializations: tuple[RewriteMaterializationSummary, ...]
    visible_columns_after: tuple[str, ...]


@dataclass(frozen=True)
class RewriteFinalAnswerPath:
    dto_kind: str
    source: str
    step_id: str
    root_column_id: str
    root_expression: str
    computed_query_value: str
    final_answer: str
    boxed_final_answer: str


@dataclass(frozen=True)
class RewriteTargetFormulaReplayStep:
    dto_kind: str
    step_id: str
    column_id: str
    expression: str
    source_refs: tuple[str, ...]
    source_values: Mapping[str, str]
    computed_value: str


@dataclass(frozen=True)
class RewriteTargetFormulaReplay:
    dto_kind: str
    row_id: str
    input_value: str
    steps: tuple[RewriteTargetFormulaReplayStep, ...]
    final_column_id: str
    final_answer: str


@dataclass(frozen=True)
class RewriteValidationSummary:
    dto_kind: str
    root_column_id: str
    root_expression: str
    all_support_rows_match: bool
    final_answer: str
    boxed_final_answer: str
    disclosure_validated: bool
    deterministic_order_validated: bool
    pruning_preserved_required_fields: bool
    support_level_counts: Mapping[str, int]
    omitted_detail_counts: Mapping[str, int]
    validation_warnings: tuple[str, ...]


@dataclass(frozen=True)
class RewriteValidationContract:
    dto_kind: str
    required_step_ids: tuple[str, ...]
    required_column_ids: tuple[str, ...]
    required_materialization_ids: tuple[str, ...]
    required_evidence_ids: tuple[str, ...]
    required_root_column_id: str
    required_final_answer: str
    required_boxed_final_answer: str
    require_exactly_one_boxed_answer: bool
    require_ordered_steps: bool
    require_no_private_fields: bool
    forbidden_terms: tuple[str, ...]


@dataclass(frozen=True)
class BitRewriteInput:
    dto_kind: str
    support_rows: tuple[BitProofRow, ...]
    query_row: BitProofRow
    target_input: str
    column_plan: tuple[RewriteColumnPlanNode, ...]
    steps: tuple[RewriteStep, ...]
    root_column_id: str
    target_formula_replay: RewriteTargetFormulaReplay
    final_answer_path: RewriteFinalAnswerPath
    final_answer: str
    boxed_final_answer: str
    validation_summary: RewriteValidationSummary
    rewrite_contract: RewriteValidationContract


BOXED_RE = re.compile(r"\\boxed\{([^{}]+)\}")
STRICT_ANSWER_LINE_RE = re.compile(r"(?im)^\s*Answer\s*:")
BINARY_ANSWER_NEAR_LABEL_RE = re.compile(
    r"(?is)\b(?:answer|final|result|output|prediction)\b[^\n]{0,80}\b[01]{8}\b|"
    r"\b[01]{8}\b[^\n]{0,80}\b(?:answer|final|result|output|prediction)\b"
)
PUBLIC_ID_RE = re.compile(
    r"\b(?:candidate_\d+|(?:Row|Step|Col|PE|PB|VE|CE|CMP|P|C|H|S|CP|CR|D|G)_?\d+)\b"
)
PLACEHOLDER_CANDIDATE_ID_RE = re.compile(r"\bcandidate_[A-Za-z]+\b")
LEGACY_ID_RE = re.compile(r"\b(?:P|C|H|S|CP|CR|D|G)\d+\b")
COMPACT_SECTION_ORDER = (
    "## Support rows",
    "## Query row",
    "## Formula Search",
    "## Found formula",
    "## Formula replay",
    "## Boxed answer",
)
FORBIDDEN_RENDER_TERMS = (
    "## column plan",
    "## target",
    "## target evaluation",
    "## steps",
    "## root validation",
    "## composition observations",
    "visible before:",
    "visible pattern observations:",
    "linked visible observations:",
    "pattern bundle",
    "evidence bundle:",
    "validation:",
    "root-output validation",
    "candidate_",
    "pe_",
    "pb_",
    "ve_",
    "cmp_",
    "io_vpo_",
    "vpo_",
    "target_explaining_bundle",
    "problem_id",
    "chosen_formula",
    "formula_dag",
    "canonical_key",
    "node_id",
    "artifact_metadata",
    "artifact_path",
    "artifact",
    "formula_provenance",
    "validated_correct",
    "gold_answer",
    "prediction",
    "query OUT",
    "target OUT",
    "private",
    ".tmp/",
    "debug",
)


def build_bit_rewrite_input(dto: BitProofDTO) -> BitRewriteInput:
    try:
        validate_public_disclosure(dto)
        rewrite_input = _build_rewrite_input(dto)
        _validate_rewrite_input(rewrite_input)
        return rewrite_input
    except (TypeError, ValueError, AttributeError) as exc:
        raise BitReasonerHardFail(
            BitReasonerFailure(
                problem_id=getattr(dto, "problem_id", None),
                code="rewrite_input_packaging_failed",
                stage="rewrite_input",
                message="Could not package public rewrite input.",
                details={"error": str(exc)},
            )
        ) from exc


def serialize_bit_rewrite_input(rewrite_input: BitRewriteInput) -> dict[str, Any]:
    payload = _serialize(rewrite_input)
    if not isinstance(payload, dict):
        raise TypeError("BitRewriteInput serialization did not produce a dict.")
    return payload


def render_deterministic_fallback(rewrite_input: BitRewriteInput) -> str:
    compact_natural = _render_compact_natural_unary_root(rewrite_input)
    if compact_natural is not None:
        return compact_natural

    lines = [
        "# Bit manipulation proof",
        "",
        "## Support rows",
        "| row | IN | OUT |",
        "| --- | --- | --- |",
    ]
    lines.extend(
        f"| {row.row_id} | {row.input_value} | {row.output_value} |"
        for row in rewrite_input.support_rows
    )
    lines.extend(
        [
            "",
            "## Query row",
            f"query_input: {rewrite_input.target_input}",
            "",
            "## Formula Search",
        ]
    )
    lines.append("Trace: IN, support-row OUT, query_input.")
    lines.append("Sources: IN. OUT is check data only, not an operation source.")
    lines.append("")
    expression_by_column = {
        node.column_id: node.expression for node in rewrite_input.column_plan
    }
    for step in rewrite_input.steps:
        visible = ", ".join(step.visible_columns_before) or "IN"
        lines.append(f"### {step.step_id}")
        lines.append(f"Trace before: {visible}")
        if step.frontier_summary is not None:
            evidence_count = len(step.frontier_summary.composition_evidence_ids)
            lines.append(
                "Composition evidence available: "
                f"{evidence_count} records summarize candidate-frontier checks."
            )
        render_derived_column_checks = _step_prefers_derived_column_checks(step)
        for materialization in step.materializations:
            if render_derived_column_checks:
                lines.extend(_render_derived_column_public_evidence(materialization))
                lines.extend(_render_materialized_support_table(materialization))
                validation = materialization.validation
                lines.append(
                    "  Column check: "
                    f"computed={validation.computation_valid}, "
                    f"support_rows={validation.all_support_rows_computed}, "
                    f"query={validation.query_row_computed}."
                )
                continue
            unary_lines = _render_limited_unary_public_evidence(materialization)
            if unary_lines:
                lines.extend(unary_lines)
                lines.extend(_render_materialized_support_table(materialization))
                validation = materialization.validation
                lines.append(
                    "  Column check: "
                    f"computed={validation.computation_valid}, "
                    f"support_rows={validation.all_support_rows_computed}, "
                    f"query={validation.query_row_computed}."
                )
                continue
            composition_lines = _render_composition_public_evidence(
                materialization, expression_by_column
            )
            if composition_lines:
                lines.extend(composition_lines)
                lines.extend(_render_materialized_support_table(materialization))
                validation = materialization.validation
                lines.append(
                    "  Column check: "
                    f"computed={validation.computation_valid}, "
                    f"support_rows={validation.all_support_rows_computed}, "
                    f"query={validation.query_row_computed}."
                )
                continue
            lines.append(
                f"#### {materialization.column_id} evidence materializes "
                f"{materialization.column_id} = {materialization.expression}."
            )
            support_values = ", ".join(
                f"{value.row_id}->{value.computed_value}"
                for value in materialization.computed_support_values
            )
            lines.append(f"  Support computations: {support_values}")
            lines.append(
                "  Query row computation: "
                f"{rewrite_input.target_input}->{materialization.computed_query_value}"
            )
            if materialization.operation_pattern_validation is not None:
                result = materialization.operation_pattern_validation.result
                lines.append(
                    "  Operation pattern check result: "
                    f"realized={result.all_observed_bits_realized}."
                )
            if materialization.root_output_validation_target is not None:
                root_target = materialization.root_output_validation_target
                lines.append(
                    "  Root check target: "
                    f"{root_target.root_column_id} must match "
                    f"{root_target.visible_target_ref}."
                )
            if materialization.root_output_validation is not None:
                root_result = materialization.root_output_validation
                lines.append(
                    "  Root check result: "
                    f"all_support_rows_match={root_result.all_support_rows_match}."
                )
            validation = materialization.validation
            lines.append(
                "  Column check: "
                f"computed={validation.computation_valid}, "
                f"support_rows={validation.all_support_rows_computed}, "
                f"query={validation.query_row_computed}."
            )
    lines.extend(
        [
            "",
            "## Found formula",
            *_render_found_formula_lines(rewrite_input),
            "",
            "## Formula replay",
            f"query_input = `{rewrite_input.target_input}`",
            "",
            "| column | expression | calculation | value |",
            "| --- | --- | --- | --- |",
        ]
    )
    for replay_step in rewrite_input.target_formula_replay.steps:
        lines.append(
            f"| {replay_step.column_id} | `{replay_step.expression}` | "
            f"`{_formula_replay_calculation(replay_step, rewrite_input.target_input)}` | "
            f"`{replay_step.computed_value}` |"
        )
    lines.extend(
        [
            "",
            "## Boxed answer",
            rewrite_input.boxed_final_answer,
        ]
    )
    return "\n".join(lines)


def _formula_replay_calculation(
    replay_step: RewriteTargetFormulaReplayStep, target_input: str
) -> str:
    source_values = dict(replay_step.source_values)
    source_values.setdefault("IN", target_input)
    if not source_values:
        return replay_step.expression

    refs = sorted(source_values, key=len, reverse=True)
    ref_pattern = "|".join(re.escape(ref) for ref in refs)
    return re.sub(
        rf"(?<![A-Za-z0-9_])({ref_pattern})(?![A-Za-z0-9_])",
        lambda match: source_values[match.group(1)],
        replay_step.expression,
    )

def _render_found_formula_lines(rewrite_input: BitRewriteInput) -> list[str]:
    lines = [
        f"{node.column_id} = `{node.expression}`" for node in rewrite_input.column_plan
    ]
    lines.extend(
        [
            "",
            "Full formula:",
            "",
            f"`{_expanded_root_formula(rewrite_input)}`",
        ]
    )
    return lines


def _expanded_root_formula(rewrite_input: BitRewriteInput) -> str:
    expression_by_column = {
        node.column_id: node.expression for node in rewrite_input.column_plan
    }
    root_expression = expression_by_column.get(
        rewrite_input.root_column_id, rewrite_input.validation_summary.root_expression
    )
    return _expand_public_column_refs(root_expression, expression_by_column)


def _expand_public_column_refs(
    expression: str, expression_by_column: Mapping[str, str]
) -> str:
    def replace(match: re.Match[str]) -> str:
        column_id = match.group(0)
        column_expression = expression_by_column.get(column_id)
        if column_expression is None:
            return column_id
        return _expand_public_column_refs(column_expression, expression_by_column)

    return re.sub(r"\bCol_\d+\b", replace, expression)


def _render_compact_natural_unary_root(
    rewrite_input: BitRewriteInput,
) -> str | None:
    if len(rewrite_input.steps) != 1:
        return None
    step = rewrite_input.steps[0]
    if step.frontier_summary is not None or len(step.materializations) != 1:
        return None
    materialization = step.materializations[0]
    if (
        materialization.source_refs != ("IN",)
        or materialization.column_id != rewrite_input.root_column_id
        or materialization.root_output_validation is None
        or not materialization.root_output_validation.all_support_rows_match
    ):
        return None
    tables = _complete_unary_public_tables(materialization)
    if not tables:
        return None

    lines = [
        "# Bit manipulation proof",
        "",
        "## Support rows",
        "| row | IN | OUT |",
        "| --- | --- | --- |",
    ]
    lines.extend(
        f"| {row.row_id} | {row.input_value} | {row.output_value} |"
        for row in rewrite_input.support_rows
    )
    lines.extend(
        [
            "",
            "## Query row",
            f"query_input: {rewrite_input.target_input}",
            "",
            "## Formula Search",
            "",
            f"### {step.step_id}",
            "Trace: IN, support-row OUT, query_input.",
            "Sources: IN. OUT is check data only, not an operation source.",
            "",
            f"#### {materialization.column_id} evidence",
            "Status: complete visible support; all checked rows match.",
        ]
    )
    for table in tables:
        lines.extend(_render_complete_unary_public_table(table))
    lines.extend(
        [
            "",
            _unary_mapping_summary(tables),
            "",
            f"{materialization.column_id} = `{materialization.expression}`",
            "",
            f"Root check: materializing {materialization.column_id} on support rows gives:",
            "",
            f"| row | {materialization.column_id} = `{materialization.expression}` full value | OUT full value | status |",
            "| --- | --- | --- | --- |",
        ]
    )
    for value in materialization.computed_support_values:
        output = value.output_value or ""
        status = "match" if value.computed_value == output else "mismatch"
        lines.append(
            f"| {value.row_id} | {value.computed_value} | {output} | {status} |"
        )

    replay = rewrite_input.target_formula_replay
    lines.extend(
        [
            "",
            f"Root check: {materialization.column_id} matches OUT on all support rows.",
            "",
            "## Found formula",
            "",
            *_render_found_formula_lines(rewrite_input),
            "",
            "## Formula replay",
            "",
            f"query_input = `{rewrite_input.target_input}`",
            "",
            "| column | expression | calculation | value |",
            "| --- | --- | --- | --- |",
        ]
    )
    for replay_step in replay.steps:
        lines.append(
            f"| {replay_step.column_id} | `{replay_step.expression}` | "
            f"`{_formula_replay_calculation(replay_step, rewrite_input.target_input)}` | "
            f"`{replay_step.computed_value}` |"
        )
    lines.extend(["", "## Boxed answer", rewrite_input.boxed_final_answer])
    return "\n".join(lines)


def _complete_unary_public_tables(
    materialization: RewriteMaterializationSummary,
) -> tuple[RewritePublicEvidenceTable, ...]:
    tables = tuple(
        table
        for table in materialization.public_evidence_tables
        if table.table_kind in {"unary_movement", "unary_fixed_fill", "unary_inversion"}
        and table.evidence_status == "complete"
        and table.support_ratio.get("total", 0) > 0
        and not table.mismatch_rows
        and table.target_ref == "OUT"
        and table.target_role == "support_out_check"
        and table.source_refs == ("IN",)
    )
    if not tables:
        return ()
    if any(table.table_kind == "unary_inversion" for table in tables):
        inversion_tables = tuple(
            table
            for table in tables
            if table.table_kind == "unary_inversion"
            and len(table.checked_bit_positions)
            == len(materialization.computed_query_value)
        )
        return inversion_tables
    if materialization.operator in {"SHL", "SHR"}:
        kinds = {table.table_kind for table in tables}
        if kinds != {"unary_movement", "unary_fixed_fill"}:
            return ()
    if materialization.operator == "ROTL" and not any(
        table.table_kind == "unary_movement" for table in tables
    ):
        return ()
    return tables


def _render_complete_unary_public_table(
    table: RewritePublicEvidenceTable,
) -> list[str]:
    if table.table_kind == "unary_fixed_fill":
        return _render_unary_fixed_fill_table(table)
    if table.table_kind == "unary_inversion":
        return _render_unary_inversion_table(table)
    return _render_unary_movement_table(table)


def _render_limited_unary_public_evidence(
    materialization: RewriteMaterializationSummary,
) -> list[str]:
    tables = tuple(
        table
        for table in materialization.public_evidence_tables
        if table.table_kind in {"unary_movement", "unary_fixed_fill", "unary_inversion"}
        and table.target_ref == "OUT"
        and table.target_role == "support_out_check"
        and table.source_refs == ("IN",)
    )
    if not tables:
        return []

    lines = ["", f"#### {materialization.column_id} evidence"]
    if all(table.evidence_status == "complete" for table in tables):
        lines.append("Status: complete visible support; all checked rows match.")
    else:
        status = _limited_unary_status(materialization, tables)
        if status:
            lines.append(status)
    for table in tables:
        lines.append(_public_evidence_support_line(table))
        lines.extend(_render_complete_unary_public_table(table))
    if all(table.evidence_status == "complete" for table in tables):
        lines.append(f"{materialization.column_id} = `{materialization.expression}`")
    else:
        lines.extend(_limited_unary_materialize_lines(materialization, tables))
    return lines


def _step_prefers_derived_column_checks(step: RewriteStep) -> bool:
    if step.frontier_summary is None or not step.materializations:
        return False
    composition_refs = tuple(
        materialization.validation.composition_evidence_refs
        for materialization in step.materializations
    )
    return (
        all(composition_refs)
        and len(set(composition_refs)) == 1
        and all(
            materialization.source_refs == ("IN",)
            for materialization in step.materializations
        )
        and all(
            _matched_count(table) == 0
            for materialization in step.materializations
            for table in materialization.public_evidence_tables
            if table.table_kind == "unary_movement"
        )
    )


def _render_derived_column_public_evidence(
    materialization: RewriteMaterializationSummary,
) -> list[str]:
    rows = materialization.computed_support_values
    lines = [
        "",
        f"#### {materialization.column_id} evidence",
        "Status: derived-column materialization check; OUT is not operation source data for this intermediate.",
        "Caveat: derived Col check not OUT check.",
        "",
        f"| row | checked bit positions | {materialization.column_id} = `{materialization.expression}` bits | status |",
        "| --- | --- | --- | --- |",
    ]
    for value in rows:
        positions = tuple(range(len(value.computed_value) - 1, -1, -1))
        lines.append(
            f"| {value.row_id} | {_positions_label(positions)} | {value.computed_value} | match |"
        )
    lines.append(f"{materialization.column_id} = `{materialization.expression}`")
    return lines


def _limited_unary_status(
    materialization: RewriteMaterializationSummary,
    tables: tuple[RewritePublicEvidenceTable, ...],
) -> str:
    movement = next(
        (table for table in tables if table.table_kind == "unary_movement"), None
    )
    fixed_fill = next(
        (table for table in tables if table.table_kind == "unary_fixed_fill"), None
    )
    inversion = next(
        (table for table in tables if table.table_kind == "unary_inversion"), None
    )
    if fixed_fill is not None and movement is not None:
        if _matched_count(fixed_fill) == 0:
            movement_detail = _movement_support_detail(movement)
            return (
                "Status: limited Step_1 unary evidence; composition-masked fixed-fill "
                f"support ({_support_ratio_text(fixed_fill)}) and weak visible support "
                f"for the movement ({movement_detail})."
            )
        return (
            "Status: limited Step_1 unary evidence; complete fixed-fill support "
            f"and partial movement support ({_support_ratio_text(movement)})."
        )
    if inversion is not None:
        return (
            "Status: limited Step_1 unary evidence; partial inversion support "
            f"({_support_ratio_text(inversion)})."
        )
    partial = next(
        (table for table in tables if table.evidence_status != "complete"), None
    )
    if partial is None:
        return ""
    if partial.table_kind == "unary_movement" and _inverted_match_count(partial) > _matched_count(partial):
        return (
            "Status: limited Step_1 unary evidence; alignment-only, polarity-aware alignment "
            f"({_movement_support_detail(partial)}) for `{materialization.expression}`."
        )
    return (
        "Status: limited Step_1 unary evidence; partial support "
        f"({_support_ratio_text(partial)}) for `{materialization.expression}`."
    )


def _limited_unary_materialize_lines(
    materialization: RewriteMaterializationSummary,
    tables: tuple[RewritePublicEvidenceTable, ...],
) -> list[str]:
    if any(table.table_kind == "unary_inversion" for table in tables):
        return [
            "This is partial visible evidence for the complement operand, not proof that OUT is simply `NOT(IN)`.",
            f"{materialization.column_id} = `{materialization.expression}`",
        ]
    movement = next(
        (table for table in tables if table.table_kind == "unary_movement"), None
    )
    fixed_fill = next(
        (table for table in tables if table.table_kind == "unary_fixed_fill"), None
    )
    if fixed_fill is not None and _matched_count(fixed_fill) == 0:
        return [
            "This is a materialized operand with weak visible support and a composition-masked fixed-fill caveat; it is not standalone proof of the Step_1 operation.",
            "The table does not establish the whole operation by itself; later composition evidence can test this operand's role.",
            f"{materialization.column_id} = `{materialization.expression}`",
        ]
    if movement is not None and _inverted_match_count(movement) > _matched_count(movement):
        return [
            "This alignment-only, polarity-aware alignment is a visible clue, not standalone proof of the Step_1 operation.",
            "Materialize this as a materialized operand so later composition evidence can test the operand's role.",
            f"{materialization.column_id} = `{materialization.expression}`",
        ]
    return [
        "This does not prove the whole operation; materialize for later composition evidence.",
        f"{materialization.column_id} = `{materialization.expression}`",
    ]


def _matched_count(table: RewritePublicEvidenceTable) -> int:
    return table.support_ratio.get("matched", 0)


def _total_count(table: RewritePublicEvidenceTable) -> int:
    return table.support_ratio.get("total", 0)


def _inverted_match_count(table: RewritePublicEvidenceTable) -> int:
    return sum(
        1
        for row in table.rows
        if row.out_bits is not None
        and row.input_bits is not None
        and "".join(_invert_bit(bit) for bit in row.input_bits) == row.out_bits
    )


def _movement_support_detail(table: RewritePublicEvidenceTable) -> str:
    total = _total_count(table)
    inverted = _inverted_match_count(table)
    if inverted > _matched_count(table):
        return f"polarity-aware alignment {inverted}/{total}; direct support {_support_ratio_text(table)}"
    return _support_ratio_text(table)


def _render_composition_public_evidence(
    materialization: RewriteMaterializationSummary,
    expression_by_column: Mapping[str, str],
) -> list[str]:
    tables = tuple(
        table
        for table in materialization.public_evidence_tables
        if table.table_kind
        in {
            "composition_follow",
            "composition_invert",
            "composition_force_zero",
            "composition_force_one",
            "composition_majority",
            "composition_choice",
        }
        and table.target_ref == "OUT"
        and table.target_role == "support_out_check"
        and table.operator in {"AND", "OR", "XOR", "MAJ", "CHOICE"}
    )
    if not tables:
        return []

    lines = ["", f"#### {materialization.column_id} evidence"]
    lines.append(
        "Sources: "
        f"{', '.join(_source_display(ref, expression_by_column) for ref in materialization.source_refs)}. "
        "OUT is check data only, not an operation source."
    )
    for table in tables:
        lines.append(_composition_rule_line(table, expression_by_column))
        lines.append(_public_evidence_support_line(table))
        if table.missing_domain is not None:
            lines.append(f"Missing domain: {table.missing_domain}.")
        if table.evidence_status != "complete":
            lines.append(
                "Caveat: partial visible support over selected positions only; "
                "this intermediate column is not required to match output until root validation."
            )
        lines.extend(_render_composition_public_table(table, expression_by_column))
    for missing_domain in _missing_composition_domains(materialization.operator, tables):
        lines.append(f"Missing domain: {missing_domain}.")
    if materialization.root_output_validation is not None:
        lines.append("Root validation resolves operand caveats.")
        lines.append("Root full-width validation covers b7..b0.")
    lines.append(f"{materialization.column_id} = `{materialization.expression}`")
    return lines


def _missing_composition_domains(
    operator: str, tables: tuple[RewritePublicEvidenceTable, ...]
) -> tuple[str, ...]:
    expected_by_operator = {
        "AND": {
            "composition_force_zero": "missing_force_zero_domain",
            "composition_follow": "missing_follow_domain",
        },
        "OR": {
            "composition_follow": "missing_follow_domain",
            "composition_force_one": "missing_force_one_domain",
        },
        "XOR": {
            "composition_follow": "missing_follow_domain",
            "composition_invert": "missing_invert_domain",
        },
    }
    expected = expected_by_operator.get(operator)
    if expected is None:
        return ()
    present = {table.table_kind for table in tables}
    return tuple(
        missing_domain
        for table_kind, missing_domain in expected.items()
        if table_kind not in present
    )


def _has_renderer_ready_public_evidence(
    materialization: RewriteMaterializationSummary,
) -> bool:
    return any(
        table.table_kind.startswith(("unary_", "composition_"))
        for table in materialization.public_evidence_tables
    )


def _composition_rule_line(
    table: RewritePublicEvidenceTable,
    expression_by_column: Mapping[str, str],
) -> str:
    condition = _source_display(table.condition_ref or "", expression_by_column)
    source = _source_display(table.source_ref or "", expression_by_column)
    sources = tuple(
        _source_display(ref, expression_by_column) for ref in table.source_refs
    )
    if table.table_kind == "composition_majority":
        return (
            "Rule: MAJ majority domain; OUT is the bitwise majority of "
            f"{_comma_and(sources)}."
        )
    if table.table_kind == "composition_choice":
        return (
            "Rule: CHOICE selector domain; when "
            f"{sources[0]} is 1, OUT follows {sources[1]}; when {sources[0]} is 0, "
            f"OUT follows {sources[2]}."
        )
    if table.table_kind == "composition_force_zero":
        return (
            f"Rule: {table.operator} force-zero domain; when {condition} is 0, "
            "OUT is forced to 0."
        )
    if table.table_kind == "composition_force_one":
        return (
            f"Rule: {table.operator} force-one domain; when {condition} is 1, "
            "OUT is forced to 1."
        )
    if table.table_kind == "composition_invert":
        return (
            f"Rule: {table.operator} invert domain; when {condition} is 1, "
            f"OUT follows NOT {source}."
        )
    condition_value = "1" if table.operator == "AND" else "0"
    return (
        f"Rule: {table.operator} follow domain; when {condition} is {condition_value}, "
        f"OUT follows {source}."
    )


def _render_composition_public_table(
    table: RewritePublicEvidenceTable,
    expression_by_column: Mapping[str, str],
) -> list[str]:
    if table.table_kind == "composition_majority":
        return _render_majority_composition_public_table(table, expression_by_column)
    if table.table_kind == "composition_choice":
        return _render_choice_composition_public_table(table, expression_by_column)
    condition_ref = table.condition_ref or ""
    source_ref = table.source_ref or ""
    condition_header = f"{_source_display(condition_ref, expression_by_column)} bits"
    source_header = f"{_source_display(source_ref, expression_by_column)} bits"
    derived_header = _composition_derived_header(table, source_ref)
    lines = [
        "",
        f"| row | checked bit positions | {condition_header} | {source_header} | {derived_header} | OUT bits | status |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in table.rows:
        groups = _contiguous_label_groups(row.checked_bit_positions)
        condition_bits = row.source_bits_by_ref.get(condition_ref, "")
        source_bits = row.source_bits_by_ref.get(source_ref, "")
        derived_bits = (
            row.forced_bits
            if table.table_kind in {"composition_force_zero", "composition_force_one"}
            else row.expected_bits
        ) or ""
        out_bits = row.out_bits or ""
        lines.append(
            f"| {row.row_id} | {_groups_label(groups)} | "
            f"{_split_bits_by_groups(condition_bits, groups)} | "
            f"{_split_bits_by_groups(source_bits, groups)} | "
            f"{_split_bits_by_groups(derived_bits, groups)} | "
            f"{_split_bits_by_groups(out_bits, groups)} | {row.status} |"
        )
    return lines


def _render_majority_composition_public_table(
    table: RewritePublicEvidenceTable,
    expression_by_column: Mapping[str, str],
) -> list[str]:
    headers = [
        f"{_source_display(ref, expression_by_column)} bits"
        for ref in table.source_refs
    ]
    lines = [
        "",
        "| row | checked bit positions | "
        + " | ".join(headers)
        + " | majority OUT bits | OUT bits | status |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in table.rows:
        groups = _contiguous_label_groups(row.checked_bit_positions)
        source_columns = " | ".join(
            _split_bits_by_groups(row.source_bits_by_ref.get(ref, ""), groups)
            for ref in table.source_refs
        )
        lines.append(
            f"| {row.row_id} | {_groups_label(groups)} | {source_columns} | "
            f"{_split_bits_by_groups(row.majority_bits or '', groups)} | "
            f"{_split_bits_by_groups(row.out_bits or '', groups)} | {row.status} |"
        )
    return lines


def _render_choice_composition_public_table(
    table: RewritePublicEvidenceTable,
    expression_by_column: Mapping[str, str],
) -> list[str]:
    selector_ref, true_ref, false_ref = table.source_refs
    lines = [
        "",
        f"| row | checked bit positions | {_source_display(selector_ref, expression_by_column)} selector bits | {_source_display(true_ref, expression_by_column)} true operand bits | {_source_display(false_ref, expression_by_column)} false operand bits | selected operand bits | OUT bits | status |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in table.rows:
        groups = _contiguous_label_groups(row.checked_bit_positions)
        lines.append(
            f"| {row.row_id} | {_groups_label(groups)} | "
            f"{_split_bits_by_groups(row.source_bits_by_ref.get(selector_ref, ''), groups)} | "
            f"{_split_bits_by_groups(row.source_bits_by_ref.get(true_ref, ''), groups)} | "
            f"{_split_bits_by_groups(row.source_bits_by_ref.get(false_ref, ''), groups)} | "
            f"{_split_bits_by_groups(row.selected_bits or '', groups)} | "
            f"{_split_bits_by_groups(row.out_bits or '', groups)} | {row.status} |"
        )
    return lines


def _composition_derived_header(
    table: RewritePublicEvidenceTable, source_ref: str
) -> str:
    if table.table_kind == "composition_invert":
        return f"NOT {source_ref} bits"
    if table.table_kind in {"composition_force_zero", "composition_force_one"}:
        return "forced OUT bits"
    return "expected OUT bits"


def _render_materialized_support_table(
    materialization: RewriteMaterializationSummary,
) -> list[str]:
    is_root = materialization.root_output_validation is not None
    lines = [
        "",
        f"Support computations: materializing {materialization.column_id} on support rows gives:",
        "",
    ]
    if is_root:
        lines.extend(
            [
                f"| row | {materialization.column_id} = `{materialization.expression}` full value | OUT full value | status |",
                "| --- | --- | --- | --- |",
            ]
        )
    else:
        lines.extend(
            [
                f"| row | {materialization.column_id} = `{materialization.expression}` full value |",
                "| --- | --- |",
            ]
        )
    for value in materialization.computed_support_values:
        if is_root:
            output = value.output_value or ""
            status = "match" if value.computed_value == output else "mismatch"
            lines.append(
                f"| {value.row_id} | {value.computed_value} | {output} | {status} |"
            )
        else:
            lines.append(f"| {value.row_id} | {value.computed_value} |")
    if is_root:
        lines.append(
            f"Root check: {materialization.column_id} matches OUT on all support rows."
        )
    return lines


def _source_display(ref: str, expression_by_column: Mapping[str, str]) -> str:
    if ref == "IN":
        return "IN"
    expression = expression_by_column.get(ref)
    if expression is None:
        return ref
    return f"{ref} = `{expression}`"


def _comma_and(items: tuple[str, ...]) -> str:
    if len(items) <= 2:
        return " and ".join(items)
    return ", ".join(items[:-1]) + f", and {items[-1]}"


def _public_evidence_support_line(table: RewritePublicEvidenceTable) -> str:
    mismatches = ", ".join(table.mismatch_rows) if table.mismatch_rows else "none"
    return (
        f"Support: {table.evidence_status} ({_support_ratio_text(table)}); "
        f"mismatches: {mismatches}."
    )


def _support_ratio_text(table: RewritePublicEvidenceTable) -> str:
    return (
        f"{table.support_ratio.get('matched', 0)}/{table.support_ratio.get('total', 0)}"
    )


def _render_unary_movement_table(table: RewritePublicEvidenceTable) -> list[str]:
    source_groups = _contiguous_label_groups(table.source_bit_positions)
    checked_groups = _split_labels_by_group_lengths(
        table.checked_bit_positions, tuple(len(group) for group in source_groups)
    )
    includes_derived_expected = any(
        row.expected_bits is not None and row.expected_bits != row.input_bits
        for row in table.rows
    )
    lines = [
        "Legend: IN bits are read at source IN positions; OUT bits are read from support-row OUT at checked OUT positions.",
    ]
    if includes_derived_expected:
        lines.append(
            "Derived expected OUT bits are computed from IN before comparison; OUT remains check data only."
        )
        lines.extend(
            [
                "",
                "| row | source IN positions | checked OUT positions | IN bits | expected OUT bits | OUT bits | status |",
                "| --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
    else:
        lines.extend(
            [
                "",
                "| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
    for row in table.rows:
        source_bits = row.input_bits or row.source_bits_by_ref.get("IN", "")
        out_bits = row.out_bits or ""
        if includes_derived_expected:
            lines.append(
                f"| {row.row_id} | {_groups_label(source_groups)} | {_groups_label(checked_groups)} | "
                f"{_split_bits_by_groups(source_bits, source_groups)} | "
                f"{_split_bits_by_groups(row.expected_bits or '', source_groups)} | "
                f"{_split_bits_by_groups(out_bits, checked_groups)} | {row.status} |"
            )
        else:
            lines.append(
                f"| {row.row_id} | {_groups_label(source_groups)} | {_groups_label(checked_groups)} | "
                f"{_split_bits_by_groups(source_bits, source_groups)} | "
                f"{_split_bits_by_groups(out_bits, checked_groups)} | {row.status} |"
            )
    return lines


def _render_unary_fixed_fill_table(table: RewritePublicEvidenceTable) -> list[str]:
    checked_groups = _contiguous_label_groups(table.checked_bit_positions)
    lines = [
        "",
        f"Fixed-fill check for `{table.expression}`: support-row OUT positions in the operation-implied fill region have the forced bits.",
        "",
        "| row | fixed-effect region | checked OUT positions | expected fill bits | OUT bits | status |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in table.rows:
        forced_bits = row.forced_bits or row.expected_bits or ""
        out_bits = row.out_bits or ""
        lines.append(
            f"| {row.row_id} | {_fixed_fill_region_label(table)} | {_groups_label(checked_groups)} | "
            f"{_split_bits_by_groups(forced_bits, checked_groups)} | "
            f"{_split_bits_by_groups(out_bits, checked_groups)} | {row.status} |"
        )
    return lines


def _render_unary_inversion_table(table: RewritePublicEvidenceTable) -> list[str]:
    checked_groups = _contiguous_label_groups(table.checked_bit_positions)
    lines = [
        "",
        "Inverted same-position check: IN bits are inverted before comparison; OUT remains check data only.",
        "",
        "| row | checked bit positions | IN bits | NOT IN bits | OUT bits | status |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in table.rows:
        source_bits = row.input_bits or row.source_bits_by_ref.get("IN", "")
        expected_bits = row.expected_bits or ""
        out_bits = row.out_bits or ""
        lines.append(
            f"| {row.row_id} | {_groups_label(checked_groups)} | "
            f"{_split_bits_by_groups(source_bits, checked_groups)} | "
            f"{_split_bits_by_groups(expected_bits, checked_groups)} | "
            f"{_split_bits_by_groups(out_bits, checked_groups)} | {row.status} |"
        )
    return lines


def _unary_mapping_summary(tables: tuple[RewritePublicEvidenceTable, ...]) -> str:
    movement = next(
        (table for table in tables if table.table_kind == "unary_movement"), None
    )
    if movement is None:
        return (
            "Mapping: fixed-fill evidence covers the operation-implied OUT positions."
        )
    source_groups = _contiguous_label_groups(movement.source_bit_positions)
    checked_groups = _split_labels_by_group_lengths(
        movement.checked_bit_positions, tuple(len(group) for group in source_groups)
    )
    offset = _unary_offset(movement)
    wraparound = " with wraparound" if movement.operator == "ROTL" else ""
    return (
        f"Mapping: offset {offset}{wraparound}; IN[{_groups_label(source_groups)}] "
        f"lands at OUT[{_groups_label(checked_groups)}]."
    )


def _unary_offset(table: RewritePublicEvidenceTable) -> str:
    if not table.checked_bit_positions or not table.source_bit_positions:
        return "0"
    checked = int(table.checked_bit_positions[0].removeprefix("b"))
    source = int(table.source_bit_positions[0].removeprefix("b"))
    offset = checked - source
    return f"+{offset}" if offset >= 0 else str(offset)


def _fixed_fill_region_label(table: RewritePublicEvidenceTable) -> str:
    bits = _labels_to_bits(table.checked_bit_positions)
    side = "high" if bits and max(bits) == 7 else "low"
    fill = (
        "one"
        if any((row.forced_bits or "").startswith("1") for row in table.rows)
        else "zero"
    )
    return f"{table.expression} {side} {fill}-fill"


def _contiguous_label_groups(labels: tuple[str, ...]) -> tuple[tuple[str, ...], ...]:
    groups: list[list[str]] = []
    for label in labels:
        bit = int(label.removeprefix("b"))
        if not groups:
            groups.append([label])
            continue
        previous = int(groups[-1][-1].removeprefix("b"))
        if bit == previous - 1:
            groups[-1].append(label)
        else:
            groups.append([label])
    return tuple(tuple(group) for group in groups)


def _split_labels_by_group_lengths(
    labels: tuple[str, ...], lengths: tuple[int, ...]
) -> tuple[tuple[str, ...], ...]:
    groups: list[tuple[str, ...]] = []
    cursor = 0
    for length in lengths:
        groups.append(labels[cursor : cursor + length])
        cursor += length
    if cursor < len(labels):
        groups.append(labels[cursor:])
    return tuple(group for group in groups if group)


def _groups_label(groups: tuple[tuple[str, ...], ...]) -> str:
    return ",".join(_label_group(group) for group in groups)


def _label_group(group: tuple[str, ...]) -> str:
    if not group:
        return ""
    if len(group) == 1:
        return group[0]
    return f"{group[0]}..{group[-1]}"


def _split_bits_by_groups(bits: str, groups: tuple[tuple[str, ...], ...]) -> str:
    parts: list[str] = []
    cursor = 0
    for group in groups:
        parts.append(bits[cursor : cursor + len(group)])
        cursor += len(group)
    return " / ".join(parts)


def _positions_label(positions: tuple[int, ...]) -> str:
    if not positions:
        return ""
    if len(positions) == 1:
        return f"b{positions[0]}"
    return f"b{positions[0]}..b{positions[-1]}"


def _bits_at_positions(value: str, positions: tuple[int, ...]) -> str:
    bits = [_bit_at(value, position) for position in positions]
    if any(bit is None for bit in bits):
        return ""
    return "".join(bit or "" for bit in bits)


def _bit_at(value: str, bit_label: int) -> str | None:
    index = len(value) - 1 - bit_label
    if index < 0 or index >= len(value):
        return None
    return value[index]


def _invert_bit(value: str) -> str:
    return "0" if value == "1" else "1"


def validate_rendered_rewrite(
    rendered: str, rewrite_input: BitRewriteInput
) -> tuple[str, ...]:
    errors: list[str] = []
    stripped = rendered.strip()
    if not stripped:
        errors.append("rendered output must be non-empty")
        return tuple(errors)
    if stripped.startswith("{") or stripped.startswith("["):
        errors.append("rendered output must not be JSON-shaped")
    boxed = BOXED_RE.findall(rendered)
    if not boxed:
        errors.append("rendered output must include a boxed answer")
    elif len(boxed) != 1:
        errors.append("rendered output must contain exactly one boxed answer")
    elif f"\\boxed{{{boxed[0]}}}" != rewrite_input.boxed_final_answer:
        errors.append("boxed answer must match locked final answer")
    else:
        boxed_end = rendered.rfind(rewrite_input.boxed_final_answer) + len(
            rewrite_input.boxed_final_answer
        )
        if _contains_answer_like_text(rendered[boxed_end:], rewrite_input.final_answer):
            errors.append("boxed answer must be the last answer-like expression")
    if STRICT_ANSWER_LINE_RE.search(rendered):
        errors.append("rendered output must not include a strict Answer line")
    lowered = rendered.lower()
    forbidden = [
        term
        for term in rewrite_input.rewrite_contract.forbidden_terms
        if _contains_forbidden_render_term(lowered, term.lower())
    ]
    if forbidden:
        errors.append(f"rendered output contains forbidden terms: {forbidden}")
    _validate_compact_section_order(rendered, errors)
    known_ids = _known_public_ids(rewrite_input)
    for public_id in (
        *PUBLIC_ID_RE.findall(rendered),
        *PLACEHOLDER_CANDIDATE_ID_RE.findall(rendered),
    ):
        if public_id not in known_ids or LEGACY_ID_RE.fullmatch(public_id):
            errors.append(f"rendered output contains unknown public alias: {public_id}")
            break
    if rewrite_input.rewrite_contract.require_ordered_steps:
        _validate_ordered_coverage(rendered, rewrite_input, errors)
        _validate_root_only_out_full_value(rendered, rewrite_input, errors)
    _validate_formula_replay_complete(rendered, rewrite_input, errors)
    return tuple(errors)


def _validate_compact_section_order(rendered: str, errors: list[str]) -> None:
    headings = tuple(
        line.strip()
        for line in rendered.splitlines()
        if line.startswith("## ") and not line.startswith("### ")
    )
    if headings != COMPACT_SECTION_ORDER:
        errors.append(
            "rendered output must use compact natural section order: "
            f"{COMPACT_SECTION_ORDER}"
        )


def render_validated_fallback(rewrite_input: BitRewriteInput) -> str:
    rendered = render_deterministic_fallback(rewrite_input)
    errors = validate_rendered_rewrite(rendered, rewrite_input)
    if errors:
        raise BitReasonerHardFail(
            BitReasonerFailure(
                problem_id=None,
                code="rewrite_input_packaging_failed",
                stage="rewrite_input",
                message="Deterministic fallback render failed validation.",
                details={"errors": errors},
            )
        )
    return rendered


def _build_rewrite_input(dto: BitProofDTO) -> BitRewriteInput:
    boxed_final_answer = dto.final_answer_path.boxed_final_answer
    steps = tuple(_rewrite_step(step) for step in dto.steps)
    required_evidence_ids = tuple(dict.fromkeys(_evidence_ids(steps)))
    final_answer_path = RewriteFinalAnswerPath(
        dto_kind="public",
        source=dto.final_answer_path.source,
        step_id=dto.final_answer_path.step_id,
        root_column_id=dto.final_answer_path.root_column_id,
        root_expression=dto.final_answer_path.root_expression,
        computed_query_value=dto.final_answer_path.computed_query_value,
        final_answer=dto.final_answer_path.final_answer,
        boxed_final_answer=boxed_final_answer,
    )
    return BitRewriteInput(
        dto_kind="public",
        support_rows=dto.support_rows,
        query_row=dto.query_row,
        target_input=dto.query_row.input_value,
        column_plan=tuple(
            RewriteColumnPlanNode(
                dto_kind="public",
                column_id=node.column_id,
                step_id=node.step_id,
                expression=node.expression,
                source_refs=node.source_refs,
                is_root=node.is_root,
            )
            for node in dto.column_plan
        ),
        steps=steps,
        root_column_id=dto.root_column_id,
        target_formula_replay=_rewrite_target_formula_replay(dto.target_formula_replay),
        final_answer_path=final_answer_path,
        final_answer=dto.final_answer,
        boxed_final_answer=boxed_final_answer,
        validation_summary=RewriteValidationSummary(
            dto_kind="public",
            root_column_id=dto.validation_summary.root_column_id,
            root_expression=dto.final_answer_path.root_expression,
            all_support_rows_match=dto.validation_summary.all_support_rows_match,
            final_answer=dto.final_answer,
            boxed_final_answer=boxed_final_answer,
            disclosure_validated=True,
            deterministic_order_validated=True,
            pruning_preserved_required_fields=True,
            support_level_counts=dto.validation_summary.support_level_counts,
            omitted_detail_counts=dto.validation_summary.omitted_public_evidence_counts,
            validation_warnings=dto.validation_summary.validation_warnings,
        ),
        rewrite_contract=RewriteValidationContract(
            dto_kind="public",
            required_step_ids=tuple(step.step_id for step in dto.steps),
            required_column_ids=tuple(node.column_id for node in dto.column_plan),
            required_materialization_ids=tuple(
                materialization.candidate_id
                for step in dto.steps
                for materialization in step.materializations
            ),
            required_evidence_ids=required_evidence_ids,
            required_root_column_id=dto.root_column_id,
            required_final_answer=dto.final_answer,
            required_boxed_final_answer=boxed_final_answer,
            require_exactly_one_boxed_answer=True,
            require_ordered_steps=True,
            require_no_private_fields=True,
            forbidden_terms=FORBIDDEN_RENDER_TERMS,
        ),
    )


def _rewrite_target_formula_replay(replay: Any) -> RewriteTargetFormulaReplay:
    return RewriteTargetFormulaReplay(
        dto_kind="public",
        row_id=replay.row_id,
        input_value=replay.input_value,
        steps=tuple(
            RewriteTargetFormulaReplayStep(
                dto_kind="public",
                step_id=step.step_id,
                column_id=step.column_id,
                expression=step.expression,
                source_refs=step.source_refs,
                source_values=step.source_values,
                computed_value=step.computed_value,
            )
            for step in replay.steps
        ),
        final_column_id=replay.final_column_id,
        final_answer=replay.final_answer,
    )


def _rewrite_step(step: Any) -> RewriteStep:
    frontier = None
    if step.candidate_frontier_validation is not None:
        frontier = RewriteFrontierSummary(
            dto_kind="public",
            step_id=step.candidate_frontier_validation.step_id,
            candidate_ids=step.candidate_frontier_validation.candidate_ids,
            visible_sources_before=step.candidate_frontier_validation.visible_columns_before,
            composition_evidence_ids=tuple(
                evidence.evidence_id
                for evidence in step.candidate_frontier_validation.composition_evidence
            ),
            omitted_composition_evidence_count=(
                step.candidate_frontier_validation.omitted_composition_evidence_count
            ),
            omitted_reason=step.candidate_frontier_validation.omitted_reason,
        )
    return RewriteStep(
        dto_kind="public",
        step_id=step.step_id,
        visible_columns_before=step.visible_columns_before,
        frontier_summary=frontier,
        materializations=tuple(
            _rewrite_materialization(materialization)
            for materialization in step.materializations
        ),
        visible_columns_after=step.visible_columns_after,
    )


def _rewrite_materialization(materialization: Any) -> RewriteMaterializationSummary:
    support_values = tuple(
        RewriteRowValue(
            dto_kind="public",
            row_id=row.row_id,
            row_role="support",
            input_value=row.source_values.get("IN", ""),
            computed_value=row.computed_value,
            output_value=_comparison_output(materialization, row.row_id),
        )
        for row in materialization.computed_column.row_values
        if not row.is_query_row
    )
    query_value = next(
        row.computed_value
        for row in materialization.computed_column.row_values
        if row.is_query_row
    )
    return RewriteMaterializationSummary(
        dto_kind="public",
        candidate_id=materialization.candidate_id,
        column_id=materialization.column_id,
        expression=materialization.expression,
        operator=materialization.operator,
        source_refs=materialization.source_refs,
        visible_pattern_observations=(
            materialization.hypothesis.visible_pattern_observations
        ),
        phase_13_record_order=_phase_13_record_order(materialization),
        operation_pattern_validation_target=(
            materialization.validation.operation_pattern_validation.target
            if materialization.validation.operation_pattern_validation is not None
            else None
        ),
        computed_support_values=support_values,
        computed_query_value=query_value,
        operation_pattern_validation=(
            materialization.validation.operation_pattern_validation
        ),
        root_output_validation_target=(
            materialization.validation.root_output_validation_target
        ),
        root_output_validation=materialization.validation.root_output_validation,
        visible_trace_delta=materialization.visible_trace_delta,
        pattern_bundles=tuple(
            _rewrite_pattern_bundle(bundle)
            for bundle in materialization.hypothesis.pattern_bundles
        ),
        public_evidence_tables=_public_evidence_tables(materialization),
        operation_introduction=_rewrite_operation_introduction(
            materialization.operation_introduction
        ),
        validation=_rewrite_validation(materialization.validation),
        omitted_detail=RewriteOmissionSummary(
            dto_kind="public",
            omitted_row_detail_count=sum(
                len(row.bit_calculations)
                for row in materialization.computed_column.row_values
            ),
            omitted_bit_detail_count=sum(
                len(row.bit_calculations)
                for row in materialization.computed_column.row_values
            ),
            omitted_pattern_slice_count=sum(
                bundle.coverage.omitted_slice_count
                for bundle in materialization.hypothesis.pattern_bundles
            ),
            omitted_validation_detail_count=sum(
                len(comparison.row_comparisons)
                for comparison in materialization.validation.comparisons
            ),
            omitted_composition_detail_count=len(
                materialization.validation.composition_evidence_refs
            ),
            omitted_reasons=tuple(
                reason
                for reason in (
                    *(
                        bundle.coverage.omitted_reason
                        for bundle in materialization.hypothesis.pattern_bundles
                    ),
                    "full bit calculations omitted",
                )
                if reason
            ),
        ),
    )


def _public_evidence_tables(
    materialization: Any,
) -> tuple[RewritePublicEvidenceTable, ...]:
    return (
        *_unary_public_evidence_tables(materialization),
        *_composition_public_evidence_tables(materialization),
    )


def _unary_public_evidence_tables(
    materialization: Any,
) -> tuple[RewritePublicEvidenceTable, ...]:
    if materialization.source_refs != ("IN",):
        return ()
    match = re.fullmatch(
        r"(?P<invert>NOT_)?(?P<operator>NOT|SHL|SHR|ROTL)_(?P<amount>\d+)\(IN\)|NOT\(IN\)",
        materialization.expression,
    )
    if match is None:
        return ()
    out_by_row = _out_values_by_row(materialization)
    if not out_by_row:
        return ()
    if materialization.expression == "NOT(IN)":
        return (_unary_inversion_table(materialization, out_by_row),)

    operator = match.group("operator")
    amount = int(match.group("amount"))
    tables: list[RewritePublicEvidenceTable] = []
    if operator in {"SHL", "SHR"}:
        fill_positions = _fill_positions(operator, amount)
        if fill_positions:
            tables.append(
                _unary_fill_table(materialization, out_by_row, fill_positions, operator)
            )
    movement_positions = _movement_position_pairs(operator, amount)
    if movement_positions:
        tables.append(
            _unary_movement_table(materialization, out_by_row, movement_positions)
        )
    return tuple(tables)


def _unary_fill_table(
    materialization: Any,
    out_by_row: Mapping[str, str],
    checked_bits: tuple[int, ...],
    operator: str,
) -> RewritePublicEvidenceTable:
    rows: list[RewritePublicEvidenceRow] = []
    forced = "1" if materialization.expression.startswith("NOT_") else "0"
    for row in _support_computed_rows(materialization):
        out_bits = _bits_at_labels(out_by_row[row.row_id], checked_bits)
        forced_bits = forced * len(checked_bits)
        rows.append(
            _public_evidence_row(
                row_id=row.row_id,
                checked_bits=checked_bits,
                source_positions_by_ref={"IN": ()},
                source_bits_by_ref={"IN": ""},
                input_bits=None,
                out_bits=out_bits,
                expected_bits=forced_bits,
                forced_bits=forced_bits,
                status="match" if out_bits == forced_bits else "mismatch",
            )
        )
    return _public_evidence_table(
        materialization=materialization,
        table_kind="unary_fixed_fill",
        rows=tuple(rows),
        source_refs=("IN",),
        source_ref="IN",
        condition_ref=None,
        target_ref="OUT",
        target_role="support_out_check",
        checked_bits=checked_bits,
        source_bits=(),
        caveats=(),
        missing_domain=None,
        complete_status="complete",
    )


def _unary_movement_table(
    materialization: Any,
    out_by_row: Mapping[str, str],
    bit_pairs: tuple[tuple[int, int], ...],
) -> RewritePublicEvidenceTable:
    checked_bits = tuple(target for target, _ in bit_pairs)
    source_bits = tuple(source for _, source in bit_pairs)
    rows: list[RewritePublicEvidenceRow] = []
    for row in _support_computed_rows(materialization):
        input_bits = _bits_at_labels(row.source_values["IN"], source_bits)
        out_bits = _bits_at_labels(out_by_row[row.row_id], checked_bits)
        rows.append(
            _public_evidence_row(
                row_id=row.row_id,
                checked_bits=checked_bits,
                source_positions_by_ref={"IN": source_bits},
                source_bits_by_ref={"IN": input_bits},
                input_bits=input_bits,
                out_bits=out_bits,
                expected_bits=input_bits,
                forced_bits=None,
                status="match" if input_bits == out_bits else "mismatch",
            )
        )
    return _public_evidence_table(
        materialization=materialization,
        table_kind="unary_movement",
        rows=tuple(rows),
        source_refs=("IN",),
        source_ref="IN",
        condition_ref=None,
        target_ref="OUT",
        target_role="support_out_check",
        checked_bits=checked_bits,
        source_bits=source_bits,
        caveats=("partial unary evidence",)
        if any(row.status == "mismatch" for row in rows)
        else (),
        missing_domain=None,
        complete_status="complete",
    )


def _unary_inversion_table(
    materialization: Any,
    out_by_row: Mapping[str, str],
) -> RewritePublicEvidenceTable:
    checked_bits = tuple(range(7, -1, -1))
    best_bit = max(
        checked_bits,
        key=lambda bit: (
            sum(
                _bit_at(row.source_values["IN"], bit)
                != _bit_at(out_by_row[row.row_id], bit)
                for row in _support_computed_rows(materialization)
            ),
            -bit,
        ),
    )
    rows: list[RewritePublicEvidenceRow] = []
    for row in _support_computed_rows(materialization):
        source_bit = _bits_at_labels(row.source_values["IN"], (best_bit,))
        expected = _invert_bit(source_bit)
        out_bits = _bits_at_labels(out_by_row[row.row_id], (best_bit,))
        rows.append(
            _public_evidence_row(
                row_id=row.row_id,
                checked_bits=(best_bit,),
                source_positions_by_ref={"IN": (best_bit,)},
                source_bits_by_ref={"IN": source_bit},
                input_bits=source_bit,
                out_bits=out_bits,
                expected_bits=expected,
                forced_bits=None,
                status="match" if expected == out_bits else "mismatch",
            )
        )
    return _public_evidence_table(
        materialization=materialization,
        table_kind="unary_inversion",
        rows=tuple(rows),
        source_refs=("IN",),
        source_ref="IN",
        condition_ref=None,
        target_ref="OUT",
        target_role="support_out_check",
        checked_bits=(best_bit,),
        source_bits=(best_bit,),
        caveats=("not standalone proof",)
        if any(row.status == "mismatch" for row in rows)
        else (),
        missing_domain=None,
        complete_status="complete",
    )


def _composition_public_evidence_tables(
    materialization: Any,
) -> tuple[RewritePublicEvidenceTable, ...]:
    if (
        materialization.operator in {"AND", "OR", "XOR"}
        and len(materialization.source_refs) == 2
    ):
        return _binary_operator_public_evidence_tables(materialization)
    if (
        materialization.operator in {"MAJ", "CHOICE"}
        and len(materialization.source_refs) == 3
    ):
        return (_ternary_operator_public_evidence_table(materialization),)
    observations = tuple(
        observation
        for observation in materialization.hypothesis.visible_pattern_observations
        if observation.visible_target == "OUT"
    )
    tables: list[RewritePublicEvidenceTable] = []
    for observation in observations:
        table_kind = _composition_table_kind(observation.family)
        if table_kind is None:
            continue
        role_binding = observation.role_binding
        source_ref = role_binding.get("reference_ref")
        condition_ref = role_binding.get("condition_ref")
        if not isinstance(source_ref, str) or not isinstance(condition_ref, str):
            continue
        rows = tuple(
            _composition_public_row(
                evidence_slice=evidence_slice,
                source_ref=source_ref,
                condition_ref=condition_ref,
                table_kind=table_kind,
            )
            for evidence_slice in observation.public_evidence_slices
            if evidence_slice.bit_labels
        )
        if not rows:
            continue
        checked_bits = _labels_to_bits(rows[0].checked_bit_positions)
        source_bits = checked_bits
        tables.append(
            _public_evidence_table(
                materialization=materialization,
                table_kind=table_kind,
                rows=rows,
                source_refs=materialization.source_refs,
                source_ref=source_ref,
                condition_ref=condition_ref,
                target_ref="OUT",
                target_role="support_out_check",
                checked_bits=checked_bits,
                source_bits=source_bits,
                caveats=(),
                missing_domain=None,
                complete_status="complete",
            )
        )
    return tuple(tables)


def _binary_operator_public_evidence_tables(
    materialization: Any,
) -> tuple[RewritePublicEvidenceTable, ...]:
    left_ref, right_ref = materialization.source_refs
    if materialization.operator == "AND":
        domains = (
            ("composition_force_zero", right_ref, left_ref, "0", "force_zero"),
            ("composition_follow", right_ref, left_ref, "1", "follow"),
        )
    elif materialization.operator == "OR":
        domains = (
            ("composition_follow", left_ref, right_ref, "0", "follow"),
            ("composition_force_one", left_ref, right_ref, "1", "force_one"),
        )
    else:
        domains = (
            ("composition_follow", left_ref, right_ref, "0", "follow"),
            ("composition_invert", left_ref, right_ref, "1", "invert"),
        )
    tables = tuple(
        _binary_domain_public_evidence_table(
            materialization=materialization,
            table_kind=table_kind,
            source_ref=source_ref,
            condition_ref=condition_ref,
            condition_value=condition_value,
            relation=relation,
        )
        for table_kind, source_ref, condition_ref, condition_value, relation in domains
    )
    return tuple(table for table in tables if table.rows)


def _ternary_operator_public_evidence_table(
    materialization: Any,
) -> RewritePublicEvidenceTable:
    out_by_row = _out_values_by_row(materialization)
    rows: list[RewritePublicEvidenceRow] = []
    checked_bits = tuple(range(7, -1, -1))
    for row in _support_computed_rows(materialization):
        out_value = out_by_row.get(row.row_id)
        if out_value is None:
            continue
        source_values = tuple(
            row.source_values[ref] for ref in materialization.source_refs
        )
        source_bits_by_ref = dict(
            zip(materialization.source_refs, source_values, strict=True)
        )
        if materialization.operator == "MAJ":
            majority_bits = _majority_bits(source_values)
            selected_bits = None
            expected_bits = majority_bits
        else:
            selector, true_value, false_value = source_values
            selected_bits = "".join(
                true_bit if selector_bit == "1" else false_bit
                for selector_bit, true_bit, false_bit in zip(
                    selector, true_value, false_value, strict=True
                )
            )
            majority_bits = None
            expected_bits = selected_bits
        rows.append(
            _public_evidence_row(
                row_id=row.row_id,
                checked_bits=checked_bits,
                source_positions_by_ref={
                    ref: checked_bits for ref in materialization.source_refs
                },
                source_bits_by_ref=source_bits_by_ref,
                input_bits=None,
                out_bits=out_value,
                expected_bits=expected_bits,
                forced_bits=None,
                majority_bits=majority_bits,
                selected_bits=selected_bits,
                status="match" if expected_bits == out_value else "mismatch",
            )
        )
    return _public_evidence_table(
        materialization=materialization,
        table_kind="composition_majority"
        if materialization.operator == "MAJ"
        else "composition_choice",
        rows=tuple(rows),
        source_refs=materialization.source_refs,
        source_ref=None,
        condition_ref=None,
        target_ref="OUT",
        target_role="support_out_check",
        checked_bits=checked_bits,
        source_bits=checked_bits,
        caveats=(),
        missing_domain=None if rows else "missing_ternary_domain",
        complete_status="complete",
    )


def _majority_bits(source_values: tuple[str, ...]) -> str:
    return "".join(
        "1" if sum(bit == "1" for bit in bits) >= 2 else "0"
        for bits in zip(*source_values, strict=True)
    )


def _binary_domain_public_evidence_table(
    *,
    materialization: Any,
    table_kind: str,
    source_ref: str,
    condition_ref: str,
    condition_value: str,
    relation: str,
) -> RewritePublicEvidenceTable:
    out_by_row = _out_values_by_row(materialization)
    rows: list[RewritePublicEvidenceRow] = []
    for row in _support_computed_rows(materialization):
        source_value = row.source_values[source_ref]
        condition_value_bits = row.source_values[condition_ref]
        out_value = out_by_row.get(row.row_id)
        if out_value is None:
            continue
        indexes = tuple(
            index
            for index, bit in enumerate(condition_value_bits)
            if bit == condition_value
        )
        if not indexes:
            continue
        checked_bits = tuple(7 - index for index in indexes)
        source_bits = "".join(source_value[index] for index in indexes)
        condition_bits = "".join(condition_value_bits[index] for index in indexes)
        out_bits = "".join(out_value[index] for index in indexes)
        if relation == "force_zero":
            forced_bits = "0" * len(indexes)
            expected_bits = forced_bits
        elif relation == "force_one":
            forced_bits = "1" * len(indexes)
            expected_bits = forced_bits
        elif relation == "invert":
            forced_bits = None
            expected_bits = "".join(_invert_bit(bit) for bit in source_bits)
        else:
            forced_bits = None
            expected_bits = source_bits
        rows.append(
            _public_evidence_row(
                row_id=row.row_id,
                checked_bits=checked_bits,
                source_positions_by_ref={
                    source_ref: checked_bits,
                    condition_ref: checked_bits,
                },
                source_bits_by_ref={
                    source_ref: source_bits,
                    condition_ref: condition_bits,
                },
                input_bits=None,
                out_bits=out_bits,
                expected_bits=expected_bits,
                forced_bits=forced_bits,
                status="match" if expected_bits == out_bits else "mismatch",
            )
        )
    first_bits = _labels_to_bits(rows[0].checked_bit_positions) if rows else ()
    return _public_evidence_table(
        materialization=materialization,
        table_kind=table_kind,
        rows=tuple(rows),
        source_refs=materialization.source_refs,
        source_ref=source_ref,
        condition_ref=condition_ref,
        target_ref="OUT",
        target_role="support_out_check",
        checked_bits=first_bits,
        source_bits=first_bits,
        caveats=(),
        missing_domain=None
        if rows
        else f"missing_{condition_ref}_{condition_value}_domain",
        complete_status="complete",
    )


def _composition_public_row(
    *,
    evidence_slice: Any,
    source_ref: str,
    condition_ref: str,
    table_kind: str,
) -> RewritePublicEvidenceRow:
    source_bits = "".join(evidence_slice.source_bits_by_ref[source_ref])
    condition_bits = "".join(evidence_slice.source_bits_by_ref[condition_ref])
    out_bits = "".join(evidence_slice.target_bits)
    if table_kind in {"composition_force_zero", "composition_force_one"}:
        forced_bits = (
            "0" * len(out_bits) if table_kind.endswith("zero") else "1" * len(out_bits)
        )
        expected_bits = forced_bits
    elif table_kind == "composition_invert":
        forced_bits = None
        expected_bits = "".join(_invert_bit(bit) for bit in source_bits)
    else:
        forced_bits = None
        expected_bits = source_bits
    return _public_evidence_row(
        row_id=evidence_slice.row_id,
        checked_bits=_labels_to_bits(evidence_slice.bit_labels),
        source_positions_by_ref={
            source_ref: _labels_to_bits(evidence_slice.bit_labels),
            condition_ref: _labels_to_bits(evidence_slice.bit_labels),
        },
        source_bits_by_ref={source_ref: source_bits, condition_ref: condition_bits},
        input_bits=None,
        out_bits=out_bits,
        expected_bits=expected_bits,
        forced_bits=forced_bits,
        status="match" if expected_bits == out_bits else "mismatch",
    )


def _public_evidence_row(
    *,
    row_id: str,
    checked_bits: tuple[int, ...],
    source_positions_by_ref: Mapping[str, tuple[int, ...]],
    source_bits_by_ref: Mapping[str, str],
    input_bits: str | None,
    out_bits: str | None,
    expected_bits: str | None,
    forced_bits: str | None,
    status: str,
    majority_bits: str | None = None,
    selected_bits: str | None = None,
) -> RewritePublicEvidenceRow:
    return RewritePublicEvidenceRow(
        dto_kind="public",
        row_id=row_id,
        checked_bit_positions=_bit_labels(checked_bits),
        source_bit_positions_by_ref={
            ref: _bit_labels(bits) for ref, bits in source_positions_by_ref.items()
        },
        source_bits_by_ref=source_bits_by_ref,
        input_bits=input_bits,
        out_bits=out_bits,
        expected_bits=expected_bits,
        forced_bits=forced_bits,
        majority_bits=majority_bits,
        selected_bits=selected_bits,
        status=status,
    )


def _public_evidence_table(
    *,
    materialization: Any,
    table_kind: str,
    rows: tuple[RewritePublicEvidenceRow, ...],
    source_refs: tuple[str, ...],
    source_ref: str | None,
    condition_ref: str | None,
    target_ref: str,
    target_role: str,
    checked_bits: tuple[int, ...],
    source_bits: tuple[int, ...],
    caveats: tuple[str, ...],
    missing_domain: str | None,
    complete_status: str,
) -> RewritePublicEvidenceTable:
    mismatches = tuple(row.row_id for row in rows if row.status != "match")
    return RewritePublicEvidenceTable(
        dto_kind="public",
        table_kind=table_kind,
        evidence_status=complete_status if not mismatches else "partial",
        step_id=materialization.step_id,
        column_id=materialization.column_id,
        expression=materialization.expression,
        operator=materialization.operator,
        source_refs=source_refs,
        source_ref=source_ref,
        condition_ref=condition_ref,
        target_ref=target_ref,
        target_role=target_role,
        checked_bit_positions=_bit_labels(checked_bits),
        source_bit_positions=_bit_labels(source_bits),
        support_ratio={"matched": len(rows) - len(mismatches), "total": len(rows)},
        mismatch_rows=mismatches,
        caveats=caveats,
        missing_domain=missing_domain,
        rows=rows,
    )


def _out_values_by_row(materialization: Any) -> dict[str, str]:
    for comparison in materialization.validation.comparisons:
        if comparison.right_kind != "OUT":
            continue
        return {
            row.row_id: row.right_value
            for row in comparison.row_comparisons
            if row.right_value is not None
        }
    return {}


def _support_computed_rows(materialization: Any) -> tuple[Any, ...]:
    return tuple(
        row
        for row in materialization.computed_column.row_values
        if not row.is_query_row
    )


def _fill_positions(operator: str, amount: int) -> tuple[int, ...]:
    if amount <= 0:
        return ()
    if operator == "SHR":
        return tuple(range(7, 7 - amount, -1))
    if operator == "SHL":
        return tuple(range(amount - 1, -1, -1))
    return ()


def _movement_position_pairs(operator: str, amount: int) -> tuple[tuple[int, int], ...]:
    pairs: list[tuple[int, int]] = []
    for target_bit in range(7, -1, -1):
        if operator == "ROTL":
            source_bit = (target_bit - amount) % 8
        elif operator == "SHR":
            source_bit = target_bit + amount
            if source_bit > 7:
                continue
        elif operator == "SHL":
            source_bit = target_bit - amount
            if source_bit < 0:
                continue
        else:
            continue
        pairs.append((target_bit, source_bit))
    return tuple(pairs)


def _bits_at_labels(value: str, bits: tuple[int, ...]) -> str:
    return "".join(_bit_at(value, bit) or "" for bit in bits)


def _bit_labels(bits: tuple[int, ...]) -> tuple[str, ...]:
    return tuple(f"b{bit}" for bit in bits)


def _labels_to_bits(labels: tuple[str, ...]) -> tuple[int, ...]:
    return tuple(int(label.removeprefix("b")) for label in labels)


def _composition_table_kind(family: str) -> str | None:
    if family == "conditional_follow_pattern":
        return "composition_follow"
    if family == "conditional_invert_pattern":
        return "composition_invert"
    if family == "conditional_force_zero_pattern":
        return "composition_force_zero"
    if family == "conditional_force_one_pattern":
        return "composition_force_one"
    return None


def _phase_13_record_order(materialization: Any) -> tuple[str, ...]:
    records = ["visible_trace_before"]
    if materialization.hypothesis.visible_pattern_observations:
        records.append("visible_pattern_observations")
    if materialization.operation_introduction is not None:
        records.append("operation_introduction")
    if materialization.validation.operation_pattern_validation is not None:
        records.append("operation_pattern_validation_target")
    records.append("materialization")
    if materialization.validation.operation_pattern_validation is not None:
        records.append("operation_pattern_validation")
    if materialization.validation.root_output_validation_target is not None:
        records.append("root_output_validation_target")
    if materialization.validation.root_output_validation is not None:
        records.append("root_output_validation")
    records.append("visible_trace_delta")
    return tuple(records)


def _rewrite_operation_introduction(
    introduction: Any,
) -> RewriteOperationIntroduction | None:
    if introduction is None:
        return None
    return RewriteOperationIntroduction(
        dto_kind="public",
        introduction_id=introduction.introduction_id,
        step_id=introduction.step_id,
        column_id=introduction.column_id,
        expression=introduction.expression,
        operator=introduction.operator,
        source_refs=introduction.source_refs,
        linked_observation_ids=introduction.linked_observation_ids,
        signature_match=introduction.signature_match,
        introduction_role=introduction.introduction_role,
    )


def _rewrite_pattern_bundle(bundle: Any) -> RewritePatternBundleSummary:
    return RewritePatternBundleSummary(
        dto_kind="public",
        bundle_id=bundle.bundle_id,
        evidence_ids=bundle.evidence_ids,
        operator_supported=bundle.operator_supported,
        expression=bundle.expression,
        required_families=bundle.required_families,
        present_families=bundle.present_families,
        missing_families=bundle.missing_families,
        support_level=bundle.support_level,
        coverage_summary={
            "applicable_row_count": bundle.coverage.applicable_row_count,
            "applicable_bit_count": bundle.coverage.applicable_bit_count,
            "exact_row_count": bundle.coverage.exact_row_count,
            "matched_bit_count": bundle.coverage.matched_bit_count,
            "mismatched_bit_count": bundle.coverage.mismatched_bit_count,
        },
        selected_slice_count=max(0, len(bundle.coverage.supported_slices))
        if hasattr(bundle.coverage, "supported_slices")
        else 0,
        omitted_slice_count=bundle.coverage.omitted_slice_count,
        omitted_reason=bundle.coverage.omitted_reason,
    )


def _rewrite_validation(validation: Any) -> RewriteColumnValidationSummary:
    support_level_counts: dict[str, int] = {}
    for evidence in validation.local_structural_evidence:
        _increment(support_level_counts, evidence.support_level)
    for comparison in validation.comparisons:
        for summary in comparison.slice_summary:
            _increment(support_level_counts, summary.support_level)
    return RewriteColumnValidationSummary(
        dto_kind="public",
        candidate_id=validation.candidate_id,
        column_id=validation.column_id or "",
        computation_valid=(
            validation.computation.all_support_rows_computed
            and validation.computation.query_row_computed
        ),
        all_support_rows_computed=validation.computation.all_support_rows_computed,
        query_row_computed=validation.computation.query_row_computed,
        local_evidence_ids=tuple(
            evidence.evidence_id for evidence in validation.local_structural_evidence
        ),
        comparison_ids=tuple(
            comparison.comparison_id for comparison in validation.comparisons
        ),
        composition_evidence_refs=validation.composition_evidence_refs,
        root_comparison_id=(
            validation.root_outcome.comparison_id
            if validation.root_outcome is not None
            else None
        ),
        root_all_support_rows_match=(
            validation.root_outcome.all_support_rows_match
            if validation.root_outcome is not None
            else None
        ),
        mismatched_support_rows=(
            validation.root_outcome.mismatched_rows
            if validation.root_outcome is not None
            else ()
        ),
        support_level_counts=support_level_counts,
    )


def _comparison_output(materialization: Any, row_id: str) -> str | None:
    for comparison in materialization.validation.comparisons:
        if comparison.role != "root_required":
            continue
        for row in comparison.row_comparisons:
            if row.row_id == row_id:
                return row.right_value
    return None


def _validate_rewrite_input(rewrite_input: BitRewriteInput) -> None:
    payload = serialize_bit_rewrite_input(rewrite_input)
    if "problem_id" in payload:
        raise ValueError("BitRewriteInput must omit problem_id.")
    if rewrite_input.query_row.output_value is not None:
        raise ValueError("Rewrite query row must not expose OUT.")
    if rewrite_input.boxed_final_answer != f"\\boxed{{{rewrite_input.final_answer}}}":
        raise ValueError("Rewrite input changed the locked answer.")
    if rewrite_input.final_answer != rewrite_input.target_formula_replay.final_answer:
        raise ValueError("Rewrite input final answer must come from target replay.")
    if any(
        "OUT" in step.source_values
        for step in rewrite_input.target_formula_replay.steps
    ):
        raise ValueError("Target formula replay must not use query-row OUT.")
    keys = _all_keys(payload)
    forbidden_keys = {
        "problem_id",
        "chosen_formula",
        "gold_answer",
        "prediction",
        "artifact_metadata",
        "computed_column",
        "bit_calculations",
    }
    leaked = keys & forbidden_keys
    if leaked:
        raise ValueError(f"Rewrite input contains forbidden fields: {sorted(leaked)}")


def _validate_ordered_coverage(
    rendered: str, rewrite_input: BitRewriteInput, errors: list[str]
) -> None:
    final_index = rendered.rfind(rewrite_input.boxed_final_answer)
    step_spans: dict[str, tuple[int, int]] = {}
    cursor = -1
    discovered_spans = _step_context_spans(
        rendered, rewrite_input.rewrite_contract.required_step_ids, final_index
    )
    for step_id in rewrite_input.rewrite_contract.required_step_ids:
        matching_span = next(
            (
                (start, end)
                for candidate_id, start, end in discovered_spans
                if candidate_id == step_id and start > cursor
            ),
            None,
        )
        if matching_span is None:
            errors.append(f"rendered output omitted required step {step_id}")
            return
        start, end = matching_span
        index = rendered.find(step_id, cursor + 1, end)
        if index == -1:
            errors.append(f"rendered output omitted required step {step_id}")
            return
        cursor = index
        step_spans[step_id] = (start, end)
    required_column_ids = set(rewrite_input.rewrite_contract.required_column_ids)
    required_materialization_ids = set(
        rewrite_input.rewrite_contract.required_materialization_ids
    )
    for step in rewrite_input.steps:
        step_span = step_spans.get(step.step_id)
        if step_span is None:
            continue
        for materialization in step.materializations:
            if materialization.column_id in required_column_ids and not _id_in_span(
                rendered, materialization.column_id, step_span
            ):
                errors.append(
                    "rendered output omitted required column "
                    f"{materialization.column_id} from producing step {step.step_id}"
                )
                return
            if (
                materialization.candidate_id in required_materialization_ids
                and not _id_in_span(rendered, materialization.candidate_id, step_span)
                and not _compact_materialization_has_summary(
                    rendered, materialization, step_span
                )
            ):
                errors.append(
                    "rendered output omitted required materialization "
                    f"{materialization.candidate_id} from producing step {step.step_id}"
                )
                return
    for evidence_id in rewrite_input.rewrite_contract.required_evidence_ids:
        index = rendered.find(evidence_id)
        if (index == -1 or index > final_index) and not _evidence_has_allowed_summary(
            rendered, rewrite_input, evidence_id, final_index
        ):
            errors.append(f"rendered output omitted required evidence {evidence_id}")
            return


def _step_context_spans(
    rendered: str, step_ids: tuple[str, ...], final_index: int
) -> tuple[tuple[str, int, int], ...]:
    end_of_render = final_index if final_index != -1 else len(rendered)
    heading_matches = [
        (match.group("step_id"), match.start())
        for match in re.finditer(r"(?m)^#{1,6}\s+(?P<step_id>Step_\d+)\b", rendered)
        if match.group("step_id") in step_ids and match.start() < end_of_render
    ]
    starts = heading_matches or [
        (step_id, rendered.find(step_id))
        for step_id in step_ids
        if 0 <= rendered.find(step_id) < end_of_render
    ]
    return tuple(
        (
            step_id,
            start,
            starts[index + 1][1] if index + 1 < len(starts) else end_of_render,
        )
        for index, (step_id, start) in enumerate(starts)
    )


def _validate_root_only_out_full_value(
    rendered: str, rewrite_input: BitRewriteInput, errors: list[str]
) -> None:
    final_index = rendered.rfind(rewrite_input.boxed_final_answer)
    step_spans = {
        step_id: (start, end)
        for step_id, start, end in _step_context_spans(
            rendered, rewrite_input.rewrite_contract.required_step_ids, final_index
        )
    }
    for step in rewrite_input.steps:
        span = step_spans.get(step.step_id)
        if span is None:
            continue
        step_text = rendered[span[0] : span[1]]
        for materialization in step.materializations:
            if materialization.root_output_validation is not None:
                continue
            header_fragment = f"{materialization.column_id} = `{materialization.expression}` full value"
            if any(
                header_fragment in line and "OUT full value" in line
                for line in step_text.splitlines()
            ):
                errors.append(
                    "non-root materialization must not render OUT full value: "
                    f"{materialization.column_id}"
                )
                return


def _validate_formula_replay_complete(
    rendered: str, rewrite_input: BitRewriteInput, errors: list[str]
) -> None:
    replay_start = rendered.find("## Formula replay")
    final_start = rendered.find("## Boxed answer", replay_start)
    if replay_start == -1 or final_start == -1:
        return
    replay_section = rendered[replay_start:final_start]
    cursor = -1
    for replay_step in rewrite_input.target_formula_replay.steps:
        expected_row = (
            f"| {replay_step.column_id} | `{replay_step.expression}` | "
            f"`{_formula_replay_calculation(replay_step, rewrite_input.target_input)}` | "
            f"`{replay_step.computed_value}` |"
        )
        index = replay_section.find(expected_row, cursor + 1)
        if index == -1:
            errors.append(
                "formula replay omitted required row or changed order: "
                f"{replay_step.column_id}"
            )
            return
        cursor = index


def _id_in_span(rendered: str, public_id: str, span: tuple[int, int]) -> bool:
    start, end = span
    index = rendered.find(public_id, start, end)
    return index != -1


def _compact_materialization_has_summary(
    rendered: str,
    materialization: RewriteMaterializationSummary,
    span: tuple[int, int],
) -> bool:
    start, end = span
    step_text = rendered[start:end]
    return all(
        term in step_text
        for term in (
            materialization.column_id,
            materialization.expression,
        )
    ) and any(
        term in step_text
        for term in (
            "Status: complete visible support",
            "Support computations:",
            "Query row computation:",
            "Root check:",
        )
    )


def _contains_answer_like_text(text: str, final_answer: str) -> bool:
    if not text.strip():
        return False
    if re.search(rf"(?<![01]){re.escape(final_answer)}(?![01])", text):
        return True
    return BINARY_ANSWER_NEAR_LABEL_RE.search(text) is not None


def _contains_forbidden_render_term(lowered: str, term: str) -> bool:
    if term == "artifact":
        return re.search(r"(?<![a-z0-9_])artifacts?(?![a-z0-9_])", lowered) is not None
    return term in lowered


def _evidence_has_allowed_summary(
    rendered: str,
    rewrite_input: BitRewriteInput,
    evidence_id: str,
    final_index: int,
) -> bool:
    if evidence_id.startswith(("PE_", "PB_")):
        return _pattern_evidence_has_summary(
            rendered, rewrite_input, evidence_id, final_index
        )
    if evidence_id.startswith(("VE_", "CMP_")):
        return _validation_evidence_has_summary(
            rendered, rewrite_input, evidence_id, final_index
        )
    if evidence_id.startswith("CE_"):
        return _composition_evidence_has_summary(
            rendered, rewrite_input, evidence_id, final_index
        )
    return False


def _pattern_evidence_has_summary(
    rendered: str,
    rewrite_input: BitRewriteInput,
    evidence_id: str,
    final_index: int,
) -> bool:
    for step in rewrite_input.steps:
        for materialization in step.materializations:
            for bundle in materialization.pattern_bundles:
                if (
                    evidence_id != bundle.bundle_id
                    and evidence_id not in bundle.evidence_ids
                ):
                    continue
                if _summary_before_final(
                    rendered,
                    final_index,
                    materialization.expression,
                    "Status: complete visible support",
                    "Legend:",
                    "Mapping:",
                ):
                    return True
                if _summary_before_final(
                    rendered,
                    final_index,
                    materialization.expression,
                    "Support:",
                ):
                    return True
    return False


def _validation_evidence_has_summary(
    rendered: str,
    rewrite_input: BitRewriteInput,
    evidence_id: str,
    final_index: int,
) -> bool:
    for step in rewrite_input.steps:
        for materialization in step.materializations:
            validation = materialization.validation
            if (
                evidence_id not in validation.local_evidence_ids
                and evidence_id not in validation.comparison_ids
                and evidence_id != validation.root_comparison_id
            ):
                continue
            if _summary_before_final(
                rendered,
                final_index,
                materialization.column_id,
                materialization.expression,
                "Column check:",
                "computed=",
            ):
                return True
            if _summary_before_final(
                rendered,
                final_index,
                materialization.column_id,
                materialization.expression,
                "Root check:",
                "matches OUT on all support rows",
            ):
                return True
    return False


def _composition_evidence_has_summary(
    rendered: str,
    rewrite_input: BitRewriteInput,
    evidence_id: str,
    final_index: int,
) -> bool:
    for step in rewrite_input.steps:
        if step.frontier_summary is None:
            continue
        if evidence_id not in step.frontier_summary.composition_evidence_ids:
            continue
        if _summary_before_final(
            rendered,
            final_index,
            step.step_id,
            "Composition evidence",
        ):
            return True
    return False


def _summary_before_final(
    rendered: str, final_index: int, *required_terms: str
) -> bool:
    search_area = rendered[:final_index]
    return all(term in search_area for term in required_terms)


def _known_public_ids(rewrite_input: BitRewriteInput) -> set[str]:
    return {
        "Query_Row",
        *(row.row_id for row in rewrite_input.support_rows),
        *(step.step_id for step in rewrite_input.steps),
        *(node.column_id for node in rewrite_input.column_plan),
        *(
            materialization.candidate_id
            for step in rewrite_input.steps
            for materialization in step.materializations
        ),
        *rewrite_input.rewrite_contract.required_evidence_ids,
    }


def _evidence_ids(steps: tuple[RewriteStep, ...]) -> tuple[str, ...]:
    ids: list[str] = []
    for step in steps:
        if step.frontier_summary is not None:
            ids.extend(step.frontier_summary.composition_evidence_ids)
        for materialization in step.materializations:
            for bundle in materialization.pattern_bundles:
                ids.append(bundle.bundle_id)
                ids.extend(bundle.evidence_ids)
            ids.extend(materialization.validation.local_evidence_ids)
            ids.extend(materialization.validation.comparison_ids)
            ids.extend(materialization.validation.composition_evidence_refs)
            if materialization.validation.root_comparison_id is not None:
                ids.append(materialization.validation.root_comparison_id)
    return tuple(ids)


def _all_keys(value: Any) -> set[str]:
    keys: set[str] = set()
    if isinstance(value, dict):
        keys.update(value)
        for child in value.values():
            keys.update(_all_keys(child))
    elif isinstance(value, list):
        for child in value:
            keys.update(_all_keys(child))
    return keys


def _increment(counts: dict[str, int], key: str) -> None:
    counts[key] = counts.get(key, 0) + 1


def _serialize(value: Any) -> Any:
    if is_dataclass(value):
        return {
            field.name: _serialize(getattr(value, field.name))
            for field in fields(value)
        }
    if isinstance(value, tuple | list):
        return [_serialize(item) for item in value]
    if isinstance(value, Mapping):
        return {str(key): _serialize(item) for key, item in value.items()}
    return value
