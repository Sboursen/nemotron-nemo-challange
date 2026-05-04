import re
from typing import Any
from bit_ops_tool import run_bit_ops

class Evaluator:
    def __init__(self, in_arr: list[str]):
        self.state: dict[str, list[str]] = {"IN": in_arr}

    def evaluate(self, expr: str, step_label: str = None) -> list[str]:
        # Examples of expr:
        # SHL_1(IN)
        # XOR(Step A,Step B)
        # OR(Step A,Step B)
        # CHOICE(Step A,Step B,Step C)
        # NOT(Step C)
        
        m = re.match(r"^([A-Z_0-9]+)\((.*)\)$", expr.strip())
        if not m:
            raise ValueError(f"Invalid expression format: {expr}")
        
        op_full = m.group(1).lower()
        args_str = m.group(2)
        # The arguments could be "Step A", "Step B" or "IN"
        args = [arg.strip() for arg in args_str.split(",")]
        
        op = op_full
        k = None
        
        if op.startswith("shl_") or op.startswith("shr_") or op.startswith("rotl_"):
            parts = op.split("_")
            op = parts[0]
            k = parts[1]
            
        kwargs: dict[str, Any] = {"op": op}
        if k is not None:
            kwargs["k"] = k
            
        if len(args) >= 1:
            kwargs["a"] = self.state[args[0]]
        if len(args) >= 2:
            kwargs["b"] = self.state[args[1]]
        if len(args) >= 3:
            kwargs["c"] = self.state[args[2]]
            
        raw_result = run_bit_ops(kwargs)
        result = raw_result.get("results") or [raw_result.get("result")]
        
        if step_label:
            self.state[step_label] = result
            
        return result
