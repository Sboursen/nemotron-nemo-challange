import json
import argparse
import os
import ollama
from datetime import datetime
from pathlib import Path
from evaluator import Evaluator
from prompts import SYSTEM_PROMPT, build_prompt, get_operator_definition

REPO_ROOT = Path(__file__).resolve().parents[3]
INPUT_FILE = REPO_ROOT / "references/tonghuikang/reasoning/bit_manipulation/problems.jsonl"
DEFAULT_MODEL = "gemma4:31b-cloud"

def format_table_header(columns: list[str]) -> str:
    header = "| Example | " + " | ".join(columns) + " |"
    sep = "|---------|" + "|".join(["-" * (len(c) + 2) for c in columns]) + "|"
    return f"{header}\\n{sep}"

def generate_cot(problem: dict, model: str) -> str:
    examples = problem["examples"]
    question_in = problem["question"]
    gold_out = problem["gold_answer"]
    v7_steps = problem["v7_steps"]
    
    in_arr = [ex["input_value"] for ex in examples]
    out_arr = [ex["output_value"] for ex in examples]
    
    evaluator = Evaluator(in_arr)
    evaluator.state["OUT"] = out_arr
    
    columns = ["IN", "OUT"]
    table_rows = {i: [in_arr[i], out_arr[i]] for i in range(len(examples))}
    
    cot = f"### Target Problem\\nGiven the transformation patterns below, let's calculate the output for target input: `{question_in}`\\n\\n"
    cot += "### 1. Initial State\\n"
    
    def render_table():
        lines = [format_table_header(columns)]
        for i in range(len(examples)):
            row_str = f"| {i} | " + " | ".join(table_rows[i]) + " |"
            lines.append(row_str)
        return "\\n".join(lines)
        
    cot += render_table() + "\\n\\n"
    
    client = ollama.Client()
    
    for step_idx, step in enumerate(v7_steps):
        step_label = step["label"]
        step_expr = step["expression"]
        
        # Ask Gemma to deduce the step BEFORE applying it
        prompt = build_prompt(render_table(), step_label, step_expr)
        
        response = client.chat(model=model, messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ])
        
        gemma_text = response['message']['content'].strip()
        cot += f"{gemma_text}\\n\\n"
        
        # If it's the very first step, insert headers for solving the problem AFTER initial deduction
        if step_idx == 0:
            cot += "### 2. Solving the Problem Step-by-Step\\nLet's find the formula responsible for the transformation step by step.\\n\\n"
            cot += "### 3. Iterative Observations, Comparisons and Deductions\\n\\n"
            
        definition = get_operator_definition(step_expr)
        cot += f"#### {step_label}: `{step_expr}`\\n"
        cot += f"Let's try the operation `{step_expr}`.\\n{definition}\\n\\n"
        
        # Calculate step
        step_result = evaluator.evaluate(step_expr, step_label)
        
        # Calculate diff
        diff_label = f"Diff_{step_label[-1]}_OUT" # e.g. "Diff_A_OUT"
        diff_expr = f"XOR({step_label},OUT)"
        diff_result = evaluator.evaluate(diff_expr, diff_label)
        
        # Update table
        columns.extend([step_label, diff_label])
        for i in range(len(examples)):
            table_rows[i].extend([step_result[i], diff_result[i]])
            
        cot += render_table() + "\\n\\n"

    # Target Calculation
    cot += "### 4. Target Calculation\\nApplying the exact steps to our target input `Target_IN`:\\n"
    target_eval = Evaluator([question_in])
    
    for step in v7_steps:
        step_label = step["label"]
        step_expr = step["expression"]
        res = target_eval.evaluate(step_expr, step_label)
        cot += f"- {step_label}: `{step_expr}` = `{res[0]}`\\n"
        
    cot += f"\\n\\boxed{{{gold_out}}}\\n"
    
    return cot

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=2)
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL)
    args = parser.parse_args()
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = REPO_ROOT / "references" / "tonghuikang" / ".tmp" / "ollama-procedural" / timestamp
    os.makedirs(out_dir, exist_ok=True)
    out_file = out_dir / "problems_with_cot_smoke.jsonl"
    
    with open(INPUT_FILE, "r") as f:
        problems = [json.loads(line) for line in f]
        
    problems = problems[:args.limit]
    
    with open(out_file, "w") as f:
        for p in problems:
            print(f"Processing problem {p['id']}...")
            try:
                cot = generate_cot(p, args.model)
                p["procedural_cot"] = cot
                f.write(json.dumps(p) + "\\n")
            except Exception as e:
                print(f"Error processing {p['id']}: {e}")
                
    print(f"Smoke test results written to {out_file}")

if __name__ == "__main__":
    main()
