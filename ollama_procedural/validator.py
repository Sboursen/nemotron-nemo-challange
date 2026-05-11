"""Structural validation of phase-specific LLM responses."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any


REQUIRED_OBSERVATION_FIELDS = {
    "pattern_definitions",
    "current_trace_patterns",
    "diff_patterns",
    "cross_column_relationships",
    "row_exceptions",
    "next_operation_hypothesis",
}
REQUIRED_CANDIDATE_FIELDS = {"label", "support", "fit"}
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

    pattern_definitions = observations.get("pattern_definitions")
    if not isinstance(pattern_definitions, list) or not pattern_definitions:
        return ValidationResult(
            is_valid=False,
            error="observations.pattern_definitions must be a non-empty array",
        )
    for index, pattern in enumerate(pattern_definitions):
        if not isinstance(pattern, dict) or set(pattern.keys()) != {"pattern", "definition"}:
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
        return ValidationResult(is_valid=False, error="candidates must be a non-empty array")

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


def validate_candidate_response(text: str) -> ValidationResult:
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
    return ValidationResult(is_valid=True, parsed_json=data)


def validate_deduction_response(text: str) -> ValidationResult:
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
        return ValidationResult(is_valid=False, error="deduction must be a non-empty string")
    if not isinstance(data["chosen"], str) or not data["chosen"].strip():
        return ValidationResult(is_valid=False, error="chosen must be a non-empty string")
    return ValidationResult(is_valid=True, parsed_json=data)


def validate_compacted_response(text: str) -> ValidationResult:
    stripped = text.strip()
    if not stripped:
        return ValidationResult(is_valid=False, error="Compacted response must be non-empty markdown text")

    parsed = _parse_json_object(text)
    if parsed.is_valid:
        return ValidationResult(
            is_valid=False,
            error="Compacted response must be markdown text, not JSON",
        )

    return ValidationResult(is_valid=True)


def validate_response(text: str) -> ValidationResult:
    return validate_compacted_response(text)
