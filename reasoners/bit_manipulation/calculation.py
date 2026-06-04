"""Mechanical public-column calculation and final-answer locking."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping

from reasoners.bit_manipulation.bit_ops import (
    bit_and,
    bit_choice,
    bit_maj,
    bit_not,
    bit_or,
    bit_rotl,
    bit_shl,
    bit_shr,
    bit_xor,
)
from reasoners.bit_manipulation.errors import BitReasonerFailure, BitReasonerHardFail
from reasoners.bit_manipulation.input import BitInvestigationProblem
from reasoners.bit_manipulation.trace import ColumnPlanNode, ColumnTrace


@dataclass(frozen=True)
class BitCalculation:
    dto_kind: str
    bit: int
    bit_label: str
    source_bits: Mapping[str, int]
    computed_bit: int


@dataclass(frozen=True)
class ComputedRowValue:
    dto_kind: str
    row_id: str
    is_query_row: bool
    source_values: Mapping[str, str]
    computed_value: str
    bit_calculations: tuple[BitCalculation, ...]


@dataclass(frozen=True)
class ComputedColumn:
    dto_kind: str
    column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    row_values: tuple[ComputedRowValue, ...]
    computed_query_value: str


@dataclass(frozen=True)
class RootValidation:
    dto_kind: str
    root_column_id: str
    comparisons_by_row: Mapping[str, bool]
    all_support_rows_match: bool
    mismatched_support_rows: tuple[str, ...]
    query_row_evaluated: bool


@dataclass(frozen=True)
class TargetFormulaReplayStep:
    dto_kind: str
    step_id: str
    column_id: str
    expression: str
    source_refs: tuple[str, ...]
    source_values: Mapping[str, str]
    computed_value: str


@dataclass(frozen=True)
class TargetFormulaReplay:
    dto_kind: str
    row_id: str
    input_value: str
    steps: tuple[TargetFormulaReplayStep, ...]
    final_column_id: str
    final_answer: str


@dataclass(frozen=True)
class FinalAnswerPath:
    dto_kind: str
    source: str
    step_id: str
    root_column_id: str
    root_expression: str
    computed_query_value: str
    final_answer: str
    boxed_final_answer: str


@dataclass(frozen=True)
class BitCalculationResult:
    dto_kind: str
    column_plan: tuple[ColumnPlanNode, ...]
    computed_columns: tuple[ComputedColumn, ...]
    root_validation: RootValidation
    target_formula_replay: TargetFormulaReplay
    final_answer_path: FinalAnswerPath
    final_answer: str


_UNARY_EXPRESSION_RE = re.compile(r"^(NOT_)?(NOT|SHL|SHR|ROTL)(?:_(\d+))?\(([^()]*)\)$")
_CALL_EXPRESSION_RE = re.compile(r"^([A-Z]+)\(([^()]*)\)$")


def build_bit_calculation(
    problem: BitInvestigationProblem, trace: ColumnTrace
) -> BitCalculationResult:
    visible_by_row = _initial_visible_by_row(problem)
    computed_columns: list[ComputedColumn] = []

    for node in trace.column_plan:
        row_values: list[ComputedRowValue] = []
        for row_id, visible_values in visible_by_row.items():
            source_values = {ref: visible_values[ref] for ref in node.source_refs}
            computed_value = _evaluate_expression(
                node.expression, node.source_refs, source_values
            )
            row_values.append(
                ComputedRowValue(
                    dto_kind="public",
                    row_id=row_id,
                    is_query_row=row_id == "Query_Row",
                    source_values=source_values,
                    computed_value=computed_value,
                    bit_calculations=_bit_calculations(
                        node.expression, node.source_refs, source_values, computed_value
                    ),
                )
            )
            visible_values[node.column_id] = computed_value
        computed_columns.append(
            ComputedColumn(
                dto_kind="public",
                column_id=node.column_id,
                expression=node.expression,
                operator=node.operator,
                source_refs=node.source_refs,
                row_values=tuple(row_values),
                computed_query_value=visible_by_row["Query_Row"][node.column_id],
            )
        )

    root_column = _root_column(trace.root_column_id, tuple(computed_columns))
    root_node = _root_node(trace.root_column_id, trace.column_plan)
    root_validation = _validate_root(problem, root_column)
    if not root_validation.all_support_rows_match:
        _hard_fail(
            problem.id,
            "Root column did not match every support-row OUT.",
            {"mismatched_support_rows": root_validation.mismatched_support_rows},
        )

    target_formula_replay = _replay_target_formula(problem, trace.column_plan)
    final_answer = target_formula_replay.final_answer
    final_answer_path = FinalAnswerPath(
        dto_kind="public",
        source="target_formula_replay",
        step_id=root_node.step_id,
        root_column_id=target_formula_replay.final_column_id,
        root_expression=root_column.expression,
        computed_query_value=final_answer,
        final_answer=final_answer,
        boxed_final_answer=f"\\boxed{{{final_answer}}}",
    )
    return BitCalculationResult(
        dto_kind="public",
        column_plan=trace.column_plan,
        computed_columns=tuple(computed_columns),
        root_validation=root_validation,
        target_formula_replay=target_formula_replay,
        final_answer_path=final_answer_path,
        final_answer=final_answer,
    )


def _initial_visible_by_row(
    problem: BitInvestigationProblem,
) -> dict[str, dict[str, str]]:
    visible = {
        example.row_id: {"IN": example.input_value} for example in problem.examples
    }
    visible["Query_Row"] = {"IN": problem.target_input}
    return visible


def _evaluate_expression(
    expression: str, source_refs: tuple[str, ...], source_values: Mapping[str, str]
) -> str:
    unary = _UNARY_EXPRESSION_RE.fullmatch(expression)
    if unary is not None:
        not_prefix, operator, amount_text, _ = unary.groups()
        value = source_values[source_refs[0]]
        if operator == "NOT":
            computed = bit_not(value)
        elif operator == "SHL":
            computed = bit_shl(value, _amount(amount_text))
        elif operator == "SHR":
            computed = bit_shr(value, _amount(amount_text))
        elif operator == "ROTL":
            computed = bit_rotl(value, _amount(amount_text))
        else:
            _calculation_fail(f"Unsupported unary expression: {expression}")
        return bit_not(computed) if not_prefix else computed

    call = _CALL_EXPRESSION_RE.fullmatch(expression)
    if call is None:
        _calculation_fail(f"Could not parse public expression: {expression}")
    operator = call.group(1)
    values = tuple(source_values[ref] for ref in source_refs)
    if operator == "XOR":
        return bit_xor(values[0], values[1])
    if operator == "AND":
        return bit_and(values[0], values[1])
    if operator == "OR":
        return bit_or(values[0], values[1])
    if operator == "MAJ":
        return bit_maj(values[0], values[1], values[2])
    if operator == "CHOICE":
        return bit_choice(values[0], values[1], values[2])
    _calculation_fail(f"Unsupported composition expression: {expression}")


def _bit_calculations(
    expression: str,
    source_refs: tuple[str, ...],
    source_values: Mapping[str, str],
    computed_value: str,
) -> tuple[BitCalculation, ...]:
    return tuple(
        BitCalculation(
            dto_kind="public",
            bit=bit,
            bit_label=f"b{bit}",
            source_bits=_source_bits(expression, source_refs, source_values, index),
            computed_bit=int(computed_value[index]),
        )
        for index, bit in enumerate(range(7, -1, -1))
    )


def _source_bits(
    expression: str,
    source_refs: tuple[str, ...],
    source_values: Mapping[str, str],
    output_index: int,
) -> Mapping[str, int]:
    unary = _UNARY_EXPRESSION_RE.fullmatch(expression)
    if unary is None:
        return {ref: int(source_values[ref][output_index]) for ref in source_refs}

    _, operator, amount_text, _ = unary.groups()
    ref = source_refs[0]
    amount = _amount(amount_text) if operator != "NOT" else 0
    if operator == "NOT":
        return {ref: int(source_values[ref][output_index])}
    if operator == "SHL":
        source_index = output_index + amount
        if source_index >= 8:
            return {ref: 0}
        return {ref: int(source_values[ref][source_index])}
    if operator == "SHR":
        source_index = output_index - amount
        if source_index < 0:
            return {ref: 0}
        return {ref: int(source_values[ref][source_index])}
    if operator == "ROTL":
        return {ref: int(source_values[ref][(output_index + amount) % 8])}
    _calculation_fail(f"Unsupported bit calculation expression: {expression}")


def _validate_root(
    problem: BitInvestigationProblem, root_column: ComputedColumn
) -> RootValidation:
    expected_by_row = {
        example.row_id: example.output_value for example in problem.examples
    }
    comparisons = {
        value.row_id: value.computed_value == expected_by_row[value.row_id]
        for value in root_column.row_values
        if not value.is_query_row
    }
    mismatches = tuple(row_id for row_id, matched in comparisons.items() if not matched)
    return RootValidation(
        dto_kind="public",
        root_column_id=root_column.column_id,
        comparisons_by_row=comparisons,
        all_support_rows_match=not mismatches,
        mismatched_support_rows=mismatches,
        query_row_evaluated=any(value.is_query_row for value in root_column.row_values),
    )


def _replay_target_formula(
    problem: BitInvestigationProblem,
    column_plan: tuple[ColumnPlanNode, ...],
) -> TargetFormulaReplay:
    visible_values = {"IN": problem.target_input}
    replay_steps: list[TargetFormulaReplayStep] = []
    for node in column_plan:
        source_values = {ref: visible_values[ref] for ref in node.source_refs}
        computed_value = _evaluate_expression(
            node.expression, node.source_refs, source_values
        )
        visible_values[node.column_id] = computed_value
        replay_steps.append(
            TargetFormulaReplayStep(
                dto_kind="public",
                step_id=node.step_id,
                column_id=node.column_id,
                expression=node.expression,
                source_refs=node.source_refs,
                source_values=source_values,
                computed_value=computed_value,
            )
        )
    root_node = next((node for node in column_plan if node.is_root), None)
    if root_node is None:
        _calculation_fail("Target formula replay could not find a root column.")
    return TargetFormulaReplay(
        dto_kind="public",
        row_id="Query_Row",
        input_value=problem.target_input,
        steps=tuple(replay_steps),
        final_column_id=root_node.column_id,
        final_answer=visible_values[root_node.column_id],
    )


def _root_column(
    root_column_id: str, computed_columns: tuple[ComputedColumn, ...]
) -> ComputedColumn:
    for column in computed_columns:
        if column.column_id == root_column_id:
            return column
    _calculation_fail(f"Root column was not computed: {root_column_id}")


def _root_node(
    root_column_id: str, column_plan: tuple[ColumnPlanNode, ...]
) -> ColumnPlanNode:
    for node in column_plan:
        if node.column_id == root_column_id:
            return node
    _calculation_fail(f"Root column was not planned: {root_column_id}")


def _amount(amount_text: str | None) -> int:
    if amount_text is None:
        _calculation_fail("Shift/rotate expression is missing an amount.")
    return int(amount_text)


def _calculation_fail(message: str) -> None:
    _hard_fail(None, message, {})


def _hard_fail(
    problem_id: str | None, message: str, details: Mapping[str, object]
) -> None:
    raise BitReasonerHardFail(
        BitReasonerFailure(
            problem_id=problem_id,
            code="candidate_calculation_error",
            stage="candidate_calculation",
            message=message,
            details=details,
        )
    )
