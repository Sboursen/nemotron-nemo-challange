"""Public column-plan lowering and visible trace scheduling."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Mapping

from reasoners.bit_manipulation.errors import BitReasonerFailure, BitReasonerHardFail
from reasoners.bit_manipulation.formula import (
    FormulaNode,
    canonical_key,
    evaluate_formula,
    parse_formula,
    public_formula,
)
from reasoners.bit_manipulation.input import BitInvestigationProblem


@dataclass(frozen=True)
class ColumnPlanNode:
    dto_kind: str
    column_id: str
    step_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    is_root: bool


@dataclass(frozen=True)
class ColumnJustificationCard:
    dto_kind: str
    column_id: str
    expression: str
    expression_ref: str
    operator: str
    operator_ref: str
    source_refs: tuple[str, ...]
    computed_support_values: Mapping[str, str]
    computed_query_value: str
    linked_visible_observation_ids: tuple[str, ...]
    pattern_family_names: tuple[str, ...]
    public_evidence_refs: tuple[str, ...]
    operation_introduction_ref: str | None
    operation_pattern_validation_refs: Mapping[str, Any] | None
    root_output_validation_refs: Mapping[str, Any] | None
    selection_rationale: Mapping[str, Any]


@dataclass(frozen=True)
class VisibleTraceDelta:
    dto_kind: str
    added_column_id: str
    added_expression: str
    visible_columns_before: tuple[str, ...]
    visible_columns_after: tuple[str, ...]
    values_by_row: Mapping[str, str]
    computed_query_value: str
    column_justification_card: ColumnJustificationCard | None


@dataclass(frozen=True)
class ColumnTrace:
    dto_kind: str
    column_plan: tuple[ColumnPlanNode, ...]
    steps: tuple[str, ...]
    visible_trace_deltas: tuple[VisibleTraceDelta, ...]
    root_column_id: str


_UNARY_OPERATORS = {"NOT", "SHL", "SHR", "ROTL"}
_COMPOSITION_OPERATORS = {"XOR", "AND", "OR", "MAJ", "CHOICE"}
_COMMUTATIVE_OPERATORS = {"XOR", "AND", "OR", "MAJ"}
_COLUMN_RE = re.compile(r"^Col_(\d+)$")


def build_column_trace(source: BitInvestigationProblem | FormulaNode) -> ColumnTrace:
    if isinstance(source, BitInvestigationProblem):
        root = parse_formula(source.chosen_formula)
        row_inputs = tuple(
            (example.row_id, example.input_value) for example in source.examples
        )
        query_input = source.target_input
    else:
        root = source
        row_inputs = ()
        query_input = ""

    material_nodes = _collect_material_nodes(root)
    if not material_nodes:
        _hard_fail("column_plan_error", "No operation nodes were available to lower.")

    materialized: dict[tuple[object, ...], str] = {}
    visible_columns: tuple[str, ...] = ()
    plan_nodes: list[ColumnPlanNode] = []
    deltas: list[VisibleTraceDelta] = []
    step_index = 1

    step_1 = [node for node in material_nodes if _is_public_unary_leaf(node)]
    if step_1:
        _materialize_wave(
            step_id="Step_1",
            wave_nodes=step_1,
            materialized=materialized,
            visible_columns=visible_columns,
            plan_nodes=plan_nodes,
            deltas=deltas,
            row_inputs=row_inputs,
            query_input=query_input,
        )
        visible_columns = tuple(node.column_id for node in plan_nodes)
        step_index = 2

    while len(materialized) < len(material_nodes):
        step_id = f"Step_{step_index}"
        ready = [
            node
            for node in material_nodes
            if canonical_key(node) not in materialized
            and not _is_public_unary_leaf(node)
            and _sources_ready(node, materialized)
        ]
        if not ready:
            _hard_fail(
                "column_plan_error",
                "Could not lower remaining formula nodes with visible sources.",
            )
        before_count = len(plan_nodes)
        _materialize_wave(
            step_id=step_id,
            wave_nodes=ready,
            materialized=materialized,
            visible_columns=visible_columns,
            plan_nodes=plan_nodes,
            deltas=deltas,
            row_inputs=row_inputs,
            query_input=query_input,
        )
        visible_columns = tuple(node.column_id for node in plan_nodes)
        if len(plan_nodes) == before_count:
            _hard_fail("column_plan_error", "Column lowering made no progress.")
        step_index += 1

    root_column_id = materialized[canonical_key(root)]
    column_plan = tuple(
        ColumnPlanNode(
            dto_kind=node.dto_kind,
            column_id=node.column_id,
            step_id=node.step_id,
            expression=node.expression,
            operator=node.operator,
            source_refs=node.source_refs,
            is_root=node.column_id == root_column_id,
        )
        for node in plan_nodes
    )
    return ColumnTrace(
        dto_kind="public",
        column_plan=column_plan,
        steps=tuple(dict.fromkeys(node.step_id for node in column_plan)),
        visible_trace_deltas=tuple(deltas),
        root_column_id=root_column_id,
    )


def validate_column_plan_sources(
    *,
    step_id: str,
    expression: str,
    source_refs: tuple[str, ...],
    visible_columns_before: tuple[str, ...],
    current_wave_columns: tuple[str, ...],
) -> None:
    allowed = {"IN", *visible_columns_before}
    forbidden = set(current_wave_columns)
    for source_ref in source_refs:
        if source_ref in forbidden:
            _hard_fail(
                "source_policy_violation",
                f"{source_ref} is not visible before {step_id}.",
            )
        if source_ref not in allowed:
            _hard_fail(
                "source_policy_violation",
                f"{source_ref} is not a legal public materialization source.",
            )
        if source_ref != "IN" and _COLUMN_RE.fullmatch(source_ref) is None:
            _hard_fail(
                "source_policy_violation",
                f"{source_ref} is not a public source ref.",
            )
    for token in ("OUT", "diff", "node_", "formula", "("):
        if token in expression and token == "(":
            continue
        if token in expression:
            _hard_fail(
                "source_policy_violation",
                f"{expression} contains a forbidden source-policy token.",
            )
    _validate_expression_refs(expression, source_refs)


def _collect_material_nodes(root: FormulaNode) -> tuple[FormulaNode, ...]:
    seen: set[tuple[object, ...]] = set()
    ordered: list[FormulaNode] = []

    def visit(node: FormulaNode) -> None:
        if node.operator == "IN":
            return
        if _is_fused_not_leaf(node):
            _append_once(node, seen, ordered)
            return
        for arg in node.args:
            visit(arg)
        _append_once(node, seen, ordered)

    visit(root)
    return tuple(ordered)


def _append_once(
    node: FormulaNode, seen: set[tuple[object, ...]], ordered: list[FormulaNode]
) -> None:
    key = canonical_key(node)
    if key not in seen:
        seen.add(key)
        ordered.append(node)


def _is_public_unary_leaf(node: FormulaNode) -> bool:
    if _is_fused_not_leaf(node):
        return True
    return node.operator in _UNARY_OPERATORS and node.args[0].operator == "IN"


def _is_fused_not_leaf(node: FormulaNode) -> bool:
    if node.operator != "NOT" or not node.args:
        return False
    child = node.args[0]
    return child.operator in {"SHL", "SHR", "ROTL"} and child.args[0].operator == "IN"


def _sources_ready(
    node: FormulaNode, materialized: dict[tuple[object, ...], str]
) -> bool:
    return all(
        arg.operator == "IN" or canonical_key(arg) in materialized for arg in node.args
    )


def _materialize_wave(
    *,
    step_id: str,
    wave_nodes: list[FormulaNode],
    materialized: dict[tuple[object, ...], str],
    visible_columns: tuple[str, ...],
    plan_nodes: list[ColumnPlanNode],
    deltas: list[VisibleTraceDelta],
    row_inputs: tuple[tuple[str, str], ...],
    query_input: str,
) -> None:
    current_wave_columns = tuple(
        f"Col_{index}"
        for index in range(len(plan_nodes) + 1, len(plan_nodes) + len(wave_nodes) + 1)
    )
    for node in wave_nodes:
        key = canonical_key(node)
        if key in materialized:
            continue
        column_id = f"Col_{len(plan_nodes) + 1}"
        source_refs = _source_refs(node, materialized)
        expression = _public_expression(node, source_refs)
        validate_column_plan_sources(
            step_id=step_id,
            expression=expression,
            source_refs=source_refs,
            visible_columns_before=visible_columns,
            current_wave_columns=current_wave_columns,
        )
        materialized[key] = column_id
        plan_nodes.append(
            ColumnPlanNode(
                dto_kind="public",
                column_id=column_id,
                step_id=step_id,
                expression=expression,
                operator=node.operator or "IN",
                source_refs=source_refs,
                is_root=False,
            )
        )
        visible_after = (
            *visible_columns,
            *current_wave_columns[: len(plan_nodes) - len(visible_columns)],
        )
        deltas.append(
            VisibleTraceDelta(
                dto_kind="public",
                added_column_id=column_id,
                added_expression=expression,
                visible_columns_before=visible_columns,
                visible_columns_after=visible_after,
                values_by_row={
                    row_id: evaluate_formula(node, input_value)
                    for row_id, input_value in row_inputs
                },
                computed_query_value=evaluate_formula(node, query_input)
                if query_input
                else "",
                column_justification_card=None,
            )
        )


def _source_refs(
    node: FormulaNode, materialized: dict[tuple[object, ...], str]
) -> tuple[str, ...]:
    if _is_public_unary_leaf(node):
        return ("IN",)
    refs = tuple(
        "IN" if arg.operator == "IN" else materialized[canonical_key(arg)]
        for arg in node.args
    )
    if node.operator in _COMMUTATIVE_OPERATORS:
        return tuple(sorted(refs, key=_source_sort_key))
    return refs


def _public_expression(node: FormulaNode, source_refs: tuple[str, ...]) -> str:
    if _is_public_unary_leaf(node):
        return public_formula(node)
    if node.operator not in _COMPOSITION_OPERATORS:
        _hard_fail(
            "column_plan_error",
            f"Unsupported materialization operator: {node.operator}",
        )
    return f"{node.operator}({','.join(source_refs)})"


def _source_sort_key(source_ref: str) -> tuple[int, int]:
    if source_ref == "IN":
        return (0, 0)
    match = _COLUMN_RE.fullmatch(source_ref)
    if match is None:
        return (2, 0)
    return (1, int(match.group(1)))


def _validate_expression_refs(expression: str, source_refs: tuple[str, ...]) -> None:
    if "(" not in expression or not expression.endswith(")"):
        _hard_fail("source_policy_violation", "Expression must be functional form.")
    inner = expression[expression.find("(") + 1 : -1]
    rendered_refs = tuple(inner.split(",")) if inner else ()
    if rendered_refs != source_refs:
        _hard_fail(
            "source_policy_violation",
            "Expression refs must match declared public source refs.",
        )


def _hard_fail(code: str, message: str) -> None:
    raise BitReasonerHardFail(
        BitReasonerFailure(
            problem_id=None,
            code=code,  # type: ignore[arg-type]
            stage="column_plan",
            message=message,
            details={},
        )
    )
