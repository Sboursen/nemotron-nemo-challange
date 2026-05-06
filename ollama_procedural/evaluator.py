from __future__ import annotations

from typing import Any

from .bit_ops_tool import BitOpsToolError, run_bit_ops
from .expressions import lower_expression


class EvaluatorError(RuntimeError):
    pass


class Evaluator:
    def __init__(self, in_arr: list[str]):
        self.state: dict[str, list[str]] = {"IN": in_arr}

    def evaluate(self, expr: str, step_label: str | None = None) -> list[str]:
        lowered = lower_expression(expr)

        kwargs: dict[str, Any] = {"op": lowered.runtime_op}
        if lowered.runtime_k is not None:
            kwargs["k"] = lowered.runtime_k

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
            if len(lowered.arguments) >= 1:
                kwargs["a"] = [all_vals[0][i] for i in valid_indices]
            if len(lowered.arguments) >= 2:
                kwargs["b"] = [all_vals[1][i] for i in valid_indices]
            if len(lowered.arguments) >= 3:
                kwargs["c"] = [all_vals[2][i] for i in valid_indices]

            try:
                raw_result = run_bit_ops(kwargs)
            except BitOpsToolError as exc:
                raise EvaluatorError(f"bit_ops failed for {expr}: {exc}") from exc
            valid_results = raw_result["results"]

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
