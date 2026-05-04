import json
import argparse
import os
import re
import sys
import ollama
from datetime import datetime
from pathlib import Path
from evaluator import Evaluator
from prompts import SYSTEM_PROMPT, CONCLUSION_SYSTEM_PROMPT, build_prompt, build_final_summary_prompt, get_operator_definition

REPO_ROOT = Path(__file__).resolve().parents[3]
INPUT_FILE = REPO_ROOT / "references/tonghuikang/reasoning/bit_manipulation/problems.jsonl"
DEFAULT_MODEL = "gemma4:31b-cloud"

def format_table_header(columns: list[str]) -> str:
    header = "| Example | " + " | ".join(columns) + " |"
    sep = "|---------|" + "|".join(["-" * (len(c) + 2) for c in columns]) + "|"
    return f"{header}\\n{sep}"

def expand_formula(expr: str, mapping: dict[str, str]) -> str:
    """Recursively expand step labels into their underlying expressions."""
    def replace_match(match):
        label = match.group(0)
        if label in mapping:
            # Wrap in parentheses for clarity if it's an expanded expression
            return expand_formula(mapping[label], mapping)
        return label
    return re.sub(r"Step [A-Z]", replace_match, expr)

SUPPORTED_OPS = {"NOT", "REV", "SHL", "SHR", "ROTL", "AND", "OR", "XOR", "MAJ", "CH", "CHOICE"}

def is_supported_problem(problem: dict) -> bool:
    """Check if all operators in the problem's steps are supported by bit_ops tool."""
    for step in problem.get("v7_steps", []):
        expr = step["expression"]
        # Extract operator name (e.g., SHL_1 -> SHL)
        m = re.match(r"^([A-Z_0-9]+)\((.*)\)$", expr.strip())
        if not m:
            return False
        op_name = m.group(1).upper()
        base_op = op_name.split("_")[0] if "_" in op_name else op_name
        
        if base_op not in SUPPORTED_OPS:
            return False
    return True

def generate_cot(problem: dict, model: str) -> str:
    examples = problem["examples"]
    question_in = problem["question"]
    gold_out = problem["gold_answer"]
    v7_steps = problem["v7_steps"]
    
    in_arr = [ex["input_value"] for ex in examples]
    out_arr = [ex["output_value"] for ex in examples]
    
    # Unified evaluator for examples + target
    evaluator = Evaluator(in_arr + [question_in])
    evaluator.state["OUT"] = out_arr + ["?"]
    
    columns = ["IN", "OUT"]
    table_rows = {i: [in_arr[i], out_arr[i]] for i in range(len(examples))}
    table_rows["target"] = [question_in, "?"]
    
    step_mapping = {}
    target_calculation_steps = []
    
    cot = f"### Target Problem\nGiven the transformation patterns below, let's calculate the output for target input: `{question_in}`\n\n"
    cot += "### 1. Initial State\n"
    cot += "Let's analyze the initial state of the truth table. We have the input values and the corresponding output values."
    
    def render_table():
        lines = [format_table_header(columns)]
        for i in range(len(examples)):
            row_str = f"| {i} | " + " | ".join(table_rows[i]) + " |"
            lines.append(row_str)
        # Add target row
        target_row_str = "| **Target** | " + " | ".join(table_rows["target"]) + " |"
        lines.append(target_row_str)
        return "\n\n**Truth Table**\n" + "\n".join(lines)
        
    cot += render_table() + "\n\n"
    
    client = ollama.Client()
    
    for step_idx, step in enumerate(v7_steps):
        step_label = step["label"]
        step_expr = step["expression"]
        
        # Ask LLM to deduce the step BEFORE applying it
        prompt = build_prompt(render_table(), step_label, step_expr)
        
        response = client.chat(model=model, think="medium", options={"temperature": 0.3, "top_p": 0.95, "top_k": 64}, messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ])
        
        gemma_text = response['message']['content'].strip()
        cot += f"{gemma_text}\n\n"
        
        # If it's the very first step, insert headers for solving the problem AFTER initial deduction
        if step_idx == 0:
            cot += "### 2. Iterative Observations, Comparisons and Deductions\n\n"
        else:
            cot += "\n---\n\n"
            
        definition = get_operator_definition(step_expr)
        # Detailed Header: Step A (SHL_1(IN))
        step_header = f"{step_label} ({step_expr})"
        cot += f"#### {step_header}\n\n"
        cot += f"Let's try the operation `{step_expr}`.\n{definition}\n\n"
        
        # Calculate step
        step_result = evaluator.evaluate(step_expr, step_label)
        
        # Calculate diff
        diff_label = f"Diff_{step_label[-1]}_OUT" # e.g. "Diff_A_OUT"
        diff_expr = f"XOR({step_label},OUT)"
        diff_result = evaluator.evaluate(diff_expr, diff_label)
        
        # Update table
        columns.extend([step_header, diff_label])
        for i in range(len(examples)):
            table_rows[i].extend([step_result[i], diff_result[i]])
        # Update target row
        table_rows["target"].extend([step_result[-1], diff_result[-1]])
        
        # Record target step calculation
        step_mapping[step_label] = step_expr
        target_val = step_result[-1]
        
        # Parse arguments to show values
        m = re.match(r"^([A-Z_0-9]+)\((.*)\)$", step_expr.strip())
        if m:
            op_name = m.group(1)
            args_str = m.group(2)
            args = [arg.strip() for arg in args_str.split(",")]
            arg_vals = []
            for arg in args:
                if arg == "IN":
                    arg_vals.append(question_in)
                elif arg in evaluator.state:
                    arg_vals.append(evaluator.state[arg][-1])
                else:
                    arg_vals.append("?")
            calc_line = f"{op_name}({', '.join(arg_vals)})"
            target_calculation_steps.append(f"{step_label}: `{step_expr}` applied to target input -> `{calc_line}` = `{target_val}`")
        else:
            target_calculation_steps.append(f"{step_label}: `{step_expr}` applied to target input = `{target_val}`")
            
        cot += render_table() + "\n\n"
        
    # Final model call to provide summary/conclusion
    prompt = build_final_summary_prompt(render_table())
    response = client.chat(model=model, think="medium", messages=[
        {"role": "system", "content": CONCLUSION_SYSTEM_PROMPT},
        {"role": "user", "content": prompt}
    ], options={"temperature": 0.3, "top_p": 0.95, "top_k": 64})
    conclusion_text = response['message']['content'].strip()
    cot += f"### Final Analytical Summary\n\n{conclusion_text}\n\n"

    # Final Target Result from the table
    target_out = table_rows["target"][-2] # The last step result for target
    
    # Reconstruct final formula
    last_step_label = v7_steps[-1]["label"]
    final_formula = expand_formula(step_mapping[last_step_label], step_mapping)
    
    cot += "### 3. Target Calculation\n"
    cot += "Based on the patterns observed, we can derive the final transformation formula:\n"
    cot += f"```\nout = {final_formula}\n```\n\n"
    
    cot += "#### Applying formula to target step by step:\n"
    cot += f"target = `{question_in}`\n"
    for t_step in target_calculation_steps:
        cot += f"- {t_step}\n"
        
    cot += f"\n**Final result:**\n"
    cot += f"\n\\boxed{{{target_out}}}"
    
    return cot

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=2)
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL)
    parser.add_argument("--id", type=str, help="Specific problem ID to run")
    args = parser.parse_args()
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = REPO_ROOT / "references" / "tonghuikang" / ".tmp" / "ollama-procedural" / timestamp
    os.makedirs(out_dir, exist_ok=True)
    
    out_file = out_dir / "problems_with_cot_smoke.jsonl"
    log_file = out_dir / "process.log"
    
    print(f"Run Directory: {out_dir}")
    print(f"Log File: {log_file}")
    
    # Redirect stdout and stderr to the log file
    log_f = open(log_file, "w", encoding="utf-8")
    sys.stdout = log_f
    sys.stderr = log_f
    
    with open(INPUT_FILE, "r") as f:
        all_problems = [json.loads(line) for line in f]
        
    if args.id:
        problems = [p for p in all_problems if p.get("id") == args.id]
        if not problems:
            print(f"Problem ID {args.id} not found in dataset.", flush=True)
            return
        # Warn if the requested ID doesn't meet quality/support criteria
        if not (problems[0].get("v7_correct") and is_supported_problem(problems[0])):
            print(f"Warning: Problem {args.id} is either marked as incorrect or uses unsupported operators.", flush=True)
    else:
        # Filter problems: must be v7_correct and use supported operators
        problems = [
            p for p in all_problems 
            if p.get("v7_correct") and is_supported_problem(p)
        ]
        print(f"Filtered {len(all_problems)} problems down to {len(problems)} supported problems.", flush=True)
        problems = problems[:args.limit]
    
    with open(out_file, "w") as f:
        for p in problems:
            print(f"Processing problem {p['id']}...", flush=True)
            try:
                cot = generate_cot(p, args.model)
                p["procedural_cot"] = cot
                f.write(json.dumps(p) + "\n")
                f.flush()
            except Exception as e:
                print(f"Error processing {p['id']}: {e}", flush=True)
                
    print(f"Generation complete. Results written to {out_file}", flush=True)

if __name__ == "__main__":
    main()
