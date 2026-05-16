"""Tests for phase-specific LLM response validation."""

from __future__ import annotations

import importlib
import json

import procedural_reasoner.validator as validator
from procedural_reasoner.validator import (
    validate_candidate_response,
    validate_deduction_response,
    validate_observation_response,
    validate_rewrite_response,
)

VALID_OBSERVATION = {
    "observations": {
        "pattern_claims": [
            {
                "claim_id": "C1",
                "evidence_refs": ["P1", "R1"],
                "matched_examples": [
                    {
                        "row_id": "Row_0",
                        "source_value": "01010001",
                        "target_value": "11011101",
                        "observed_bits": "01 -> 11",
                    }
                ],
                "excluded_examples": [
                    {
                        "row_id": "Row_1",
                        "source_value": "00001001",
                        "target_value": "01101101",
                        "observed_bits": "00 -> 01",
                    }
                ],
                "summary": "High bits repeatedly reappear in altered upper output positions.",
                "exception_analysis": "The exception at Row_1 is due to a carry over from the lower bits.",
                "implication_for_search": "Consider shift-based operations.",
            }
        ],
        "operation_hypotheses": [
            {
                "hypothesis_id": "H1",
                "name": "shift-like movement with inversion",
                "family_tags": [
                    "shift_left",
                    "bitwise_not",
                    "partial_preservation",
                    "residual_alignment",
                ],
                "parameter_guess": [7, "high-bit"],
                "summary": "Row_0 and Row_1 both preserve the idea of leftward movement, but Row_1 shows that a plain shift is not enough.",
                "evidence_refs": ["P1", "R1", "C1"],
                "supported_rows": ["Row_0"],
                "excluded_rows": ["Row_1"],
                "matched_examples": [
                    {
                        "row_id": "Row_0",
                        "input": "01010001",
                        "output": "11011101",
                        "claim": "The upper region behaves like a moved and flipped slice.",
                    }
                ],
                "excluded_examples": [
                    {
                        "row_id": "Row_1",
                        "input": "00001001",
                        "output": "01101101",
                        "claim": "This row breaks a pure logical left shift explanation.",
                    }
                ],
                "transformation_description": "A leftward movement family explains much of the visible trace, but inversion or mixing is also present.",
                "exception_analysis": "Exception at Row_1 might require an additional ADD operation.",
                "implication_for_search": "Focus on left shifts combined with logical operators.",
            }
        ],
    }
}

VALID_CANDIDATES = {
    "candidates": [
        {
            "candidate_id": "Step_1_Cand_1",
            "label": "C1",
            "expression": "SHL_1(IN)",
            "summary": "Grounded fit.",
            "observation_refs": ["P1", "R1", "C1", "H1"],
            "candidate_refs": ["CP1", "CR1"],
            "matched_examples": [
                {
                    "row_id": "Row_0",
                    "candidate_value": "10100010",
                    "target_value": "11011101",
                    "why_it_matches": "The upper slice movement matches the observation-backed shift family.",
                }
            ],
            "excluded_examples": [],
            "exception_analysis": "One visible row still breaks a pure shift explanation.",
            "implication_for_search": "Needs secondary operators.",
        },
        {
            "candidate_id": "Step_1_Cand_2",
            "label": "C2",
            "expression": "ROTL_1(IN)",
            "summary": "Grounded weak fit.",
            "observation_refs": ["P1"],
            "candidate_refs": ["CP1", "CR1"],
            "matched_examples": [],
            "excluded_examples": [
                {
                    "row_id": "Row_1",
                    "candidate_value": "00010010",
                    "target_value": "01101101",
                    "why_it_fails": "This row does not preserve the observed upper remapping.",
                }
            ],
            "exception_analysis": "Rotation misses the observed inverted slice pattern.",
            "implication_for_search": "Consider combining with inversion.",
        },
    ]
}
VALID_CANDIDATE_PAIRS = [
    (candidate["candidate_id"], candidate["label"], candidate["expression"])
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
    "summary": "C1 is grounded.",
    "matched_examples": [
        {
            "row_id": "Row_0",
            "candidate_value": "1",
            "target_value": "1",
            "why_it_matches": "ok",
        }
    ],
    "excluded_examples": [],
    "exception_analysis": "none",
    "implication_for_search": "ok",
    "materialized_candidate_ids": ["Step_1_Cand_1"],
}

VALID_REWRITE = {
    "target_problem": "Use Step_1 and Step_2 to derive the target output for `00110100`.",
    "steps": [
        {
            "step_id": "Step_1",
            "observations": "Step_1 keeps Row_0 and Row_1 grounded in the visible mismatch pattern before materializing Col_1 and Col_2.",
            "candidate_evaluation": "Step_1_Cand_1 -> NOT_SHL_7(IN) and Step_1_Cand_2 -> SHL_1(IN) preserve the grounded candidate identities while Step_1_Cand_3 -> ROTL_1(IN) remains the explicit contrast on Row_1.",
            "materialization_decision": "Materialize Step_1_Cand_1 as Col_1 and Step_1_Cand_2 as Col_2 because the row evidence stays grounded.",
        },
        {
            "step_id": "Step_2",
            "observations": "Step_2 compares Col_1 and Col_2 against OUT and keeps the final XOR relationship grounded.",
            "candidate_evaluation": "Step_2_Cand_1 -> XOR(Col_2,Col_1) preserves the exact XOR expression over Col_2 and Col_1.",
            "materialization_decision": "Materialize Step_2_Cand_1 as Col_3 to complete the grounded formula.",
        },
    ],
    "formula_assembly": "The grounded formula combines Col_1, Col_2, and Col_3 without changing the solver-owned structure.",
    "final_answer": "\\boxed{10010111}",
}
VALID_REWRITE_CONTRACT = {
    "step_requirements": [
        {
            "step_id": "Step_1",
            "candidate_ids": [
                "Step_1_Cand_1",
                "Step_1_Cand_2",
                "Step_1_Cand_3",
            ],
            "candidate_expressions": [
                "NOT_SHL_7(IN)",
                "SHL_1(IN)",
                "ROTL_1(IN)",
            ],
            "materialized_candidate_ids": ["Step_1_Cand_1", "Step_1_Cand_2"],
            "materialized_column_ids": ["Col_1", "Col_2"],
            "negative_row_ids": ["Row_1"],
        },
        {
            "step_id": "Step_2",
            "candidate_ids": ["Step_2_Cand_1"],
            "candidate_expressions": ["XOR(Col_2,Col_1)"],
            "materialized_candidate_ids": ["Step_2_Cand_1"],
            "materialized_column_ids": ["Col_3"],
            "negative_row_ids": [],
        },
    ],
    "formula_assembly_column_ids": ["Col_1", "Col_2", "Col_3"],
}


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
                "candidate_id": "Step_1_Cand_1",
                "label": "C1",
                "expression": "SHL_1(IN)",
                "summary": "ok",
                "observation_refs": [],
                "candidate_refs": ["CP1", "CR1"],
                "matched_examples": [
                    {
                        "row_id": "Row_0",
                        "candidate_value": "0",
                        "target_value": "0",
                        "why_it_matches": "ok",
                    }
                ],
                "excluded_examples": [],
                "exception_analysis": "ok",
                "implication_for_search": "ok",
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
        eligible_candidate_ids=["Step_1_Cand_1"],
        shown_candidate_ids=["Step_1_Cand_1", "Step_1_Cand_2"],
    )
    assert result.is_valid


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
    payload["observations"]["pattern_claims"][0]["evidence_refs"] = ["P9"]
    result = validate_observation_response(
        json.dumps(payload),
        available_evidence_refs={"P1", "R1"},
    )
    assert not result.is_valid
    assert "evidence_refs" in result.error


def test_observation_response_rejects_invalid_claim_id_pattern() -> None:
    payload = json.loads(json.dumps(VALID_OBSERVATION))
    payload["observations"]["pattern_claims"][0]["claim_id"] = "Claim_1"
    result = validate_observation_response(
        json.dumps(payload),
        available_evidence_refs={"P1", "R1"},
    )
    assert not result.is_valid
    assert "claim_id must match" in result.error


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
    payload["observations"]["operation_hypotheses"][0]["family_tags"] = [
        "shift_left",
        "",
    ]
    result = validate_observation_response(
        json.dumps(payload),
        available_evidence_refs={"P1", "R1"},
    )
    assert not result.is_valid
    assert "family_tags" in result.error


def test_observation_response_rejects_unknown_family_tags() -> None:
    payload = json.loads(json.dumps(VALID_OBSERVATION))
    payload["observations"]["operation_hypotheses"][0]["family_tags"] = [
        "shift",
        "invert",
    ]

    result = validate_observation_response(
        json.dumps(payload),
        available_evidence_refs={"P1", "R1"},
    )

    assert not result.is_valid
    assert "must use the documented family_tags vocabulary" in result.error


def test_observation_response_accepts_readme_family_tags() -> None:
    payload = json.loads(json.dumps(VALID_OBSERVATION))
    payload["observations"]["operation_hypotheses"][0]["family_tags"] = [
        "rotate_right",
        "bitwise_not",
        "partial_preservation",
        "residual_alignment",
    ]

    result = validate_observation_response(
        json.dumps(payload),
        available_evidence_refs={"P1", "R1"},
    )

    assert result.is_valid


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
    payload["candidates"][0]["expression"] = "SHL_1(Col_1)"
    result = validate_candidate_response(
        json.dumps(payload),
        shown_candidates=VALID_CANDIDATE_PAIRS,
    )
    assert not result.is_valid
    assert "candidate_id, label, expression" in result.error


def test_candidate_response_rejects_reordered_candidates() -> None:
    payload = json.loads(json.dumps(VALID_CANDIDATES))
    payload["candidates"] = list(reversed(payload["candidates"]))
    result = validate_candidate_response(
        json.dumps(payload),
        shown_candidates=VALID_CANDIDATE_PAIRS,
    )
    assert not result.is_valid
    assert "preserve the exact shown" in result.error


def test_candidate_response_rejects_invalid_candidate_id_pattern() -> None:
    payload = json.loads(json.dumps(VALID_CANDIDATES))
    payload["candidates"][0]["candidate_id"] = "Cand_1"
    result = validate_candidate_response(json.dumps(payload))
    assert not result.is_valid
    assert "candidate_id must match" in result.error


def test_candidate_response_allows_same_label_with_different_expressions() -> None:
    payload = {
        "candidates": [
            {
                "candidate_id": "Step_1_Cand_1",
                "label": "SHL_1",
                "expression": "SHL_1(IN)",
                "summary": "fit",
                "observation_refs": [],
                "candidate_refs": ["CR1"],
                "matched_examples": [
                    {
                        "row_id": "Row_0",
                        "candidate_value": "10100010",
                        "target_value": "11011101",
                        "why_it_matches": "fit",
                    }
                ],
                "excluded_examples": [],
                "exception_analysis": "fit",
                "implication_for_search": "fit",
            },
            {
                "candidate_id": "Step_1_Cand_2",
                "label": "SHL_1",
                "expression": "SHL_1(Col_1)",
                "summary": "fit",
                "observation_refs": [],
                "candidate_refs": ["CR1"],
                "matched_examples": [],
                "excluded_examples": [
                    {
                        "row_id": "Row_1",
                        "candidate_value": "00010010",
                        "target_value": "01101101",
                        "why_it_fails": "fit",
                    }
                ],
                "exception_analysis": "fit",
                "implication_for_search": "fit",
            },
        ]
    }
    result = validate_candidate_response(
        json.dumps(payload),
        shown_candidates=[
            ("Step_1_Cand_1", "SHL_1", "SHL_1(IN)"),
            ("Step_1_Cand_2", "SHL_1", "SHL_1(Col_1)"),
        ],
    )
    assert result.is_valid


def test_candidate_response_rejects_duplicate_expressions_even_with_different_labels() -> (
    None
):
    payload = {
        "candidates": [
            {
                "candidate_id": "Step_1_Cand_1",
                "label": "C1",
                "expression": "SHL_1(IN)",
                "summary": "fit",
                "observation_refs": [],
                "candidate_refs": ["CR1"],
                "matched_examples": [
                    {
                        "row_id": "Row_0",
                        "candidate_value": "1",
                        "target_value": "1",
                        "why_it_matches": "fit",
                    }
                ],
                "excluded_examples": [],
                "exception_analysis": "fit",
                "implication_for_search": "fit",
            },
            {
                "candidate_id": "Step_1_Cand_2",
                "label": "C2",
                "expression": "SHL_1(IN)",
                "summary": "fit",
                "observation_refs": [],
                "candidate_refs": ["CR1"],
                "matched_examples": [],
                "excluded_examples": [
                    {
                        "row_id": "Row_1",
                        "candidate_value": "0",
                        "target_value": "1",
                        "why_it_fails": "fit",
                    }
                ],
                "exception_analysis": "fit",
                "implication_for_search": "fit",
            },
        ]
    }
    result = validate_candidate_response(
        json.dumps(payload),
        shown_candidates=[
            ("Step_1_Cand_1", "C1", "SHL_1(IN)"),
            ("Step_1_Cand_2", "C2", "SHL_1(IN)"),
        ],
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
    assert "must contain exactly" in result.error


def test_deduction_response_rejects_missing_eligible_choice() -> None:
    payload = dict(VALID_DEDUCTION)
    payload["materialized_candidate_ids"] = []
    result = validate_deduction_response(
        json.dumps(payload),
        eligible_candidate_ids=["Step_1_Cand_1"],
    )
    assert not result.is_valid
    assert "preserve the exact eligible_candidate_ids order" in result.error


def test_deduction_response_rejects_unknown_candidate_id() -> None:
    payload = dict(VALID_DEDUCTION)
    payload["materialized_candidate_ids"] = ["Step_1_Cand_9"]
    result = validate_deduction_response(
        json.dumps(payload),
        shown_candidate_ids=["Step_1_Cand_1", "Step_1_Cand_2"],
    )
    assert not result.is_valid
    assert "contains unknown candidate id" in result.error


def test_deduction_response_rejects_duplicate_materialized_candidate_ids() -> None:
    payload = dict(VALID_DEDUCTION)
    payload["materialized_candidate_ids"] = ["Step_1_Cand_1", "Step_1_Cand_1"]
    result = validate_deduction_response(json.dumps(payload))
    assert not result.is_valid
    assert "must not contain duplicates" in result.error


def test_deduction_response_rejects_eligible_ids_in_wrong_order() -> None:
    payload = {
        **VALID_DEDUCTION,
        "materialized_candidate_ids": ["Step_1_Cand_2", "Step_1_Cand_1"],
    }
    result = validate_deduction_response(
        json.dumps(payload),
        eligible_candidate_ids=["Step_1_Cand_1", "Step_1_Cand_2"],
        shown_candidate_ids=["Step_1_Cand_1", "Step_1_Cand_2"],
    )

    assert not result.is_valid
    assert "preserve the exact eligible_candidate_ids order" in result.error
    assert "Expected ordered sequence" in result.error
    assert "Returned ordered sequence" in result.error


def test_valid_rewrite_response_passes() -> None:
    result = validate_rewrite_response(
        json.dumps(VALID_REWRITE),
        expected_step_ids=["Step_1", "Step_2"],
        allowed_text_ids={
            "Step_1",
            "Step_2",
            "Step_1_Cand_1",
            "Step_1_Cand_2",
            "Step_1_Cand_3",
            "Step_2_Cand_1",
            "Col_1",
            "Col_2",
            "Col_3",
            "Row_0",
            "Row_1",
            "OUT",
            "\\boxed{10010111}",
        },
        expected_final_answer="\\boxed{10010111}",
        expected_rewrite_contract=VALID_REWRITE_CONTRACT,
    )
    assert result.is_valid


def test_valid_rewrite_response_passes_with_compact_candidate_contract() -> None:
    payload = json.loads(json.dumps(VALID_REWRITE))
    payload["steps"][0]["candidate_evaluation"] = (
        "Step_1_Cand_1 -> NOT_SHL_7(IN) and Step_1_Cand_2 -> SHL_1(IN) "
        "preserve the grounded candidate identities while Step_1_Cand_3 -> ROTL_1(IN) "
        "remains the explicit contrast on Row_1."
    )
    compact_contract = {
        "step_requirements": [
            {
                "step_id": "Step_1",
                "candidate_ids": [
                    "Step_1_Cand_1",
                    "Step_1_Cand_2",
                    "Step_1_Cand_3",
                ],
                "candidate_expressions": [
                    "NOT_SHL_7(IN)",
                    "SHL_1(IN)",
                    "ROTL_1(IN)",
                ],
                "materialized_candidate_ids": ["Step_1_Cand_1", "Step_1_Cand_2"],
                "materialized_column_ids": ["Col_1", "Col_2"],
                "negative_row_ids": ["Row_1"],
            },
            VALID_REWRITE_CONTRACT["step_requirements"][1],
        ],
        "formula_assembly_column_ids": ["Col_1", "Col_2", "Col_3"],
    }

    result = validate_rewrite_response(
        json.dumps(payload),
        expected_step_ids=["Step_1", "Step_2"],
        allowed_text_ids={
            "Step_1",
            "Step_2",
            "Step_1_Cand_1",
            "Step_1_Cand_2",
            "Step_1_Cand_3",
            "Step_1_Cand_4",
            "Step_2_Cand_1",
            "Col_1",
            "Col_2",
            "Col_3",
            "Row_0",
            "Row_1",
            "\\boxed{10010111}",
        },
        expected_final_answer="\\boxed{10010111}",
        expected_rewrite_contract=compact_contract,
    )

    assert result.is_valid


def test_rewrite_response_accepts_row_ids_when_grounded_in_allowed_set() -> None:
    payload = json.loads(json.dumps(VALID_REWRITE))
    payload["steps"][0]["candidate_evaluation"] = (
        "Step_1_Cand_1 -> NOT_SHL_7(IN) and Step_1_Cand_2 -> SHL_1(IN) "
        "preserve the grounded candidate identities while Step_1_Cand_3 -> ROTL_1(IN) "
        "remains the grounded contrast on Row_7."
    )

    result = validate_rewrite_response(
        json.dumps(payload),
        expected_step_ids=["Step_1", "Step_2"],
        allowed_text_ids={
            "Step_1",
            "Step_2",
            "Step_1_Cand_1",
            "Step_1_Cand_2",
            "Step_1_Cand_3",
            "Step_2_Cand_1",
            "Col_1",
            "Col_2",
            "Col_3",
            "Row_0",
            "Row_1",
            "Row_7",
            "\\boxed{10010111}",
        },
        expected_final_answer="\\boxed{10010111}",
        expected_rewrite_contract={
            "step_requirements": [
                {
                    **VALID_REWRITE_CONTRACT["step_requirements"][0],
                    "negative_row_ids": ["Row_7"],
                },
                VALID_REWRITE_CONTRACT["step_requirements"][1],
            ],
            "formula_assembly_column_ids": VALID_REWRITE_CONTRACT[
                "formula_assembly_column_ids"
            ],
        },
    )

    assert result.is_valid


def test_rewrite_response_rejects_missing_grounded_contrast_and_expression() -> None:
    payload = json.loads(json.dumps(VALID_REWRITE))
    payload["steps"][0]["candidate_evaluation"] = (
        "Step_1_Cand_1 and Step_1_Cand_2 preserve the grounded candidate identities."
    )

    result = validate_rewrite_response(
        json.dumps(payload),
        expected_step_ids=["Step_1", "Step_2"],
        allowed_text_ids={
            "Step_1",
            "Step_2",
            "Step_1_Cand_1",
            "Step_1_Cand_2",
            "Step_1_Cand_3",
            "Step_2_Cand_1",
            "Col_1",
            "Col_2",
            "Col_3",
            "Row_0",
            "Row_1",
            "\\boxed{10010111}",
        },
        expected_final_answer="\\boxed{10010111}",
        expected_rewrite_contract=VALID_REWRITE_CONTRACT,
    )

    assert not result.is_valid
    assert "grounded candidate expression" in result.error or "grounded candidate id" in result.error


def test_rewrite_response_rejects_missing_plural_materialization_details() -> None:
    payload = json.loads(json.dumps(VALID_REWRITE))
    payload["steps"][0]["materialization_decision"] = (
        "Materialize Step_1_Cand_1 as Col_1 because the row evidence stays grounded."
    )

    result = validate_rewrite_response(
        json.dumps(payload),
        expected_step_ids=["Step_1", "Step_2"],
        allowed_text_ids={
            "Step_1",
            "Step_2",
            "Step_1_Cand_1",
            "Step_1_Cand_2",
            "Step_1_Cand_3",
            "Step_2_Cand_1",
            "Col_1",
            "Col_2",
            "Col_3",
            "Row_0",
            "Row_1",
            "\\boxed{10010111}",
        },
        expected_final_answer="\\boxed{10010111}",
        expected_rewrite_contract=VALID_REWRITE_CONTRACT,
    )

    assert not result.is_valid
    assert "materialized candidate id" in result.error or "materialized column id" in result.error


def test_rewrite_response_rejects_step_coverage_mismatch() -> None:
    payload = json.loads(json.dumps(VALID_REWRITE))
    payload["steps"] = list(reversed(payload["steps"]))
    result = validate_rewrite_response(
        json.dumps(payload),
        expected_step_ids=["Step_1", "Step_2"],
        allowed_text_ids={"Step_1", "Step_2", "Col_1", "Col_2", "Col_3"},
        expected_final_answer="\\boxed{10010111}",
        expected_rewrite_contract=VALID_REWRITE_CONTRACT,
    )
    assert not result.is_valid
    assert "exact step coverage and order" in result.error


def test_rewrite_response_rejects_unknown_ids() -> None:
    payload = json.loads(json.dumps(VALID_REWRITE))
    payload["steps"][0]["observations"] = "Step_1 introduces unknown Col_9."
    result = validate_rewrite_response(
        json.dumps(payload),
        expected_step_ids=["Step_1", "Step_2"],
        allowed_text_ids={"Step_1", "Step_2", "Col_1", "Col_2", "Col_3"},
        expected_final_answer="\\boxed{10010111}",
        expected_rewrite_contract=VALID_REWRITE_CONTRACT,
    )
    assert not result.is_valid
    assert "unknown ids" in result.error


def test_rewrite_response_rejects_boxed_answer_mismatch() -> None:
    payload = json.loads(json.dumps(VALID_REWRITE))
    payload["final_answer"] = "\\boxed{00000000}"
    result = validate_rewrite_response(
        json.dumps(payload),
        expected_step_ids=["Step_1", "Step_2"],
        allowed_text_ids={"Step_1", "Step_2", "Col_1", "Col_2", "Col_3"},
        expected_final_answer="\\boxed{10010111}",
        expected_rewrite_contract=VALID_REWRITE_CONTRACT,
    )
    assert not result.is_valid
    assert "exact boxed answer" in result.error


def test_legacy_validate_response_import_surface_is_gone() -> None:
    assert not hasattr(validator, "validate_response")

    reloaded = importlib.reload(validator)
    assert not hasattr(reloaded, "validate_response")
