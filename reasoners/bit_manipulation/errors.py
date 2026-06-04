"""Typed hard-fail shell for the bit-manipulation reasoner."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Mapping

BitReasonerFailureCode = Literal[
    "input_file_missing",
    "input_json_invalid",
    "input_schema_invalid",
    "input_not_validated_correct",
    "formula_missing",
    "formula_parse_error",
    "unsupported_operator",
    "unsupported_formula_shape",
    "formula_replay_mismatch",
    "column_plan_error",
    "source_policy_violation",
    "pattern_generation_error",
    "candidate_calculation_error",
    "validation_invariant_failed",
    "disclosure_validator_failed",
    "rewrite_input_packaging_failed",
]

BitReasonerStage = Literal[
    "input_load",
    "input_normalize",
    "formula_parse",
    "formula_replay",
    "column_plan",
    "pattern_generation",
    "candidate_calculation",
    "validation",
    "dto_build",
    "disclosure_validation",
    "rewrite_input",
]


@dataclass(frozen=True)
class BitReasonerFailure:
    problem_id: str | None
    code: BitReasonerFailureCode
    stage: BitReasonerStage
    message: str
    details: Mapping[str, object] = field(default_factory=dict)


class BitReasonerHardFail(RuntimeError):
    def __init__(self, failure: BitReasonerFailure):
        super().__init__(failure.message)
        self.failure = failure
