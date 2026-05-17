"""DAG construction from formula AST.

Converts a FormulaNode tree into a topologically-sorted flat list of DagNodes
with stable numeric IDs and dependency tracking.

Copied from procedural_reasoner/dag.py with import path adapted.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .formula import FormulaArg, FormulaNode


@dataclass
class DagNode:
    """A single node in the evaluation DAG."""

    node_id: int
    operator: str | None  # None for leaf nodes (e.g. "IN")
    amount: int | None  # shift/rotate amount
    label: str  # "IN" for leaves, or canonical op string
    dependencies: tuple[int, ...]  # node_ids of inputs
    display_label: str | None = field(default=None)  # assigned at render time


def build_dag(formula: FormulaNode) -> list[DagNode]:
    """Build a topologically-sorted DAG from a FormulaNode.

    - Leaf identifiers (e.g. ``"IN"``) are deduplicated.
    - IDs are sequential starting from 0.
    - Display labels are ``None`` at build time.
    """
    nodes: list[DagNode] = []
    seen_leaves: dict[str, int] = {}
    counter = 0

    def visit(node: FormulaArg) -> int:
        nonlocal counter

        if isinstance(node, str):
            # Leaf identifier
            if node in seen_leaves:
                return seen_leaves[node]
            node_id = counter
            counter += 1
            nodes.append(
                DagNode(
                    node_id=node_id,
                    operator=None,
                    amount=None,
                    label=node,
                    dependencies=(),
                )
            )
            seen_leaves[node] = node_id
            return node_id

        # FormulaNode: visit children first (post-order)
        dep_ids = tuple(visit(arg) for arg in node.arguments)
        node_id = counter
        counter += 1

        if node.amount is not None:
            label = f"{node.operator}_{node.amount}"
        else:
            label = node.operator

        nodes.append(
            DagNode(
                node_id=node_id,
                operator=node.operator,
                amount=node.amount,
                label=label,
                dependencies=dep_ids,
            )
        )
        return node_id

    visit(formula)
    return nodes
