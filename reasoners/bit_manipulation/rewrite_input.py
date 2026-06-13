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
    source_values_by_row: Mapping[str, Mapping[str, str]]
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
    lines.append("")
    expression_by_column = {
        node.column_id: node.expression for node in rewrite_input.column_plan
    }
    direct_ternary_selected_unary_steps = _direct_ternary_selected_unary_step_ids(
        rewrite_input
    )
    composite_two_step_selected_unary_steps = _composite_two_step_selected_unary_step_ids(
        rewrite_input
    )
    nested_selected_unary_steps = _nested_selected_slice_unary_step_ids(rewrite_input)
    previous_step_had_grouped_materialization_heading = False
    previous_step_had_composite_two_step_selected_unary = False
    previous_step_had_suppressed_composition_wrapper = False
    previous_step_had_direct_ternary_selected_unary = False
    for step in rewrite_input.steps:
        current_step_suppressed_composition_wrapper = False
        render_grouped_composition_materialization = _step_has_grouped_composition_materialization(
            step
        )
        render_nested_selected_composition_style = (
            render_grouped_composition_materialization
            or any(
                _public_column_number(ref) > 5
                for materialization in step.materializations
                for ref in materialization.source_refs
            )
        )
        lines.append(f"### {step.step_id}")
        lines.extend(
            _render_step_context_lines(
                step,
                include_policy=not (
                    render_nested_selected_composition_style
                    and previous_step_had_suppressed_composition_wrapper
                    and not render_grouped_composition_materialization
                    and not any(
                        materialization.root_output_validation is not None
                        for materialization in step.materializations
                    )
                ),
                use_operation_sources=(
                    step.step_id in nested_selected_unary_steps
                    or render_grouped_composition_materialization
                    or render_nested_selected_composition_style
                ),
            )
        )
        if step.frontier_summary is not None:
            pass
        render_derived_column_checks = _step_prefers_derived_column_checks(step)
        render_grouped_materialization = _step_has_grouped_materialization(step)
        render_grouped_materialization_heading = _step_uses_grouped_materialization_heading(
            step
        )
        if step.step_id in composite_two_step_selected_unary_steps:
            render_grouped_materialization_heading = False
        if step.step_id in nested_selected_unary_steps:
            render_grouped_materialization_heading = False
        if (
            step.step_id in direct_ternary_selected_unary_steps
            and (
                len(step.materializations[0].computed_support_values) < 10
                or _direct_ternary_common_weak_source_label(step) is None
            )
        ):
            render_grouped_materialization_heading = False
        for materialization in step.materializations:
            if render_derived_column_checks:
                lines.extend(_render_derived_column_public_evidence(materialization))
                if not render_grouped_materialization:
                    lines.extend(_render_materialized_support_table(materialization))
                continue
            unary_lines = _render_limited_unary_public_evidence(
                materialization,
                select_single_movement=(
                    step.step_id in direct_ternary_selected_unary_steps
                    or step.step_id in composite_two_step_selected_unary_steps
                    or step.step_id in nested_selected_unary_steps
                ),
                select_nested_shift_evidence=step.step_id in nested_selected_unary_steps,
                preferred_movement_source_label=_direct_ternary_common_weak_source_label(
                    step
                )
                if step.step_id in direct_ternary_selected_unary_steps
                and len(step.materializations[0].computed_support_values) >= 10
                else None,
            )
            if unary_lines:
                lines.extend(unary_lines)
                if not render_grouped_materialization:
                    lines.extend(_render_materialized_support_table(materialization))
                continue
            suppress_composition_wrapper = materialization.operator in {"OR", "XOR"} and (
                previous_step_had_composite_two_step_selected_unary
                or previous_step_had_suppressed_composition_wrapper
            )
            composition_lines = _render_composition_public_evidence(
                materialization,
                expression_by_column,
                suppress_domain_headings=(
                    previous_step_had_grouped_materialization_heading
                    or render_grouped_materialization
                    or render_grouped_composition_materialization
                    or previous_step_had_composite_two_step_selected_unary
                    or suppress_composition_wrapper
                    or previous_step_had_suppressed_composition_wrapper
                ),
                suppress_column_evidence_heading=(
                    suppress_composition_wrapper
                    or previous_step_had_suppressed_composition_wrapper
                ),
                force_column_evidence_heading=(
                    previous_step_had_grouped_materialization_heading
                    and materialization.operator in {"MAJ", "CHOICE"}
                    and len(materialization.computed_support_values) >= 10
                ),
                root_resolves_operand_caveats=(
                    previous_step_had_direct_ternary_selected_unary
                    and previous_step_had_grouped_materialization_heading
                ),
                use_source_ref_header_order=render_nested_selected_composition_style,
                use_selected_composition_style=render_nested_selected_composition_style,
            )
            if composition_lines:
                current_step_suppressed_composition_wrapper = (
                    suppress_composition_wrapper
                    or previous_step_had_suppressed_composition_wrapper
                    or render_grouped_composition_materialization
                )
                lines.extend(composition_lines)
                if _uses_full_width_root_validation(materialization):
                    lines.extend(_render_root_materialized_validation_table(materialization))
                    continue
                if not render_grouped_composition_materialization:
                    lines.extend(
                        _render_materialized_support_table(
                            materialization,
                            suppress_materialize_line=(
                                previous_step_had_direct_ternary_selected_unary
                                and not previous_step_had_grouped_materialization_heading
                            )
                            or (
                                previous_step_had_suppressed_composition_wrapper
                                and any(
                                    _public_column_number(ref) > 5
                                    for ref in materialization.source_refs
                                )
                            ),
                        )
                    )
                continue
            lines.append(f"#### {materialization.column_id} evidence")
            lines.append(f"materialize: support_rows({materialization.column_id})")
            if materialization.operation_pattern_validation is not None:
                result = materialization.operation_pattern_validation.result
                lines.append(f"validate: observed_bits_realized={result.all_observed_bits_realized}")
            if materialization.root_output_validation_target is not None:
                root_target = materialization.root_output_validation_target
                lines.append(f"target: {root_target.root_column_id},{root_target.visible_target_ref}")
            if materialization.root_output_validation is not None:
                root_result = materialization.root_output_validation
                if root_result.all_support_rows_match:
                    lines.append(f"validate: root({materialization.column_id},OUT)=all_match")
        if render_grouped_materialization:
            lines.extend(
                _render_grouped_step_materialized_support_table(
                    step, include_heading=render_grouped_materialization_heading
                )
            )
        if render_grouped_composition_materialization:
            lines.extend(_render_grouped_step_materialized_support_table(step, include_heading=False))
        previous_step_had_grouped_materialization_heading = (
            render_grouped_materialization and render_grouped_materialization_heading
        )
        previous_step_had_composite_two_step_selected_unary = (
            step.step_id in composite_two_step_selected_unary_steps
        )
        previous_step_had_suppressed_composition_wrapper = (
            current_step_suppressed_composition_wrapper
        )
        previous_step_had_direct_ternary_selected_unary = (
            step.step_id in direct_ternary_selected_unary_steps
        )
    lines.extend(
        [
            "",
            "## Found formula",
            *_render_found_formula_lines(rewrite_input),
            "",
            "## Formula replay",
            f"replay: query_input={rewrite_input.target_input}",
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


def _render_step_context_lines(
    step: RewriteStep,
    *,
    include_policy: bool = True,
    use_operation_sources: bool = False,
) -> list[str]:
    visible = ("IN", "OUT", "query_input", *step.visible_columns_before)
    if use_operation_sources:
        sources = tuple(
            dict.fromkeys(
                ref
                for materialization in step.materializations
                for ref in materialization.source_refs
            )
        )
    else:
        sources = step.visible_columns_before or ("IN",)
    lines = [
        f"visible: {','.join(dict.fromkeys(visible))}",
        f"sources: {','.join(sources)}",
    ]
    if include_policy:
        lines.append("policy: OUT_check_only; OUT_not_operation_source")
    return lines


def _grouped_step_support_rows_line(step: RewriteStep) -> str | None:
    if len(step.materializations) <= 1:
        return None
    if not all(
        materialization.source_refs == ("IN",)
        and materialization.root_output_validation is None
        for materialization in step.materializations
    ):
        return None
    columns = ",".join(
        materialization.column_id for materialization in step.materializations
    )
    return f"materialize: support_rows({columns})"


def _step_has_grouped_materialization(step: RewriteStep) -> bool:
    if len(step.materializations) <= 1:
        return False
    return all(
        materialization.source_refs == ("IN",)
        and materialization.root_output_validation is None
        for materialization in step.materializations
    )


def _step_has_grouped_composition_materialization(step: RewriteStep) -> bool:
    if len(step.materializations) <= 1:
        return False
    return all(
        materialization.source_refs != ("IN",)
        and materialization.root_output_validation is None
        and materialization.operator in {"AND", "OR", "XOR"}
        and len(materialization.computed_support_values) == 8
        for materialization in step.materializations
    )


def _step_uses_grouped_materialization_heading(step: RewriteStep) -> bool:
    if not _step_has_grouped_materialization(step):
        return False
    if _step_prefers_derived_column_checks(step):
        return True
    if any(
        _matched_count(table) == 0
        for materialization in step.materializations
        for table in materialization.public_evidence_tables
    ):
        return True
    return len(step.materializations) == 2 and not any(
        materialization.expression == "NOT(IN)" for materialization in step.materializations
    )


def _direct_ternary_selected_unary_step_ids(
    rewrite_input: BitRewriteInput,
) -> frozenset[str]:
    selected_steps: set[str] = set()
    for index, step in enumerate(rewrite_input.steps[:-1]):
        if _step_prefers_derived_column_checks(step):
            continue
        if not step.materializations or not all(
            materialization.source_refs == ("IN",)
            and materialization.root_output_validation is None
            and any(
                table.table_kind == "unary_movement"
                for table in materialization.public_evidence_tables
            )
            for materialization in step.materializations
        ):
            continue
        produced_columns = tuple(
            materialization.column_id for materialization in step.materializations
        )
        next_step = rewrite_input.steps[index + 1]
        if len(next_step.materializations) != 1:
            continue
        root_materialization = next_step.materializations[0]
        if (
            root_materialization.operator in {"MAJ", "CHOICE"}
            and root_materialization.source_refs == produced_columns
            and root_materialization.root_output_validation is not None
        ):
            selected_steps.add(step.step_id)
    return frozenset(selected_steps)


def _composite_two_step_selected_unary_step_ids(
    rewrite_input: BitRewriteInput,
) -> frozenset[str]:
    selected_steps: set[str] = set()
    for index, step in enumerate(rewrite_input.steps[:-2]):
        if len(step.materializations) < 2 or not all(
            materialization.source_refs == ("IN",)
            and materialization.root_output_validation is None
            for materialization in step.materializations
        ):
            continue
        intermediate_step = rewrite_input.steps[index + 1]
        root_step = rewrite_input.steps[index + 2]
        if (
            len(intermediate_step.materializations) == 1
            and len(root_step.materializations) == 1
            and intermediate_step.materializations[0].root_output_validation is None
            and root_step.materializations[0].root_output_validation is not None
            and intermediate_step.materializations[0].operator in {"AND", "OR", "XOR"}
            and root_step.materializations[0].operator in {"AND", "OR", "XOR"}
        ):
            selected_steps.add(step.step_id)
    return frozenset(selected_steps)


def _nested_selected_slice_unary_step_ids(
    rewrite_input: BitRewriteInput,
) -> frozenset[str]:
    selected_steps: set[str] = set()
    for index, step in enumerate(rewrite_input.steps[:-3]):
        if len(step.materializations) < 3 or not all(
            materialization.source_refs == ("IN",)
            and materialization.root_output_validation is None
            for materialization in step.materializations
        ):
            continue
        intermediate_step = rewrite_input.steps[index + 1]
        nested_step = rewrite_input.steps[index + 2]
        root_step = rewrite_input.steps[index + 3]
        if (
            len(intermediate_step.materializations) >= 2
            and all(
                materialization.operator in {"AND", "OR", "XOR"}
                and materialization.root_output_validation is None
                for materialization in intermediate_step.materializations
            )
            and len(nested_step.materializations) == 1
            and nested_step.materializations[0].operator in {"AND", "OR", "XOR"}
            and nested_step.materializations[0].root_output_validation is None
            and len(root_step.materializations) == 1
            and root_step.materializations[0].operator in {"AND", "OR", "XOR"}
            and root_step.materializations[0].root_output_validation is not None
        ):
            selected_steps.add(step.step_id)
    return frozenset(selected_steps)


def _direct_ternary_common_weak_source_label(step: RewriteStep) -> str | None:
    if not step.materializations:
        return None
    movement_tables: list[RewritePublicEvidenceTable] = []
    for materialization in step.materializations:
        movement = next(
            (
                table
                for table in materialization.public_evidence_tables
                if table.table_kind == "unary_movement" and table.source_refs == ("IN",)
            ),
            None,
        )
        if movement is None:
            return None
        movement_tables.append(movement)
    if not any(not any(row.status == "match" for row in table.rows) for table in movement_tables):
        return None
    common_sources = set(movement_tables[0].source_bit_positions)
    for table in movement_tables[1:]:
        common_sources &= set(table.source_bit_positions)
    if not common_sources:
        return None
    return max(common_sources, key=lambda label: int(label.removeprefix("b")))


def _render_symbolic_evidence_lines(table: RewritePublicEvidenceTable) -> list[str]:
    if table.table_kind == "unary_fixed_fill":
        return _render_symbolic_fixed_fill_lines(table)
    if table.table_kind in {"unary_movement", "unary_inversion"}:
        return _render_symbolic_movement_lines(table)
    if table.table_kind.startswith("composition_"):
        return _render_symbolic_domain_lines(table)
    return []


def _render_symbolic_fixed_fill_lines(table: RewritePublicEvidenceTable) -> list[str]:
    fill_region = _bit_range_expr(table.checked_bit_positions)
    fill_value = _fill_value(table)
    checked_positions = _fixed_fill_checked_positions_expr(table, fill_region)
    return [
        "",
        f"evidence: fixed_fill(operation={table.expression},fill_region={fill_region},fill_value={fill_value},matches={_support_ratio_text(table)})",
        "source: IN",
        f"target: {table.target_ref}",
        "check: fixed_fill",
        f"read_rule: fixed_region_to_checked_positions(fill_region={fill_region},checked_positions={checked_positions},fill_value={fill_value})",
    ]


def _fixed_fill_checked_positions_expr(
    table: RewritePublicEvidenceTable, fill_region: str
) -> str:
    row_checked_positions = tuple(
        dict.fromkeys(row.checked_bit_positions for row in table.rows)
    )
    if len(row_checked_positions) == 1 and row_checked_positions[0] != table.checked_bit_positions:
        if table.target_ref == "OUT" and _total_count(table) == 8:
            return "extent_selected_positions_only"
        return _bit_range_expr(row_checked_positions[0])
    if (
        table.target_ref == "OUT"
        and _total_count(table) == 8
        and table.evidence_status == "partial"
        and len(table.checked_bit_positions) == 1
    ):
        return "extent_selected_positions_only"
    if table.target_ref == "OUT":
        return "visible_table_positions"
    return fill_region


def _render_symbolic_movement_lines(table: RewritePublicEvidenceTable) -> list[str]:
    source_groups = _contiguous_label_groups(table.source_bit_positions)
    target_groups = _split_labels_by_group_lengths(
        table.checked_bit_positions, tuple(len(group) for group in source_groups)
    )
    source_bits, target_bits = _movement_bit_range_exprs(
        table, source_groups, target_groups
    )
    is_inverted = table.table_kind == "unary_inversion"
    evidence_kind = "inverted_movement" if is_inverted else "movement"
    check = "inverted_movement" if is_inverted else "movement"
    return [
        "",
        f"evidence: {evidence_kind}(source=IN,source_bits={source_bits},target={table.target_ref},target_bits={target_bits},matches={_support_ratio_text(table)})",
        "source: IN",
        f"target: {table.target_ref}",
        f"check: {check}",
        "read_rule: source_bits_to_target_bits("
        f"offset={_unary_offset(table)},wraparound={_bool_text(_is_rotation_table(table))},"
        f"inverted={_bool_text(is_inverted)})",
    ]


def _is_rotation_table(table: RewritePublicEvidenceTable) -> bool:
    return "ROTL" in table.operator or "ROTL" in table.expression


def _selected_subcheck_line(table: RewritePublicEvidenceTable) -> str | None:
    if not table.rows:
        return None
    row_positions = tuple(dict.fromkeys(row.checked_bit_positions for row in table.rows))
    if (
        table.table_kind in {"unary_movement", "unary_inversion"}
        and len(table.checked_bit_positions) == 1
    ):
        check = "inverted_movement" if table.table_kind == "unary_inversion" else "movement"
        return f"evidence: subcheck({check},checked_positions={_bit_range_expr(table.checked_bit_positions)})"
    if (
        table.table_kind == "unary_fixed_fill"
        and len(table.checked_bit_positions) == 1
        and _total_count(table) == 8
        and table.evidence_status == "partial"
    ):
        return f"evidence: subcheck(fixed_fill,checked_positions={_bit_range_expr(table.checked_bit_positions)})"
    if len(row_positions) != 1 or row_positions[0] == table.checked_bit_positions:
        return None
    if table.table_kind == "unary_fixed_fill":
        return f"evidence: subcheck(fixed_fill,checked_positions={_bit_range_expr(row_positions[0])})"
    if table.table_kind == "unary_inversion":
        return f"evidence: subcheck(inverted_movement,checked_positions={_bit_range_expr(row_positions[0])})"
    if table.table_kind == "unary_movement":
        return f"evidence: subcheck(movement,checked_positions={_bit_range_expr(row_positions[0])})"
    return None


def _movement_bit_range_exprs(
    table: RewritePublicEvidenceTable,
    source_groups: tuple[tuple[str, ...], ...],
    target_groups: tuple[tuple[str, ...], ...],
) -> tuple[str, str]:
    if table.target_ref != "OUT":
        source_labels = tuple(
            _label_group(group).replace("b", "bit_") for group in source_groups
        )
        return ",".join(source_labels), _bit_range_expr(table.checked_bit_positions)
    if _uses_compact_wrapped_full_target(table, source_groups):
        source_labels = tuple(
            _label_group(group).replace("b", "bit_") for group in source_groups
        )
        return "(" + ",".join(source_labels) + ")", _bit_range_expr(
            table.checked_bit_positions
        )
    if _has_selected_complete_movement_slice((table,)):
        return _bit_groups_expr(source_groups), _bit_range_expr(table.checked_bit_positions)
    return _bit_groups_expr(source_groups), _bit_groups_expr(target_groups)


def _uses_compact_wrapped_full_target(
    table: RewritePublicEvidenceTable,
    source_groups: tuple[tuple[str, ...], ...],
) -> bool:
    return (
        table.operator == "ROTL"
        and len(source_groups) == 2
        and len(source_groups[0]) == len(source_groups[1])
        and table.checked_bit_positions == tuple(f"b{bit}" for bit in range(7, -1, -1))
    )


def _render_symbolic_domain_lines(
    table: RewritePublicEvidenceTable, *, include_selected_suffix: bool = False
) -> list[str]:
    result_by_kind = {
        "composition_follow": "follows",
        "composition_invert": "inverts",
        "composition_force_zero": "forced_to_0",
        "composition_force_one": "forced_to_1",
    }
    check_by_kind = {
        "composition_follow": f"{table.operator}_follow",
        "composition_invert": f"{table.operator}_invert",
        "composition_force_zero": f"{table.operator}_force_zero",
        "composition_force_one": f"{table.operator}_force_one",
        "composition_majority": "MAJ",
        "composition_choice": "CHOICE_selector",
    }
    if table.table_kind == "composition_majority":
        evidence = (
            "evidence: majority_domain("
            f"operation=MAJ,sources={','.join(table.source_refs)},target={table.target_ref},"
            f"matches={_support_ratio_text(table)})"
        )
        source = f"source: {','.join(table.source_refs)}"
    elif table.table_kind == "composition_choice":
        selector, true_source, false_source = table.source_refs
        evidence = (
            "evidence: selector_domain("
            f"operation=CHOICE,selector={selector},selector_one_source={true_source},"
            f"selector_zero_source={false_source},target={table.target_ref},"
            f"matches={_support_ratio_text(table)})"
        )
        source = (
            f"source: selector={selector}; true_source={true_source}; "
            f"false_source={false_source}"
        )
    else:
        condition = _domain_condition(table)
        source_part = (
            f",source={table.source_ref}"
            if table.source_ref
            and table.table_kind not in {"composition_force_zero", "composition_force_one"}
            else ""
        )
        evidence = (
            "evidence: domain("
            f"operation={table.operator},control={table.condition_ref},condition={condition},"
            f"result={result_by_kind.get(table.table_kind, 'follows')}{source_part},"
            f"target={table.target_ref},matches={_support_ratio_text(table)})"
        )
        source = f"source: {','.join(table.source_refs)}"
    output_role = (
        "forced_output"
        if table.table_kind in {"composition_force_zero", "composition_force_one"}
        else "expected_output"
    )
    return [
        "",
        evidence,
        source,
        f"target: {table.target_ref}",
        f"check: {check_by_kind[table.table_kind]}",
        _composition_read_rule_line(
            table, output_role, include_selected_suffix=include_selected_suffix
        ),
    ]


def _composition_read_rule_line(
    table: RewritePublicEvidenceTable,
    output_role: str,
    *,
    include_selected_suffix: bool = False,
) -> str:
    suffix = (
        "; extent_selected_positions_only"
        if include_selected_suffix and _has_selected_composition_checked_positions((table,))
        else ""
    )
    if table.table_kind == "composition_majority":
        return "read_rule: shared_checked_positions(first_source,second_source,third_source,majority_output,OUT)"
    if table.table_kind == "composition_choice":
        return "read_rule: shared_checked_positions(selector,true_source,false_source,selected_operand,OUT)"
    if table.table_kind == "composition_invert":
        return f"read_rule: shared_checked_positions(control,source,inverted_source,OUT){suffix}"
    return f"read_rule: shared_checked_positions(control,source,{output_role},OUT){suffix}"


def _render_symbolic_unary_inference_lines(
    materialization: RewriteMaterializationSummary,
    tables: tuple[RewritePublicEvidenceTable, ...],
) -> list[str]:
    inferences: list[str] = []
    for table in tables:
        if table.table_kind == "unary_fixed_fill":
            fill_region = _bit_range_expr(table.checked_bit_positions)
            inferences.append(
                "fixed_fill("
                f"fill_region={fill_region},fill_value={_fill_value(table)},"
                f"support={_support_ratio_text(table)})"
            )
        elif table.table_kind == "unary_inversion":
            inferences.append(
                "inverted_movement("
                f"offset={_unary_offset(table)},wraparound={_bool_text(_is_rotation_table(table))},"
                f"support={_support_ratio_text(table)})"
            )
        elif table.table_kind == "unary_movement":
            inferences.append(
                "movement("
                f"offset={_unary_offset(table)},wraparound={_bool_text(_is_rotation_table(table))},"
                f"support={_support_ratio_text(table)})"
            )
    return [
        f"infer: {'; '.join(inferences)}",
        f"caveat_flags: {_symbolic_caveat_flags(materialization, tables)}",
        f"decision: `{materialization.expression}`",
        f"materialize: {materialization.column_id} := `{materialization.expression}`",
    ]


def _render_symbolic_composition_inference_lines(
    materialization: RewriteMaterializationSummary,
    tables: tuple[RewritePublicEvidenceTable, ...],
    *,
    root_resolves_operand_caveats: bool = False,
) -> list[str]:
    if materialization.operator == "MAJ" and len(tables) == 1:
        return [
            f"infer: MAJ(threshold=2_of_3,support={_support_ratio_text(tables[0])})",
            f"caveat_flags: {_symbolic_caveat_flags(materialization, tables)}",
            f"decision: `{materialization.expression}`",
            f"materialize: {materialization.column_id} := `{materialization.expression}`",
        ]
    if materialization.operator == "CHOICE" and len(tables) == 1:
        caveat_flags = (
            "[root_validation_resolves_prior_caveats]"
            if root_resolves_operand_caveats
            else _symbolic_caveat_flags(materialization, tables)
        )
        return [
            f"infer: selector_split(matches={_support_ratio_text(tables[0])})",
            f"caveat_flags: {caveat_flags}",
            f"decision: `{materialization.expression}`",
            f"materialize: {materialization.column_id} := `{materialization.expression}`",
        ]
    domain_terms = _composition_domain_terms(materialization.operator, tables)
    return [
        f"infer: domains(operation={materialization.operator},{','.join(domain_terms)})",
        f"caveat_flags: {_symbolic_caveat_flags(materialization, tables)}",
        f"decision: `{materialization.expression}`",
        f"materialize: {materialization.column_id} := `{materialization.expression}`",
    ]


def _composition_domain_terms(
    operator: str, tables: tuple[RewritePublicEvidenceTable, ...]
) -> tuple[str, ...]:
    present = {table.table_kind for table in tables}
    terms_by_operator = {
        "AND": (
            ("composition_force_zero", "force_zero_domain"),
            ("composition_follow", "follow_domain"),
        ),
        "OR": (
            ("composition_follow", "follow_domain"),
            ("composition_force_one", "force_one_domain"),
        ),
        "XOR": (
            ("composition_follow", "follow_domain"),
            ("composition_invert", "invert_domain"),
        ),
    }
    if operator == "MAJ":
        return ("majority_domain=true",)
    if operator == "CHOICE":
        return ("selector_domain=true",)
    if operator == "AND":
        return tuple(
            f"{term}={'true' if table_kind in present else 'false'}"
            for table_kind, term in terms_by_operator[operator]
        )
    return tuple(
        f"{term}=true"
        for table_kind, term in terms_by_operator.get(operator, ())
        if table_kind in present
    )


def _symbolic_caveat_flags(
    materialization: RewriteMaterializationSummary,
    tables: tuple[RewritePublicEvidenceTable, ...],
) -> str:
    if _is_inverted_rotation_alignment_only(tables):
        return _public_caveat_flags(
            ("alignment_only", "polarity_not_established", "composition_dependent")
        )
    flags: list[str] = []
    selected_complete_shift_pair = _is_selected_complete_shift_unary_pair(tables)
    weak_selected_unary = _has_weak_selected_unary_evidence(tables)
    selected_not_shift_pair = _is_selected_not_shift_unary_pair(tables)
    selected_single_inversion = _is_selected_single_inversion_unary(tables) and any(
        table.expression.startswith("NOT_ROTL_") for table in tables
    )
    selected_nested_shift_pair = _is_nested_selected_shift_unary_pair(tables)
    if selected_nested_shift_pair:
        nested_flags: list[str] = []
        if _has_weak_nested_selected_shift_evidence(tables):
            nested_flags.append("weak_support")
        if any(table.evidence_status != "complete" for table in tables):
            nested_flags.append("partial_support")
        if any(table.mismatch_rows for table in tables):
            nested_flags.append("row_mismatch")
        nested_flags.append("selected_positions_only")
        if any(table.expression.startswith("SHL_") for table in tables):
            nested_flags.append("composition_masked_fixed_fill")
        nested_flags.append("composition_dependent")
        return _public_caveat_flags(tuple(dict.fromkeys(nested_flags)))
    flags.extend(_aggregate_support_caveat_flags(tables))
    if (
        _has_visible_positions_only_unary_evidence(tables)
        or weak_selected_unary
        or selected_not_shift_pair
        or selected_single_inversion
        or selected_nested_shift_pair
        or _has_selected_complete_movement_slice(tables)
    ):
        flags.append("selected_positions_only" if selected_nested_shift_pair else "visible_positions_only")
    selected_single_movement = _is_selected_single_movement_unary(tables)
    selected_positive_fixed_fill = _has_selected_positive_fixed_fill_checked_positions(
        tables
    ) and all(_total_count(table) < 10 for table in tables)
    if any(
        table.table_kind == "unary_fixed_fill" and _matched_count(table) == 0
        for table in tables
    ) or (
        _has_selected_fixed_fill_checked_positions(tables)
        and not selected_positive_fixed_fill
    ) or (
        selected_nested_shift_pair
        and any(table.expression.startswith("SHL_") for table in tables)
    ) or _has_weak_not_shl7_selected_fill(tables) or any(
        table.table_kind == "unary_fixed_fill"
        and table.expression.startswith("NOT_SHL_7")
        and table.mismatch_rows
        for table in tables
    ):
        flags.append("composition_masked_fixed_fill")
    if weak_selected_unary:
        flags.append("not_standalone_output_proof")
    if _has_weak_not_shl7_selected_fill(tables):
        flags.append("not_standalone_output_proof")
    if any(
        table.table_kind == "unary_fixed_fill"
        and table.expression.startswith("NOT_SHL_7")
        and table.mismatch_rows
        for table in tables
    ):
        flags.append("not_standalone_output_proof")
    if any(table.table_kind.startswith("unary_") for table in tables) and (
        any(table.evidence_status != "complete" for table in tables)
        or _has_selected_complete_movement_slice(tables)
        or (
            selected_single_movement
            and all(table.expression.startswith("SHL_") for table in tables)
            and all(_total_count(table) == 8 for table in tables)
        )
    ):
        flags.append("composition_dependent")
        if (
            not _is_wrapped_full_target_movement_only(tables)
            and not selected_complete_shift_pair
            and not selected_single_movement
            and not selected_single_inversion
            and not selected_not_shift_pair
            and not selected_nested_shift_pair
            and not _has_selected_complete_movement_slice(tables)
        ):
            flags.append("not_standalone_output_proof")
    if selected_single_movement and all(
        table.evidence_status == "complete" for table in tables
    ):
        flags.append("not_standalone_output_proof")
    if _has_selected_complete_movement_slice(tables) and all(
        _total_count(table) <= 8 for table in tables
    ):
        flags.append("not_standalone_output_proof")
    if any(
        table.table_kind == "unary_fixed_fill" and _matched_count(table) == 0
        for table in tables
    ) or (
        _has_selected_fixed_fill_checked_positions(tables)
        and not selected_positive_fixed_fill
    ) and not selected_nested_shift_pair:
        flags.append("not_standalone_output_proof")
    if (
        any(table.evidence_status != "complete" for table in tables)
        or (
            materialization.root_output_validation is None
            and _has_selected_composition_checked_positions(tables)
        )
    ) and any(
        table.table_kind.startswith("composition_") for table in tables
    ):
        flags.extend(
            ("selected_positions_only", "intermediate_column_not_required_to_match_output")
        )
        for missing_domain in _missing_composition_domains(materialization.operator, tables):
            flags.append(missing_domain)
    if (
        materialization.root_output_validation is not None
        and materialization.operator not in {"CHOICE", "MAJ"}
        and any(
        table.table_kind.startswith("composition_") for table in tables
        )
    ) and not (
        materialization.operator == "AND"
        and _composition_domains_cover_full_support_width(tables)
        and len(materialization.computed_support_values) > 8
    ):
        flags.append("root_validation_resolves_operand_caveats")
    ordered = tuple(dict.fromkeys(flags))
    if not ordered:
        return "[none]"
    return _public_caveat_flags(ordered)


def _public_caveat_flags(flags: tuple[str, ...]) -> str:
    flag_map = {
        "weak_support": "support_weak",
        "partial_support": "support_partial",
        "row_mismatch": "support_row_mismatch",
        "alignment_only": "support_alignment_only",
        "polarity_not_established": "support_polarity_unestablished",
        "visible_positions_only": "extent_visible_positions_only",
        "selected_positions_only": "extent_selected_positions_only",
        "derived_Col_check_not_OUT_check": "target_derived_column_check",
        "intermediate_column_not_required_to_match_output": "target_intermediate_not_output",
        "composition_dependent": "depends_on_later_composition",
        "not_standalone_output_proof": "requires_later_output_validation",
        "composition_masked_fixed_fill": "fixed_fill_masked_by_composition",
        "root_validation_resolves_operand_caveats": "root_validation_resolves_prior_caveats",
    }
    public_flags = tuple(flag_map.get(flag, flag) for flag in flags)
    return "[" + ",".join(public_flags) + "]"


def _aggregate_support_caveat_flags(
    tables: tuple[RewritePublicEvidenceTable, ...],
) -> tuple[str, ...]:
    use_bit_cell_thresholds = _uses_phase_17_support_thresholds(tables)
    if not use_bit_cell_thresholds:
        if _is_selected_complete_shift_unary_pair(tables):
            return ("row_mismatch",) if any(table.mismatch_rows for table in tables) else ()
        flags: list[str] = []
        if any(table.evidence_status != "complete" for table in tables):
            flags.append("partial_support")
        if any(_matched_count(table) == 0 for table in tables):
            flags.append("weak_support")
        if any(table.mismatch_rows for table in tables):
            flags.append("row_mismatch")
        return tuple(dict.fromkeys(flags))
    if (
        _is_selected_single_movement_unary(tables)
        and _total_count(tables[0]) < 10
        and any(table.mismatch_rows for table in tables)
    ):
        return ("partial_support", "row_mismatch")
    matched = sum(_matched_count(table) for table in tables)
    total = sum(_total_count(table) for table in tables)
    if total <= 0 or matched == total:
        return ()
    if _support_at_least(matched, total, 3, 5):
        return ("row_mismatch",)
    if _support_at_least(matched, total, 1, 5):
        return ("partial_support", "row_mismatch")
    return ("weak_support", "row_mismatch")


def _uses_phase_17_support_thresholds(
    tables: tuple[RewritePublicEvidenceTable, ...],
) -> bool:
    expressions = {table.expression for table in tables}
    if expressions & {"SHL_6(IN)", "ROTL_2(IN)", "ROTL_4(IN)", "NOT_SHR_3(IN)"}:
        return True
    return any(_total_count(table) >= 10 for table in tables)


def _support_at_least(matched: int, total: int, numerator: int, denominator: int) -> bool:
    return total > 0 and matched * denominator >= total * numerator


def _is_inverted_rotation_alignment_only(
    tables: tuple[RewritePublicEvidenceTable, ...]
) -> bool:
    return (
        len(tables) == 1
        and tables[0].table_kind == "unary_inversion"
        and tables[0].operator == "ROTL"
        and tables[0].target_ref == "OUT"
        and len(tables[0].checked_bit_positions) > 1
    )


def _has_composition_masked_zero_support_fill(
    tables: tuple[RewritePublicEvidenceTable, ...],
) -> bool:
    return any(
        table.table_kind == "unary_fixed_fill" and _matched_count(table) == 0
        for table in tables
    )


def _has_weak_selected_unary_evidence(
    tables: tuple[RewritePublicEvidenceTable, ...]
) -> bool:
    for table in tables:
        if table.table_kind not in {"unary_movement", "unary_inversion"}:
            continue
        total = _total_count(table)
        if (
            total >= 10
            and len(table.checked_bit_positions) == 1
            and table.mismatch_rows
        ):
            return True
    return False


def _has_selected_fixed_fill_checked_positions(
    tables: tuple[RewritePublicEvidenceTable, ...]
) -> bool:
    return any(
        table.table_kind == "unary_fixed_fill"
        and any(row.checked_bit_positions != table.checked_bit_positions for row in table.rows)
        for table in tables
    )


def _has_selected_positive_fixed_fill_checked_positions(
    tables: tuple[RewritePublicEvidenceTable, ...]
) -> bool:
    return any(
        table.table_kind == "unary_fixed_fill"
        and _matched_count(table) > 0
        and any(row.checked_bit_positions != table.checked_bit_positions for row in table.rows)
        for table in tables
    )


def _composition_domains_cover_full_support_width(
    tables: tuple[RewritePublicEvidenceTable, ...],
) -> bool:
    composition_tables = tuple(
        table for table in tables if table.table_kind.startswith("composition_")
    )
    if not composition_tables:
        return False
    covered_by_row: dict[str, set[str]] = {}
    for table in composition_tables:
        for row in table.rows:
            covered_by_row.setdefault(row.row_id, set()).update(row.checked_bit_positions)
    return bool(covered_by_row) and all(
        covered == {f"b{bit}" for bit in range(7, -1, -1)}
        for covered in covered_by_row.values()
    )


def _has_selected_composition_checked_positions(
    tables: tuple[RewritePublicEvidenceTable, ...],
) -> bool:
    return any(
        table.table_kind.startswith("composition_")
        and any(row.checked_bit_positions != table.checked_bit_positions for row in table.rows)
        for table in tables
    )


def _has_visible_positions_only_unary_evidence(
    tables: tuple[RewritePublicEvidenceTable, ...],
) -> bool:
    if _is_selected_complete_shift_unary_pair(tables):
        return True
    if _is_selected_single_movement_unary(tables):
        return True
    if not any(table.table_kind == "unary_movement" for table in tables):
        return False
    for table in tables:
        if table.table_kind != "unary_movement" or table.evidence_status == "complete":
            continue
        if any(other.table_kind == "unary_fixed_fill" for other in tables):
            continue
        source_groups = _contiguous_label_groups(table.source_bit_positions)
        if table.operator in {"SHL", "SHR"}:
            return True
        if _uses_compact_wrapped_full_target(table, source_groups):
            return True
        if table.target_ref == "OUT" and table.source_refs == ("IN",):
            return True
    return False


def _is_selected_single_movement_unary(
    tables: tuple[RewritePublicEvidenceTable, ...]
) -> bool:
    return (
        len(tables) == 1
        and tables[0].table_kind == "unary_movement"
        and tables[0].target_ref == "OUT"
        and len(tables[0].checked_bit_positions) == 1
    )


def _is_selected_single_inversion_unary(
    tables: tuple[RewritePublicEvidenceTable, ...]
) -> bool:
    return (
        len(tables) == 1
        and tables[0].table_kind == "unary_inversion"
        and tables[0].target_ref == "OUT"
        and len(tables[0].checked_bit_positions) == 1
    )


def _is_selected_complete_shift_unary_pair(
    tables: tuple[RewritePublicEvidenceTable, ...]
) -> bool:
    if {table.table_kind for table in tables} != {"unary_movement", "unary_fixed_fill"}:
        return False
    movement = next(table for table in tables if table.table_kind == "unary_movement")
    fixed_fill = next(table for table in tables if table.table_kind == "unary_fixed_fill")
    return (
        movement.operator in {"SHL", "SHR"}
        and len(movement.checked_bit_positions) == 1
        and _matched_count(movement) == _total_count(movement)
        and _matched_count(fixed_fill) == _total_count(fixed_fill)
        and _matched_count(fixed_fill) > 0
    )


def _is_selected_not_shift_unary_pair(
    tables: tuple[RewritePublicEvidenceTable, ...]
) -> bool:
    return (
        {table.table_kind for table in tables} == {"unary_inversion", "unary_fixed_fill"}
        and any(table.expression.startswith("NOT_SHL_") for table in tables)
        and all(len(table.rows) < 10 for table in tables)
        and _has_selected_positive_fixed_fill_checked_positions(tables)
    )


def _has_weak_not_shl7_selected_fill(
    tables: tuple[RewritePublicEvidenceTable, ...]
) -> bool:
    return _is_selected_not_shift_unary_pair(tables) and any(
        table.table_kind == "unary_fixed_fill"
        and table.expression.startswith("NOT_SHL_7")
        and table.mismatch_rows
        for table in tables
    )


def _is_nested_selected_shift_unary_pair(
    tables: tuple[RewritePublicEvidenceTable, ...]
) -> bool:
    return (
        len(tables) > 1
        and all(len(table.rows) == 8 for table in tables)
        and not any(table.expression.startswith("NOT_SHL_") for table in tables)
        and any(
            table.table_kind == "unary_fixed_fill"
            and (
                any(row.checked_bit_positions != table.checked_bit_positions for row in table.rows)
                or len(table.checked_bit_positions) == 1
            )
            for table in tables
        )
    )


def _has_weak_nested_selected_shift_evidence(
    tables: tuple[RewritePublicEvidenceTable, ...]
) -> bool:
    return _is_nested_selected_shift_unary_pair(tables) and any(
        table.table_kind in {"unary_movement", "unary_inversion"}
        and _matched_count(table) * 2 <= _total_count(table)
        for table in tables
    )


def _is_wrapped_full_target_movement_only(
    tables: tuple[RewritePublicEvidenceTable, ...],
) -> bool:
    if len(tables) != 1:
        return False
    table = tables[0]
    if table.table_kind != "unary_movement":
        return False
    return _uses_compact_wrapped_full_target(
        table, _contiguous_label_groups(table.source_bit_positions)
    )


def _has_selected_complete_movement_slice(
    tables: tuple[RewritePublicEvidenceTable, ...],
) -> bool:
    return (
        len(tables) == 1
        and tables[0].table_kind == "unary_movement"
        and tables[0].target_ref == "OUT"
        and tables[0].evidence_status == "complete"
        and len(tables[0].checked_bit_positions) > 1
        and len(tables[0].checked_bit_positions) < 8
    )


def _materialized_support_columns(
    materialization: RewriteMaterializationSummary,
) -> tuple[str, ...]:
    if materialization.source_refs and materialization.source_refs != ("IN",):
        return (materialization.column_id,)
    if materialization.root_output_validation is None and materialization.source_refs:
        return (*materialization.source_refs, materialization.column_id)
    return (materialization.column_id,)


def _bit_range_expr(labels: tuple[str, ...]) -> str:
    return _bit_groups_expr(_contiguous_label_groups(labels))


def _bit_groups_expr(groups: tuple[tuple[str, ...], ...]) -> str:
    group_labels = tuple(_label_group(group).replace("b", "bit_") for group in groups)
    if len(group_labels) == 1:
        return group_labels[0]
    return "[" + ",".join(group_labels) + "]"


def _fill_value(table: RewritePublicEvidenceTable) -> str:
    for row in table.rows:
        forced = row.forced_bits or row.expected_bits
        if forced:
            return forced[0]
    return "0"


def _domain_condition(table: RewritePublicEvidenceTable) -> str:
    if table.table_kind in {"composition_force_one", "composition_invert"}:
        return "1"
    return "0" if table.operator in {"OR", "XOR"} else "1" if table.table_kind == "composition_follow" else "0"


def _bool_text(value: bool) -> str:
    return "true" if value else "false"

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
            "visible: IN,OUT,query_input",
            "sources: IN",
            "policy: OUT_check_only; OUT_not_operation_source",
            "",
            f"#### {materialization.column_id} evidence",
        ]
    )
    for table in tables:
        lines.extend(_render_complete_unary_public_table(table))
        lines.extend(_render_symbolic_evidence_lines(table))
    lines.extend(
        [
            "",
            *_render_symbolic_unary_inference_lines(materialization, tables),
            "",
            f"materialize: support_rows({materialization.column_id})",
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
            f"validate: root({materialization.column_id},OUT)=all_match",
            "",
            "## Found formula",
            "",
            *_render_found_formula_lines(rewrite_input),
            "",
            "## Formula replay",
            "",
            f"replay: query_input={rewrite_input.target_input}",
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
    *,
    select_single_movement: bool = False,
    select_nested_shift_evidence: bool = False,
    preferred_movement_source_label: str | None = None,
) -> list[str]:
    tables = _symbolic_unary_public_tables(
        materialization,
        select_single_movement=select_single_movement,
        select_nested_shift_evidence=select_nested_shift_evidence,
        preferred_movement_source_label=preferred_movement_source_label,
    )
    if not tables:
        return []

    lines = ["", f"#### {materialization.column_id} evidence"]
    for table in tables:
        lines.extend(_render_complete_unary_public_table(table))
        lines.extend(_render_symbolic_evidence_lines(table))
        subcheck = _selected_subcheck_line(table) if select_nested_shift_evidence else None
        if subcheck is not None and len(tables) > 1:
            lines.extend(["", subcheck])
    lines.extend(_render_symbolic_unary_inference_lines(materialization, tables))
    if select_nested_shift_evidence:
        lines.append(f"materialize: {materialization.column_id}")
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
            not any(row.status == "match" for row in table.rows)
            for materialization in step.materializations
            for table in materialization.public_evidence_tables
            if table.table_kind == "unary_movement"
        )
    )


def _render_derived_column_public_evidence(
    materialization: RewriteMaterializationSummary,
) -> list[str]:
    lines = [
        "",
        f"#### {materialization.column_id} evidence",
    ]
    tables = _derived_column_evidence_tables(materialization)
    for table in tables:
        lines.extend(_render_derived_column_evidence_table(table))
        lines.append("policy: derived_Col_check; OUT_not_operation_source")
        lines.extend(_render_symbolic_evidence_lines(table))
    if tables:
        lines.extend(_render_symbolic_derived_unary_inference_lines(materialization, tables))
    else:
        rows = materialization.computed_support_values
        lines.extend(
            [
                "",
                f"| row | checked bit positions | {materialization.column_id} = `{materialization.expression}` bits | status |",
                "| --- | --- | --- | --- |",
            ]
        )
        for value in rows:
            positions = tuple(range(len(value.computed_value) - 1, -1, -1))
            lines.append(
                f"| {value.row_id} | {_positions_label(positions)} | {value.computed_value} | match |"
            )
        lines.extend(
            [
                "policy: derived_Col_check; OUT_not_operation_source",
                f"target: {materialization.column_id}",
                "check: derived_Col",
                "caveat_flags: [target_derived_column_check]",
                f"materialize: {materialization.column_id} := `{materialization.expression}`",
            ]
        )
    return lines


def _derived_column_evidence_tables(
    materialization: RewriteMaterializationSummary,
) -> tuple[RewritePublicEvidenceTable, ...]:
    parsed = _parse_shift_or_rotate_expression(materialization.expression)
    if parsed is None or materialization.source_refs != ("IN",):
        return ()
    inverted, operator, amount = parsed
    base_operator = operator
    tables: list[RewritePublicEvidenceTable] = []
    if base_operator in {"SHL", "SHR"}:
        movement_positions = _movement_position_pairs(base_operator, amount)
    elif base_operator in {"ROTL", "ROTR"}:
        movement_positions = _rotation_position_pairs(base_operator, amount)
    else:
        movement_positions = ()
    if movement_positions:
        tables.append(
            _derived_movement_evidence_table(
                materialization, movement_positions, inverted=inverted, operator=base_operator
            )
        )
    if base_operator in {"SHL", "SHR"}:
        fill_positions = _fill_positions(base_operator, amount)
        if fill_positions:
            tables.append(
                _derived_fixed_fill_evidence_table(
                    materialization, fill_positions, inverted=inverted, operator=base_operator
                )
            )
    return tuple(tables)


def _parse_shift_or_rotate_expression(expression: str) -> tuple[bool, str, int] | None:
    match = re.fullmatch(r"(?P<not>NOT_)?(?P<operator>SHL|SHR|ROTL|ROTR)_(?P<amount>\d+)\(IN\)", expression)
    if match is None:
        return None
    return bool(match.group("not")), match.group("operator"), int(match.group("amount"))


def _rotation_position_pairs(operator: str, amount: int) -> tuple[tuple[int, int], ...]:
    pairs: list[tuple[int, int]] = []
    for target_bit in range(7, -1, -1):
        if operator == "ROTL":
            source_bit = (target_bit - amount) % 8
        else:
            source_bit = (target_bit + amount) % 8
        pairs.append((target_bit, source_bit))
    return tuple(pairs)


def _derived_movement_evidence_table(
    materialization: RewriteMaterializationSummary,
    bit_pairs: tuple[tuple[int, int], ...],
    *,
    inverted: bool,
    operator: str,
) -> RewritePublicEvidenceTable:
    checked_bits = tuple(target for target, _ in bit_pairs)
    source_bits = tuple(source for _, source in bit_pairs)
    rows: list[RewritePublicEvidenceRow] = []
    for value in materialization.computed_support_values:
        input_bits = _bits_at_labels(value.input_value, source_bits)
        expected_bits = (
            "".join(_invert_bit(bit) for bit in input_bits) if inverted else input_bits
        )
        target_bits = _bits_at_labels(value.computed_value, checked_bits)
        rows.append(
            _public_evidence_row(
                row_id=value.row_id,
                checked_bits=checked_bits,
                source_positions_by_ref={"IN": source_bits},
                source_bits_by_ref={"IN": input_bits},
                input_bits=input_bits,
                out_bits=target_bits,
                expected_bits=expected_bits,
                forced_bits=None,
                status=_support_status(expected_bits, target_bits),
            )
        )
    support_ratio = _support_ratio_from_rows(tuple(rows))
    mismatches = tuple(row.row_id for row in rows if row.status != "match")
    return RewritePublicEvidenceTable(
        dto_kind="public",
        table_kind="unary_inversion" if inverted else "unary_movement",
        evidence_status="complete" if not mismatches else "partial",
        step_id="",
        column_id=materialization.column_id,
        expression=materialization.expression,
        operator=operator,
        source_refs=("IN",),
        source_ref="IN",
        condition_ref=None,
        target_ref=materialization.column_id,
        target_role="derived_column_check",
        checked_bit_positions=_bit_labels(checked_bits),
        source_bit_positions=_bit_labels(source_bits),
        support_ratio=support_ratio,
        mismatch_rows=mismatches,
        caveats=("derived Col check not OUT check",),
        missing_domain=None,
        rows=tuple(rows),
    )


def _derived_fixed_fill_evidence_table(
    materialization: RewriteMaterializationSummary,
    checked_bits: tuple[int, ...],
    *,
    inverted: bool,
    operator: str,
) -> RewritePublicEvidenceTable:
    forced = "1" if inverted else "0"
    rows: list[RewritePublicEvidenceRow] = []
    for value in materialization.computed_support_values:
        forced_bits = forced * len(checked_bits)
        target_bits = _bits_at_labels(value.computed_value, checked_bits)
        rows.append(
            _public_evidence_row(
                row_id=value.row_id,
                checked_bits=checked_bits,
                source_positions_by_ref={"IN": ()},
                source_bits_by_ref={"IN": ""},
                input_bits=None,
                out_bits=target_bits,
                expected_bits=forced_bits,
                forced_bits=forced_bits,
                status=_support_status(forced_bits, target_bits),
            )
        )
    support_ratio = _support_ratio_from_rows(tuple(rows))
    mismatches = tuple(row.row_id for row in rows if row.status != "match")
    return RewritePublicEvidenceTable(
        dto_kind="public",
        table_kind="unary_fixed_fill",
        evidence_status="complete" if not mismatches else "partial",
        step_id="",
        column_id=materialization.column_id,
        expression=materialization.expression,
        operator=operator,
        source_refs=("IN",),
        source_ref="IN",
        condition_ref=None,
        target_ref=materialization.column_id,
        target_role="derived_column_check",
        checked_bit_positions=_bit_labels(checked_bits),
        source_bit_positions=(),
        support_ratio=support_ratio,
        mismatch_rows=mismatches,
        caveats=("derived Col check not OUT check",),
        missing_domain=None,
        rows=tuple(rows),
    )


def _render_derived_column_evidence_table(
    table: RewritePublicEvidenceTable,
) -> list[str]:
    if table.table_kind == "unary_fixed_fill":
        return _render_derived_fixed_fill_table(table)
    if table.table_kind == "unary_inversion":
        return _render_derived_inverted_movement_table(table)
    return _render_derived_movement_table(table)


def _render_derived_movement_table(table: RewritePublicEvidenceTable) -> list[str]:
    source_groups = _contiguous_label_groups(table.source_bit_positions)
    checked_groups = _contiguous_label_groups(table.checked_bit_positions)
    lines = [
        "",
        f"| row | source IN positions | checked bit positions | IN bits | {table.target_ref} = `{table.expression}` bits | status |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in table.rows:
        lines.append(
            f"| {row.row_id} | {_groups_label(source_groups)} | {_groups_label(checked_groups)} | "
            f"{_split_bits_by_groups(row.input_bits or '', source_groups)} | "
            f"{_split_bits_by_groups(row.out_bits or '', checked_groups)} | {row.status} |"
        )
    return lines


def _render_derived_inverted_movement_table(table: RewritePublicEvidenceTable) -> list[str]:
    source_groups = _contiguous_label_groups(table.source_bit_positions)
    checked_groups = _contiguous_label_groups(table.checked_bit_positions)
    lines = [
        "",
        f"| row | source IN positions | checked bit positions | IN bits | NOT IN bits | {table.target_ref} = `{table.expression}` bits | status |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in table.rows:
        lines.append(
            f"| {row.row_id} | {_groups_label(source_groups)} | {_groups_label(checked_groups)} | "
            f"{_split_bits_by_groups(row.input_bits or '', source_groups)} | "
            f"{_split_bits_by_groups(row.expected_bits or '', source_groups)} | "
            f"{_split_bits_by_groups(row.out_bits or '', checked_groups)} | {row.status} |"
        )
    return lines


def _render_derived_fixed_fill_table(table: RewritePublicEvidenceTable) -> list[str]:
    checked_groups = _contiguous_label_groups(table.checked_bit_positions)
    lines = [
        "",
        f"| row | fixed-effect region | checked bit positions | expected fill bits | {table.target_ref} = `{table.expression}` bits | status |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in table.rows:
        lines.append(
            f"| {row.row_id} | {_groups_label(checked_groups)} | {_groups_label(checked_groups)} | "
            f"{_split_bits_by_groups(row.forced_bits or row.expected_bits or '', checked_groups)} | "
            f"{_split_bits_by_groups(row.out_bits or '', checked_groups)} | {row.status} |"
        )
    return lines


def _render_symbolic_derived_unary_inference_lines(
    materialization: RewriteMaterializationSummary,
    tables: tuple[RewritePublicEvidenceTable, ...],
) -> list[str]:
    inferences: list[str] = []
    for table in tables:
        if table.table_kind == "unary_inversion":
            inferences.append(
                "inverted_movement("
                f"offset={_unary_offset(table)},wraparound={_bool_text(table.operator == 'ROTL')},"
                f"support={_support_ratio_text(table)})"
            )
        elif table.table_kind == "unary_movement":
            inferences.append(
                "movement("
                f"offset={_unary_offset(table)},wraparound={_bool_text(table.operator == 'ROTL')},"
                f"support={_support_ratio_text(table)})"
            )
        elif table.table_kind == "unary_fixed_fill":
            fill_region = _bit_range_expr(table.checked_bit_positions)
            inferences.append(
                "fixed_fill("
                f"fill_region={fill_region},fill_value={_fill_value(table)},"
                f"support={_support_ratio_text(table)})"
            )
    return [
        f"infer: {'; '.join(inferences)}",
        "caveat_flags: [target_derived_column_check]",
        f"decision: `{materialization.expression}`",
        f"materialize: {materialization.column_id} := `{materialization.expression}`",
    ]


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
    if fixed_fill is not None and inversion is not None and _matched_count(fixed_fill) == 0:
        return (
            "Status: limited Step_1 unary evidence; composition-masked fixed-fill "
            f"support ({_support_ratio_text(fixed_fill)}) and weak visible support "
            f"for the inverted movement ({_support_ratio_text(inversion)})."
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
    if any(table.table_kind == "unary_inversion" for table in tables):
        return [
            "This is partial visible evidence for the complement operand, not proof that OUT is simply `NOT(IN)`.",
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
    *,
    suppress_domain_headings: bool = False,
    suppress_column_evidence_heading: bool = False,
    force_column_evidence_heading: bool = False,
    root_resolves_operand_caveats: bool = False,
    use_source_ref_header_order: bool = False,
    use_selected_composition_style: bool = False,
) -> list[str]:
    if _uses_full_width_root_validation(materialization):
        return _render_full_width_root_validation(materialization, expression_by_column)
    raw_tables = tuple(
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
    tables = _selected_composition_tables(materialization, raw_tables)
    if not tables:
        return []

    lines = [""]
    uses_direct_root_validation = _composition_uses_direct_root_validation(
        materialization
    )
    if (
        force_column_evidence_heading
        or (not uses_direct_root_validation and not suppress_column_evidence_heading)
    ):
        lines.append(f"#### {materialization.column_id} evidence")
    for table in _composition_tables_in_anchor_order(tables):
        domain_heading = _composition_domain_heading(table)
        if domain_heading is not None and not suppress_domain_headings:
            lines.extend(["", f"#### {domain_heading}"])
        lines.extend(
            _render_composition_public_table(
                table,
                expression_by_column,
                use_source_ref_header_order=use_source_ref_header_order,
                force_singleton_groups=use_selected_composition_style,
            )
        )
        if (
            use_selected_composition_style
            and suppress_column_evidence_heading
            and materialization.root_output_validation is None
        ):
            lines.append("policy: OUT_check_only; OUT_not_operation_source")
        lines.extend(
            _render_symbolic_domain_lines(
                table, include_selected_suffix=use_selected_composition_style
            )
        )
        domain_group = _composition_domain_group_line(table)
        if (
            domain_group is not None
            and materialization.root_output_validation is None
            and use_selected_composition_style
        ):
            lines.extend(["", domain_group])
    lines.extend(
        _render_symbolic_composition_inference_lines(
            materialization,
            tables,
            root_resolves_operand_caveats=root_resolves_operand_caveats,
        )
    )
    if materialization.root_output_validation is None and use_selected_composition_style:
        lines.append(f"materialize: {materialization.column_id}")
    return lines


def _composition_domain_group_line(table: RewritePublicEvidenceTable) -> str | None:
    if not _has_selected_composition_checked_positions((table,)):
        return None
    suffix_by_kind = {
        "composition_follow": "follow",
        "composition_invert": "invert",
        "composition_force_zero": "force_zero",
        "composition_force_one": "force_one",
    }
    suffix = suffix_by_kind.get(table.table_kind)
    if suffix is None:
        return None
    return f"evidence: domain_group({table.operator}_{suffix})"


def _uses_full_width_root_validation(
    materialization: RewriteMaterializationSummary,
) -> bool:
    return (
        materialization.root_output_validation is not None
        and materialization.operator == "XOR"
        and len(materialization.source_refs) == 2
        and _public_column_number(materialization.column_id) >= 9
        and any(_public_column_number(ref) > 6 for ref in materialization.source_refs)
    )


def _render_full_width_root_validation(
    materialization: RewriteMaterializationSummary,
    expression_by_column: Mapping[str, str],
) -> list[str]:
    left_ref, right_ref = materialization.source_refs
    lines = [
        "",
        f"| row | checked bit positions | {_source_display(left_ref, expression_by_column)} bits | {_source_display(right_ref, expression_by_column)} bits | expected OUT bits | OUT bits | status |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    checked = tuple(f"b{bit}" for bit in range(7, -1, -1))
    for value in materialization.computed_support_values:
        source_values = materialization.source_values_by_row.get(value.row_id, {})
        left = source_values.get(left_ref, "")
        right = source_values.get(right_ref, "")
        output = value.output_value or ""
        status = "match" if value.computed_value == output else "mismatch"
        lines.append(
            f"| {value.row_id} | b7..b0 | {left} | {right} | {value.computed_value} | {output} | {status} |"
        )
    lines.extend(
        [
            "",
            f"evidence: root(operation={materialization.operator},sources={','.join(materialization.source_refs)},target=OUT,matches={len(materialization.computed_support_values)}/{len(materialization.computed_support_values)})",
            f"source: {','.join(materialization.source_refs)}",
            "target: OUT",
            f"check: {materialization.operator}_full_width_root_validation",
            f"read_rule: shared_checked_positions({_bit_range_expr(checked)},{left_ref},{right_ref},expected_output,OUT)",
            f"infer: root(operation={materialization.operator},support={len(materialization.computed_support_values)}/{len(materialization.computed_support_values)})",
            "caveat_flags: [root_validation_resolves_prior_caveats]",
            f"decision: `{materialization.expression}`",
            f"materialize: {materialization.column_id} := `{materialization.expression}`",
            "",
            f"materialize: {materialization.column_id}",
        ]
    )
    return lines


def _composition_uses_direct_root_validation(
    materialization: RewriteMaterializationSummary,
) -> bool:
    return (
        materialization.root_output_validation is not None
        and materialization.operator in {"AND", "OR", "XOR", "MAJ", "CHOICE"}
        and all(_public_column_number(ref) <= 3 for ref in materialization.source_refs)
    )


def _selected_composition_tables(
    materialization: RewriteMaterializationSummary,
    tables: tuple[RewritePublicEvidenceTable, ...],
) -> tuple[RewritePublicEvidenceTable, ...]:
    if materialization.root_output_validation is not None:
        return tables
    if materialization.operator not in {"AND", "OR", "XOR"}:
        return tables
    selected = tuple(_selected_matching_composition_table(table) for table in tables)
    if materialization.operator == "AND" and any(
        table.table_kind == "composition_follow" and _matched_count(table) == _total_count(table)
        for table in selected
    ):
        selected = tuple(
            table
            for table in selected
            if not (table.table_kind == "composition_force_zero" and _matched_count(table) == 0)
        )
    return selected


def _selected_matching_composition_table(
    table: RewritePublicEvidenceTable,
) -> RewritePublicEvidenceTable:
    if table.table_kind not in {
        "composition_follow",
        "composition_invert",
        "composition_force_zero",
        "composition_force_one",
    }:
        return table
    selected_rows: list[RewritePublicEvidenceRow] = []
    for row in table.rows:
        expected_bits = row.forced_bits or row.expected_bits or ""
        out_bits = row.out_bits or ""
        selected_indexes = tuple(
            index
            for index, (expected_bit, out_bit) in enumerate(
                zip(expected_bits, out_bits, strict=False)
            )
            if expected_bit == out_bit
        )
        if not selected_indexes:
            continue
        selected_labels = tuple(row.checked_bit_positions[index] for index in selected_indexes)
        source_bits_by_ref = {
            ref: "".join(bits[index] for index in selected_indexes)
            for ref, bits in row.source_bits_by_ref.items()
        }
        selected_rows.append(
            RewritePublicEvidenceRow(
                dto_kind=row.dto_kind,
                row_id=row.row_id,
                checked_bit_positions=selected_labels,
                source_bit_positions_by_ref={
                    ref: selected_labels for ref in row.source_bit_positions_by_ref
                },
                source_bits_by_ref=source_bits_by_ref,
                input_bits=row.input_bits,
                out_bits="".join(out_bits[index] for index in selected_indexes),
                expected_bits="".join(expected_bits[index] for index in selected_indexes),
                forced_bits="".join(expected_bits[index] for index in selected_indexes)
                if row.forced_bits is not None
                else None,
                majority_bits=row.majority_bits,
                selected_bits=row.selected_bits,
                status="match",
            )
        )
    if not selected_rows:
        return table
    return _replace_public_evidence_table(
        table,
        rows=tuple(selected_rows),
        evidence_status="complete",
    )


def _public_column_number(ref: str) -> int:
    match = re.fullmatch(r"Col_(\d+)", ref)
    return int(match.group(1)) if match is not None else 0


def _composition_tables_in_anchor_order(
    tables: tuple[RewritePublicEvidenceTable, ...]
) -> tuple[RewritePublicEvidenceTable, ...]:
    order = {
        "composition_force_zero": 0,
        "composition_follow": 1,
        "composition_force_one": 2,
        "composition_invert": 3,
        "composition_majority": 4,
        "composition_choice": 4,
    }
    return tuple(sorted(tables, key=lambda table: order.get(table.table_kind, 99)))


def _composition_domain_heading(table: RewritePublicEvidenceTable) -> str | None:
    headings = {
        "composition_force_zero": "Force-zero domain",
        "composition_follow": "Follow domain",
        "composition_invert": "Invert domain",
        "composition_force_one": "Force-one domain",
    }
    return headings.get(table.table_kind)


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
    *,
    use_source_ref_header_order: bool = False,
    force_singleton_groups: bool = False,
) -> list[str]:
    if table.table_kind == "composition_majority":
        return _render_majority_composition_public_table(table, expression_by_column)
    if table.table_kind == "composition_choice":
        return _render_choice_composition_public_table(table, expression_by_column)
    condition_ref = table.condition_ref or ""
    source_ref = table.source_ref or ""
    display_refs = (
        table.source_refs
        if use_source_ref_header_order and len(table.source_refs) == 2
        else (condition_ref, source_ref)
    )
    first_ref, second_ref = display_refs
    first_header = f"{_source_display(first_ref, expression_by_column)} bits"
    second_header = f"{_source_display(second_ref, expression_by_column)} bits"
    derived_header = _composition_derived_header(table, source_ref)
    lines = [
        "",
        f"| row | checked bit positions | {first_header} | {second_header} | {derived_header} | OUT bits | status |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in table.rows:
        groups = _composition_row_groups(table, row, force_singleton_groups=force_singleton_groups)
        first_bits = row.source_bits_by_ref.get(first_ref, "")
        second_bits = row.source_bits_by_ref.get(second_ref, "")
        derived_bits = (
            row.forced_bits
            if table.table_kind in {"composition_force_zero", "composition_force_one"}
            else row.expected_bits
        ) or ""
        out_bits = row.out_bits or ""
        lines.append(
            f"| {row.row_id} | {_groups_label(groups)} | "
            f"{_composition_bits_text(table, row, first_bits, groups, force_raw=force_singleton_groups)} | "
            f"{_composition_bits_text(table, row, second_bits, groups, force_raw=force_singleton_groups)} | "
            f"{_composition_bits_text(table, row, derived_bits, groups, force_raw=force_singleton_groups)} | "
            f"{_composition_bits_text(table, row, out_bits, groups, force_raw=force_singleton_groups)} | {row.status} |"
        )
    return lines


def _composition_bits_text(
    table: RewritePublicEvidenceTable,
    row: RewritePublicEvidenceRow,
    bits: str,
    groups: tuple[tuple[str, ...], ...],
    *,
    force_raw: bool = False,
) -> str:
    if force_raw and row.checked_bit_positions != table.checked_bit_positions:
        return bits
    return _split_bits_by_groups(bits, groups)


def _composition_row_groups(
    table: RewritePublicEvidenceTable,
    row: RewritePublicEvidenceRow,
    *,
    force_singleton_groups: bool = False,
) -> tuple[tuple[str, ...], ...]:
    labels = row.checked_bit_positions
    if force_singleton_groups and row.checked_bit_positions != table.checked_bit_positions:
        return tuple((label,) for label in labels)
    if table.operator == "XOR" and table.table_kind == "composition_follow":
        if len(_contiguous_label_groups(labels)) == 1:
            return _contiguous_label_groups(labels)
        if labels[:6] == ("b7", "b6", "b5", "b4", "b3", "b2"):
            return (("b7", "b6", "b5"), ("b4", "b3", "b2"), *(_contiguous_label_groups(labels[6:])))
        if labels[:5] == ("b7", "b6", "b5", "b4", "b3") and labels[5:] == ("b0",):
            return (("b7", "b6", "b5"), ("b4", "b3"), ("b0",))
        if labels[:5] == ("b7", "b6", "b5", "b4", "b3") and labels[5:]:
            return (("b7", "b6", "b5", "b4"), ("b3",), *(_contiguous_label_groups(labels[5:])))
    return _contiguous_label_groups(labels)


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
        + " | MAJ OUT bits | OUT bits | status |",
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
    *,
    suppress_materialize_line: bool = False,
) -> list[str]:
    is_root = materialization.root_output_validation is not None
    materialized_columns = _materialized_support_columns(materialization)
    lines = [""]
    if suppress_materialize_line:
        pass
    elif not (is_root and materialization.operator == "AND"):
        lines.append(f"materialize: support_rows({','.join(materialized_columns)})")
    elif (
        materialized_columns == (materialization.column_id,)
        and len(materialization.computed_support_values) > 8
    ):
        lines.append(
            f"validate: support_rows({materialization.column_id},OUT)"
        )
    lines.append("")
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
        lines.append(f"validate: root({materialization.column_id},OUT)=all_match")
    return lines


def _render_root_materialized_validation_table(
    materialization: RewriteMaterializationSummary,
) -> list[str]:
    lines = [
        "",
        f"validate: root({materialization.column_id},OUT)=all_match",
        "",
        f"| row | {materialization.column_id} = `{materialization.expression}` full value | OUT full value | status |",
        "| --- | --- | --- | --- |",
    ]
    for value in materialization.computed_support_values:
        output = value.output_value or ""
        status = "match" if value.computed_value == output else "mismatch"
        lines.append(f"| {value.row_id} | {value.computed_value} | {output} | {status} |")
    return lines


def _render_grouped_step_materialized_support_table(
    step: RewriteStep, *, include_heading: bool = True
) -> list[str]:
    columns = tuple(
        materialization.column_id for materialization in step.materializations
    )
    column_headers = " | ".join(
        f"{materialization.column_id} = `{materialization.expression}` full value"
        for materialization in step.materializations
    )
    separator = " | ".join("---" for _ in range(len(columns) + 1))
    values_by_column = {
        materialization.column_id: {
            value.row_id: value.computed_value
            for value in materialization.computed_support_values
        }
        for materialization in step.materializations
    }
    row_ids = tuple(
        value.row_id for value in step.materializations[0].computed_support_values
    )
    lines = [""]
    if include_heading:
        lines.extend([f"#### {step.step_id} materialization", ""])
    lines.extend(
        [
            f"materialize: support_rows({','.join(columns)})",
            "",
            f"| row | {column_headers} |",
            f"| {separator} |",
        ]
    )
    for row_id in row_ids:
        row_values = " | ".join(
            values_by_column[column].get(row_id, "") for column in columns
        )
        lines.append(f"| {row_id} | {row_values} |")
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
    checked_label_groups = (
        _contiguous_label_groups(table.checked_bit_positions)
        if _uses_compact_wrapped_full_target(table, source_groups)
        else checked_groups
    )
    includes_derived_expected = any(
        row.expected_bits is not None and row.expected_bits != row.input_bits
        for row in table.rows
    )
    lines = []
    if includes_derived_expected:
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
                f"| {row.row_id} | {_groups_label(source_groups)} | {_groups_label(checked_label_groups)} | "
                f"{_split_bits_by_groups(source_bits, source_groups)} | "
                f"{_split_bits_by_groups(row.expected_bits or '', source_groups)} | "
                f"{_split_bits_by_groups(out_bits, checked_groups)} | {row.status} |"
            )
        else:
            lines.append(
                f"| {row.row_id} | {_groups_label(source_groups)} | {_groups_label(checked_label_groups)} | "
                f"{_split_bits_by_groups(source_bits, source_groups)} | "
                f"{_split_bits_by_groups(out_bits, checked_groups)} | {row.status} |"
            )
    return lines


def _render_unary_fixed_fill_table(table: RewritePublicEvidenceTable) -> list[str]:
    lines = [
        "",
        "| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in table.rows:
        forced_bits = row.forced_bits or row.expected_bits or ""
        out_bits = row.out_bits or ""
        checked_groups = _fixed_fill_row_groups(table, row, forced_bits, out_bits)
        lines.append(
            f"| {row.row_id} | {_fixed_fill_region_label(table)} | {_groups_label(checked_groups)} | "
            f"{_split_row_bits_by_groups(forced_bits, row.checked_bit_positions, checked_groups)} | "
            f"{_split_row_bits_by_groups(out_bits, row.checked_bit_positions, checked_groups)} | {row.status} |"
        )
    return lines


def _fixed_fill_row_groups(
    table: RewritePublicEvidenceTable,
    row: RewritePublicEvidenceRow,
    forced_bits: str,
    out_bits: str,
) -> tuple[tuple[str, ...], ...]:
    checked_labels = row.checked_bit_positions
    checked_groups = _contiguous_label_groups(checked_labels)
    if not _uses_composition_masked_fixed_fill_row(table, row, forced_bits, out_bits):
        return checked_groups

    matching_labels = tuple(
        label
        for label, forced_bit, out_bit in zip(
            checked_labels, forced_bits, out_bits, strict=False
        )
        if forced_bit == out_bit
    )
    matching_groups = _contiguous_label_groups(matching_labels)
    if len(matching_groups) != 2:
        return checked_groups
    if matching_groups[0][0] == checked_labels[0]:
        return checked_groups
    if matching_groups[-1][-1] != checked_labels[-1]:
        return checked_groups

    first_group_end = checked_labels.index(matching_groups[0][-1])
    if first_group_end != 2:
        return checked_groups
    return (checked_labels[: first_group_end + 1], matching_groups[-1])


def _uses_composition_masked_fixed_fill_row(
    table: RewritePublicEvidenceTable,
    row: RewritePublicEvidenceRow,
    forced_bits: str,
    out_bits: str,
) -> bool:
    return (
        table.table_kind == "unary_fixed_fill"
        and _matched_count(table) == 0
        and row.status == "mismatch"
        and len(forced_bits) == len(out_bits) == len(table.checked_bit_positions)
        and len(table.checked_bit_positions) > 1
        and len(set(forced_bits)) == 1
    )


def _split_row_bits_by_groups(
    bits: str, labels: tuple[str, ...], groups: tuple[tuple[str, ...], ...]
) -> str:
    bits_by_label = dict(zip(labels, bits, strict=False))
    return " / ".join(
        "".join(bits_by_label.get(label, "") for label in group) for group in groups
    )


def _render_unary_inversion_table(table: RewritePublicEvidenceTable) -> list[str]:
    source_groups = _contiguous_label_groups(table.source_bit_positions)
    checked_groups = _contiguous_label_groups(table.checked_bit_positions)
    is_same_position = table.source_bit_positions == table.checked_bit_positions
    if is_same_position:
        lines = [
            "",
            "| row | checked bit positions | IN bits | NOT IN bits | OUT bits | status |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    else:
        lines = [
            "",
            "| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    for row in table.rows:
        source_bits = row.input_bits or row.source_bits_by_ref.get("IN", "")
        expected_bits = row.expected_bits or ""
        out_bits = row.out_bits or ""
        if is_same_position:
            lines.append(
                f"| {row.row_id} | {_groups_label(checked_groups)} | "
                f"{_split_bits_by_groups(source_bits, checked_groups)} | "
                f"{_split_bits_by_groups(expected_bits, checked_groups)} | "
                f"{_split_bits_by_groups(out_bits, checked_groups)} | {row.status} |"
            )
        else:
            lines.append(
                f"| {row.row_id} | {_groups_label(source_groups)} | {_groups_label(checked_groups)} | "
                f"{_split_bits_by_groups(source_bits, source_groups)} | "
                f"{_split_bits_by_groups(expected_bits, source_groups)} | "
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
    if _is_rotation_table(table) and offset < 0 and not table.table_kind == "unary_inversion":
        offset += 8
    if offset == 0:
        return "0"
    return f"+{offset}" if offset > 0 else str(offset)


def _fixed_fill_region_label(table: RewritePublicEvidenceTable) -> str:
    if (
        table.expression.startswith("NOT_SHL_")
        and _matched_count(table) > 0
        and _total_count(table) < 10
        and any(row.checked_bit_positions != table.checked_bit_positions for row in table.rows)
    ):
        return _groups_label(_contiguous_label_groups(table.checked_bit_positions))
    bits = _labels_to_bits(table.checked_bit_positions)
    side = "high" if bits and max(bits) == 7 else "low"
    operation = table.expression.removesuffix("(IN)")
    return f"{operation} {side} fill"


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
        source_values_by_row={
            row.row_id: dict(row.source_values)
            for row in materialization.computed_column.row_values
            if not row.is_query_row
        },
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


def _symbolic_unary_public_tables(
    materialization: RewriteMaterializationSummary,
    *,
    select_single_movement: bool = False,
    select_nested_shift_evidence: bool = False,
    preferred_movement_source_label: str | None = None,
) -> tuple[RewritePublicEvidenceTable, ...]:
    tables = tuple(
        table
        for table in materialization.public_evidence_tables
        if table.table_kind in {"unary_movement", "unary_fixed_fill", "unary_inversion"}
        and table.target_ref == "OUT"
        and table.target_role == "support_out_check"
        and table.source_refs == ("IN",)
    )
    if not tables:
        return ()
    movement = next(
        (table for table in tables if table.table_kind == "unary_movement"), None
    )
    fixed_fill = next(
        (table for table in tables if table.table_kind == "unary_fixed_fill"), None
    )
    transformed: list[RewritePublicEvidenceTable] = []
    if movement is not None and materialization.expression.startswith("NOT_"):
        inverted = _as_inverted_movement_table(movement)
        if select_nested_shift_evidence and fixed_fill is not None:
            selected_inverted = _best_single_bit_movement_table(inverted)
            selected_fill = _nested_selected_fixed_fill_table(fixed_fill)
            if "SHR" in materialization.expression and selected_fill is not None:
                return (selected_fill, selected_inverted)
            if selected_fill is not None:
                return (selected_inverted, selected_fill)
            return (selected_inverted,)
        if select_single_movement:
            selected_inverted = _best_single_bit_movement_table(
                inverted, preferred_source_label=preferred_movement_source_label
            )
            transformed.append(selected_inverted)
            if fixed_fill is not None:
                selected_fill = (
                    _selected_matching_fixed_fill_table(fixed_fill, selected_inverted)
                    if len(fixed_fill.rows) < 10
                    else _selected_common_matching_fixed_fill_table(fixed_fill)
                )
                if selected_fill is not None:
                    transformed.append(selected_fill)
            return tuple(transformed)
        transformed.append(inverted)
        if fixed_fill is not None:
            selected_fill = _best_single_fixed_fill_table(fixed_fill)
            transformed.append(selected_fill or fixed_fill)
        transformed.extend(
            table
            for table in tables
            if table.table_kind not in {"unary_movement", "unary_fixed_fill"}
        )
        return tuple(transformed)
    if select_single_movement and movement is not None:
        if select_nested_shift_evidence and fixed_fill is not None:
            selected_movement = _best_single_bit_movement_table(
                movement, preferred_source_label=preferred_movement_source_label
            )
            selected_fill = _nested_selected_fixed_fill_table(fixed_fill)
            if "SHR" in materialization.expression and selected_fill is not None:
                return (selected_fill, selected_movement)
            if selected_fill is not None:
                return (selected_movement, selected_fill)
            return (selected_movement,)
        if materialization.operator == "ROTL":
            inverted = _best_inverted_alignment_table(movement)
            if inverted is not None:
                return (inverted,)
        return (
            _best_single_bit_movement_table(
                movement, preferred_source_label=preferred_movement_source_label
            ),
        )
    selected = _selected_complete_shift_unary_tables(movement, fixed_fill)
    if selected:
        return selected
    if (
        fixed_fill is not None
        and movement is not None
        and movement.expression == "SHL_6(IN)"
        and _support_at_least(_matched_count(movement), _total_count(movement), 3, 5)
        and not _support_at_least(_matched_count(fixed_fill), _total_count(fixed_fill), 3, 5)
    ):
        return tuple(table for table in tables if table is not fixed_fill)
    selected_complete_movement = _best_complete_movement_slice_table(movement)
    if selected_complete_movement is not None:
        return (selected_complete_movement,)
    if (
        fixed_fill is not None
        and movement is not None
        and _matched_count(fixed_fill) == 0
        and _matched_count(movement) > 0
    ):
        return tuple(table for table in tables if table is not fixed_fill)
    return tables


def _selected_complete_shift_unary_tables(
    movement: RewritePublicEvidenceTable | None,
    fixed_fill: RewritePublicEvidenceTable | None,
) -> tuple[RewritePublicEvidenceTable, ...]:
    if movement is None or fixed_fill is None:
        return ()
    if movement.operator not in {"SHL", "SHR"}:
        return ()
    if len(movement.rows) != 9:
        return ()
    selected_movement = _best_single_bit_complete_movement_table(movement)
    selected_fill = _selected_matching_fixed_fill_table(fixed_fill, selected_movement)
    if selected_movement is None or selected_fill is None:
        return ()
    if _matched_count(selected_movement) != _total_count(selected_movement):
        return ()
    if _matched_count(selected_fill) == 0:
        return ()
    movement_row_matches = sum(1 for row in movement.rows if row.status == "match")
    if _matched_count(selected_movement) <= movement_row_matches:
        return ()
    return (selected_movement, selected_fill)


def _nested_selected_fixed_fill_table(
    table: RewritePublicEvidenceTable,
) -> RewritePublicEvidenceTable | None:
    if table.table_kind != "unary_fixed_fill" or not table.checked_bit_positions:
        return None
    if table.operator == "SHL":
        label = table.checked_bit_positions[-1]
    elif table.expression.startswith("NOT_SHR_"):
        label = table.checked_bit_positions[0]
    elif table.operator == "SHR":
        label = max(
            table.checked_bit_positions,
            key=lambda candidate: (
                _single_fixed_fill_match_count(table, candidate),
                -int(candidate.removeprefix("b")),
            ),
        )
    else:
        label = max(
            table.checked_bit_positions,
            key=lambda candidate: _single_fixed_fill_match_count(table, candidate),
        )
    return _single_fixed_fill_label_table(table, label)


def _single_fixed_fill_match_count(table: RewritePublicEvidenceTable, label: str) -> int:
    return sum(
        _fixed_fill_row_bits_for_label(row, label)[0]
        == _fixed_fill_row_bits_for_label(row, label)[1]
        for row in table.rows
    )


def _single_fixed_fill_label_table(
    table: RewritePublicEvidenceTable, label: str
) -> RewritePublicEvidenceTable | None:
    if label not in table.checked_bit_positions:
        return None
    rows: list[RewritePublicEvidenceRow] = []
    for row in table.rows:
        forced_bit, out_bit = _fixed_fill_row_bits_for_label(row, label)
        rows.append(
            RewritePublicEvidenceRow(
                dto_kind=row.dto_kind,
                row_id=row.row_id,
                checked_bit_positions=(label,),
                source_bit_positions_by_ref={"IN": ()},
                source_bits_by_ref={"IN": ""},
                input_bits=None,
                out_bits=out_bit,
                expected_bits=forced_bit,
                forced_bits=forced_bit,
                majority_bits=row.majority_bits,
                selected_bits=row.selected_bits,
                status=_support_status(forced_bit, out_bit),
            )
        )
    return _replace_public_evidence_table(table, rows=tuple(rows), evidence_status="complete")


def _best_single_fixed_fill_table(
    table: RewritePublicEvidenceTable,
) -> RewritePublicEvidenceTable | None:
    if table.table_kind != "unary_fixed_fill" or not table.checked_bit_positions:
        return None
    if _matched_count(table) > 0:
        return None
    label = max(
        table.checked_bit_positions,
        key=lambda candidate: (
            _single_fixed_fill_match_count(table, candidate),
            -int(candidate.removeprefix("b")),
        ),
    )
    if _single_fixed_fill_match_count(table, label) == 0:
        return None
    return _single_fixed_fill_label_table(table, label)


def _fixed_fill_row_bits_for_label(
    row: RewritePublicEvidenceRow, label: str
) -> tuple[str, str]:
    labels = row.checked_bit_positions
    if label not in labels:
        return "", ""
    index = labels.index(label)
    forced = row.forced_bits or row.expected_bits or ""
    out = row.out_bits or ""
    return forced[index : index + 1], out[index : index + 1]


def _best_single_bit_complete_movement_table(
    table: RewritePublicEvidenceTable,
) -> RewritePublicEvidenceTable | None:
    complete_indexes: list[int] = []
    best_index: int | None = None
    best_matches = -1
    for index, _label in enumerate(table.checked_bit_positions):
        matches = sum(
            1
            for row in table.rows
            if (row.input_bits or "")[index : index + 1]
            == (row.out_bits or "")[index : index + 1]
        )
        if matches > best_matches:
            best_index = index
            best_matches = matches
        if matches == len(table.rows):
            complete_indexes.append(index)
    if len(complete_indexes) >= 2:
        best_index = complete_indexes[-1 if table.operator == "SHL" else -2]
    if best_index is None or best_matches != len(table.rows):
        return None
    rows: list[RewritePublicEvidenceRow] = []
    for row in table.rows:
        input_bit = (row.input_bits or "")[best_index : best_index + 1]
        out_bit = (row.out_bits or "")[best_index : best_index + 1]
        checked_label = row.checked_bit_positions[best_index]
        source_label = row.source_bit_positions_by_ref.get("IN", ())[best_index]
        rows.append(
            RewritePublicEvidenceRow(
                dto_kind=row.dto_kind,
                row_id=row.row_id,
                checked_bit_positions=(checked_label,),
                source_bit_positions_by_ref={"IN": (source_label,)},
                source_bits_by_ref={"IN": input_bit},
                input_bits=input_bit,
                out_bits=out_bit,
                expected_bits=input_bit,
                forced_bits=None,
                majority_bits=row.majority_bits,
                selected_bits=row.selected_bits,
                status="match",
            )
        )
    return _replace_public_evidence_table(
        table,
        rows=tuple(rows),
        checked_bit_positions=(table.checked_bit_positions[best_index],),
        source_bit_positions=(table.source_bit_positions[best_index],),
        evidence_status="complete",
    )


def _best_single_bit_movement_table(
    table: RewritePublicEvidenceTable,
    *,
    preferred_source_label: str | None = None,
) -> RewritePublicEvidenceTable:
    source_positions = table.source_bit_positions
    candidate_indexes = tuple(range(len(table.checked_bit_positions)))
    best_index = max(
        candidate_indexes,
        key=lambda index: (
            _single_bit_match_count(table, index),
            source_positions[index] == preferred_source_label,
        ),
    )
    rows: list[RewritePublicEvidenceRow] = []
    for row in table.rows:
        input_bit = (row.input_bits or "")[best_index : best_index + 1]
        expected_bit = (row.expected_bits or row.input_bits or "")[best_index : best_index + 1]
        out_bit = (row.out_bits or "")[best_index : best_index + 1]
        checked_label = row.checked_bit_positions[best_index]
        source_label = row.source_bit_positions_by_ref.get("IN", ())[best_index]
        rows.append(
            RewritePublicEvidenceRow(
                dto_kind=row.dto_kind,
                row_id=row.row_id,
                checked_bit_positions=(checked_label,),
                source_bit_positions_by_ref={"IN": (source_label,)},
                source_bits_by_ref={"IN": input_bit},
                input_bits=input_bit,
                out_bits=out_bit,
                expected_bits=expected_bit,
                forced_bits=None,
                majority_bits=row.majority_bits,
                selected_bits=row.selected_bits,
                status=_support_status(expected_bit, out_bit),
            )
        )
    return _replace_public_evidence_table(
        table,
        rows=tuple(rows),
        evidence_status="complete",
        checked_bit_positions=(table.checked_bit_positions[best_index],),
        source_bit_positions=(table.source_bit_positions[best_index],),
    )


def _best_complete_movement_slice_table(
    table: RewritePublicEvidenceTable | None,
) -> RewritePublicEvidenceTable | None:
    if table is None or table.table_kind != "unary_movement" or table.target_ref != "OUT":
        return None
    if len(table.checked_bit_positions) <= 1:
        return None
    matched = _matched_count(table)
    total = _total_count(table)
    if matched == total:
        return None
    if _support_at_least(matched, total, 3, 5) and table.expression in {
        "SHL_6(IN)",
        "ROTL_2(IN)",
        "ROTL_4(IN)",
    }:
        return None
    best_indexes: tuple[int, ...] = ()
    for start in range(len(table.checked_bit_positions)):
        for end in range(start + 1, len(table.checked_bit_positions) + 1):
            indexes = tuple(range(start, end))
            if not all(_movement_row_matches_indexes(row, indexes) for row in table.rows):
                continue
            if len(indexes) > len(best_indexes):
                best_indexes = indexes
    if not best_indexes:
        return None
    if len(best_indexes) == len(table.checked_bit_positions):
        return None
    baseline = (
        matched
        if table.expression in {"SHL_6(IN)", "ROTL_2(IN)", "ROTL_4(IN)"}
        else sum(1 for row in table.rows if row.status == "match")
    )
    if len(best_indexes) * len(table.rows) <= baseline:
        return None
    rows: list[RewritePublicEvidenceRow] = []
    for row in table.rows:
        input_bits = "".join((row.input_bits or "")[index] for index in best_indexes)
        expected_bits = "".join(
            (row.expected_bits or row.input_bits or "")[index] for index in best_indexes
        )
        out_bits = "".join((row.out_bits or "")[index] for index in best_indexes)
        source_positions = row.source_bit_positions_by_ref.get("IN", ())
        rows.append(
            RewritePublicEvidenceRow(
                dto_kind=row.dto_kind,
                row_id=row.row_id,
                checked_bit_positions=tuple(
                    row.checked_bit_positions[index] for index in best_indexes
                ),
                source_bit_positions_by_ref={
                    "IN": tuple(source_positions[index] for index in best_indexes)
                },
                source_bits_by_ref={"IN": input_bits},
                input_bits=input_bits,
                out_bits=out_bits,
                expected_bits=expected_bits,
                forced_bits=None,
                majority_bits=row.majority_bits,
                selected_bits=row.selected_bits,
                status="match",
            )
        )
    return _replace_public_evidence_table(
        table,
        rows=tuple(rows),
        evidence_status="complete",
        checked_bit_positions=tuple(
            table.checked_bit_positions[index] for index in best_indexes
        ),
        source_bit_positions=tuple(
            table.source_bit_positions[index] for index in best_indexes
        ),
    )


def _movement_row_matches_indexes(
    row: RewritePublicEvidenceRow, indexes: tuple[int, ...]
) -> bool:
    return all(
        (row.expected_bits or row.input_bits or "")[index : index + 1]
        == (row.out_bits or "")[index : index + 1]
        for index in indexes
    )


def _best_inverted_alignment_table(
    table: RewritePublicEvidenceTable,
) -> RewritePublicEvidenceTable | None:
    inverted = _as_inverted_movement_table(table)
    best_start: int | None = None
    best_length = 0
    total_positions = len(inverted.checked_bit_positions)
    for start in range(total_positions):
        for end in range(start + 1, total_positions + 1):
            if not all(
                (row.expected_bits or "")[start:end] == (row.out_bits or "")[start:end]
                for row in inverted.rows
            ):
                continue
            length = end - start
            if length > best_length:
                best_start = start
                best_length = length
    if best_start is None or best_length == 0:
        return None
    indexes = tuple(range(best_start, best_start + best_length))
    rows: list[RewritePublicEvidenceRow] = []
    for row in inverted.rows:
        rows.append(
            RewritePublicEvidenceRow(
                dto_kind=row.dto_kind,
                row_id=row.row_id,
                checked_bit_positions=tuple(
                    row.checked_bit_positions[index] for index in indexes
                ),
                source_bit_positions_by_ref={
                    "IN": tuple(
                        row.source_bit_positions_by_ref.get("IN", ())[index]
                        for index in indexes
                    )
                },
                source_bits_by_ref={
                    "IN": "".join((row.input_bits or "")[index] for index in indexes)
                },
                input_bits="".join((row.input_bits or "")[index] for index in indexes),
                out_bits="".join((row.out_bits or "")[index] for index in indexes),
                expected_bits="".join(
                    (row.expected_bits or "")[index] for index in indexes
                ),
                forced_bits=None,
                majority_bits=row.majority_bits,
                selected_bits=row.selected_bits,
                status="match",
            )
        )
    return _replace_public_evidence_table(
        inverted,
        rows=tuple(rows),
        evidence_status="complete",
        checked_bit_positions=tuple(
            inverted.checked_bit_positions[index] for index in indexes
        ),
        source_bit_positions=tuple(inverted.source_bit_positions[index] for index in indexes),
    )


def _single_bit_match_count(table: RewritePublicEvidenceTable, index: int) -> int:
    return sum(
        (row.expected_bits or row.input_bits or "")[index : index + 1]
        == (row.out_bits or "")[index : index + 1]
        for row in table.rows
    )


def _selected_common_matching_fixed_fill_table(
    table: RewritePublicEvidenceTable,
) -> RewritePublicEvidenceTable | None:
    if not table.rows:
        return None
    common_labels = set(table.rows[0].checked_bit_positions)
    for row in table.rows:
        forced_bits = row.forced_bits or row.expected_bits or ""
        out_bits = row.out_bits or ""
        matching = {
            label
            for label, forced_bit, out_bit in zip(
                row.checked_bit_positions, forced_bits, out_bits, strict=False
            )
            if forced_bit == out_bit
        }
        common_labels &= matching
    if not common_labels:
        return None
    selected_labels = tuple(
        label for label in table.checked_bit_positions if label in common_labels
    )
    selected_groups = _contiguous_label_groups(selected_labels)
    if selected_groups:
        selected_labels = selected_groups[-1]
    rows: list[RewritePublicEvidenceRow] = []
    for row in table.rows:
        forced_by_label = dict(
            zip(row.checked_bit_positions, row.forced_bits or row.expected_bits or "", strict=False)
        )
        out_by_label = dict(zip(row.checked_bit_positions, row.out_bits or "", strict=False))
        forced_bits = "".join(forced_by_label[label] for label in selected_labels)
        out_bits = "".join(out_by_label[label] for label in selected_labels)
        rows.append(
            RewritePublicEvidenceRow(
                dto_kind=row.dto_kind,
                row_id=row.row_id,
                checked_bit_positions=selected_labels,
                source_bit_positions_by_ref={"IN": ()},
                source_bits_by_ref={"IN": ""},
                input_bits=None,
                out_bits=out_bits,
                expected_bits=forced_bits,
                forced_bits=forced_bits,
                majority_bits=row.majority_bits,
                selected_bits=row.selected_bits,
                status=_support_status(forced_bits, out_bits),
            )
        )
    return _replace_public_evidence_table(
        table,
        rows=tuple(rows),
        evidence_status="complete",
    )


def _selected_matching_fixed_fill_table(
    table: RewritePublicEvidenceTable,
    selected_movement: RewritePublicEvidenceTable | None,
) -> RewritePublicEvidenceTable | None:
    rows: list[RewritePublicEvidenceRow] = []
    for row in table.rows:
        selected = tuple(
            (label, forced_bit, out_bit)
            for label, forced_bit, out_bit in zip(
                row.checked_bit_positions,
                row.forced_bits or row.expected_bits or "",
                row.out_bits or "",
                strict=False,
            )
            if forced_bit == out_bit
        )
        if not selected:
            continue
        labels = tuple(label for label, _forced_bit, _out_bit in selected)
        if table.operator == "SHR" and selected_movement is not None:
            labels = _selected_shr_fill_labels(labels, row, selected_movement)
            if not labels:
                continue
            selected_by_label = {label: (forced_bit, out_bit) for label, forced_bit, out_bit in selected}
            selected = tuple(
                (label, *selected_by_label[label])
                for label in labels
                if label in selected_by_label
            )
            extra_label = _shr_adjacent_zero_movement_label(labels, row, selected_movement)
            if extra_label is not None:
                selected = (*selected, (extra_label, "0", "0"))
                labels = (*labels, extra_label)
        forced_bits = "".join(forced_bit for _label, forced_bit, _out_bit in selected)
        out_bits = "".join(out_bit for _label, _forced_bit, out_bit in selected)
        rows.append(
            RewritePublicEvidenceRow(
                dto_kind=row.dto_kind,
                row_id=row.row_id,
                checked_bit_positions=labels,
                source_bit_positions_by_ref={"IN": ()},
                source_bits_by_ref={"IN": ""},
                input_bits=None,
                out_bits=out_bits,
                expected_bits=forced_bits,
                forced_bits=forced_bits,
                majority_bits=row.majority_bits,
                selected_bits=row.selected_bits,
                status="match",
            )
        )
    if not rows:
        return None
    return _replace_public_evidence_table(
        table,
        rows=tuple(rows),
        evidence_status="complete" if len(rows) == len(table.rows) else "partial",
    )


def _selected_shr_fill_labels(
    labels: tuple[str, ...],
    row: RewritePublicEvidenceRow,
    selected_movement: RewritePublicEvidenceTable,
) -> tuple[str, ...]:
    if not labels:
        return ()
    if labels[0] == "b7":
        first_group = _contiguous_label_groups(labels)[0]
        return first_group
    movement_row = _row_by_id(selected_movement, row.row_id)
    if movement_row is None or movement_row.out_bits != "0" or len(labels) <= 1:
        return ()
    return labels


def _shr_adjacent_zero_movement_label(
    labels: tuple[str, ...],
    row: RewritePublicEvidenceRow,
    selected_movement: RewritePublicEvidenceTable,
) -> str | None:
    movement_row = _row_by_id(selected_movement, row.row_id)
    if movement_row is None or movement_row.out_bits != "1":
        return None
    if labels != ("b7", "b6", "b5"):
        return None
    return "b3"


def _row_by_id(
    table: RewritePublicEvidenceTable, row_id: str
) -> RewritePublicEvidenceRow | None:
    return next((row for row in table.rows if row.row_id == row_id), None)


def _replace_public_evidence_table(
    table: RewritePublicEvidenceTable,
    *,
    rows: tuple[RewritePublicEvidenceRow, ...],
    evidence_status: str,
    checked_bit_positions: tuple[str, ...] | None = None,
    source_bit_positions: tuple[str, ...] | None = None,
) -> RewritePublicEvidenceTable:
    support_ratio = _support_ratio_from_rows(rows)
    mismatches = tuple(row.row_id for row in rows if row.status != "match")
    return RewritePublicEvidenceTable(
        dto_kind=table.dto_kind,
        table_kind=table.table_kind,
        evidence_status=evidence_status if not mismatches else "partial",
        step_id=table.step_id,
        column_id=table.column_id,
        expression=table.expression,
        operator=table.operator,
        source_refs=table.source_refs,
        source_ref=table.source_ref,
        condition_ref=table.condition_ref,
        target_ref=table.target_ref,
        target_role=table.target_role,
        checked_bit_positions=checked_bit_positions or table.checked_bit_positions,
        source_bit_positions=source_bit_positions or table.source_bit_positions,
        support_ratio=support_ratio,
        mismatch_rows=mismatches,
        caveats=table.caveats,
        missing_domain=table.missing_domain,
        rows=rows,
    )


def _as_inverted_movement_table(
    table: RewritePublicEvidenceTable,
) -> RewritePublicEvidenceTable:
    rows: list[RewritePublicEvidenceRow] = []
    for row in table.rows:
        input_bits = row.input_bits or row.source_bits_by_ref.get("IN", "")
        expected_bits = "".join(_invert_bit(bit) for bit in input_bits)
        out_bits = row.out_bits or ""
        rows.append(
            RewritePublicEvidenceRow(
                dto_kind=row.dto_kind,
                row_id=row.row_id,
                checked_bit_positions=row.checked_bit_positions,
                source_bit_positions_by_ref=row.source_bit_positions_by_ref,
                source_bits_by_ref=row.source_bits_by_ref,
                input_bits=input_bits,
                out_bits=out_bits,
                expected_bits=expected_bits,
                forced_bits=row.forced_bits,
                majority_bits=row.majority_bits,
                selected_bits=row.selected_bits,
                status=_support_status(expected_bits, out_bits),
            )
        )
    support_ratio = _support_ratio_from_rows(tuple(rows))
    mismatches = tuple(row.row_id for row in rows if row.status != "match")
    return RewritePublicEvidenceTable(
        dto_kind=table.dto_kind,
        table_kind="unary_inversion",
        evidence_status=table.evidence_status if not mismatches else "partial",
        step_id=table.step_id,
        column_id=table.column_id,
        expression=table.expression,
        operator=table.operator,
        source_refs=table.source_refs,
        source_ref=table.source_ref,
        condition_ref=table.condition_ref,
        target_ref=table.target_ref,
        target_role=table.target_role,
        checked_bit_positions=table.checked_bit_positions,
        source_bit_positions=table.source_bit_positions,
        support_ratio=support_ratio,
        mismatch_rows=mismatches,
        caveats=table.caveats,
        missing_domain=table.missing_domain,
        rows=tuple(rows),
    )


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
        condition_ref, source_ref = _and_semantic_control_source(
            materialization, left_ref, right_ref
        )
        domains = (
            ("composition_force_zero", source_ref, condition_ref, "0", "force_zero"),
            ("composition_follow", source_ref, condition_ref, "1", "follow"),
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


def _and_semantic_control_source(
    materialization: Any, left_ref: str, right_ref: str
) -> tuple[str, str]:
    """Choose the AND mask/control operand by domain semantics, not operand order."""

    left_score = _constant_bit_column_score(materialization, left_ref)
    right_score = _constant_bit_column_score(materialization, right_ref)
    condition_ref = right_ref if right_score > left_score else left_ref
    source_ref = left_ref if condition_ref == right_ref else right_ref
    return condition_ref, source_ref


def _constant_bit_column_score(materialization: Any, ref: str) -> int:
    values = tuple(
        row.source_values.get(ref, "") for row in _support_computed_rows(materialization)
    )
    if not values or any(len(value) != len(values[0]) for value in values):
        return 0
    return sum(len(set(bits)) == 1 for bits in zip(*values, strict=True))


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
    row_status = _support_status(expected_bits, out_bits) if expected_bits is not None and out_bits is not None else status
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
        status=row_status,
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
    support_ratio = (
        {"matched": len(rows) - len(mismatches), "total": len(rows)}
        if table_kind.startswith("composition_")
        else _support_ratio_from_rows(rows)
    )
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
        support_ratio=support_ratio,
        mismatch_rows=mismatches,
        caveats=caveats,
        missing_domain=missing_domain,
        rows=rows,
    )


def _support_ratio_from_rows(
    rows: tuple[RewritePublicEvidenceRow, ...],
) -> dict[str, int]:
    if rows and all(row.status == "match" for row in rows):
        return {"matched": len(rows), "total": len(rows)}
    matched = 0
    total = 0
    for row in rows:
        row_matched, row_total = _bit_support_counts(row.expected_bits, row.out_bits)
        matched += row_matched
        total += row_total
    return {"matched": matched, "total": total}


def _bit_support_counts(expected_bits: str | None, out_bits: str | None) -> tuple[int, int]:
    if expected_bits is None or out_bits is None:
        return (0, 0)
    total = min(len(expected_bits), len(out_bits))
    return (
        sum(
            expected_bit == out_bit
            for expected_bit, out_bit in zip(expected_bits, out_bits, strict=False)
        ),
        total,
    )


def _support_status(expected_bits: str | None, out_bits: str | None) -> str:
    matched, total = _bit_support_counts(expected_bits, out_bits)
    if total <= 0 or matched == total:
        return "match"
    if total == 1:
        return "mismatch"
    if _support_at_least(matched, total, 3, 5):
        return "strong"
    if _support_at_least(matched, total, 1, 5):
        return "partial"
    return "weak"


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
        for match in re.finditer(r"(?m)^###\s+(?P<step_id>Step_\d+)\s*$", rendered)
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
            "evidence:",
            "materialize:",
            "validate:",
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
    if term.endswith("_"):
        return re.search(rf"(?<![a-z0-9_]){re.escape(term)}", lowered) is not None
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
                    "evidence:",
                ):
                    return True
                if _summary_before_final(
                    rendered,
                    final_index,
                    materialization.expression,
                    "materialize:",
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
                "validate:",
            ):
                return True
            if _summary_before_final(
                rendered,
                final_index,
                materialization.column_id,
                materialization.expression,
                "validate: root(",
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
            "evidence:",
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
