"""Structural validation of phase-specific LLM responses."""

from __future__ import annotations

from collections import Counter
import json
import re
from dataclasses import dataclass
from typing import Any

from .step_state import parse_compaction_record


REQUIRED_OBSERVATION_FIELDS = {
    "pattern_definitions",
    "current_trace_patterns",
    "diff_patterns",
    "cross_column_relationships",
    "row_exceptions",
    "current_operation_hypothesis",
}
REQUIRED_CANDIDATE_FIELDS = {"label", "expression", "support", "fit"}
VALID_SUPPORT_LEVELS = {"strong", "medium", "weak"}


@dataclass
class ValidationResult:
    is_valid: bool
    error: str = ""
    parsed_json: dict[str, Any] | None = None


def _parse_json_object(text: str) -> ValidationResult:
    if not text.strip():
        return ValidationResult(is_valid=False, error="Empty response")

    match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
    json_str = match.group(1) if match else text.strip()
    try:
        data = json.loads(json_str)
    except json.JSONDecodeError as exc:
        return ValidationResult(is_valid=False, error=f"Invalid JSON: {exc}")

    if not isinstance(data, dict):
        return ValidationResult(is_valid=False, error="Parsed JSON is not an object")
    return ValidationResult(is_valid=True, parsed_json=data)


def _validate_observations_object(observations: Any) -> ValidationResult:
    if not isinstance(observations, dict):
        return ValidationResult(is_valid=False, error="observations must be an object")

    missing = REQUIRED_OBSERVATION_FIELDS - set(observations.keys())
    if missing:
        return ValidationResult(
            is_valid=False,
            error=f"Missing observations fields: {missing}",
        )
    extra = set(observations.keys()) - REQUIRED_OBSERVATION_FIELDS
    if extra:
        return ValidationResult(
            is_valid=False,
            error=f"Unexpected observations fields: {extra}",
        )

    pattern_definitions = observations.get("pattern_definitions")
    if not isinstance(pattern_definitions, list) or not pattern_definitions:
        return ValidationResult(
            is_valid=False,
            error="observations.pattern_definitions must be a non-empty array",
        )
    for index, pattern in enumerate(pattern_definitions):
        if not isinstance(pattern, dict) or set(pattern.keys()) != {
            "pattern",
            "definition",
        }:
            return ValidationResult(
                is_valid=False,
                error=(
                    f"observations.pattern_definitions[{index}] must contain exactly "
                    "'pattern' and 'definition'"
                ),
            )
        for key in ("pattern", "definition"):
            value = pattern.get(key)
            if not isinstance(value, str) or not value.strip():
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"observations.pattern_definitions[{index}].{key} must be a "
                        "non-empty string"
                    ),
                )

    for field in REQUIRED_OBSERVATION_FIELDS - {"pattern_definitions"}:
        if not isinstance(observations[field], str) or not observations[field].strip():
            return ValidationResult(
                is_valid=False,
                error=f"observations.{field} must be a non-empty string",
            )
    return ValidationResult(is_valid=True)


def _validate_candidates_list(candidates: Any) -> ValidationResult:
    if not isinstance(candidates, list) or not candidates:
        return ValidationResult(
            is_valid=False, error="candidates must be a non-empty array"
        )

    for index, candidate in enumerate(candidates):
        if not isinstance(candidate, dict):
            return ValidationResult(
                is_valid=False,
                error=f"candidates[{index}] must be an object",
            )
        missing = REQUIRED_CANDIDATE_FIELDS - set(candidate.keys())
        if missing:
            return ValidationResult(
                is_valid=False,
                error=f"Missing candidate fields in candidates[{index}]: {missing}",
            )
        extra = set(candidate.keys()) - REQUIRED_CANDIDATE_FIELDS
        if extra:
            return ValidationResult(
                is_valid=False,
                error=f"Unexpected candidate fields in candidates[{index}]: {extra}",
            )

        label = candidate.get("label")
        if not isinstance(label, str) or not label.strip():
            return ValidationResult(
                is_valid=False,
                error=f"candidates[{index}].label must be a non-empty string",
            )
        expression = candidate.get("expression")
        if not isinstance(expression, str) or not expression.strip():
            return ValidationResult(
                is_valid=False,
                error=f"candidates[{index}].expression must be a non-empty string",
            )
        support = candidate.get("support")
        if support not in VALID_SUPPORT_LEVELS:
            return ValidationResult(
                is_valid=False,
                error=(
                    f"candidates[{index}].support must be one of "
                    f"{sorted(VALID_SUPPORT_LEVELS)}"
                ),
            )
        fit = candidate.get("fit")
        if not isinstance(fit, str) or not fit.strip():
            return ValidationResult(
                is_valid=False,
                error=f"candidates[{index}].fit must be a non-empty string",
            )
    return ValidationResult(is_valid=True)


def _validate_candidate_identities(
    candidates: list[dict[str, Any]],
    shown_candidates: list[tuple[str, str]],
) -> ValidationResult:
    actual_pairs = [
        (candidate["label"], candidate["expression"]) for candidate in candidates
    ]
    actual_pair_counts = Counter(actual_pairs)
    if any(count > 1 for count in actual_pair_counts.values()):
        return ValidationResult(
            is_valid=False,
            error="candidates must not contain duplicate identical (label, expression) pairs",
        )

    actual_expression_counts = Counter(
        candidate["expression"] for candidate in candidates
    )
    if any(count > 1 for count in actual_expression_counts.values()):
        return ValidationResult(
            is_valid=False,
            error="candidates must not contain duplicate expressions",
        )

    shown_pair_counts = Counter(shown_candidates)
    if any(count > 1 for count in shown_pair_counts.values()):
        return ValidationResult(
            is_valid=False,
            error="shown candidates must not contain duplicate identical (label, expression) pairs",
        )

    shown_expression_counts = Counter(expression for _, expression in shown_candidates)
    if any(count > 1 for count in shown_expression_counts.values()):
        return ValidationResult(
            is_valid=False,
            error="shown candidates must not contain duplicate expressions",
        )

    if Counter(actual_pairs) != Counter(shown_candidates):
        return ValidationResult(
            is_valid=False,
            error="candidates must exactly match the shown (label, expression) pairs",
        )
    return ValidationResult(is_valid=True)


def validate_observation_response(text: str) -> ValidationResult:
    result = _parse_json_object(text)
    if not result.is_valid:
        return result
    data = result.parsed_json or {}
    if set(data.keys()) != {"observations"}:
        return ValidationResult(
            is_valid=False,
            error="Observation response must contain only 'observations'",
        )
    nested = _validate_observations_object(data["observations"])
    if not nested.is_valid:
        return nested
    return ValidationResult(is_valid=True, parsed_json=data)


def validate_candidate_response(
    text: str,
    *,
    shown_candidates: list[tuple[str, str]] | None = None,
) -> ValidationResult:
    result = _parse_json_object(text)
    if not result.is_valid:
        return result
    data = result.parsed_json or {}
    if set(data.keys()) != {"candidates"}:
        return ValidationResult(
            is_valid=False,
            error="Candidate response must contain only 'candidates'",
        )
    nested = _validate_candidates_list(data["candidates"])
    if not nested.is_valid:
        return nested
    if shown_candidates is not None:
        identities = _validate_candidate_identities(
            data["candidates"], shown_candidates
        )
        if not identities.is_valid:
            return identities
    return ValidationResult(is_valid=True, parsed_json=data)


def validate_deduction_response(
    text: str,
    *,
    preferred_expression: str | None = None,
    candidate_expressions: set[str] | None = None,
) -> ValidationResult:
    result = _parse_json_object(text)
    if not result.is_valid:
        return result
    data = result.parsed_json or {}
    if set(data.keys()) != {"deduction", "chosen"}:
        return ValidationResult(
            is_valid=False,
            error="Deduction response must contain only 'deduction' and 'chosen'",
        )
    if not isinstance(data["deduction"], str) or not data["deduction"].strip():
        return ValidationResult(
            is_valid=False, error="deduction must be a non-empty string"
        )
    if not isinstance(data["chosen"], str) or not data["chosen"].strip():
        return ValidationResult(
            is_valid=False, error="chosen must be a non-empty string"
        )
    if preferred_expression is not None and data["chosen"] != preferred_expression:
        return ValidationResult(
            is_valid=False,
            error="chosen must exactly match the preferred candidate expression",
        )
    if (
        candidate_expressions is not None
        and data["chosen"] not in candidate_expressions
    ):
        return ValidationResult(
            is_valid=False,
            error="chosen must exactly match one candidate expression",
        )
    return ValidationResult(is_valid=True, parsed_json=data)


def validate_compacted_response(
    text: str,
    *,
    expected_chosen_expression: str | None = None,
    candidate_expressions: set[str] | None = None,
) -> ValidationResult:
    stripped = text.strip()
    if not stripped:
        return ValidationResult(
            is_valid=False, error="Compacted response must be non-empty markdown text"
        )

    parsed = _parse_json_object(text)
    if parsed.is_valid:
        return ValidationResult(
            is_valid=False,
            error="Compacted response must be markdown text, not JSON",
        )

    try:
        parse_compaction_record(
            text,
            expected_chosen_expression=expected_chosen_expression,
            candidate_expressions=candidate_expressions,
        )
    except ValueError as exc:
        return ValidationResult(is_valid=False, error=str(exc))

    return ValidationResult(is_valid=True)
