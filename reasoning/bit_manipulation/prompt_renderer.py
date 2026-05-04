from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATASET_JSONL = Path(__file__).parent / "problems.jsonl"
DEFAULT_SYSTEM_PROMPT_PATH = REPO_ROOT / ".ollama" / "system_prompt.txt"
DEFAULT_FULL_PROMPT_TEMPLATE_PATH = REPO_ROOT / ".ollama" / "full_prompt_template.txt"
REQUIRED_DATASET_FIELDS = {
    "id",
    "examples",
    "question",
    "gold_answer",
    "v7_formula",
    "v7_steps",
    "v7_correct",
}


@dataclass(frozen=True)
class ExamplePair:
    input_value: str
    output_value: str


@dataclass(frozen=True)
class ExecutionStep:
    label: str
    expression: str


@dataclass(frozen=True)
class PromptBundle:
    problem_id: str
    examples: tuple[ExamplePair, ...]
    question: str
    gold_answer: str
    v7_formula: str
    v7_steps: tuple[ExecutionStep, ...]
    v7_correct: bool


def load_system_prompt(path: Path = DEFAULT_SYSTEM_PROMPT_PATH) -> str:
    return path.read_text().strip()


def load_full_prompt_template(path: Path = DEFAULT_FULL_PROMPT_TEMPLATE_PATH) -> str:
    return path.read_text().strip()


def load_prompt_bundle(
    problem_id: str, dataset_jsonl: Path = DEFAULT_DATASET_JSONL
) -> PromptBundle:
    bundle: PromptBundle | None = None
    for line in dataset_jsonl.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("id") != problem_id:
            continue
        if bundle is not None:
            raise ValueError(
                f"Duplicate dataset row for problem id {problem_id} in {dataset_jsonl}"
            )
        fields = set(row)
        if fields != REQUIRED_DATASET_FIELDS:
            raise ValueError(
                f"Dataset row for {problem_id} has unexpected fields: {sorted(fields)}"
            )
        bundle = PromptBundle(
            problem_id=problem_id,
            examples=tuple(ExamplePair(**example) for example in row["examples"]),
            question=str(row["question"]),
            gold_answer=str(row["gold_answer"]),
            v7_formula=str(row["v7_formula"]),
            v7_steps=tuple(ExecutionStep(**step) for step in row["v7_steps"]),
            v7_correct=bool(row["v7_correct"]),
        )
    if bundle is None:
        raise ValueError(f"Problem id {problem_id} not found in {dataset_jsonl}")
    return bundle


def render_examples_block(examples: tuple[ExamplePair, ...]) -> str:
    return "\n".join(
        f"IN_{index} = {example.input_value}, OUT_{index} = {example.output_value}"
        for index, example in enumerate(examples)
    )


def render_steps_block(steps: tuple[ExecutionStep, ...]) -> str:
    return "\n".join(f"{step.label} = {step.expression}" for step in steps)


def compose_full_prompt(
    *, template: str, bundle: PromptBundle, system_prompt: str | None = None
) -> str:
    full_prompt = template
    replacements = {
        "{{EXAMPLE_COUNT}}": str(len(bundle.examples)),
        "{{EXAMPLES_BLOCK}}": render_examples_block(bundle.examples),
        "{{TARGET_INPUT}}": bundle.question,
        "{{V7_FORMULA}}": bundle.v7_formula,
        "{{V7_STEPS}}": render_steps_block(bundle.v7_steps),
    }
    if "{{SYSTEM_PROMPT}}" in full_prompt:
        if system_prompt is None:
            raise ValueError("Prompt template requires a system prompt")
        replacements["{{SYSTEM_PROMPT}}"] = system_prompt
    for placeholder, value in replacements.items():
        full_prompt = full_prompt.replace(placeholder, value)
    if "{{" in full_prompt or "}}" in full_prompt:
        raise ValueError("Prompt template contains unresolved placeholders")
    return full_prompt
