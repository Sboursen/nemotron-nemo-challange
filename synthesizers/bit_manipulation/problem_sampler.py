from __future__ import annotations

import hashlib
from pathlib import Path
import random

from .config import GenerationConfig
from .dedupe import load_real_problem_hashes, problem_hash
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
) -> tuple[list[SyntheticProblem], dict[str, int]]:
    rng = random.Random(config.seed + 1)
    problems: list[SyntheticProblem] = []
    seen_problem_hashes: set[str] = set()
    real_problem_hashes = load_real_problem_hashes(Path("train.csv"))
    stats = {
        "synthetic_duplicate_skips": 0,
        "real_duplicate_skips": 0,
        "problem_sampling_attempts": 0,
    }

    for bundle in bundles:
        for j in range(config.problems_per_rule):
            accepted = False
            for _ in range(config.max_problem_attempts):
                stats["problem_sampling_attempts"] += 1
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
                phash = problem_hash(rows, question, answer)
                if phash in seen_problem_hashes:
                    stats["synthetic_duplicate_skips"] += 1
                    continue
                if phash in real_problem_hashes:
                    stats["real_duplicate_skips"] += 1
                    continue

                prompt = _prompt_from_rows(rows, question)
                pid = _problem_id(bundle.rule_id, j, config.seed)
                problems.append(
                    SyntheticProblem(
                        id=pid,
                        problem_hash=phash,
                        rule_id=bundle.rule_id,
                        depth=bundle.depth,
                        sampled_depth=bundle.sampled_depth,
                        prompt=prompt,
                        question=question,
                        answer=answer,
                        examples=rows,
                        n_examples=n_examples,
                    )
                )
                seen_problem_hashes.add(phash)
                accepted = True
                break
            if not accepted:
                raise RuntimeError(
                    f"Could not sample a unique problem for rule {bundle.rule_id} after "
                    f"{config.max_problem_attempts} attempts"
                )

    return problems, stats
