"""Structural validation of phase-specific LLM responses."""

from __future__ import annotations

from collections import Counter
import json
import re
from dataclasses import dataclass
from typing import Any


REQUIRED_OBSERVATION_FIELDS = {
    "pattern_claims",
    "operation_hypotheses",
}
REQUIRED_CANDIDATE_FIELDS = {
    "candidate_id",
    "label",
    "expression",
    "summary",
    "observation_refs",
    "candidate_refs",
    "matched_examples",
    "excluded_examples",
    "exception_analysis",
    "implication_for_search",
}
PATTERN_CLAIM_FIELDS = {
    "claim_id",
    "evidence_refs",
    "summary",
    "matched_examples",
    "excluded_examples",
    "exception_analysis",
    "implication_for_search",
}
PATTERN_CLAIM_EXAMPLE_FIELDS = {
    "row_id",
    "source_value",
    "target_value",
    "observed_bits",
}
OPERATION_HYPOTHESIS_FIELDS = {
    "hypothesis_id",
    "name",
    "family_tags",
    "parameter_guess",
    "summary",
    "evidence_refs",
    "supported_rows",
    "excluded_rows",
    "matched_examples",
    "excluded_examples",
    "transformation_description",
    "exception_analysis",
    "implication_for_search",
}
HYPOTHESIS_EXAMPLE_FIELDS = {"row_id", "input", "output", "claim"}
CANDIDATE_MATCHED_EXAMPLE_FIELDS = {
    "row_id",
    "candidate_value",
    "target_value",
    "why_it_matches",
}
CANDIDATE_EXCLUDED_EXAMPLE_FIELDS = {
    "row_id",
    "candidate_value",
    "target_value",
    "why_it_fails",
}
DEDUCTION_FIELDS = {
    "summary",
    "matched_examples",
    "excluded_examples",
    "exception_analysis",
    "implication_for_search",
    "materialized_candidate_ids",
}

OPERATOR_FAMILY_TAGS = frozenset(
    {
        "shift_left",
        "shift_right",
        "rotate_left",
        "rotate_right",
        "bitwise_not",
        "xor",
        "and",
        "or",
        "majority",
    }
)
BEHAVIOR_FAMILY_TAGS = frozenset(
    {
        "partial_preservation",
        "residual_alignment",
        "high_bit_residual",
        "low_bit_transfer",
        "zero_fill",
        "wraparound",
        "slice_preservation",
        "localized_exception",
        "near_match_not_exact",
    }
)
ALLOWED_FAMILY_TAGS = OPERATOR_FAMILY_TAGS | BEHAVIOR_FAMILY_TAGS

STEP_ID_PATTERN = re.compile(r"^Step_\d+$")
CANDIDATE_ID_PATTERN = re.compile(r"^Step_\d+_Cand_\d+$")
CLAIM_ID_PATTERN = re.compile(r"^C\d+$")
HYPOTHESIS_ID_PATTERN = re.compile(r"^H\d+$")
PATTERN_REF_PATTERN = re.compile(r"^P\d+$")
RELATION_REF_PATTERN = re.compile(r"^R\d+$")
CANDIDATE_PATTERN_REF_PATTERN = re.compile(r"^CP\d+$")
CANDIDATE_RELATION_REF_PATTERN = re.compile(r"^CR\d+$")
STEP_ID_IN_TEXT_PATTERN = re.compile(r"\bStep_\d+\b")
CANDIDATE_ID_IN_TEXT_PATTERN = re.compile(r"\bStep_\d+_Cand_\d+\b")
CLAIM_ID_IN_TEXT_PATTERN = re.compile(r"\bC\d+\b")
HYPOTHESIS_ID_IN_TEXT_PATTERN = re.compile(r"\bH\d+\b")
PATTERN_REF_IN_TEXT_PATTERN = re.compile(r"\bP\d+\b")
RELATION_REF_IN_TEXT_PATTERN = re.compile(r"\bR\d+\b")
CANDIDATE_PATTERN_REF_IN_TEXT_PATTERN = re.compile(r"\bCP\d+\b")
CANDIDATE_RELATION_REF_IN_TEXT_PATTERN = re.compile(r"\bCR\d+\b")
VISIBLE_COLUMN_ID_IN_TEXT_PATTERN = re.compile(r"\bCol_\d+\b")
DIFF_COLUMN_ID_IN_TEXT_PATTERN = re.compile(r"\bDiff_Col_\d+_X_OUT\b")
ROW_ID_IN_TEXT_PATTERN = re.compile(r"\bRow_(?:\d+|target)\b")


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


def _validate_row_id(row_id: Any) -> bool:
    if not isinstance(row_id, str):
        return False
    return bool(re.match(r"^Row_(\d+|target)$", row_id))


def _matches(pattern: re.Pattern[str], value: Any) -> bool:
    return isinstance(value, str) and bool(pattern.match(value))


def _collect_ids_from_text(text: str) -> set[str]:
    ids: set[str] = set()
    for pattern in (
        STEP_ID_IN_TEXT_PATTERN,
        CANDIDATE_ID_IN_TEXT_PATTERN,
        CLAIM_ID_IN_TEXT_PATTERN,
        HYPOTHESIS_ID_IN_TEXT_PATTERN,
        PATTERN_REF_IN_TEXT_PATTERN,
        RELATION_REF_IN_TEXT_PATTERN,
        CANDIDATE_PATTERN_REF_IN_TEXT_PATTERN,
        CANDIDATE_RELATION_REF_IN_TEXT_PATTERN,
        VISIBLE_COLUMN_ID_IN_TEXT_PATTERN,
        DIFF_COLUMN_ID_IN_TEXT_PATTERN,
        ROW_ID_IN_TEXT_PATTERN,
    ):
        ids.update(pattern.findall(text))
    return ids


def _find_missing_terms(text: str, required_terms: list[str]) -> list[str]:
    return [term for term in required_terms if term not in text]


def _find_out_of_order_terms(text: str, ordered_terms: list[str]) -> list[str]:
    out_of_order: list[str] = []
    last_index = -1
    for term in ordered_terms:
        index = text.find(term)
        if index == -1:
            continue
        if index < last_index:
            out_of_order.append(term)
            continue
        last_index = index
    return out_of_order


def _validate_row_id_list(value: Any, field_name: str) -> ValidationResult:
    if not isinstance(value, list):
        return ValidationResult(
            is_valid=False,
            error=f"{field_name} must be an array",
        )
    for index, item in enumerate(value):
        if not _validate_row_id(item):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}[{index}] must be a valid row ID (e.g. 'Row_0' or 'Row_target')",
            )
    return ValidationResult(is_valid=True)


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
        row_id = example.get("row_id")
        if not _validate_row_id(row_id):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}[{index}].row_id must be a valid row ID",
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
        row_id = example.get("row_id")
        if not _validate_row_id(row_id):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}[{index}].row_id must be a valid row ID",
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
        row_id = example.get("row_id")
        if not _validate_row_id(row_id):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}[{index}].row_id must be a valid row ID",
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
        if not _matches(CLAIM_ID_PATTERN, claim_id):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.claim_id must match 'C<number>'",
            )
        if claim_id in claim_ids:
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.claim_id must be unique",
            )
        claim_ids.add(claim_id)

        evidence_refs = claim.get("evidence_refs")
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
            if (
                available_evidence_refs is not None
                and ref not in available_evidence_refs
            ):
                return ValidationResult(
                    is_valid=False,
                    error=f"{field_name}.evidence_refs contains unknown evidence ref '{ref}'",
                )
            if not (PATTERN_REF_PATTERN.match(ref) or RELATION_REF_PATTERN.match(ref)):
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"{field_name}.evidence_refs[{ref_index}] must match 'P<number>' or 'R<number>'"
                    ),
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
        if not _is_non_empty_string(claim.get("summary")):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.summary must be a non-empty string",
            )
        if not _is_non_empty_string(claim.get("exception_analysis")):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.exception_analysis must be a non-empty string",
            )
        if not _is_non_empty_string(claim.get("implication_for_search")):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.implication_for_search must be a non-empty string",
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
        if not _matches(HYPOTHESIS_ID_PATTERN, hypothesis_id):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.hypothesis_id must match 'H<number>'",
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
            if tag != tag.strip() or tag not in ALLOWED_FAMILY_TAGS:
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"{field_name}.family_tags[{tag_index}] must use the documented family_tags vocabulary: {sorted(ALLOWED_FAMILY_TAGS)}"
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
            if not (
                PATTERN_REF_PATTERN.match(ref)
                or RELATION_REF_PATTERN.match(ref)
                or CLAIM_ID_PATTERN.match(ref)
            ):
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"{field_name}.evidence_refs[{ref_index}] must match 'P<number>', 'R<number>', or 'C<number>'"
                    ),
                )

        supported = _validate_row_id_list(
            hypothesis.get("supported_rows"), f"{field_name}.supported_rows"
        )
        if not supported.is_valid:
            return supported
        excluded_rows = _validate_row_id_list(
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
        if not _is_non_empty_string(hypothesis.get("summary")):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.summary must be a non-empty string",
            )
        if not _is_non_empty_string(hypothesis.get("transformation_description")):
            return ValidationResult(
                is_valid=False,
                error=(
                    f"{field_name}.transformation_description must be a non-empty string"
                ),
            )
        if not _is_non_empty_string(hypothesis.get("exception_analysis")):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.exception_analysis must be a non-empty string",
            )
        if not _is_non_empty_string(hypothesis.get("implication_for_search")):
            return ValidationResult(
                is_valid=False,
                error=f"{field_name}.implication_for_search must be a non-empty string",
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

        candidate_id = candidate.get("candidate_id")
        if not _matches(CANDIDATE_ID_PATTERN, candidate_id):
            return ValidationResult(
                is_valid=False,
                error=(
                    f"candidates[{index}].candidate_id must match "
                    "'Step_<number>_Cand_<number>'"
                ),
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
        summary = candidate.get("summary")
        if not isinstance(summary, str) or not summary.strip():
            return ValidationResult(
                is_valid=False,
                error=f"candidates[{index}].summary must be a non-empty string",
            )
        observation_refs = _validate_ref_list(
            candidate.get("observation_refs"),
            f"candidates[{index}].observation_refs",
        )
        if not observation_refs.is_valid:
            return observation_refs
        for ref_index, ref in enumerate(candidate.get("observation_refs", [])):
            if not (
                PATTERN_REF_PATTERN.match(ref)
                or RELATION_REF_PATTERN.match(ref)
                or CLAIM_ID_PATTERN.match(ref)
                or HYPOTHESIS_ID_PATTERN.match(ref)
            ):
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"candidates[{index}].observation_refs[{ref_index}] must match "
                        "'P<number>', 'R<number>', 'C<number>', or 'H<number>'"
                    ),
                )
        candidate_refs = _validate_ref_list(
            candidate.get("candidate_refs"),
            f"candidates[{index}].candidate_refs",
            require_non_empty=True,
        )
        if not candidate_refs.is_valid:
            return candidate_refs
        for ref_index, ref in enumerate(candidate.get("candidate_refs", [])):
            if not (
                CANDIDATE_PATTERN_REF_PATTERN.match(ref)
                or CANDIDATE_RELATION_REF_PATTERN.match(ref)
            ):
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"candidates[{index}].candidate_refs[{ref_index}] must match "
                        "'CP<number>' or 'CR<number>'"
                    ),
                )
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
        exception_analysis = candidate.get("exception_analysis")
        if not isinstance(exception_analysis, str) or not exception_analysis.strip():
            return ValidationResult(
                is_valid=False,
                error=f"candidates[{index}].exception_analysis must be a non-empty string",
            )
        implication_for_search = candidate.get("implication_for_search")
        if (
            not isinstance(implication_for_search, str)
            or not implication_for_search.strip()
        ):
            return ValidationResult(
                is_valid=False,
                error=f"candidates[{index}].implication_for_search must be a non-empty string",
            )
    return ValidationResult(is_valid=True)


def _validate_candidate_identities(
    candidates: list[dict[str, Any]],
    shown_candidates: list[tuple[str, str, str]],
) -> ValidationResult:
    actual_triples = [
        (candidate["candidate_id"], candidate["label"], candidate["expression"])
        for candidate in candidates
    ]
    actual_triple_counts = Counter(actual_triples)
    if any(count > 1 for count in actual_triple_counts.values()):
        return ValidationResult(
            is_valid=False,
            error=(
                "candidates must not contain duplicate identical "
                "(candidate_id, label, expression) triples"
            ),
        )

    actual_candidate_ids = [candidate["candidate_id"] for candidate in candidates]
    if len(actual_candidate_ids) != len(set(actual_candidate_ids)):
        return ValidationResult(
            is_valid=False,
            error="candidates must not contain duplicate candidate_id values",
        )

    actual_expression_counts = Counter(
        candidate["expression"] for candidate in candidates
    )
    if any(count > 1 for count in actual_expression_counts.values()):
        return ValidationResult(
            is_valid=False,
            error="candidates must not contain duplicate expressions",
        )

    shown_triple_counts = Counter(shown_candidates)
    if any(count > 1 for count in shown_triple_counts.values()):
        return ValidationResult(
            is_valid=False,
            error=(
                "shown candidates must not contain duplicate identical "
                "(candidate_id, label, expression) triples"
            ),
        )

    shown_expression_counts = Counter(
        expression for _, _, expression in shown_candidates
    )
    if any(count > 1 for count in shown_expression_counts.values()):
        return ValidationResult(
            is_valid=False,
            error="shown candidates must not contain duplicate expressions",
        )

    if actual_triples != shown_candidates:
        return ValidationResult(
            is_valid=False,
            error=(
                "candidates must preserve the exact shown "
                "(candidate_id, label, expression) sequence"
            ),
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
    shown_candidates: list[tuple[str, str, str]] | None = None,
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
    eligible_candidate_ids: list[str] | None = None,
    shown_candidate_ids: list[str] | None = None,
) -> ValidationResult:
    result = _parse_json_object(text)
    if not result.is_valid:
        return result
    data = result.parsed_json or {}
    if set(data.keys()) != DEDUCTION_FIELDS:
        return ValidationResult(
            is_valid=False,
            error=f"Deduction response must contain exactly {sorted(DEDUCTION_FIELDS)}",
        )
    for key in ("summary", "exception_analysis", "implication_for_search"):
        if not _is_non_empty_string(data.get(key)):
            return ValidationResult(
                is_valid=False, error=f"{key} must be a non-empty string"
            )

    matched = _validate_candidate_examples(
        data.get("matched_examples"),
        "matched_examples",
        expected_fields=CANDIDATE_MATCHED_EXAMPLE_FIELDS,
        reason_field="why_it_matches",
    )
    if not matched.is_valid:
        return matched

    excluded = _validate_candidate_examples(
        data.get("excluded_examples"),
        "excluded_examples",
        expected_fields=CANDIDATE_EXCLUDED_EXAMPLE_FIELDS,
        reason_field="why_it_fails",
    )
    if not excluded.is_valid:
        return excluded

    materialized = data.get("materialized_candidate_ids")
    if not isinstance(materialized, list):
        return ValidationResult(
            is_valid=False,
            error="materialized_candidate_ids must be an array of strings",
        )
    for index, cid in enumerate(materialized):
        if not _matches(CANDIDATE_ID_PATTERN, cid):
            return ValidationResult(
                is_valid=False,
                error=(
                    f"materialized_candidate_ids[{index}] must match "
                    "'Step_<number>_Cand_<number>'"
                ),
            )
        if shown_candidate_ids is not None and cid not in shown_candidate_ids:
            return ValidationResult(
                is_valid=False,
                error=f"materialized_candidate_ids contains unknown candidate id '{cid}'",
            )
    if len(materialized) != len(set(materialized)):
        return ValidationResult(
            is_valid=False,
            error="materialized_candidate_ids must not contain duplicates",
        )

    if eligible_candidate_ids is not None:
        if materialized != eligible_candidate_ids:
            mismatch_index = next(
                (
                    index
                    for index, (expected, returned) in enumerate(
                        zip(eligible_candidate_ids, materialized)
                    )
                    if expected != returned
                ),
                min(len(eligible_candidate_ids), len(materialized)),
            )
            expected = (
                eligible_candidate_ids[mismatch_index]
                if mismatch_index < len(eligible_candidate_ids)
                else "<end>"
            )
            returned = (
                materialized[mismatch_index]
                if mismatch_index < len(materialized)
                else "<end>"
            )
            return ValidationResult(
                is_valid=False,
                error=(
                    "Deduction response materialized_candidate_ids must preserve the exact eligible_candidate_ids order. "
                    f"First mismatch at position {mismatch_index}: expected {expected!r} but got {returned!r}. "
                    f"Expected ordered sequence: {eligible_candidate_ids}. "
                    f"Returned ordered sequence: {materialized}."
                ),
            )

    return ValidationResult(is_valid=True, parsed_json=data)


def validate_rewrite_response(
    text: str,
    *,
    expected_step_ids: list[str],
    allowed_text_ids: set[str],
    expected_final_answer: str,
    expected_rewrite_contract: dict[str, Any] | None = None,
) -> ValidationResult:
    parsed = _parse_json_object(text)
    if not parsed.is_valid:
        return parsed

    data = parsed.parsed_json or {}
    required_fields = {"target_problem", "steps", "formula_assembly", "final_answer"}
    if set(data.keys()) != required_fields:
        return ValidationResult(
            is_valid=False,
            error=f"Rewrite response must contain exactly {sorted(required_fields)}",
        )

    for field_name in ("target_problem", "formula_assembly", "final_answer"):
        if not _is_non_empty_string(data.get(field_name)):
            return ValidationResult(
                is_valid=False,
                error=f"Rewrite response field '{field_name}' must be a non-empty string",
            )

    if data["final_answer"] != expected_final_answer:
        return ValidationResult(
            is_valid=False,
            error="Rewrite response final_answer must preserve the exact boxed answer",
        )

    steps = data.get("steps")
    if not isinstance(steps, list):
        return ValidationResult(
            is_valid=False,
            error="Rewrite response steps must be an array",
        )

    returned_step_ids: list[str] = []
    for index, step in enumerate(steps):
        if not isinstance(step, dict):
            return ValidationResult(
                is_valid=False,
                error=f"steps[{index}] must be an object",
            )
        expected_step_fields = {
            "step_id",
            "observations",
            "candidate_evaluation",
            "materialization_decision",
        }
        if set(step.keys()) != expected_step_fields:
            return ValidationResult(
                is_valid=False,
                error=(
                    f"steps[{index}] must contain exactly {sorted(expected_step_fields)}"
                ),
            )
        step_id = step.get("step_id")
        if not _matches(STEP_ID_PATTERN, step_id):
            return ValidationResult(
                is_valid=False,
                error=f"steps[{index}].step_id must match 'Step_<number>'",
            )
        returned_step_ids.append(step_id)
        for field_name in (
            "observations",
            "candidate_evaluation",
            "materialization_decision",
        ):
            if not _is_non_empty_string(step.get(field_name)):
                return ValidationResult(
                    is_valid=False,
                    error=f"steps[{index}].{field_name} must be a non-empty string",
                )

    if returned_step_ids != expected_step_ids:
        return ValidationResult(
            is_valid=False,
            error="Rewrite response must preserve exact step coverage and order",
        )

    text_fields = [
        data["target_problem"],
        data["formula_assembly"],
        data["final_answer"],
    ]
    text_fields.extend(
        value
        for step in steps
        for value in (
            step["step_id"],
            step["observations"],
            step["candidate_evaluation"],
            step["materialization_decision"],
        )
    )
    found_ids = set().union(*(_collect_ids_from_text(value) for value in text_fields))
    unknown_ids = sorted(found_ids - allowed_text_ids)
    if unknown_ids:
        return ValidationResult(
            is_valid=False,
            error=f"Rewrite response introduces unknown ids: {unknown_ids}",
        )

    if expected_rewrite_contract is not None:
        step_requirements = expected_rewrite_contract.get("step_requirements")
        if not isinstance(step_requirements, list):
            return ValidationResult(
                is_valid=False,
                error="Rewrite validation contract must provide step_requirements as an array",
            )

        steps_by_id = {
            step["step_id"]: step
            for step in steps
            if isinstance(step, dict) and isinstance(step.get("step_id"), str)
        }
        for requirement in step_requirements:
            if not isinstance(requirement, dict):
                return ValidationResult(
                    is_valid=False,
                    error="Rewrite validation contract step requirements must be objects",
                )

            step_id = requirement.get("step_id")
            if not isinstance(step_id, str) or step_id not in steps_by_id:
                return ValidationResult(
                    is_valid=False,
                    error=f"Rewrite validation contract references unknown step_id {step_id!r}",
                )

            step_payload = steps_by_id[step_id]
            candidate_evaluation = step_payload["candidate_evaluation"]
            materialization_decision = step_payload["materialization_decision"]

            candidate_ids = requirement.get("candidate_ids")
            if not isinstance(candidate_ids, list) or not all(
                isinstance(candidate_id, str) for candidate_id in candidate_ids
            ):
                return ValidationResult(
                    is_valid=False,
                    error=(
                        "Rewrite validation contract must provide candidate_ids as a string array"
                    ),
                )
            missing_candidate_ids = _find_missing_terms(
                candidate_evaluation, candidate_ids
            )
            if missing_candidate_ids:
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"Rewrite response for {step_id} must preserve every grounded candidate id in candidate_evaluation. "
                        f"Missing: {missing_candidate_ids}"
                    ),
                )

            candidate_expressions = requirement.get("candidate_expressions")
            if not isinstance(candidate_expressions, list) or not all(
                isinstance(expression, str) for expression in candidate_expressions
            ):
                return ValidationResult(
                    is_valid=False,
                    error=(
                        "Rewrite validation contract must provide candidate_expressions as a string array"
                    ),
                )
            missing_candidate_expressions = _find_missing_terms(
                candidate_evaluation, candidate_expressions
            )
            if missing_candidate_expressions:
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"Rewrite response for {step_id} must preserve every grounded candidate expression in candidate_evaluation. "
                        f"Missing: {missing_candidate_expressions}"
                    ),
                )

            out_of_order_expressions = _find_out_of_order_terms(
                candidate_evaluation, candidate_expressions
            )
            if out_of_order_expressions:
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"Rewrite response for {step_id} must preserve grounded candidate expression order in candidate_evaluation. "
                        f"Out of order: {out_of_order_expressions}"
                    ),
                )

            materialized_candidate_ids = requirement.get("materialized_candidate_ids")
            if not isinstance(materialized_candidate_ids, list) or not all(
                isinstance(candidate_id, str)
                for candidate_id in materialized_candidate_ids
            ):
                return ValidationResult(
                    is_valid=False,
                    error=(
                        "Rewrite validation contract must provide materialized_candidate_ids as a string array"
                    ),
                )
            missing_materialized_candidate_ids = _find_missing_terms(
                materialization_decision, materialized_candidate_ids
            )
            if missing_materialized_candidate_ids:
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"Rewrite response for {step_id} must preserve every grounded materialized candidate id in materialization_decision. "
                        f"Missing: {missing_materialized_candidate_ids}"
                    ),
                )

            materialized_column_ids = requirement.get("materialized_column_ids")
            if not isinstance(materialized_column_ids, list) or not all(
                isinstance(column_id, str) for column_id in materialized_column_ids
            ):
                return ValidationResult(
                    is_valid=False,
                    error=(
                        "Rewrite validation contract must provide materialized_column_ids as a string array"
                    ),
                )
            missing_materialized_column_ids = _find_missing_terms(
                materialization_decision, materialized_column_ids
            )
            if missing_materialized_column_ids:
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"Rewrite response for {step_id} must preserve every grounded materialized column id in materialization_decision. "
                        f"Missing: {missing_materialized_column_ids}"
                    ),
                )

            out_of_order_column_ids = _find_out_of_order_terms(
                materialization_decision, materialized_column_ids
            )
            if out_of_order_column_ids:
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"Rewrite response for {step_id} must preserve grounded materialized column order in materialization_decision. "
                        f"Out of order: {out_of_order_column_ids}"
                    ),
                )

            negative_row_ids = requirement.get("negative_row_ids")
            if not isinstance(negative_row_ids, list) or not all(
                isinstance(row_id, str) for row_id in negative_row_ids
            ):
                return ValidationResult(
                    is_valid=False,
                    error=(
                        "Rewrite validation contract must provide negative_row_ids as a string array"
                    ),
                )
            if negative_row_ids and not any(
                row_id in candidate_evaluation for row_id in negative_row_ids
            ):
                return ValidationResult(
                    is_valid=False,
                    error=(
                        f"Rewrite response for {step_id} must preserve grounded negative evidence for non-materialized candidates. "
                        f"Expected at least one of {negative_row_ids} in candidate_evaluation."
                    ),
                )

        formula_assembly_column_ids = expected_rewrite_contract.get(
            "formula_assembly_column_ids"
        )
        if not isinstance(formula_assembly_column_ids, list) or not all(
            isinstance(column_id, str) for column_id in formula_assembly_column_ids
        ):
            return ValidationResult(
                is_valid=False,
                error=(
                    "Rewrite validation contract must provide formula_assembly_column_ids as a string array"
                ),
            )
        missing_formula_columns = _find_missing_terms(
            data["formula_assembly"], formula_assembly_column_ids
        )
        if missing_formula_columns:
            return ValidationResult(
                is_valid=False,
                error=(
                    "Rewrite response formula_assembly must preserve every grounded materialized column id. "
                    f"Missing: {missing_formula_columns}"
                ),
            )

    return ValidationResult(is_valid=True, parsed_json=data)
