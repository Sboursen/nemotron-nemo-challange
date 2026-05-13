"""Tests for phase-specific LLM response validation."""

from __future__ import annotations

import importlib
import json

import procedural_reasoner.validator as validator
from procedural_reasoner.validator import (
    validate_candidate_response,
    validate_compacted_response,
    validate_deduction_response,
    validate_observation_response,
)

VALID_OBSERVATION = {
    "observations": {
        "pattern_definitions": [
            {
                "pattern": "left-by-2 slice",
                "definition": "IN b5..b1 maps to OUT b7..b3.",
            }
        ],
        "current_trace_patterns": "Pattern with row evidence.",
        "diff_patterns": "Diff evidence.",
        "cross_column_relationships": "Cross-column evidence.",
        "row_exceptions": "No single row exception dominates.",
        "current_operation_hypothesis": "Expose the unstable region.",
    }
}

VALID_CANDIDATES = {
    "candidates": [
        {
            "label": "C1",
            "expression": "SHL_1(IN)",
            "support": "strong",
            "fit": "Grounded fit.",
        },
        {
            "label": "C2",
            "expression": "ROTL_1(IN)",
            "support": "weak",
            "fit": "Grounded weak fit.",
        },
    ]
}
VALID_CANDIDATE_PAIRS = [
    (candidate["label"], candidate["expression"])
    for candidate in VALID_CANDIDATES["candidates"]
]

VALID_DEDUCTION = {
    "deduction": "C1 is the best visible next step.",
    "chosen": "SHL_1(IN)",
}

VALID_COMPACTED = """#### Observations
Stable lower bits are preserved.

#### Candidates
- `C1` -> `SHL_1(IN)` (`strong`): Grounded fit.
- `C2` -> `ROTL_1(IN)` (`weak`): Grounded weak fit.

#### Deduction
C1 is the best visible next step.

#### Chosen Candidate
`SHL_1(IN)`
"""


def test_valid_observation_response_passes() -> None:
    result = validate_observation_response(json.dumps(VALID_OBSERVATION))
    assert result.is_valid


def test_valid_candidate_response_passes_without_contrast() -> None:
    result = validate_candidate_response(
        json.dumps(VALID_CANDIDATES),
        shown_candidates=VALID_CANDIDATE_PAIRS,
    )
    assert result.is_valid


def test_candidate_response_rejects_contrast_field() -> None:
    payload = {
        "candidates": [
            {
                "label": "C1",
                "expression": "SHL_1(IN)",
                "support": "strong",
                "fit": "ok",
                "contrast": "bad",
            }
        ]
    }
    result = validate_candidate_response(json.dumps(payload))
    assert not result.is_valid
    assert "Unexpected candidate fields" in result.error


def test_valid_deduction_response_passes() -> None:
    result = validate_deduction_response(
        json.dumps(VALID_DEDUCTION),
        preferred_expression="SHL_1(IN)",
        candidate_expressions={"SHL_1(IN)", "ROTL_1(IN)"},
    )
    assert result.is_valid


def test_valid_compacted_response_passes() -> None:
    result = validate_compacted_response(VALID_COMPACTED)
    assert result.is_valid


def test_compacted_response_rejects_legacy_candidate_evaluations_heading() -> None:
    legacy_compacted = VALID_COMPACTED.replace("#### Candidates", "#### Candidate Evaluations")

    result = validate_compacted_response(legacy_compacted)

    assert not result.is_valid
    assert "observations, candidates, deduction, and chosen sections" in result.error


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


def test_observation_response_rejects_legacy_hypothesis_field() -> None:
    payload = json.loads(json.dumps(VALID_OBSERVATION))
    payload["observations"]["next_operation_hypothesis"] = payload["observations"].pop(
        "current_operation_hypothesis"
    )
    result = validate_observation_response(json.dumps(payload))
    assert not result.is_valid
    assert "current_operation_hypothesis" in result.error


def test_observation_response_rejects_pattern_definition_without_definition() -> None:
    payload = json.loads(json.dumps(VALID_OBSERVATION))
    payload["observations"]["pattern_definitions"] = [{"pattern": "left shift"}]
    result = validate_observation_response(json.dumps(payload))
    assert not result.is_valid
    assert "pattern_definitions[0]" in result.error


def test_candidate_response_rejects_mismatched_shown_pairs() -> None:
    payload = json.loads(json.dumps(VALID_CANDIDATES))
    payload["candidates"][0]["expression"] = "SHL_1(Step_A)"
    result = validate_candidate_response(
        json.dumps(payload),
        shown_candidates=VALID_CANDIDATE_PAIRS,
    )
    assert not result.is_valid
    assert "shown (label, expression) pairs" in result.error


def test_candidate_response_allows_same_label_with_different_expressions() -> None:
    payload = {
        "candidates": [
            {
                "label": "SHL_1",
                "expression": "SHL_1(IN)",
                "support": "strong",
                "fit": "fit",
            },
            {
                "label": "SHL_1",
                "expression": "SHL_1(Step_A)",
                "support": "medium",
                "fit": "fit",
            },
        ]
    }
    result = validate_candidate_response(
        json.dumps(payload),
        shown_candidates=[("SHL_1", "SHL_1(IN)"), ("SHL_1", "SHL_1(Step_A)")],
    )
    assert result.is_valid


def test_candidate_response_rejects_duplicate_expressions_even_with_different_labels() -> None:
    payload = {
        "candidates": [
            {
                "label": "C1",
                "expression": "SHL_1(IN)",
                "support": "strong",
                "fit": "fit",
            },
            {
                "label": "C2",
                "expression": "SHL_1(IN)",
                "support": "weak",
                "fit": "fit",
            },
        ]
    }
    result = validate_candidate_response(
        json.dumps(payload),
        shown_candidates=[("C1", "SHL_1(IN)"), ("C2", "SHL_1(IN)")],
    )
    assert not result.is_valid
    assert "duplicate expressions" in result.error


def test_deduction_response_rejects_extra_fields() -> None:
    payload = dict(VALID_DEDUCTION)
    payload["candidates"] = []
    result = validate_deduction_response(json.dumps(payload))
    assert not result.is_valid
    assert "contain only 'deduction' and 'chosen'" in result.error


def test_deduction_response_rejects_non_preferred_choice() -> None:
    payload = dict(VALID_DEDUCTION)
    payload["chosen"] = "ROTL_1(IN)"
    result = validate_deduction_response(
        json.dumps(payload),
        preferred_expression="SHL_1(IN)",
        candidate_expressions={"SHL_1(IN)", "ROTL_1(IN)"},
    )
    assert not result.is_valid
    assert "preferred candidate expression" in result.error


def test_deduction_response_rejects_unknown_candidate_expression() -> None:
    payload = dict(VALID_DEDUCTION)
    payload["chosen"] = "SHL_1(Step_A)"
    result = validate_deduction_response(
        json.dumps(payload),
        candidate_expressions={"SHL_1(IN)", "ROTL_1(IN)"},
    )
    assert not result.is_valid
    assert "one candidate expression" in result.error


def test_compacted_response_rejects_chosen_expression_mismatch() -> None:
    result = validate_compacted_response(
        VALID_COMPACTED,
        expected_chosen_expression="ROTL_1(IN)",
        candidate_expressions={"SHL_1(IN)", "ROTL_1(IN)"},
    )
    assert not result.is_valid
    assert "preferred expression" in result.error


def test_compacted_response_rejects_chosen_expression_outside_shown_set() -> None:
    result = validate_compacted_response(
        VALID_COMPACTED,
        candidate_expressions={"ROTL_1(IN)", "NOT_SHL_1(IN)"},
    )
    assert not result.is_valid
    assert "shown candidate expressions" in result.error


def test_legacy_validate_response_import_surface_is_gone() -> None:
    assert not hasattr(validator, "validate_response")

    reloaded = importlib.reload(validator)
    assert not hasattr(reloaded, "validate_response")
