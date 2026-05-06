from __future__ import annotations

import argparse
import json
import re
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import ollama

from .evaluator import Evaluator
from .expressions import is_supported_expression, parse_expression
from .prompts import (
    CONCLUSION_SYSTEM_PROMPT,
    SYSTEM_PROMPT,
    build_final_summary_prompt,
    build_prompt,
    get_operator_definition,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
INPUT_FILE = (
    REPO_ROOT / "references/tonghuikang/reasoning/bit_manipulation/problems.jsonl"
)
DEFAULT_MODEL = "gemma4:31b-cloud"
CHAT_OPTIONS = {"temperature": 0.2, "top_p": 0.95, "top_k": 64}


@dataclass
class TraceContext:
    example_count: int
    question_in: str
    evaluator: Evaluator
    columns: list[str]
    table_rows: dict[int | str, list[str]]
    step_mapping: dict[str, str] = field(default_factory=dict)
    target_calculation_steps: list[str] = field(default_factory=list)


def format_table_header(columns: list[str]) -> str:
    header = "| Example | " + " | ".join(columns) + " |"
    sep = "|---------|" + "|".join(["-" * (len(c) + 2) for c in columns]) + "|"
    return f"{header}\n{sep}"


def expand_formula(expr: str, mapping: dict[str, str]) -> str:
    def replace_match(match):
        label = match.group(0)
        if label in mapping:
            return expand_formula(mapping[label], mapping)
        return label

    return re.sub(r"Step [A-Z]", replace_match, expr)


def is_supported_problem(problem: dict) -> bool:
    return all(
        is_supported_expression(step["expression"])
        for step in problem.get("v7_steps", [])
    )


def prepare_problem_context(problem: dict) -> TraceContext:
    examples = problem["examples"]
    question_in = problem["question"]
    in_arr = [example["input_value"] for example in examples]
    out_arr = [example["output_value"] for example in examples]

    evaluator = Evaluator(in_arr + [question_in])
    evaluator.state["OUT"] = out_arr + ["?"]

    table_rows = {i: [in_arr[i], out_arr[i]] for i in range(len(examples))}
    table_rows["target"] = [question_in, "?"]
    return TraceContext(
        example_count=len(examples),
        question_in=question_in,
        evaluator=evaluator,
        columns=["IN", "OUT"],
        table_rows=table_rows,
    )


def render_truth_table(context: TraceContext) -> str:
    lines = [format_table_header(context.columns)]
    for i in range(context.example_count):
        row_str = f"| {i} | " + " | ".join(context.table_rows[i]) + " |"
        lines.append(row_str)
    lines.append("| **Target** | " + " | ".join(context.table_rows["target"]) + " |")
    return "\n\n**Truth Table**\n" + "\n".join(lines)


def request_step_analysis(
    client: ollama.Client,
    model: str,
    truth_table: str,
    step_label: str,
    step_expr: str,
) -> str:
    response = client.chat(
        model=model,
        think="high",
        options=CHAT_OPTIONS,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": build_prompt(truth_table, step_label, step_expr),
            },
        ],
    )
    return response["message"]["content"].strip()


def record_target_calculation_step(
    context: TraceContext,
    step_label: str,
    step_expr: str,
    target_value: str,
) -> None:
    parsed = parse_expression(step_expr)
    arg_vals = []
    for arg in parsed.arguments:
        if arg == "IN":
            arg_vals.append(context.question_in)
        elif arg in context.evaluator.state:
            arg_vals.append(context.evaluator.state[arg][-1])
        else:
            arg_vals.append("?")

    calc_line = f"{parsed.operator}({', '.join(arg_vals)})"
    context.target_calculation_steps.append(
        f"{step_label}: `{step_expr}` applied to target input -> `{calc_line}` = `{target_value}`"
    )


def apply_step_and_update_trace(
    context: TraceContext,
    step_label: str,
    step_expr: str,
) -> tuple[str, str]:
    step_header = f"{step_label} ({step_expr})"
    step_result = context.evaluator.evaluate(step_expr, step_label)

    diff_suffix = step_label.split()[-1]
    diff_label = f"Diff_{diff_suffix}_OUT"
    diff_result = context.evaluator.evaluate(f"XOR({step_label},OUT)", diff_label)

    context.columns.extend([step_header, diff_label])
    for i in range(context.example_count):
        context.table_rows[i].extend([step_result[i], diff_result[i]])
    context.table_rows["target"].extend([step_result[-1], diff_result[-1]])

    context.step_mapping[step_label] = step_expr
    record_target_calculation_step(context, step_label, step_expr, step_result[-1])
    return step_header, diff_label


def request_final_summary(client: ollama.Client, model: str, truth_table: str) -> str:
    response = client.chat(
        model=model,
        think="medium",
        messages=[
            {"role": "system", "content": CONCLUSION_SYSTEM_PROMPT},
            {"role": "user", "content": build_final_summary_prompt(truth_table)},
        ],
        options=CHAT_OPTIONS,
    )
    return response["message"]["content"].strip()


def build_target_calculation_section(
    context: TraceContext,
    question_in: str,
    final_formula: str,
    target_out: str,
) -> str:
    lines = [
        "### 3. Target Calculation",
        "Based on the patterns observed, we can derive the final transformation formula:",
        f"```\nout = {final_formula}\n```",
        "#### Applying formula to target step by step:",
        f"target = `{question_in}`",
    ]
    lines.extend(f"- {step}" for step in context.target_calculation_steps)
    lines.append("**Final result:**")
    lines.append(f"\\boxed{{{target_out}}}")
    return "\n".join(lines)


def generate_cot(problem: dict, model: str) -> str:
    context = prepare_problem_context(problem)
    v7_steps = problem["v7_steps"]

    cot = (
        "### Target Problem\n"
        "Given the transformation patterns below, let's calculate the output for target input: "
        f"`{context.question_in}`\n\n"
        "### 1. Initial State\n"
        "Let's analyze the initial state of the truth table. We have the input values and the corresponding output values."
    )
    cot += render_truth_table(context) + "\n\n"

    client = ollama.Client()

    for step_idx, step in enumerate(v7_steps):
        step_label = step["label"]
        step_expr = step["expression"]
        truth_table = render_truth_table(context)

        cot += f"{request_step_analysis(client, model, truth_table, step_label, step_expr)}\n\n"
        if step_idx == 0:
            cot += "### 2. Iterative Observations, Comparisons and Deductions\n\n"
        else:
            cot += "---\n\n"

        definition = get_operator_definition(step_expr)
        step_header, _ = apply_step_and_update_trace(context, step_label, step_expr)
        cot += f"#### {step_header}\n\n"
        cot += f"Let's try the operation `{step_expr}`.\n{definition}\n\n"
        cot += render_truth_table(context) + "\n\n"

    final_truth_table = render_truth_table(context)
    conclusion_text = request_final_summary(client, model, final_truth_table)
    cot += f"### Final Analytical Summary\n\n{conclusion_text}\n\n"

    last_step_label = v7_steps[-1]["label"]
    final_formula = expand_formula(
        context.step_mapping[last_step_label], context.step_mapping
    )
    target_out = context.table_rows["target"][-2]
    cot += build_target_calculation_section(
        context,
        context.question_in,
        final_formula,
        target_out,
    )
    return cot


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=2)
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL)
    parser.add_argument("--id", type=str, help="Specific problem ID to run")
    args = parser.parse_args()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = (
        REPO_ROOT
        / "references"
        / "tonghuikang"
        / ".tmp"
        / "ollama-procedural"
        / timestamp
    )
    out_dir.mkdir(parents=True, exist_ok=True)

    out_file = out_dir / "problems_with_cot_smoke.jsonl"
    log_file = out_dir / "process.log"

    print(f"Run Directory: {out_dir}")
    print(f"Log File: {log_file}")

    with log_file.open("w", encoding="utf-8") as log_f:
        with redirect_stdout(log_f), redirect_stderr(log_f):
            with INPUT_FILE.open("r", encoding="utf-8") as input_f:
                all_problems = [json.loads(line) for line in input_f]

            if args.id:
                problems = [p for p in all_problems if p.get("id") == args.id]
                if not problems:
                    print(f"Problem ID {args.id} not found in dataset.", flush=True)
                    return
                if not (
                    problems[0].get("v7_correct") and is_supported_problem(problems[0])
                ):
                    print(
                        f"Warning: Problem {args.id} is either marked as incorrect or uses unsupported operators.",
                        flush=True,
                    )
            else:
                problems = [
                    problem
                    for problem in all_problems
                    if problem.get("v7_correct") and is_supported_problem(problem)
                ]
                print(
                    f"Filtered {len(all_problems)} problems down to {len(problems)} supported problems.",
                    flush=True,
                )
                problems = problems[: args.limit]

            with out_file.open("w", encoding="utf-8") as out_f:
                for problem in problems:
                    print(f"Processing problem {problem['id']}...", flush=True)
                    try:
                        cot = generate_cot(problem, args.model)
                        problem["procedural_cot"] = cot
                        out_f.write(json.dumps(problem) + "\n")
                        out_f.flush()
                    except Exception as exc:
                        print(f"Error processing {problem['id']}: {exc}", flush=True)

            print(f"Generation complete. Results written to {out_file}", flush=True)


if __name__ == "__main__":
    main()
