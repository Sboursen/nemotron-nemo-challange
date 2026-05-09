"""Structural validation of LLM narration responses."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any


REQUIRED_OBSERVATION_FIELDS = {
    "current_trace_patterns",
    "diff_patterns",
    "cross_column_relationships",
    "row_exceptions",
    "next_operation_hypothesis",
}
REQUIRED_CANDIDATE_FIELDS = {"label", "support", "fit", "contrast"}
VALID_SUPPORT_LEVELS = {"strong", "medium", "weak"}


@dataclass
class ValidationResult:
    """Result of structural validation."""

    is_valid: bool
    error: str = ""
    parsed_json: dict[str, Any] | None = None


def validate_response(text: str) -> ValidationResult:
    """Validate that the response is a valid JSON object matching the required schema.

    Returns a ValidationResult with parsed contents or error details.
    """
    if not text.strip():
        return ValidationResult(is_valid=False, error="Empty response")

    # Try to extract from ```json block if present
    match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
    json_str = match.group(1) if match else text.strip()

    try:
        data = json.loads(json_str)
    except json.JSONDecodeError as exc:
        return ValidationResult(is_valid=False, error=f"Invalid JSON: {exc}")

    if not isinstance(data, dict):
        return ValidationResult(
            is_valid=False,
            error="Parsed JSON is not an object",
        )

    required_fields = {"observations", "candidates", "deduction", "chosen"}
    missing = required_fields - set(data.keys())
    if missing:
        return ValidationResult(
            is_valid=False,
            error=f"Missing required fields: {missing}",
        )

    observations = data["observations"]
    if not isinstance(observations, dict):
        return ValidationResult(
            is_valid=False,
            error="observations must be an object",
        )

    missing_observations = REQUIRED_OBSERVATION_FIELDS - set(observations.keys())
    if missing_observations:
        return ValidationResult(
            is_valid=False,
            error=f"Missing observations fields: {missing_observations}",
        )

    for field in REQUIRED_OBSERVATION_FIELDS:
        if not isinstance(observations[field], str) or not observations[field].strip():
            return ValidationResult(
                is_valid=False,
                error=f"observations.{field} must be a non-empty string",
            )

    candidates = data["candidates"]
    if not isinstance(candidates, list) or not candidates:
        return ValidationResult(
            is_valid=False,
            error="candidates must be a non-empty array",
        )

    candidate_labels: set[str] = set()
    for index, candidate in enumerate(candidates):
        if not isinstance(candidate, dict):
            return ValidationResult(
                is_valid=False,
                error=f"candidates[{index}] must be an object",
            )

        missing_candidate_fields = REQUIRED_CANDIDATE_FIELDS - set(candidate.keys())
        if missing_candidate_fields:
            return ValidationResult(
                is_valid=False,
                error=(
                    f"Missing candidate fields in candidates[{index}]: "
                    f"{missing_candidate_fields}"
                ),
            )

        label = candidate["label"]
        if not isinstance(label, str) or not label.strip():
            return ValidationResult(
                is_valid=False,
                error=f"candidates[{index}].label must be a non-empty string",
            )

        support = candidate["support"]
        if support not in VALID_SUPPORT_LEVELS:
            return ValidationResult(
                is_valid=False,
                error=(
                    f"candidates[{index}].support must be one of "
                    f"{sorted(VALID_SUPPORT_LEVELS)}"
                ),
            )

        for field in ("fit", "contrast"):
            if not isinstance(candidate[field], str) or not candidate[field].strip():
                return ValidationResult(
                    is_valid=False,
                    error=f"candidates[{index}].{field} must be a non-empty string",
                )

        candidate_labels.add(label)

    if not isinstance(data["deduction"], str) or not data["deduction"].strip():
        return ValidationResult(
            is_valid=False,
            error="deduction must be a non-empty string",
        )

    if not isinstance(data["chosen"], str) or not data["chosen"].strip():
        return ValidationResult(
            is_valid=False,
            error="chosen must be a non-empty string",
        )

    if data["chosen"] not in candidate_labels:
        return ValidationResult(
            is_valid=False,
            error="chosen must match one of the candidate labels",
        )

    return ValidationResult(
        is_valid=True,
        parsed_json=data,
    )
