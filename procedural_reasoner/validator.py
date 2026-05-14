"""Structural validation of phase-specific LLM responses."""

from __future__ import annotations

from collections import Counter
import json
import re
from dataclasses import dataclass
from typing import Any

from .step_state import parse_compaction_record


REQUIRED_OBSERVATION_FIELDS = {
    "pattern_claims",
    "operation_hypotheses",
}
REQUIRED_CANDIDATE_FIELDS = {
    "label",
    "expression",
    "fit",
    "observation_refs",
    "candidate_refs",
    "matched_examples",
    "excluded_examples",
    "limitations",
}
PATTERN_CLAIM_FIELDS = {
    "claim_id",
    "pattern_refs",
    "matched_examples",
    "excluded_examples",
    "claim",
}
PATTERN_CLAIM_EXAMPLE_FIELDS = {"row", "source_value", "target_value", "observed_bits"}
OPERATION_HYPOTHESIS_FIELDS = {
    "hypothesis_id",
    "name",
    "family_tags",
    "parameter_guess",
    "evidence_refs",
    "supported_rows",
    "excluded_rows",
    "matched_examples",
    "excluded_examples",
    "transformation_description",
}
HYPOTHESIS_EXAMPLE_FIELDS = {"row", "input", "output", "claim"}
CANDIDATE_MATCHED_EXAMPLE_FIELDS = {
    "row",
    "candidate_value",
    "target_value",
    "why_it_matches",
}
CANDIDATE_EXCLUDED_EXAMPLE_FIELDS = {
    "row",
    "candidate_value",
    "target_value",
    "why_it_fails",
}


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


def _is_non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _validate_index_list(value: Any, field_name: str) -> ValidationResult:
    if not isinstance(value, list):
        return ValidationResult(
            is_valid=False,
            error=f"{field_name} must be an array",
        )
    for index, item in enumerate(value):
        if isinstance(item, bool) or not isinstance(item, int) or item < 0:
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}[{index}] must be a non-negative integer",
            )
    return ValidationResult(is_valid=True)


def _validate_claim_examples(examples: Any, field_name: str) -> ValidationResult:
    if not isinstance(examples, list):
        return ValidationResult(is_valid=False, error=f"{field_name} must be an array")
    for index, example in enumerate(examples):
        if (
            not isinstance(example, dict)
            or set(example.keys()) != PATTERN_CLAIM_EXAMPLE_FIELDS
        ):
            return ValidationResult(
                is_valid=False,
                error=(
                    f"{field_name}[{index}] must contain exactly {sorted(PATTERN_CLAIM_EXAMPLE_FIELDS)}"
                ),
            )
        row = example.get("row")
        if isinstance(row, bool) or not isinstance(row, int) or row < 0:
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}[{index}].row must be a non-negative integer",
            )
        for key in ("source_value", "target_value", "observed_bits"):
            if not _is_non_empty_string(example.get(key)):
                return ValidationResult(
                    is_valid=False,
                    error=f"{field_name}[{index}].{key} must be a non-empty string",
                )
    return ValidationResult(is_valid=True)


def _validate_hypothesis_examples(examples: Any, field_name: str) -> ValidationResult:
    if not isinstance(examples, list):
        return ValidationResult(is_valid=False, error=f"{field_name} must be an array")
    for index, example in enumerate(examples):
        if (
            not isinstance(example, dict)
            or set(example.keys()) != HYPOTHESIS_EXAMPLE_FIELDS
        ):
            return ValidationResult(
                is_valid=False,
                error=(
                    f"{field_name}[{index}] must contain exactly {sorted(HYPOTHESIS_EXAMPLE_FIELDS)}"
                ),
            )
        row = example.get("row")
        if isinstance(row, bool) or not isinstance(row, int) or row < 0:
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}[{index}].row must be a non-negative integer",
            )
        for key in ("input", "output", "claim"):
            if not _is_non_empty_string(example.get(key)):
                return ValidationResult(
                    is_valid=False,
                    error=f"{field_name}[{index}].{key} must be a non-empty string",
                )
    return ValidationResult(is_valid=True)


def _validate_candidate_examples(
    examples: Any,
    field_name: str,
    *,
    expected_fields: set[str],
    reason_field: str,
) -> ValidationResult:
    if not isinstance(examples, list):
        return ValidationResult(is_valid=False, error=f"{field_name} must be an array")
    for index, example in enumerate(examples):
        if not isinstance(example, dict) or set(example.keys()) != expected_fields:
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}[{index}] must contain exactly {sorted(expected_fields)}",
            )
        row = example.get("row")
        if isinstance(row, bool) or not isinstance(row, int) or row < 0:
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}[{index}].row must be a non-negative integer",
            )
        for key in ("candidate_value", "target_value", reason_field):
            if not _is_non_empty_string(example.get(key)):
                return ValidationResult(
                    is_valid=False,
                    error=f"{field_name}[{index}].{key} must be a non-empty string",
                )
    return ValidationResult(is_valid=True)


def _validate_ref_list(
    refs: Any,
    field_name: str,
    *,
    allowed_refs: set[str] | None = None,
    require_non_empty: bool = False,
) -> ValidationResult:
    if not isinstance(refs, list):
        return ValidationResult(is_valid=False, error=f"{field_name} must be an array")
    if require_non_empty and not refs:
        return ValidationResult(
            is_valid=False,
            error=f"{field_name} must be a non-empty array",
        )
    for index, ref in enumerate(refs):
        if not _is_non_empty_string(ref):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}[{index}] must be a non-empty string",
            )
        if allowed_refs is not None and ref not in allowed_refs:
            return ValidationResult(
                is_valid=False,
                error=f"{field_name} contains unknown ref '{ref}'",
            )
    return ValidationResult(is_valid=True)


def _validate_pattern_claims(
    pattern_claims: Any,
    *,
    available_evidence_refs: set[str] | None,
) -> ValidationResult:
    if not isinstance(pattern_claims, list) or not pattern_claims:
        return ValidationResult(
            is_valid=False,
            error="observations.pattern_claims must be a non-empty array",
        )

    claim_ids: set[str] = set()
    for index, claim in enumerate(pattern_claims):
        field_name = f"observations.pattern_claims[{index}]"
        if not isinstance(claim, dict) or set(claim.keys()) != PATTERN_CLAIM_FIELDS:
            return ValidationResult(
                is_valid=False,
                error=f"{field_name} must contain exactly {sorted(PATTERN_CLAIM_FIELDS)}",
            )
        claim_id = claim.get("claim_id")
        if not _is_non_empty_string(claim_id):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.claim_id must be a non-empty string",
            )
        if claim_id in claim_ids:
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.claim_id must be unique",
            )
        claim_ids.add(claim_id)

        pattern_refs = claim.get("pattern_refs")
        if not isinstance(pattern_refs, list) or not pattern_refs:
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.pattern_refs must be a non-empty array",
            )
        for ref_index, ref in enumerate(pattern_refs):
            if not _is_non_empty_string(ref):
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"{field_name}.pattern_refs[{ref_index}] must be a non-empty string"
                    ),
                )
            if (
                available_evidence_refs is not None
                and ref not in available_evidence_refs
            ):
                return ValidationResult(
                    is_valid=False,
                    error=f"{field_name}.pattern_refs contains unknown evidence ref '{ref}'",
                )

        matched = _validate_claim_examples(
            claim.get("matched_examples"), f"{field_name}.matched_examples"
        )
        if not matched.is_valid:
            return matched
        excluded = _validate_claim_examples(
            claim.get("excluded_examples"), f"{field_name}.excluded_examples"
        )
        if not excluded.is_valid:
            return excluded
        if not claim["matched_examples"] and not claim["excluded_examples"]:
            return ValidationResult(
                is_valid=False,
                error=(
                    f"{field_name} must include at least one concrete matched or excluded example"
                ),
            )
        if not _is_non_empty_string(claim.get("claim")):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.claim must be a non-empty string",
            )

    return ValidationResult(is_valid=True, parsed_json={"claim_ids": sorted(claim_ids)})


def _validate_operation_hypotheses(
    hypotheses: Any,
    *,
    available_evidence_refs: set[str] | None,
    claim_ids: set[str],
) -> ValidationResult:
    if not isinstance(hypotheses, list) or not hypotheses:
        return ValidationResult(
            is_valid=False,
            error="observations.operation_hypotheses must be a non-empty array",
        )

    seen_ids: set[str] = set()
    allowed_refs = claim_ids | (available_evidence_refs or set())
    for index, hypothesis in enumerate(hypotheses):
        field_name = f"observations.operation_hypotheses[{index}]"
        if (
            not isinstance(hypothesis, dict)
            or set(hypothesis.keys()) != OPERATION_HYPOTHESIS_FIELDS
        ):
            return ValidationResult(
                is_valid=False,
                error=(
                    f"{field_name} must contain exactly {sorted(OPERATION_HYPOTHESIS_FIELDS)}"
                ),
            )

        hypothesis_id = hypothesis.get("hypothesis_id")
        if not _is_non_empty_string(hypothesis_id):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.hypothesis_id must be a non-empty string",
            )
        if hypothesis_id in seen_ids:
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.hypothesis_id must be unique",
            )
        seen_ids.add(hypothesis_id)

        if not _is_non_empty_string(hypothesis.get("name")):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.name must be a non-empty string",
            )

        family_tags = hypothesis.get("family_tags")
        if not isinstance(family_tags, list) or not family_tags:
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.family_tags must be a non-empty array",
            )
        for tag_index, tag in enumerate(family_tags):
            if not _is_non_empty_string(tag):
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"{field_name}.family_tags[{tag_index}] must be a non-empty string"
                    ),
                )

        parameter_guess = hypothesis.get("parameter_guess")
        if not isinstance(parameter_guess, list):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.parameter_guess must be an array",
            )
        for guess_index, guess in enumerate(parameter_guess):
            if isinstance(guess, bool) or not isinstance(guess, (int, str)):
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"{field_name}.parameter_guess[{guess_index}] must be a string or integer"
                    ),
                )
            if isinstance(guess, str) and not guess.strip():
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"{field_name}.parameter_guess[{guess_index}] must not be blank"
                    ),
                )

        evidence_refs = hypothesis.get("evidence_refs")
        if not isinstance(evidence_refs, list) or not evidence_refs:
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.evidence_refs must be a non-empty array",
            )
        for ref_index, ref in enumerate(evidence_refs):
            if not _is_non_empty_string(ref):
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"{field_name}.evidence_refs[{ref_index}] must be a non-empty string"
                    ),
                )
            if ref not in allowed_refs:
                return ValidationResult(
                    is_valid=False,
                    error=f"{field_name}.evidence_refs contains unknown evidence ref '{ref}'",
                )

        supported = _validate_index_list(
            hypothesis.get("supported_rows"), f"{field_name}.supported_rows"
        )
        if not supported.is_valid:
            return supported
        excluded_rows = _validate_index_list(
            hypothesis.get("excluded_rows"), f"{field_name}.excluded_rows"
        )
        if not excluded_rows.is_valid:
            return excluded_rows

        matched = _validate_hypothesis_examples(
            hypothesis.get("matched_examples"), f"{field_name}.matched_examples"
        )
        if not matched.is_valid:
            return matched
        excluded = _validate_hypothesis_examples(
            hypothesis.get("excluded_examples"), f"{field_name}.excluded_examples"
        )
        if not excluded.is_valid:
            return excluded
        if not hypothesis["matched_examples"] and not hypothesis["excluded_examples"]:
            return ValidationResult(
                is_valid=False,
                error=(
                    f"{field_name} must include at least one concrete matched or excluded example"
                ),
            )
        if not _is_non_empty_string(hypothesis.get("transformation_description")):
            return ValidationResult(
                is_valid=False,
                error=(
                    f"{field_name}.transformation_description must be a non-empty string"
                ),
            )

    return ValidationResult(is_valid=True)


def _validate_observations_object(
    observations: Any,
    *,
    available_evidence_refs: set[str] | None,
) -> ValidationResult:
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

    pattern_claims = _validate_pattern_claims(
        observations.get("pattern_claims"),
        available_evidence_refs=available_evidence_refs,
    )
    if not pattern_claims.is_valid:
        return pattern_claims

    claim_ids = set((pattern_claims.parsed_json or {}).get("claim_ids", []))
    hypotheses = _validate_operation_hypotheses(
        observations.get("operation_hypotheses"),
        available_evidence_refs=available_evidence_refs,
        claim_ids=claim_ids,
    )
    if not hypotheses.is_valid:
        return hypotheses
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
        fit = candidate.get("fit")
        if not isinstance(fit, str) or not fit.strip():
            return ValidationResult(
                is_valid=False,
                error=f"candidates[{index}].fit must be a non-empty string",
            )
        observation_refs = _validate_ref_list(
            candidate.get("observation_refs"),
            f"candidates[{index}].observation_refs",
        )
        if not observation_refs.is_valid:
            return observation_refs
        candidate_refs = _validate_ref_list(
            candidate.get("candidate_refs"),
            f"candidates[{index}].candidate_refs",
            require_non_empty=True,
        )
        if not candidate_refs.is_valid:
            return candidate_refs
        matched = _validate_candidate_examples(
            candidate.get("matched_examples"),
            f"candidates[{index}].matched_examples",
            expected_fields=CANDIDATE_MATCHED_EXAMPLE_FIELDS,
            reason_field="why_it_matches",
        )
        if not matched.is_valid:
            return matched
        excluded = _validate_candidate_examples(
            candidate.get("excluded_examples"),
            f"candidates[{index}].excluded_examples",
            expected_fields=CANDIDATE_EXCLUDED_EXAMPLE_FIELDS,
            reason_field="why_it_fails",
        )
        if not excluded.is_valid:
            return excluded
        if not candidate["matched_examples"] and not candidate["excluded_examples"]:
            return ValidationResult(
                is_valid=False,
                error=(
                    f"candidates[{index}] must include at least one concrete matched or excluded example"
                ),
            )
        limitations = candidate.get("limitations")
        if not isinstance(limitations, str) or not limitations.strip():
            return ValidationResult(
                is_valid=False,
                error=f"candidates[{index}].limitations must be a non-empty string",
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


def _validate_candidate_attached_refs(
    candidates: list[dict[str, Any]],
    *,
    allowed_observation_refs: dict[tuple[str, str], set[str]] | None,
    allowed_candidate_refs: dict[tuple[str, str], set[str]] | None,
) -> ValidationResult:
    for index, candidate in enumerate(candidates):
        pair = (candidate["label"], candidate["expression"])
        observation_refs = _validate_ref_list(
            candidate["observation_refs"],
            f"candidates[{index}].observation_refs",
            allowed_refs=(allowed_observation_refs or {}).get(pair),
        )
        if not observation_refs.is_valid:
            return observation_refs
        candidate_refs = _validate_ref_list(
            candidate["candidate_refs"],
            f"candidates[{index}].candidate_refs",
            allowed_refs=(allowed_candidate_refs or {}).get(pair),
            require_non_empty=True,
        )
        if not candidate_refs.is_valid:
            return candidate_refs
    return ValidationResult(is_valid=True)


def validate_observation_response(
    text: str,
    *,
    available_evidence_refs: set[str] | None = None,
) -> ValidationResult:
    result = _parse_json_object(text)
    if not result.is_valid:
        return result
    data = result.parsed_json or {}
    if set(data.keys()) != {"observations"}:
        return ValidationResult(
            is_valid=False,
            error="Observation response must contain only 'observations'",
        )
    nested = _validate_observations_object(
        data["observations"],
        available_evidence_refs=available_evidence_refs,
    )
    if not nested.is_valid:
        return nested
    return ValidationResult(is_valid=True, parsed_json=data)


def validate_candidate_response(
    text: str,
    *,
    shown_candidates: list[tuple[str, str]] | None = None,
    allowed_observation_refs: dict[tuple[str, str], set[str]] | None = None,
    allowed_candidate_refs: dict[tuple[str, str], set[str]] | None = None,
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
    if allowed_observation_refs is not None or allowed_candidate_refs is not None:
        refs = _validate_candidate_attached_refs(
            data["candidates"],
            allowed_observation_refs=allowed_observation_refs,
            allowed_candidate_refs=allowed_candidate_refs,
        )
        if not refs.is_valid:
            return refs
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
