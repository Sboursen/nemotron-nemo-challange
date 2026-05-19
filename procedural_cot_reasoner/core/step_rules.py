"""Step rule owner for legality and normalization."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Literal

from .expressions import normalize_expression, parse_expression, parse_operator_token

UNARY_OPERATORS = frozenset({"NOT", "SHL", "SHR", "ROTL"})
FUSED_NEGATED_UNARY_PREFIXES = frozenset({"NOT_SHL", "NOT_SHR", "NOT_ROTL"})
COMPOSITION_OPERATORS = frozenset({"XOR", "AND", "OR", "MAJ", "CHOICE"})

StepKind = Literal["unary", "composition"]
_PUBLIC_COLUMN_RE = re.compile(r"^Col_\d+$")
_PUBLIC_DIFF_COLUMN_RE = re.compile(r"^Diff_Col_\d+_X_OUT$")


@dataclass(frozen=True)
class StepIdentity:
    step_number: int

    @property
    def step_id(self) -> str:
        return f"Step_{self.step_number}"

    @property
    def step_kind(self) -> StepKind:
        return "unary" if self.step_number == 1 else "composition"

    @property
    def is_unary(self) -> bool:
        return self.step_number == 1

    @property
    def is_composition(self) -> bool:
        return self.step_number >= 2


def parse_step_id(step_id: str) -> StepIdentity:
    if not step_id.startswith("Step_"):
        raise ValueError(f"Invalid step_id format: {step_id}")
    try:
        step_number = int(step_id[5:])
    except ValueError as exc:
        raise ValueError(f"Invalid step number in {step_id}") from exc
    if step_number < 1:
        raise ValueError(f"Step number must be >= 1, got {step_number}")
    return StepIdentity(step_number=step_number)


def is_legal_unary_operator(op: str) -> bool:
    try:
        parsed = parse_operator_token(op) if "(" not in op else parse_expression(op)
    except ValueError:
        return False
    return parsed.base_operator in UNARY_OPERATORS


def is_legal_composition_operator(op: str) -> bool:
    try:
        parsed = parse_operator_token(op) if "(" not in op else parse_expression(op)
    except ValueError:
        return False
    return parsed.base_operator in COMPOSITION_OPERATORS


def is_legal_operator_for_step(op: str, step: StepIdentity) -> bool:
    try:
        parsed = parse_operator_token(op) if "(" not in op else parse_expression(op)
    except ValueError:
        return False
    if step.is_unary:
        return parsed.base_operator in UNARY_OPERATORS
    return parsed.base_operator in COMPOSITION_OPERATORS


def normalize_rotr(operator: str, amount: int) -> tuple[str, int]:
    if operator == "ROTR":
        return "ROTL", (8 - amount) % 8
    return operator, amount


def get_step_kind(step_id: str) -> StepKind:
    return parse_step_id(step_id).step_kind


def validate_expression_for_step(expression: str, step: StepIdentity) -> list[str]:
    errors: list[str] = []
    try:
        normalized = normalize_expression(expression)
        parsed = parse_expression(normalized)
    except ValueError as exc:
        return [str(exc)]
    if step.is_unary and parsed.base_operator not in UNARY_OPERATORS:
        errors.append(
            f"Step_1 requires unary operator, got '{parsed.base_operator}' in '{expression}'"
        )
    if step.is_composition and parsed.base_operator not in COMPOSITION_OPERATORS:
        errors.append(
            f"Step_{step.step_number} requires composition operator, got '{parsed.base_operator}' in '{expression}'"
        )
    if step.is_composition and any("(" in arg for arg in parsed.arguments):
        errors.append(
            f"Step_{step.step_number} must not wrap composite expressions inside unary growth: '{expression}'"
        )
    if expression.strip() != normalized:
        errors.append(f"Expression must be canonical: expected '{normalized}'")
    return errors


def validate_expression_sources_for_step(
    expression: str,
    step: StepIdentity,
    columns: dict[str, list[str]],
    *,
    allow_diff_sources: bool = False,
) -> list[str]:
    """Validate that flat expression args use only public sources for this step."""

    try:
        parsed = parse_expression(normalize_expression(expression))
    except ValueError as exc:
        return [str(exc)]

    errors: list[str] = []
    for source_id in parsed.arguments:
        if "(" in source_id or ")" in source_id:
            errors.append(
                f"Expression source '{source_id}' must be a flat public column id"
            )
            continue
        if source_id == "OUT":
            errors.append(
                "Expression source 'OUT' is a target column, not a public source"
            )
            continue
        if _PUBLIC_DIFF_COLUMN_RE.fullmatch(source_id) and not allow_diff_sources:
            errors.append(f"Expression source '{source_id}' is a diff column")
            continue
        if source_id not in columns:
            errors.append(
                f"Expression source '{source_id}' is not in the visible trace"
            )
            continue
        if step.is_unary:
            if source_id != "IN":
                errors.append(
                    f"Step_1 expression source '{source_id}' must be public IN"
                )
            continue
        if not _PUBLIC_COLUMN_RE.fullmatch(source_id):
            errors.append(
                f"Step_{step.step_number} expression source '{source_id}' must be a visible Col_N column"
            )
    return errors
