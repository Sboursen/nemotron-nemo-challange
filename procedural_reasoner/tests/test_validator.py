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
        "pattern_claims": [
            {
                "claim_id": "C1",
                "pattern_refs": ["P1", "R1"],
                "matched_examples": [
                    {
                        "row": 0,
                        "source_value": "01010001",
                        "target_value": "11011101",
                        "observed_bits": "01 -> 11",
                    }
                ],
                "excluded_examples": [
                    {
                        "row": 1,
                        "source_value": "00001001",
                        "target_value": "01101101",
                        "observed_bits": "00 -> 01",
                    }
                ],
                "claim": "High bits repeatedly reappear in altered upper output positions.",
            }
        ],
        "operation_hypotheses": [
            {
                "hypothesis_id": "H1",
                "name": "shift-like movement with inversion",
                "family_tags": ["shift", "left", "invert"],
                "parameter_guess": [1, "high-bit"],
                "evidence_refs": ["P1", "R1", "C1"],
                "supported_rows": [0],
                "excluded_rows": [1],
                "matched_examples": [
                    {
                        "row": 0,
                        "input": "01010001",
                        "output": "11011101",
                        "claim": "The upper region behaves like a moved and flipped slice.",
                    }
                ],
                "excluded_examples": [
                    {
                        "row": 1,
                        "input": "00001001",
                        "output": "01101101",
                        "claim": "This row breaks a pure logical left shift explanation.",
                    }
                ],
                "transformation_description": "A leftward movement family explains much of the visible trace, but inversion or mixing is also present.",
            }
        ],
    }
}

VALID_CANDIDATES = {
    "candidates": [
        {
            "label": "C1",
            "expression": "SHL_1(IN)",
            "fit": "Grounded fit.",
            "observation_refs": ["P1", "R1", "C1", "H1"],
            "candidate_refs": ["CP1", "CR1"],
            "matched_examples": [
                {
                    "row": 0,
                    "candidate_value": "10100010",
                    "target_value": "11011101",
                    "why_it_matches": "The upper slice movement matches the observation-backed shift family.",
                }
            ],
            "excluded_examples": [],
            "limitations": "One visible row still breaks a pure shift explanation.",
        },
        {
            "label": "C2",
            "expression": "ROTL_1(IN)",
            "fit": "Grounded weak fit.",
            "observation_refs": ["P1"],
            "candidate_refs": ["CP1", "CR1"],
            "matched_examples": [],
            "excluded_examples": [
                {
                    "row": 1,
                    "candidate_value": "00010010",
                    "target_value": "01101101",
                    "why_it_fails": "This row does not preserve the observed upper remapping.",
                }
            ],
            "limitations": "Rotation misses the observed inverted slice pattern.",
        },
    ]
}
VALID_CANDIDATE_PAIRS = [
    (candidate["label"], candidate["expression"])
    for candidate in VALID_CANDIDATES["candidates"]
]
VALID_ALLOWED_OBSERVATION_REFS = {
    ("C1", "SHL_1(IN)"): {"P1", "R1", "C1", "H1"},
    ("C2", "ROTL_1(IN)"): {"P1"},
}
VALID_ALLOWED_CANDIDATE_REFS = {
    ("C1", "SHL_1(IN)"): {"CP1", "CR1"},
    ("C2", "ROTL_1(IN)"): {"CP1", "CR1"},
}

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
    result = validate_observation_response(
        json.dumps(VALID_OBSERVATION),
        available_evidence_refs={"P1", "R1"},
    )
    assert result.is_valid


def test_valid_candidate_response_passes_without_contrast() -> None:
    result = validate_candidate_response(
        json.dumps(VALID_CANDIDATES),
        shown_candidates=VALID_CANDIDATE_PAIRS,
        allowed_observation_refs=VALID_ALLOWED_OBSERVATION_REFS,
        allowed_candidate_refs=VALID_ALLOWED_CANDIDATE_REFS,
    )
    assert result.is_valid


def test_candidate_response_rejects_contrast_field() -> None:
    payload = {
        "candidates": [
            {
                "label": "C1",
                "expression": "SHL_1(IN)",
                "fit": "ok",
                "observation_refs": [],
                "candidate_refs": ["CP1"],
                "matched_examples": [
                    {
                        "row": 0,
                        "candidate_value": "1",
                        "target_value": "1",
                        "why_it_matches": "ok",
                    }
                ],
                "excluded_examples": [],
                "limitations": "ok",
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
    legacy_compacted = VALID_COMPACTED.replace(
        "#### Candidates", "#### Candidate Evaluations"
    )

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
    del payload["observations"]["operation_hypotheses"]
    result = validate_observation_response(
        json.dumps(payload),
        available_evidence_refs={"P1", "R1"},
    )
    assert not result.is_valid
    assert "operation_hypotheses" in result.error


def test_observation_response_rejects_legacy_prose_bucket_payload() -> None:
    payload = {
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
    result = validate_observation_response(json.dumps(payload))
    assert not result.is_valid
    assert "pattern_claims" in result.error


def test_observation_response_rejects_pattern_claim_with_dangling_ref() -> None:
    payload = json.loads(json.dumps(VALID_OBSERVATION))
    payload["observations"]["pattern_claims"][0]["pattern_refs"] = ["P9"]
    result = validate_observation_response(
        json.dumps(payload),
        available_evidence_refs={"P1", "R1"},
    )
    assert not result.is_valid
    assert "pattern_refs" in result.error


def test_observation_response_rejects_hypothesis_with_dangling_evidence_ref() -> None:
    payload = json.loads(json.dumps(VALID_OBSERVATION))
    payload["observations"]["operation_hypotheses"][0]["evidence_refs"] = [
        "P1",
        "R9",
        "C1",
    ]
    result = validate_observation_response(
        json.dumps(payload),
        available_evidence_refs={"P1", "R1"},
    )
    assert not result.is_valid
    assert "evidence_refs" in result.error


def test_observation_response_rejects_malformed_family_tags() -> None:
    payload = json.loads(json.dumps(VALID_OBSERVATION))
    payload["observations"]["operation_hypotheses"][0]["family_tags"] = ["shift", ""]
    result = validate_observation_response(
        json.dumps(payload),
        available_evidence_refs={"P1", "R1"},
    )
    assert not result.is_valid
    assert "family_tags" in result.error


def test_observation_response_rejects_claim_without_concrete_examples() -> None:
    payload = json.loads(json.dumps(VALID_OBSERVATION))
    payload["observations"]["pattern_claims"][0]["matched_examples"] = []
    payload["observations"]["pattern_claims"][0]["excluded_examples"] = []
    result = validate_observation_response(
        json.dumps(payload),
        available_evidence_refs={"P1", "R1"},
    )
    assert not result.is_valid
    assert "pattern_claims[0]" in result.error


def test_observation_response_rejects_hypothesis_without_concrete_examples() -> None:
    payload = json.loads(json.dumps(VALID_OBSERVATION))
    payload["observations"]["operation_hypotheses"][0]["matched_examples"] = []
    payload["observations"]["operation_hypotheses"][0]["excluded_examples"] = []
    result = validate_observation_response(
        json.dumps(payload),
        available_evidence_refs={"P1", "R1"},
    )
    assert not result.is_valid
    assert "operation_hypotheses[0]" in result.error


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
                "fit": "fit",
                "observation_refs": ["P1"],
                "candidate_refs": ["CP1"],
                "matched_examples": [
                    {
                        "row": 0,
                        "candidate_value": "1",
                        "target_value": "1",
                        "why_it_matches": "fit",
                    }
                ],
                "excluded_examples": [],
                "limitations": "fit",
            },
            {
                "label": "SHL_1",
                "expression": "SHL_1(Step_A)",
                "fit": "fit",
                "observation_refs": [],
                "candidate_refs": ["CP2"],
                "matched_examples": [],
                "excluded_examples": [
                    {
                        "row": 0,
                        "candidate_value": "1",
                        "target_value": "0",
                        "why_it_fails": "fit",
                    }
                ],
                "limitations": "fit",
            },
        ]
    }
    result = validate_candidate_response(
        json.dumps(payload),
        shown_candidates=[("SHL_1", "SHL_1(IN)"), ("SHL_1", "SHL_1(Step_A)")],
    )
    assert result.is_valid


def test_candidate_response_rejects_duplicate_expressions_even_with_different_labels() -> (
    None
):
    payload = {
        "candidates": [
            {
                "label": "C1",
                "expression": "SHL_1(IN)",
                "fit": "fit",
                "observation_refs": [],
                "candidate_refs": ["CP1"],
                "matched_examples": [
                    {
                        "row": 0,
                        "candidate_value": "1",
                        "target_value": "1",
                        "why_it_matches": "fit",
                    }
                ],
                "excluded_examples": [],
                "limitations": "fit",
            },
            {
                "label": "C2",
                "expression": "SHL_1(IN)",
                "fit": "fit",
                "observation_refs": [],
                "candidate_refs": ["CP2"],
                "matched_examples": [],
                "excluded_examples": [
                    {
                        "row": 1,
                        "candidate_value": "0",
                        "target_value": "1",
                        "why_it_fails": "fit",
                    }
                ],
                "limitations": "fit",
            },
        ]
    }
    result = validate_candidate_response(
        json.dumps(payload),
        shown_candidates=[("C1", "SHL_1(IN)"), ("C2", "SHL_1(IN)")],
    )
    assert not result.is_valid
    assert "duplicate expressions" in result.error


def test_candidate_response_rejects_legacy_support_field() -> None:
    payload = json.loads(json.dumps(VALID_CANDIDATES))
    payload["candidates"][0]["support"] = "strong"

    result = validate_candidate_response(json.dumps(payload))

    assert not result.is_valid
    assert "Unexpected candidate fields" in result.error


def test_candidate_response_requires_concrete_examples() -> None:
    payload = json.loads(json.dumps(VALID_CANDIDATES))
    payload["candidates"][0]["matched_examples"] = []
    payload["candidates"][0]["excluded_examples"] = []

    result = validate_candidate_response(json.dumps(payload))

    assert not result.is_valid
    assert "matched or excluded example" in result.error


def test_candidate_response_rejects_unknown_attached_refs() -> None:
    payload = json.loads(json.dumps(VALID_CANDIDATES))
    payload["candidates"][0]["candidate_refs"] = ["CP9"]

    result = validate_candidate_response(
        json.dumps(payload),
        shown_candidates=VALID_CANDIDATE_PAIRS,
        allowed_observation_refs=VALID_ALLOWED_OBSERVATION_REFS,
        allowed_candidate_refs=VALID_ALLOWED_CANDIDATE_REFS,
    )

    assert not result.is_valid
    assert "unknown ref 'CP9'" in result.error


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
