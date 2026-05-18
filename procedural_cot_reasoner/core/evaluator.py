"""In-process evaluator for formula ASTs and flat expressions.

Copied from procedural_reasoner/evaluator.py with import paths adapted.
Removes the subprocess-based legacy path (bit_ops_tool dependency).
"""

from __future__ import annotations

from typing import Any

from .bit_ops import (
    and_bits,
    ch_bits,
    maj_bits,
    not_bits,
    or_bits,
    rotl,
    shl,
    shr,
    xor_bits,
)
from .expressions import lower_expression
from .formula import FormulaArg, FormulaNode


class EvaluatorError(RuntimeError):
    pass


# ---------------------------------------------------------------------------
# In-process operator dispatch
# ---------------------------------------------------------------------------

_UNARY_OPS: dict[str, Any] = {
    "NOT": lambda a, _k: not_bits(a),
    "SHL": lambda a, k: shl(a, k),
    "SHR": lambda a, k: shr(a, k),
    "ROTL": lambda a, k: rotl(a, k),
    "ROTR": lambda a, k: rotl(a, (8 - k) % 8),
}

_BINARY_OPS: dict[str, Any] = {
    "AND": and_bits,
    "OR": or_bits,
    "XOR": xor_bits,
}

_TERNARY_OPS: dict[str, Any] = {
    "MAJ": maj_bits,
    "CH": ch_bits,
    "CHOICE": ch_bits,
}


def _execute_op(
    operator: str,
    amount: int | None,
    arg_values: list[list[str]],
) -> list[str]:
    """Execute a single operator in-process on a batch of values."""
    batch_size = len(arg_values[0])

    if operator in _UNARY_OPS:
        fn = _UNARY_OPS[operator]
        k = amount if amount is not None else 0
        return [fn(arg_values[0][i], k) for i in range(batch_size)]

    if operator in _BINARY_OPS:
        fn = _BINARY_OPS[operator]
        return [fn(arg_values[0][i], arg_values[1][i]) for i in range(batch_size)]

    if operator in _TERNARY_OPS:
        fn = _TERNARY_OPS[operator]
        return [
            fn(arg_values[0][i], arg_values[1][i], arg_values[2][i])
            for i in range(batch_size)
        ]

    raise EvaluatorError(f"Unknown operator: {operator}")


class Evaluator:
    """Evaluates formula ASTs and flat expression strings in-process."""

    def __init__(self, in_arr: list[str]):
        self.state: dict[str, list[str]] = {"IN": in_arr}

    def evaluate(self, expr: str, step_label: str | None = None) -> list[str]:
        """Evaluate a flat expression string using in-process bit ops."""
        lowered = lower_expression(expr)

        all_vals = [self.state[arg] for arg in lowered.arguments]
        batch_size = len(all_vals[0])

        valid_indices = [
            i
            for i in range(batch_size)
            if not any(all_vals[j][i] == "?" for j in range(len(all_vals)))
        ]

        if not valid_indices:
            result = ["?"] * batch_size
        else:
            valid_arg_values = [
                [all_vals[j][i] for i in valid_indices] for j in range(len(all_vals))
            ]
            valid_results = valid_arg_values[0] if len(valid_arg_values) == 1 else None
            if valid_results is None:
                valid_results = []
            current_values = valid_arg_values
            for step_index, (runtime_op, amount) in enumerate(lowered.runtime_steps):
                if step_index == 0:
                    valid_results = _execute_op(runtime_op, amount, current_values)
                else:
                    valid_results = _execute_op(runtime_op, amount, [valid_results])

            result = []
            valid_ptr = 0
            for i in range(batch_size):
                if i in valid_indices:
                    result.append(valid_results[valid_ptr])
                    valid_ptr += 1
                else:
                    result.append("?")

        if step_label:
            self.state[step_label] = result

        return result

    def evaluate_formula(
        self,
        formula: FormulaNode,
        step_label: str | None = None,
    ) -> list[str]:
        """Evaluate a FormulaNode in-process using exact uint8 semantics.

        Recursively evaluates sub-expressions, handles unknown (``"?"``)
        values, and optionally stores the result under ``step_label``.
        """
        result = self._eval_node(formula)

        if step_label:
            self.state[step_label] = result

        return result

    def _eval_node(self, node: FormulaArg) -> list[str]:
        """Recursively evaluate a formula node or leaf reference."""
        if isinstance(node, str):
            # Leaf reference — look up in state
            return self.state[node]

        # Recurse into arguments
        arg_values = [self._eval_node(arg) for arg in node.arguments]
        batch_size = len(arg_values[0])

        # Find valid (non-unknown) indices
        valid_indices = [
            i
            for i in range(batch_size)
            if not any(arg_values[j][i] == "?" for j in range(len(arg_values)))
        ]

        if not valid_indices:
            return ["?"] * batch_size

        # Extract valid slices
        valid_arg_values = [
            [arg_values[j][i] for i in valid_indices] for j in range(len(arg_values))
        ]

        valid_results = _execute_op(node.operator, node.amount, valid_arg_values)

        # Reconstruct full result with unknowns
        result: list[str] = []
        valid_ptr = 0
        for i in range(batch_size):
            if i in valid_indices:
                result.append(valid_results[valid_ptr])
                valid_ptr += 1
            else:
                result.append("?")

        return result
