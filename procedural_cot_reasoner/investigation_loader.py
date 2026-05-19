"""Package-local loader for validated bit-manipulation investigation rows."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

from .runtime.models import InvestigationExample, InvestigationProblem

DEFAULT_INVESTIGATION_PATH = (
    Path(__file__).resolve().parents[1]
    / "investigations"
    / "bit_manipulation"
    / "problems.jsonl"
)

_REQUIRED_ACCEPTED_FIELDS = {
    "id",
    "examples",
    "target",
    "gold_answer",
    "phase_label",
    "chosen_formula",
}


@dataclass(frozen=True)
class _LineContext:
    path: Path
    line_number: int

    def prefix(self) -> str:
        return f"Malformed investigation row at {self.path}:{self.line_number}"


def load_investigation_problems(
    path: Path = DEFAULT_INVESTIGATION_PATH,
) -> list[InvestigationProblem]:
    """Load validated investigation problems from a JSONL file."""

    if not path.exists():
        raise FileNotFoundError(f"Investigation data file not found: {path}")

    problems: list[InvestigationProblem] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            context = _LineContext(path=path, line_number=line_number)
            try:
                row = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"{context.prefix()}: invalid JSON: {exc.msg}"
                ) from exc
            if not isinstance(row, dict):
                raise ValueError(f"{context.prefix()}: expected JSON object")
            if _is_safe_for_runtime(row):
                problems.append(_normalize_problem(row, context))
    return problems


def select_investigation_problems(
    problems: list[InvestigationProblem],
    *,
    problem_id: str | None = None,
    limit: int | None = None,
) -> list[InvestigationProblem]:
    """Select problems deterministically by id or prefix limit."""

    if problem_id is not None:
        selected = [problem for problem in problems if problem.id == problem_id]
        if not selected:
            raise ValueError(f"Investigation problem id not found: {problem_id}")
        return selected
    if limit is None:
        return list(problems)
    if limit < 0:
        raise ValueError("limit must be non-negative")
    return list(problems[:limit])


def _is_safe_for_runtime(row: dict[str, Any]) -> bool:
    return bool(
        row.get("validated_correct")
        and row.get("chosen_formula")
        and row.get("formula_replay_error") is None
    )


def _normalize_problem(
    row: dict[str, Any], context: _LineContext
) -> InvestigationProblem:
    missing = sorted(field for field in _REQUIRED_ACCEPTED_FIELDS if field not in row)
    if missing:
        raise ValueError(
            f"{context.prefix()}: missing required fields: {', '.join(missing)}"
        )

    examples_raw = row["examples"]
    if not isinstance(examples_raw, list) or not examples_raw:
        raise ValueError(f"{context.prefix()}: examples must be a non-empty list")

    examples: list[InvestigationExample] = []
    for index, example in enumerate(examples_raw):
        if not isinstance(example, dict):
            raise ValueError(f"{context.prefix()}: example {index} must be an object")
        input_value = example.get("input_value")
        output_value = example.get("output_value")
        if not isinstance(input_value, str) or not isinstance(output_value, str):
            raise ValueError(
                f"{context.prefix()}: example {index} requires string input_value and output_value"
            )
        examples.append(
            InvestigationExample(input_value=input_value, output_value=output_value)
        )

    original_prompt = (
        row.get("original_prompt") or row.get("prompt") or row.get("question")
    )
    return InvestigationProblem(
        id=_require_str(row, "id", context),
        examples=examples,
        target=_require_str(row, "target", context),
        gold_answer=_require_str(row, "gold_answer", context),
        phase_label=_require_str(row, "phase_label", context),
        chosen_formula=_require_str(row, "chosen_formula", context),
        original_prompt=original_prompt if isinstance(original_prompt, str) else None,
    )


def _require_str(row: dict[str, Any], field: str, context: _LineContext) -> str:
    value = row[field]
    if not isinstance(value, str) or not value:
        raise ValueError(
            f"{context.prefix()}: field {field} must be a non-empty string"
        )
    return value
