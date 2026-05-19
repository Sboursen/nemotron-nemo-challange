"""Private formula replay and provisional public trace construction."""

from __future__ import annotations

from dataclasses import dataclass

from ..core.evaluator import Evaluator
from ..core.expressions import OPERATOR_ARITY, parse_expression
from ..core.formula import FormulaArg, FormulaNode, canonicalize, parse_formula
from ..seeds.coverage import CoverageRequirement
from ..runtime.models import InvestigationProblem
from .trace_updater import diff_column_name, diff_values

_UNARY_OPERATORS = frozenset({"NOT", "SHL", "SHR", "ROTL"})
_COMPOSITION_OPERATORS = frozenset({"XOR", "AND", "OR", "MAJ", "CHOICE"})


@dataclass(frozen=True)
class VisibleTraceStep:
    step_id: str
    columns: dict[str, list[str]]
    example_count: int
    pattern_records: list[dict] | None = None
    coverage_requirements: list[CoverageRequirement] | None = None


@dataclass(frozen=True)
class VisibleTrace:
    steps: list[VisibleTraceStep]


@dataclass(frozen=True)
class _MaterializedNode:
    label: str
    values: list[str]
    expression: str
    node_kind: str


def build_visible_trace(problem: InvestigationProblem) -> VisibleTrace:
    """Replay the private formula into public-shaped provisional steps."""

    formula = parse_formula(problem.chosen_formula)
    inputs = [example.input_value for example in problem.examples] + [problem.target]
    observed_out = [example.output_value for example in problem.examples] + ["?"]
    values_by_key: dict[str, list[str]] = {}
    materialized_by_key: dict[str, _MaterializedNode] = {}
    materialized_order: list[_MaterializedNode] = []
    composition_nodes: list[FormulaNode] = []

    def values_for(node: FormulaNode) -> list[str]:
        key = canonicalize(node)
        if key not in values_by_key:
            values_by_key[key] = Evaluator(inputs).evaluate_formula(node)
        return values_by_key[key]

    def materialize_unary(node: FormulaNode) -> _MaterializedNode:
        key = canonicalize(node)
        if key not in materialized_by_key:
            materialized = _MaterializedNode(
                label=_next_public_column_label(materialized_order),
                values=values_for(node),
                expression=_render_supported_unary_expression(node),
                node_kind="unary",
            )
            materialized_by_key[key] = materialized
            materialized_order.append(materialized)
        return materialized_by_key[key]

    def visit(node: FormulaArg) -> str:
        if isinstance(node, str):
            return node
        if _is_unary_node(node):
            return materialize_unary(node).label
        if not _is_composition_node(node):
            raise ValueError(
                f"Unsupported formula operator for visible trace: {node.operator}"
            )
        for arg in node.arguments:
            visit(arg)
        composition_nodes.append(node)
        key = canonicalize(node)
        if key not in materialized_by_key:
            materialized = _MaterializedNode(
                label=_next_public_column_label(materialized_order),
                values=values_for(node),
                expression=_render_composition_expression(node, materialized_by_key),
                node_kind="composition",
            )
            materialized_by_key[key] = materialized
            materialized_order.append(materialized)
        return materialized_by_key[key].label

    visit(formula)

    steps: list[VisibleTraceStep] = []
    unary_materializations = [
        item for item in materialized_order if item.node_kind == "unary"
    ]
    if _is_unary_node(formula):
        steps.append(
            _build_step1(
                inputs=inputs,
                observed_out=observed_out,
                example_count=len(problem.examples),
                unary_materializations=unary_materializations,
            )
        )
    elif unary_materializations:
        steps.append(
            _build_step1(
                inputs=inputs,
                observed_out=observed_out,
                example_count=len(problem.examples),
                unary_materializations=unary_materializations,
            )
        )

    for index, node in enumerate(composition_nodes, start=2):
        steps.append(
            _build_composition_step(
                step_id=f"Step_{index}",
                node=node,
                inputs=inputs,
                observed_out=observed_out,
                materialized_order=materialized_order,
                materialized_by_key=materialized_by_key,
                example_count=len(problem.examples),
            )
        )

    return VisibleTrace(steps=steps)


def _build_step1(
    *,
    inputs: list[str],
    observed_out: list[str],
    example_count: int,
    unary_materializations: list[_MaterializedNode],
) -> VisibleTraceStep:
    requirements = [
        _coverage_requirement(materialized.expression)
        for materialized in unary_materializations
    ]
    return VisibleTraceStep(
        step_id="Step_1",
        columns={"IN": inputs, "OUT": observed_out},
        example_count=example_count,
        pattern_records=[],
        coverage_requirements=requirements,
    )


def _build_composition_step(
    *,
    step_id: str,
    node: FormulaNode,
    inputs: list[str],
    observed_out: list[str],
    materialized_order: list[_MaterializedNode],
    materialized_by_key: dict[str, _MaterializedNode],
    example_count: int,
) -> VisibleTraceStep:
    columns = {"IN": inputs, "OUT": observed_out}
    current = materialized_by_key[canonicalize(node)]
    current_index = next(
        index
        for index, materialized in enumerate(materialized_order)
        if materialized.label == current.label
    )
    for materialized in materialized_order[:current_index]:
        columns[materialized.label] = materialized.values
        columns[diff_column_name(materialized.label)] = diff_values(
            materialized.values, observed_out, example_count
        )
    source_labels = [_source_label(arg, materialized_by_key) for arg in node.arguments]
    expression = _render_operator(node) + f"({','.join(source_labels)})"
    return VisibleTraceStep(
        step_id=step_id,
        columns=columns,
        example_count=example_count,
        coverage_requirements=[_coverage_requirement(expression)],
    )


def _source_label(
    arg: FormulaArg, materialized_by_key: dict[str, _MaterializedNode]
) -> str:
    if isinstance(arg, str):
        return arg
    return materialized_by_key[canonicalize(arg)].label


def _next_public_column_label(materialized_order: list[_MaterializedNode]) -> str:
    return f"Col_{len(materialized_order) + 1}"


def _render_composition_expression(
    node: FormulaNode, materialized_by_key: dict[str, _MaterializedNode]
) -> str:
    labels = [_source_label(arg, materialized_by_key) for arg in node.arguments]
    return _render_operator(node) + f"({','.join(labels)})"


def _render_supported_unary_expression(node: FormulaNode) -> str:
    if node.operator == "NOT" and len(node.arguments) == 1:
        child = node.arguments[0]
        if isinstance(child, FormulaNode) and _is_shift_or_rotation_node(child):
            grandchild = child.arguments[0]
            if isinstance(grandchild, str):
                return f"NOT_{_render_operator(child)}({grandchild})"
    if (
        _is_unary_node(node)
        and len(node.arguments) == 1
        and isinstance(node.arguments[0], str)
    ):
        return f"{_render_operator(node)}({node.arguments[0]})"
    raise ValueError(
        f"Unsupported unary materialization shape for Step_1: {canonicalize(node)}"
    )


def _coverage_requirement(expression: str) -> CoverageRequirement:
    parsed = parse_expression(expression)
    return CoverageRequirement(
        expression=expression,
        operator=parsed.operator,
        arity=OPERATOR_ARITY[parsed.base_operator],
        source_column_ids=list(parsed.arguments),
    )


def _is_unary_node(node: FormulaNode) -> bool:
    if node.operator == "NOT" and len(node.arguments) == 1:
        child = node.arguments[0]
        return isinstance(child, str) or (
            isinstance(child, FormulaNode)
            and _is_shift_or_rotation_node(child)
            and len(child.arguments) == 1
            and isinstance(child.arguments[0], str)
        )
    return node.operator in _UNARY_OPERATORS


def _is_shift_or_rotation_node(node: FormulaNode) -> bool:
    return node.operator in {"SHL", "SHR", "ROTL"}


def _is_composition_node(node: FormulaNode) -> bool:
    return node.operator in _COMPOSITION_OPERATORS


def _render_operator(node: FormulaNode) -> str:
    return (
        f"{node.operator}_{node.amount}" if node.amount is not None else node.operator
    )
