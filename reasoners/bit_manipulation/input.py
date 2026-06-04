"""Canonical input normalization for native bit-manipulation reasoning."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from reasoners.bit_manipulation.errors import BitReasonerFailure, BitReasonerHardFail


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROBLEMS_JSONL = (
    REPO_ROOT / "investigations" / "bit_manipulation" / "problems.jsonl"
)
QUERY_ROW_ID = "Query_Row"


@dataclass(frozen=True)
class BitInvestigationExample:
    row_id: str
    input_value: str
    output_value: str


@dataclass(frozen=True)
class QueryRow:
    row_id: str
    input_value: str


@dataclass(frozen=True)
class BitInvestigationMetadata:
    source_path: str
    line_number: int
    gold_answer: str | None
    prediction: str | None
    correct: bool | None
    validated_correct: bool | None
    formula_replay_error: str | None


@dataclass(frozen=True)
class BitInvestigationProblem:
    id: str
    examples: tuple[BitInvestigationExample, ...]
    target_input: str
    chosen_formula: str
    phase_label: str
    solved_phase: int | None
    original_prompt: str | None
    artifact_metadata: BitInvestigationMetadata

    @property
    def query_row(self) -> QueryRow:
        return QueryRow(row_id=QUERY_ROW_ID, input_value=self.target_input)


def load_investigation_problems(
    *,
    path: Path | str = DEFAULT_PROBLEMS_JSONL,
    ids: tuple[str, ...] | None = None,
    limit: int | None = None,
) -> list[BitInvestigationProblem]:
    source_path = Path(path)
    if not source_path.exists():
        _hard_fail(
            problem_id=None,
            code="input_file_missing",
            stage="input_load",
            message="Canonical bit-manipulation investigation file is missing.",
            details={"path": str(source_path)},
        )

    selected_ids = set(ids) if ids is not None else None
    problems_by_id: dict[str, BitInvestigationProblem] = {}
    problems_in_file_order: list[BitInvestigationProblem] = []

    with source_path.open() as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                _hard_fail(
                    problem_id=None,
                    code="input_json_invalid",
                    stage="input_load",
                    message="Canonical bit-manipulation investigation row is invalid JSON.",
                    details={
                        "path": str(source_path),
                        "line_number": line_number,
                        "error": str(exc),
                    },
                )
            problem_id = payload.get("id") if isinstance(payload, dict) else None
            if selected_ids is not None and problem_id not in selected_ids:
                continue
            problem = normalize_investigation_payload(payload, source_path, line_number)
            problems_by_id[problem.id] = problem
            problems_in_file_order.append(problem)
            if (
                ids is None
                and limit is not None
                and len(problems_in_file_order) >= limit
            ):
                break

    if ids is not None:
        missing = [problem_id for problem_id in ids if problem_id not in problems_by_id]
        if missing:
            _hard_fail(
                problem_id=missing[0],
                code="input_schema_invalid",
                stage="input_normalize",
                message="Requested bit-manipulation investigation id was not found.",
                details={"missing_ids": tuple(missing), "path": str(source_path)},
            )
        ordered = [problems_by_id[problem_id] for problem_id in ids]
        return ordered[:limit] if limit is not None else ordered

    return problems_in_file_order


def normalize_bit_investigation_input(problem: object) -> BitInvestigationProblem:
    if isinstance(problem, BitInvestigationProblem):
        return problem

    problem_id = getattr(problem, "id", None)
    if not isinstance(problem_id, str) or not problem_id:
        _hard_fail(
            problem_id=None,
            code="input_schema_invalid",
            stage="input_normalize",
            message="Bit manipulation problem must expose a non-empty string id.",
            details={"input_type": type(problem).__name__},
        )

    return load_investigation_problems(ids=(problem_id,))[0]


def normalize_investigation_payload(
    payload: Any,
    source_path: Path,
    line_number: int,
) -> BitInvestigationProblem:
    if not isinstance(payload, dict):
        _schema_fail(None, source_path, line_number, "row must be a JSON object")

    problem_id = _required_non_empty_string(
        payload, "id", None, source_path, line_number
    )
    chosen_formula = payload.get("chosen_formula")
    if not isinstance(chosen_formula, str) or not chosen_formula:
        _hard_fail(
            problem_id=problem_id,
            code="formula_missing",
            stage="input_normalize",
            message="Accepted bit-manipulation row must include a non-empty chosen_formula.",
            details={
                "field": "chosen_formula",
                "path": str(source_path),
                "line_number": line_number,
            },
        )

    if "formula_replay_error" not in payload:
        _not_validated_fail(
            problem_id, source_path, line_number, "formula_replay_error"
        )
    formula_replay_error = payload["formula_replay_error"]
    if formula_replay_error is not None:
        _not_validated_fail(
            problem_id, source_path, line_number, "formula_replay_error"
        )

    validated_correct = payload.get("validated_correct")
    if validated_correct is not True:
        _not_validated_fail(problem_id, source_path, line_number, "validated_correct")

    correct = payload.get("correct")
    if "correct" in payload and correct is not True:
        _not_validated_fail(problem_id, source_path, line_number, "correct")

    phase_label = _required_non_empty_string(
        payload, "phase_label", problem_id, source_path, line_number
    )
    target_input = _required_binary_string(
        payload, "target", problem_id, source_path, line_number
    )
    examples = _normalize_examples(payload, problem_id, source_path, line_number)

    return BitInvestigationProblem(
        id=problem_id,
        examples=examples,
        target_input=target_input,
        chosen_formula=chosen_formula,
        phase_label=phase_label,
        solved_phase=_optional_int(
            payload.get("solved_phase"), problem_id, source_path, line_number
        ),
        original_prompt=_optional_prompt(payload),
        artifact_metadata=BitInvestigationMetadata(
            source_path=str(source_path),
            line_number=line_number,
            gold_answer=_optional_string(payload.get("gold_answer")),
            prediction=_optional_string(payload.get("prediction")),
            correct=correct if isinstance(correct, bool) else None,
            validated_correct=validated_correct
            if isinstance(validated_correct, bool)
            else None,
            formula_replay_error=formula_replay_error
            if isinstance(formula_replay_error, str)
            else None,
        ),
    )


def _normalize_examples(
    payload: dict[str, Any],
    problem_id: str,
    source_path: Path,
    line_number: int,
) -> tuple[BitInvestigationExample, ...]:
    examples_payload = payload.get("examples")
    if not isinstance(examples_payload, list) or not examples_payload:
        _schema_fail(
            problem_id, source_path, line_number, "examples must be a non-empty list"
        )

    examples: list[BitInvestigationExample] = []
    for index, example_payload in enumerate(examples_payload, start=1):
        if not isinstance(example_payload, dict):
            _schema_fail(
                problem_id, source_path, line_number, "example must be a JSON object"
            )
        examples.append(
            BitInvestigationExample(
                row_id=f"Row_{index}",
                input_value=_required_binary_string(
                    example_payload, "input_value", problem_id, source_path, line_number
                ),
                output_value=_required_binary_string(
                    example_payload,
                    "output_value",
                    problem_id,
                    source_path,
                    line_number,
                ),
            )
        )
    return tuple(examples)


def _required_non_empty_string(
    payload: dict[str, Any],
    field: str,
    problem_id: str | None,
    source_path: Path,
    line_number: int,
) -> str:
    value = payload.get(field)
    if isinstance(value, str) and value:
        return value
    _schema_fail(
        problem_id, source_path, line_number, f"{field} must be a non-empty string"
    )


def _required_binary_string(
    payload: dict[str, Any],
    field: str,
    problem_id: str | None,
    source_path: Path,
    line_number: int,
) -> str:
    value = payload.get(field)
    if isinstance(value, str) and len(value) == 8 and set(value) <= {"0", "1"}:
        return value
    _schema_fail(
        problem_id,
        source_path,
        line_number,
        f"{field} must be exactly 8 binary characters",
    )


def _optional_int(
    value: object, problem_id: str, source_path: Path, line_number: int
) -> int | None:
    if value is None or isinstance(value, int):
        return value
    _schema_fail(
        problem_id,
        source_path,
        line_number,
        "solved_phase must be an integer when present",
    )


def _optional_string(value: object) -> str | None:
    return value if isinstance(value, str) else None


def _optional_prompt(payload: dict[str, Any]) -> str | None:
    for field in ("original_prompt", "prompt", "question"):
        value = payload.get(field)
        if isinstance(value, str):
            return value
    return None


def _schema_fail(
    problem_id: str | None, source_path: Path, line_number: int, reason: str
) -> None:
    _hard_fail(
        problem_id=problem_id,
        code="input_schema_invalid",
        stage="input_normalize",
        message="Bit-manipulation investigation row violates the accepted input schema.",
        details={
            "reason": reason,
            "path": str(source_path),
            "line_number": line_number,
        },
    )


def _not_validated_fail(
    problem_id: str, source_path: Path, line_number: int, field: str
) -> None:
    _hard_fail(
        problem_id=problem_id,
        code="input_not_validated_correct",
        stage="input_normalize",
        message="Bit-manipulation investigation row is not an accepted validated row.",
        details={"field": field, "path": str(source_path), "line_number": line_number},
    )


def _hard_fail(**kwargs: Any) -> None:
    raise BitReasonerHardFail(BitReasonerFailure(**kwargs))
