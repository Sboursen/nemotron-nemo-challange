from __future__ import annotations

import csv
import hashlib
from pathlib import Path

from .schema import ExampleRow

PROMPT_HEADER = "Here are some examples of input -> output:\n"
PROMPT_QUESTION = "\n\nNow, determine the output for: "
PROMPT_PREFIX = (
    "In Alice's Wonderland, a secret bit manipulation rule transforms 8-bit "
    "binary numbers. The transformation involves operations like bit shifts, "
    "rotations, XOR, AND, OR, NOT, and possibly majority or choice functions."
)


def problem_hash(
    examples: tuple[ExampleRow, ...],
    question: str,
    answer: str,
) -> str:
    normalized_examples = sorted(
        (row.input_value, row.output_value) for row in examples
    )
    payload = {
        "examples": normalized_examples,
        "question": question,
        "answer": answer,
    }
    return hashlib.sha256(repr(payload).encode()).hexdigest()[:16]


def parse_bit_prompt(prompt: str) -> tuple[tuple[ExampleRow, ...], str]:
    if not prompt.startswith(PROMPT_PREFIX):
        raise ValueError("Prompt is not a bit-manipulation prompt")
    if PROMPT_HEADER not in prompt or PROMPT_QUESTION not in prompt:
        raise ValueError("Prompt does not match expected bit prompt structure")

    after_header = prompt.split(PROMPT_HEADER, 1)[1]
    examples_block, question = after_header.split(PROMPT_QUESTION, 1)
    rows: list[ExampleRow] = []
    for line in examples_block.strip().splitlines():
        left, right = line.split(" -> ", 1)
        rows.append(ExampleRow(input_value=left.strip(), output_value=right.strip()))
    return tuple(rows), question.strip()


def load_real_problem_hashes(train_csv: Path) -> set[str]:
    hashes: set[str] = set()
    with train_csv.open(newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            prompt = str(row["prompt"])
            if not prompt.startswith(PROMPT_PREFIX):
                continue
            examples, question = parse_bit_prompt(prompt)
            hashes.add(problem_hash(examples, question, str(row["answer"])))
    return hashes
