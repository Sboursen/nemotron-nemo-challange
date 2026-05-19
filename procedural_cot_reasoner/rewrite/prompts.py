"""Prompt scaffolding for grounded-summary-to-markdown rewrite."""

from __future__ import annotations

from dataclasses import asdict
import json

from ..contracts.schemas import GroundedProblemSummary

EXAMPLE_05D58FB3 = """Problem id 05d58fb3
In Alice's Wonderland, a secret bit manipulation rule transforms 8-bit binary numbers. The transformation involves operations like bit shifts, rotations, XOR, AND, OR, NOT, and possibly majority or choice functions.

Here are some examples of input -> output:
00110010 -> 10001000
11110000 -> 00001100
00110110 -> 10001001
10101001 -> 00101010
10011110 -> 00101001
11000000 -> 00000000
10001011 -> 00101000
01011100 -> 00010101
01111001 -> 01000110

Now, determine the output for: 11110101"""


def build_rewrite_prompt(summary: GroundedProblemSummary) -> str:
    return "\n".join(
        [
            "You are rewriting a grounded procedural trace into final markdown chain-of-thought.",
            "Input is a GroundedProblemSummary, not solver-private state.",
            "Preserve ids, ordering, ambiguity, and final answer exactly.",
            "Never invent facts, repair missing support, or change materialization decisions.",
            "Use only the provided public grounded summary; do not infer hidden formulas, gold-answer checks, private replay nodes, or private probe status.",
            "Explain materialized expressions as public components carried forward through Col_N bindings, not as hidden step-local targets.",
            "Mention excluded rows, residual evidence, complementarity, redundancy, and sparse coverage fallback when those public fields are present.",
            "Do not recompute candidates, alter decisions, omit caveats, or change the answer.",
            f"End with exactly one authoritative final-answer rendering: Answer: {summary.final_answer}",
            "Top-level fields:",
            "- problem_id: stable problem identifier",
            "- target_input: target value to evaluate",
            "- original_prompt: optional problem statement for framing",
            "- step_summaries: ordered grounded summaries for each step",
            "- final_formula_summary: final assembled formula text",
            "- target_evaluation_summary: grounded final evaluation text",
            "- final_answer: exact answer to preserve",
            "- final_answer_path: public materialized-column path that produced the answer, when available",
            "Step-level fields:",
            "- visible_columns: public trace snapshot seen by this step",
            "- observations: public grouped evidence with ids and seed lineage",
            "- candidate_summaries: shown candidates with matched/excluded rows and decisions",
            "- deduction_summary: why candidates were materialized or rejected, including grounded group structure",
            "- materialized_columns: expressions carried forward",
            "- materialized_column_bindings: public Col_N bindings created by materialized candidates",
            "- observation_output, candidate_output, deduction_output: full public DTO payloads preserved for auditability",
            "Render final output as markdown, not JSON.",
            "Concrete example documentation:",
            EXAMPLE_05D58FB3,
            "Current grounded summary to transform:",
            serialize_grounded_summary(summary),
        ]
    )


def serialize_grounded_summary(summary: GroundedProblemSummary) -> str:
    return json.dumps(asdict(summary), indent=2, sort_keys=True)
