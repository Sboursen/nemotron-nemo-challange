"""Rewritten generator using the new architecture.

Loads investigation rows, builds procedural packets, calls
provider-agnostic LLM, validates responses, and writes artifacts.
"""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .candidates import build_visible_candidate_ranking, build_visible_frontier
from .dag import build_dag
from .evaluator import Evaluator
from .formula import canonicalize, parse_formula
from .investigation_loader import InvestigationRow, load_investigation_rows
from .llm_client import LLMClient, LLMConfig
from .prompts import REASONER_SYSTEM_PROMPT, build_prompt
from .llm_renderer import render_llm_step_packet
from .renderer import render_step_packet
from .validator import validate_response

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[3]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ObservationFields(_StrictModel):
    current_trace_patterns: str
    diff_patterns: str
    cross_column_relationships: str
    row_exceptions: str
    next_operation_hypothesis: str


class CandidateEvaluation(_StrictModel):
    label: str
    support: Literal["strong", "medium", "weak"]
    fit: str
    contrast: str


class ReasoningResponse(_StrictModel):
    observations: ObservationFields
    candidates: list[CandidateEvaluation] = Field(min_length=1)
    deduction: str
    chosen: str


@dataclass
class GeneratorConfig:
    """Configuration for the generator."""

    llm_config: LLMConfig | None = None


@dataclass
class GenerationResult:
    """Result of generating a CoT trace for one problem."""

    problem_id: str
    success: bool
    cot: str | None = None
    error: str | None = None
    llm_turns: list[dict] = field(default_factory=list)


def generate_cot_v2(
    row: InvestigationRow,
    config: GeneratorConfig,
    *,
    client: LLMClient | None = None,
) -> GenerationResult:
    """Generate a CoT trace for a single investigation row.

    Uses the new architecture: investigation loader → formula parser →
    DAG → evaluator → candidates → evidence → renderer → LLM narration.
    """
    try:
        formula = parse_formula(row.chosen_formula)
    except ValueError as exc:
        return GenerationResult(
            problem_id=row.id,
            success=False,
            error=f"Formula parse error: {exc}",
        )

    # Build input arrays
    in_arr = [e["input_value"] for e in row.examples] + [row.target]
    out_arr = [e["output_value"] for e in row.examples] + ["?"]

    # Evaluate the full formula
    evaluator = Evaluator(in_arr)
    evaluator.state["OUT"] = out_arr

    try:
        result = evaluator.evaluate_formula(formula)
    except Exception as exc:
        return GenerationResult(
            problem_id=row.id,
            success=False,
            error=f"Evaluation error: {exc}",
        )

    # Build DAG for step-by-step decomposition
    dag = build_dag(formula)

    # Evaluate each DAG node
    for node in dag:
        if node.operator is None:
            continue  # leaf
        # Build a mini FormulaNode for this node
        dep_values = []
        for dep_id in node.dependencies:
            dep_node = dag[dep_id]
            if dep_node.operator is None:
                dep_values.append(
                    evaluator.state.get(dep_node.label, ["?"] * len(in_arr))
                )
            else:
                dep_values.append(
                    evaluator.state.get(f"_node_{dep_id}", ["?"] * len(in_arr))
                )

        # Simple single-op evaluation
        from .evaluator import _execute_op

        valid_indices = [
            i for i in range(len(in_arr)) if not any(dv[i] == "?" for dv in dep_values)
        ]

        if valid_indices:
            valid_dep_values = [[dv[i] for i in valid_indices] for dv in dep_values]
            valid_results = _execute_op(node.operator, node.amount, valid_dep_values)
            node_result = []
            vptr = 0
            for i in range(len(in_arr)):
                if i in valid_indices:
                    node_result.append(valid_results[vptr])
                    vptr += 1
                else:
                    node_result.append("?")
        else:
            node_result = ["?"] * len(in_arr)

        evaluator.state[f"_node_{node.node_id}"] = node_result

    # Build CoT sections
    example_count = len(row.examples)
    cot_sections: list[str] = []

    # Header
    cot_sections.append(
        f"### Target Problem\n"
        f"Given the transformation patterns below, "
        f"calculate the output for target input: {row.target}"
    )

    # Initial state table
    cot_sections.append("### 1. Initial State")
    cot_sections.append("Bit order: `b7 b6 b5 b4 b3 b2 b1 b0`")

    # Build initial IN/OUT table
    initial_header = "| Row | IN | OUT |"
    initial_sep = "| --- | --- | --- |"
    initial_rows = [initial_header, initial_sep]
    for i in range(example_count):
        initial_rows.append(f"| {i} | {in_arr[i]} | {out_arr[i]} |")
    initial_rows.append(
        f"| Target | {in_arr[example_count] if example_count < len(in_arr) else '?'} | ? |"
    )
    cot_sections.append("\n".join(initial_rows))

    # Step-by-step narration
    step_num = 0
    processed_node_ids = {n.node_id for n in dag if n.operator is None}
    materialized_expressions: set[str] = set()
    previous_steps_rendered: dict[str, list[str]] = {}
    llm_turns = []

    while True:
        visible_frontier = build_visible_frontier(
            dag=dag,
            evaluator_state=evaluator.state,
            processed_node_ids=processed_node_ids,
            materialized_expressions=materialized_expressions,
        )
        if not visible_frontier:
            break

        ranking = build_visible_candidate_ranking(
            visible_candidates=visible_frontier,
            out_values=out_arr,
            previous_steps=previous_steps_rendered,
            example_count=example_count,
        )

        preferred_visible = ranking.preferred.candidate
        positive_visible = [entry.candidate for entry in ranking.positives]
        negative_visible = list(ranking.negatives)
        step_num += 1
        step_display_label = f"Step {chr(64 + step_num)}"
        step_formula_display = f"{step_display_label}: {preferred_visible.expression}"

        # Render clean step packet for CoT (previous_steps does NOT include current node yet)
        packet = render_step_packet(
            step_number=step_num,
            step_label=step_formula_display,
            preferred=preferred_visible,
            positives=positive_visible,
            negatives=negative_visible,
            in_values=in_arr,
            out_values=out_arr,
            previous_steps=previous_steps_rendered,
            example_count=example_count,
        )

        next_processed_node_ids = processed_node_ids | set(
            preferred_visible.consumed_node_ids
        )
        next_materialized_expressions = materialized_expressions | {
            preferred_visible.expression
        }
        is_final_step = not build_visible_frontier(
            dag=dag,
            evaluator_state=evaluator.state,
            processed_node_ids=next_processed_node_ids,
            materialized_expressions=next_materialized_expressions,
        )

        # Request LLM narration if client available
        if client and not is_final_step:
            try:
                # Render verbose packet for LLM (previous_steps still does NOT include current node)
                llm_packet = render_llm_step_packet(
                    step_number=step_num,
                    step_label=step_formula_display,
                    preferred=preferred_visible,
                    positives=positive_visible,
                    negatives=negative_visible,
                    in_values=in_arr,
                    out_values=out_arr,
                    previous_steps=previous_steps_rendered,
                    example_count=example_count,
                )
                llm_user_prompt = build_prompt(
                    llm_packet,
                    step_display_label,
                    preferred_visible.expression,
                )

                system_prompt = REASONER_SYSTEM_PROMPT

                llm_response = client.chat(
                    system_prompt=system_prompt,
                    user_prompt=llm_user_prompt,
                    format=ReasoningResponse.model_json_schema(),
                )

                validation = validate_response(llm_response.content)
                if not validation.is_valid:
                    logger.warning(
                        "Step %d validation: %s (continuing with raw LLM output)",
                        step_num,
                        validation.error,
                    )

                cot_sections.append(packet.rendered)
                cot_sections.append(llm_response.content)

                llm_turns.append(
                    {
                        "system": system_prompt,
                        "user": llm_user_prompt,
                        "assistant": llm_response.content,
                        "ranking": [
                            {
                                "label": entry.candidate.label,
                                "expression": entry.candidate.expression,
                                "score_vector": list(entry.score_vector),
                                "packed_score": entry.packed_score,
                                "consumed_node_ids": list(
                                    entry.candidate.consumed_node_ids
                                ),
                            }
                            for entry in (ranking.preferred, *ranking.positives)
                        ],
                    }
                )

            except Exception as exc:
                return GenerationResult(
                    problem_id=row.id,
                    success=False,
                    error=f"Step {step_num} LLM error: {exc}",
                )
        else:
            cot_sections.append(packet.rendered)

        previous_steps_rendered[step_formula_display] = preferred_visible.values
        processed_node_ids.update(preferred_visible.consumed_node_ids)
        materialized_expressions.add(preferred_visible.expression)

    # Final formula and answer
    canonical = canonicalize(formula)
    target_result = result[-1] if result else "?"

    cot_sections.append(f"### Final Formula\n```text\nout = {canonical}\n```")
    cot_sections.append(
        f"### Target Calculation\ntarget = `{row.target}`\n\\\\boxed{{{target_result}}}"
    )

    cot = "\n\n".join(cot_sections)

    return GenerationResult(
        problem_id=row.id,
        success=True,
        cot=cot,
        llm_turns=llm_turns,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate CoT traces (v2)")
    parser.add_argument("--limit", type=int, default=2)
    parser.add_argument("--model", type=str, default="gemma4:31b-cloud")
    parser.add_argument("--id", type=str, help="Specific problem ID")
    parser.add_argument("--base-url", type=str, default="http://localhost:11434/v1")
    args = parser.parse_args()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = (
        REPO_ROOT
        / "references"
        / "tonghuikang"
        / ".tmp"
        / "ollama-procedural-v2"
        / timestamp
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "problems_with_cot.jsonl"

    rows = load_investigation_rows()

    if args.id:
        rows = [r for r in rows if r.id == args.id]
        if not rows:
            print(f"Problem ID {args.id} not found.")
            return
    else:
        rows = rows[: args.limit]

    llm_config = LLMConfig(model=args.model, base_url=args.base_url)
    config = GeneratorConfig(llm_config=llm_config)
    client = LLMClient(llm_config)

    print(f"Processing {len(rows)} problems...")
    with out_file.open("w", encoding="utf-8") as f:
        for row in rows:
            print(f"  {row.id}...", end=" ")
            result = generate_cot_v2(row, config, client=client)
            if result.success:
                print("OK")

                # Write isolated artifacts
                cot_file = out_dir / f"cot_{row.id}.md"
                cot_file.write_text(result.cot or "", encoding="utf-8")

                if result.llm_turns:
                    llm_turns_file = out_dir / f"llm_turns_{row.id}.md"
                    turns_md = []
                    for i, turn in enumerate(result.llm_turns):
                        turns_md.append(f"## Turn {i + 1}")
                        turns_md.append(
                            f"### System Prompt\n```text\n{turn['system']}\n```"
                        )
                        turns_md.append(f"### User Prompt\n{turn['user']}")
                        if turn.get("ranking"):
                            turns_md.append("### Ranking Diagnostics")
                            turns_md.append("```json")
                            turns_md.append(json.dumps(turn["ranking"], indent=2))
                            turns_md.append("```")
                        turns_md.append(
                            f"### Assistant Response\n```json\n{turn['assistant']}\n```\n"
                        )
                    llm_turns_file.write_text("\n".join(turns_md), encoding="utf-8")

                f.write(
                    json.dumps(
                        {
                            "id": row.id,
                            "procedural_cot": result.cot,
                            "gold_answer": row.gold_answer,
                        }
                    )
                    + "\n"
                )
            else:
                print(f"FAILED: {result.error}")
                f.write(
                    json.dumps(
                        {
                            "id": row.id,
                            "error": result.error,
                        }
                    )
                    + "\n"
                )
            f.flush()

    print(f"Done. Output: {out_file}")


if __name__ == "__main__":
    main()
