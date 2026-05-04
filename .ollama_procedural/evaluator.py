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
        
        if op.startswith("shl_") or op.startswith("shr_") or op.startswith("rotl_") or op.startswith("rotr_"):
            parts = op.split("_")
            op = parts[0]
            k = parts[1]
            
        kwargs: dict[str, Any] = {"op": op}
        if k is not None:
            kwargs["k"] = k
            
        # Get values for all args
        all_vals = [self.state[arg] for arg in args]
        batch_size = len(all_vals[0])
        
        # Identify indices that have '?' in any argument
        valid_indices = [i for i in range(batch_size) if not any(all_vals[j][i] == "?" for j in range(len(all_vals)))]
        
        if not valid_indices:
            result = ["?"] * batch_size
        else:
            # Prepare filtered inputs for valid indices
            if len(args) >= 1:
                kwargs["a"] = [all_vals[0][i] for i in valid_indices]
            if len(args) >= 2:
                kwargs["b"] = [all_vals[1][i] for i in valid_indices]
            if len(args) >= 3:
                kwargs["c"] = [all_vals[2][i] for i in valid_indices]
                
            raw_result = run_bit_ops(kwargs)
            valid_results = raw_result.get("results") or [raw_result.get("result")]
            
            # Reconstruct full result array with '?' at invalid indices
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
