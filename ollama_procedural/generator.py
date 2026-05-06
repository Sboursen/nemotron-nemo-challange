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
    SYSTEM_PROMPT,
    build_prompt,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
INPUT_FILE = (
    REPO_ROOT / "references/tonghuikang/reasoning/bit_manipulation/problems.jsonl"
)
DEFAULT_MODEL = "gemma4:31b-cloud"
CHAT_OPTIONS = {"temperature": 0.2, "top_p": 0.95, "top_k": 64}
BIT_ORDER_RULER = "Bit order: b7 b6 b5 b4 b3 b2 b1 b0"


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


def render_bit_order_ruler() -> str:
    return BIT_ORDER_RULER


def _render_compact_table(
    value_headers: list[str],
    example_rows: list[list[str]],
    target_row: list[str],
) -> str:
    header = "| Row | " + " | ".join(value_headers) + " |"
    sep = "| --- | " + " | ".join(["---"] * len(value_headers)) + " |"
    lines = [header, sep]
    for row_index, values in enumerate(example_rows):
        lines.append(f"| {row_index} | " + " | ".join(values) + " |")
    lines.append("| Target | " + " | ".join(target_row) + " |")
    return "\n".join(lines)


def render_initial_cot_table(context: TraceContext) -> str:
    example_rows = [context.table_rows[i][:2] for i in range(context.example_count)]
    target_row = context.table_rows["target"][:2]
    return _render_compact_table(["IN", "OUT"], example_rows, target_row)


def render_step_result_table(
    context: TraceContext,
    step_header: str,
    diff_label: str,
) -> str:
    step_idx = context.columns.index(step_header)
    diff_idx = context.columns.index(diff_label)
    example_rows = [
        [context.table_rows[i][step_idx], context.table_rows[i][diff_idx]]
        for i in range(context.example_count)
    ]
    target_row = [
        context.table_rows["target"][step_idx],
        context.table_rows["target"][diff_idx],
    ]
    return _render_compact_table([step_header, diff_label], example_rows, target_row)


def build_formula_section(final_formula: str) -> str:
    return f"### Final Formula\n```text\nout = {final_formula}\n```"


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


def build_target_calculation_section(
    context: TraceContext,
    question_in: str,
    final_formula: str,
    target_out: str,
) -> str:
    lines = [
        "### 3. Target Calculation",
        render_bit_order_ruler(),
        f"```\nout = {final_formula}\n```",
        f"target = `{question_in}`",
    ]
    lines.extend(f"- {step}" for step in context.target_calculation_steps)
    lines.append(f"\\boxed{{{target_out}}}")
    return "\n".join(lines)


def generate_cot(problem: dict, model: str) -> str:
    context = prepare_problem_context(problem)
    v7_steps = problem["v7_steps"]
    client = ollama.Client()

    first_step = v7_steps[0]
    pending_step_analysis = request_step_analysis(
        client,
        model,
        render_truth_table(context),
        first_step["label"],
        first_step["expression"],
    )

    cot = (
        "### Target Problem\n"
        "Given the transformation patterns below, let's calculate the output for target input: "
        f"{context.question_in}\n\n"
        "### 1. Initial State\n"
        f"{render_bit_order_ruler()}\n"
    )
    cot += render_initial_cot_table(context) + "\n\n"
    cot += f"{pending_step_analysis}\n\n"

    for step_idx, step in enumerate(v7_steps):
        step_label = step["label"]
        step_expr = step["expression"]
        step_header, diff_label = apply_step_and_update_trace(
            context, step_label, step_expr
        )

        cot += f"#### {step_header}\n\n"
        cot += render_step_result_table(context, step_header, diff_label) + "\n\n"

        if step_idx < len(v7_steps) - 1:
            next_step = v7_steps[step_idx + 1]
            next_step_analysis = request_step_analysis(
                client,
                model,
                render_truth_table(context),
                next_step["label"],
                next_step["expression"],
            )
            cot += f"{next_step_analysis}\n\n"

    last_step_label = v7_steps[-1]["label"]
    final_formula = expand_formula(
        context.step_mapping[last_step_label], context.step_mapping
    )
    target_out = context.table_rows["target"][-2]
    cot += build_formula_section(final_formula) + "\n\n"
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
