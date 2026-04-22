from __future__ import annotations

import hashlib
import random

from .config import GenerationConfig
from .schema import ExampleRow, RuleBundle, SyntheticProblem

PROMPT_INTRO = (
    "In Alice's Wonderland, a secret bit manipulation rule transforms 8-bit "
    "binary numbers. The transformation involves operations like bit shifts, "
    "rotations, XOR, AND, OR, NOT, and possibly majority or choice functions."
)


def _prompt_from_rows(examples: tuple[ExampleRow, ...], question: str) -> str:
    lines = [f"{row.input_value} -> {row.output_value}" for row in examples]
    return (
        f"{PROMPT_INTRO}\n\n"
        "Here are some examples of input -> output:\n"
        + "\n".join(lines)
        + "\n\n"
        + f"Now, determine the output for: {question}"
    )


def _problem_id(rule_id: str, idx: int, seed: int) -> str:
    return hashlib.sha256(f"synth_bit|{rule_id}|{idx}|{seed}".encode()).hexdigest()[:8]


def sample_problems(
    bundles: list[RuleBundle],
    config: GenerationConfig,
) -> list[SyntheticProblem]:
    rng = random.Random(config.seed + 1)
    problems: list[SyntheticProblem] = []

    for bundle in bundles:
        for j in range(config.problems_per_rule):
            n_examples = config.sample_n_examples(rng)
            indices = rng.sample(range(256), k=n_examples + 1)
            example_indices = indices[:n_examples]
            query_index = indices[-1]

            rows = tuple(
                ExampleRow(
                    input_value=format(i, "08b"),
                    output_value=bundle.output_table[i],
                )
                for i in example_indices
            )
            question = format(query_index, "08b")
            answer = bundle.output_table[query_index]
            prompt = _prompt_from_rows(rows, question)

            pid = _problem_id(bundle.rule_id, j, config.seed)
            problems.append(
                SyntheticProblem(
                    id=pid,
                    rule_id=bundle.rule_id,
                    depth=bundle.depth,
                    prompt=prompt,
                    question=question,
                    answer=answer,
                    examples=rows,
                    n_examples=n_examples,
                )
            )

    return problems
