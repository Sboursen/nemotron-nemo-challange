"""Tests for phase-specific LLM response validation."""

from __future__ import annotations

import json

from ollama_procedural.validator import (
    validate_candidate_response,
    validate_compacted_response,
    validate_deduction_response,
    validate_observation_response,
)

VALID_OBSERVATION = {
    "observations": {
        "pattern_definitions": [
            {"pattern": "left-by-2 slice", "definition": "IN b5..b1 maps to OUT b7..b3."}
        ],
        "current_trace_patterns": "Pattern with row evidence.",
        "diff_patterns": "Diff evidence.",
        "cross_column_relationships": "Cross-column evidence.",
        "row_exceptions": "No single row exception dominates.",
        "next_operation_hypothesis": "Expose the unstable region.",
    }
}

VALID_CANDIDATES = {
    "candidates": [
        {"label": "C1", "support": "strong", "fit": "Grounded fit."},
        {"label": "C2", "support": "weak", "fit": "Grounded weak fit."},
    ]
}

VALID_DEDUCTION = {"deduction": "C1 is the best visible next step.", "chosen": "C1"}

VALID_COMPACTED = """#### Observations
Stable lower bits are preserved.

#### Candidate Evaluations
- `C1` (`strong`): Grounded fit.
- `C2` (`weak`): Grounded weak fit.

#### Deduction
C1 is the best visible next step.

#### Chosen Candidate
`C1`
"""


def test_valid_observation_response_passes() -> None:
    result = validate_observation_response(json.dumps(VALID_OBSERVATION))
    assert result.is_valid


def test_valid_candidate_response_passes_without_contrast() -> None:
    result = validate_candidate_response(json.dumps(VALID_CANDIDATES))
    assert result.is_valid


def test_candidate_response_rejects_contrast_field() -> None:
    payload = {"candidates": [{"label": "C1", "support": "strong", "fit": "ok", "contrast": "bad"}]}
    result = validate_candidate_response(json.dumps(payload))
    assert not result.is_valid
    assert "Unexpected candidate fields" in result.error


def test_valid_deduction_response_passes() -> None:
    result = validate_deduction_response(json.dumps(VALID_DEDUCTION))
    assert result.is_valid


def test_valid_compacted_response_passes() -> None:
    result = validate_compacted_response(VALID_COMPACTED)
    assert result.is_valid


def test_compacted_response_rejects_json() -> None:
    payload = {**VALID_OBSERVATION, **VALID_CANDIDATES, **VALID_DEDUCTION}
    result = validate_compacted_response(json.dumps(payload))
    assert not result.is_valid
    assert "markdown text, not JSON" in result.error


def test_observation_response_rejects_missing_nested_field() -> None:
    payload = json.loads(json.dumps(VALID_OBSERVATION))
    del payload["observations"]["diff_patterns"]
    result = validate_observation_response(json.dumps(payload))
    assert not result.is_valid
    assert "diff_patterns" in result.error


def test_observation_response_rejects_pattern_definition_without_definition() -> None:
    payload = json.loads(json.dumps(VALID_OBSERVATION))
    payload["observations"]["pattern_definitions"] = [{"pattern": "left shift"}]
    result = validate_observation_response(json.dumps(payload))
    assert not result.is_valid
    assert "pattern_definitions[0]" in result.error


def test_deduction_response_rejects_extra_fields() -> None:
    payload = dict(VALID_DEDUCTION)
    payload["candidates"] = []
    result = validate_deduction_response(json.dumps(payload))
    assert not result.is_valid
    assert "contain only 'deduction' and 'chosen'" in result.error
