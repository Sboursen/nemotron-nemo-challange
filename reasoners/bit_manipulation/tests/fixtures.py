"""Behavior-test helpers for canonical bit-manipulation fixtures."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from reasoners.bit_manipulation.dto import build_bit_manipulation_proof_dto
from reasoners.bit_manipulation.rewrite_input import (
    BOXED_RE,
    build_bit_rewrite_input,
    validate_rendered_rewrite,
)
from reasoners.bit_manipulation.solver import reasoning_bit_manipulation
from reasoners.store_types import Example, Problem

EXPECTED_INVALID_EXCLUDED_FIXTURE_IDS = (
    "0df8306a",
    "101410e4",
    "177b7d80",
    "257e7158",
    "2841d283",
    "288c7eca",
    "4b8f6727",
    "5791e7c4",
    "5a6dd286",
    "6abc8047",
    "78616706",
    "82d937aa",
    "8631d7b6",
    "955e8713",
    "9b1761fb",
    "a84ac590",
    "ccf02dee",
    "cf5b4ab4",
    "d9ce7d0d",
    "e3590284",
    "e5bb9b26",
    "f507b7f1",
    "fee5976e",
)

EXPECTED_INVALID_EXCLUDED_FAMILY_BUCKETS = {
    "phase1_base": 4,
    "phase2_binary": 7,
    "phase3_ternary": 3,
    "phase4_nested_binary": 4,
    "phase5_residual": 5,
}

INVALID_EXCLUSION_REASON = "input_acceptance_gate"

OLD_REPORT_DEBUG_PUBLIC_TERMS = (
    "## Column plan",
    "## Target",
    "## Target evaluation",
    "## Steps",
    "Visible before:",
    "Visible pattern observations:",
    "Linked visible observations:",
    "Pattern bundle",
    "Evidence bundle:",
    "Validation:",
    "Root-output validation",
    "## Composition observations",
    "candidate_",
    "PE_",
    "PB_",
    "VE_",
    "CMP_",
    "IO_VPO_",
    "VPO_",
    "Target_Explaining_Bundle",
    "problem_id",
    "chosen_formula",
    "formula_dag",
    "canonical_key",
    "artifact_metadata",
    "validated_correct",
    "gold_answer",
    "prediction",
    "target OUT",
    "query OUT",
    "private",
    ".tmp/",
    "debug",
)

REQUIRED_FIXTURE_IDS = (
    "0031df9c",
    "00066667",
    "000b53cf",
    "01d894fb",
    "004ef7c7",
    "01e395d0",
    "0ec17d2e",
)

REPO_ROOT = Path(__file__).resolve().parents[3]
CANONICAL_PROBLEMS_JSONL = (
    REPO_ROOT / "investigations" / "bit_manipulation" / "problems.jsonl"
)


@dataclass(frozen=True)
class FixtureTargetSelectionReport:
    accepted_target_ids: tuple[str, ...]
    invalid_excluded_ids: tuple[str, ...]
    invalid_exclusion_reason: str = INVALID_EXCLUSION_REASON

    @property
    def accepted_render_target_count(self) -> int:
        return len(self.accepted_target_ids)

    @property
    def invalid_excluded_count(self) -> int:
        return len(self.invalid_excluded_ids)

    def as_public_report(self) -> dict[str, object]:
        return {
            "accepted_render_target_count": self.accepted_render_target_count,
            "invalid_excluded_count": self.invalid_excluded_count,
            "invalid_excluded_ids": self.invalid_excluded_ids,
            "invalid_exclusion_reason": self.invalid_exclusion_reason,
        }


@dataclass(frozen=True)
class FixtureSweepViolation:
    fixture_id: str
    invariant: str
    detail: str


@dataclass(frozen=True)
class FixtureSweepReport:
    target_selection: FixtureTargetSelectionReport
    rendered_ids: tuple[str, ...]
    none_output_ids: tuple[str, ...]
    boxed_mismatches: tuple[FixtureSweepViolation, ...]
    multibox_outputs: tuple[FixtureSweepViolation, ...]
    validation_errors: tuple[FixtureSweepViolation, ...]
    old_report_debug_outputs: tuple[FixtureSweepViolation, ...]

    @property
    def accepted_target_count(self) -> int:
        return self.target_selection.accepted_render_target_count

    @property
    def invalid_excluded_count(self) -> int:
        return self.target_selection.invalid_excluded_count

    @property
    def rendered_output_count(self) -> int:
        return len(self.rendered_ids)

    @property
    def none_output_count(self) -> int:
        return len(self.none_output_ids)

    @property
    def boxed_mismatch_count(self) -> int:
        return len(self.boxed_mismatches)

    @property
    def multibox_output_count(self) -> int:
        return len(self.multibox_outputs)

    @property
    def validation_error_count(self) -> int:
        return len(self.validation_errors)

    @property
    def old_report_debug_output_count(self) -> int:
        return len(self.old_report_debug_outputs)

    def metrics(self) -> dict[str, int]:
        return {
            "accepted_target_count": self.accepted_target_count,
            "invalid_excluded_count": self.invalid_excluded_count,
            "rendered_output_count": self.rendered_output_count,
            "none_output_count": self.none_output_count,
            "boxed_mismatch_count": self.boxed_mismatch_count,
            "multibox_output_count": self.multibox_output_count,
            "validation_error_count": self.validation_error_count,
            "old_report_debug_output_count": self.old_report_debug_output_count,
        }

    def violations(self) -> tuple[FixtureSweepViolation, ...]:
        return (
            *self.boxed_mismatches,
            *self.multibox_outputs,
            *self.validation_errors,
            *self.old_report_debug_outputs,
            *(
                FixtureSweepViolation(fixture_id, "none_output", "solver returned None")
                for fixture_id in self.none_output_ids
            ),
        )

    def failure_summary(self, limit: int = 20) -> str:
        lines = [f"metrics={self.metrics()}"]
        for violation in self.violations()[:limit]:
            lines.append(
                f"{violation.fixture_id}: {violation.invariant}: {violation.detail}"
            )
        remaining = len(self.violations()) - limit
        if remaining > 0:
            lines.append(f"... {remaining} more violations")
        return "\n".join(lines)


def load_required_fixture_payloads(
    ids: tuple[str, ...] = REQUIRED_FIXTURE_IDS,
) -> dict[str, dict[str, Any]]:
    payloads = load_canonical_fixture_payloads()

    missing = set(ids) - set(payloads)
    if missing:
        raise AssertionError(f"Missing required fixture ids: {sorted(missing)}")
    return {problem_id: payloads[problem_id] for problem_id in ids}


def load_canonical_fixture_payloads() -> dict[str, dict[str, Any]]:
    payloads: dict[str, dict[str, Any]] = {}
    with CANONICAL_PROBLEMS_JSONL.open() as handle:
        for line in handle:
            payload = json.loads(line)
            problem_id = payload.get("id")
            payloads[problem_id] = payload
    return payloads


def select_validated_correct_fixture_targets(
    payloads: dict[str, dict[str, Any]],
) -> FixtureTargetSelectionReport:
    accepted_target_ids: list[str] = []
    invalid_excluded_ids: list[str] = []
    expected_invalid_ids = set(EXPECTED_INVALID_EXCLUDED_FIXTURE_IDS)

    for fixture_id, payload in payloads.items():
        if payload.get("validated_correct") is True and payload.get("correct") is True:
            accepted_target_ids.append(fixture_id)
        elif fixture_id in expected_invalid_ids:
            invalid_excluded_ids.append(fixture_id)

    return FixtureTargetSelectionReport(
        accepted_target_ids=tuple(accepted_target_ids),
        invalid_excluded_ids=tuple(invalid_excluded_ids),
    )


def classify_invalid_excluded_fixtures(
    payloads: dict[str, dict[str, Any]],
) -> dict[str, dict[str, object]]:
    classifications: dict[str, dict[str, object]] = {}
    for fixture_id in EXPECTED_INVALID_EXCLUDED_FIXTURE_IDS:
        payload = payloads[fixture_id]
        classifications[fixture_id] = {
            "phase_label": payload.get("phase_label"),
            "validated_correct": payload.get("validated_correct"),
            "correct": payload.get("correct"),
            "exclusion_reason": INVALID_EXCLUSION_REASON,
        }
    return classifications


def sweep_validated_correct_accepted_public_outputs(
    payloads: dict[str, dict[str, Any]],
) -> FixtureSweepReport:
    target_selection = select_validated_correct_fixture_targets(payloads)
    rendered_ids: list[str] = []
    none_output_ids: list[str] = []
    boxed_mismatches: list[FixtureSweepViolation] = []
    multibox_outputs: list[FixtureSweepViolation] = []
    validation_errors: list[FixtureSweepViolation] = []
    old_report_debug_outputs: list[FixtureSweepViolation] = []

    for fixture_id in target_selection.accepted_target_ids:
        payload = payloads[fixture_id]
        expected_answer = str(payload.get("gold_answer", ""))
        problem = problem_from_fixture_payload(payload)
        output = reasoning_bit_manipulation(problem)

        if output is None:
            none_output_ids.append(fixture_id)
            continue

        rendered_ids.append(fixture_id)
        boxed_answers = BOXED_RE.findall(output)
        if len(boxed_answers) != 1:
            multibox_outputs.append(
                FixtureSweepViolation(
                    fixture_id,
                    "multibox_output",
                    f"found {len(boxed_answers)} boxed answers",
                )
            )
        elif boxed_answers[0] != expected_answer:
            boxed_mismatches.append(
                FixtureSweepViolation(
                    fixture_id,
                    "boxed_mismatch",
                    f"expected {expected_answer}, got {boxed_answers[0]}",
                )
            )

        lower_output = output.lower()
        forbidden_terms = tuple(
            term for term in OLD_REPORT_DEBUG_PUBLIC_TERMS if term.lower() in lower_output
        )
        if forbidden_terms:
            old_report_debug_outputs.append(
                FixtureSweepViolation(
                    fixture_id,
                    "old_report_debug_output",
                    f"forbidden terms: {forbidden_terms}",
                )
            )

        try:
            rewrite_input = build_bit_rewrite_input(
                build_bit_manipulation_proof_dto(problem)
            )
            errors = validate_rendered_rewrite(output, rewrite_input)
        except Exception as exc:  # noqa: BLE001 - test report must preserve fixture id.
            validation_errors.append(
                FixtureSweepViolation(fixture_id, "validation_error", repr(exc))
            )
        else:
            validation_errors.extend(
                FixtureSweepViolation(fixture_id, "validation_error", error)
                for error in errors
            )

    return FixtureSweepReport(
        target_selection=target_selection,
        rendered_ids=tuple(rendered_ids),
        none_output_ids=tuple(none_output_ids),
        boxed_mismatches=tuple(boxed_mismatches),
        multibox_outputs=tuple(multibox_outputs),
        validation_errors=tuple(validation_errors),
        old_report_debug_outputs=tuple(old_report_debug_outputs),
    )


def problem_from_fixture_payload(payload: dict[str, Any]) -> Problem:
    examples = [
        Example(
            input_value=str(example["input_value"]),
            output_value=str(example["output_value"]),
        )
        for example in payload["examples"]
    ]
    return Problem(
        id=str(payload["id"]),
        category="bit_manipulation",
        examples=examples,
        question=str(payload["target"]),
        answer=str(payload.get("gold_answer", "")),
    )


def assert_exactly_one_boxed_answer(output: str | None, expected_answer: str) -> None:
    assert output is not None
    assert re.findall(r"\\boxed\{([^{}]+)\}", output) == [expected_answer]
