from __future__ import annotations

import json
from pathlib import Path

import pytest

from reasoners.bit_manipulation import calibration as calibration_module
from reasoners.bit_manipulation.calibration import run_bit_calibration
from reasoners.bit_manipulation.dto import build_bit_manipulation_proof_dto
from reasoners.bit_manipulation.solver import reasoning_bit_manipulation

from .fixtures import (
    REQUIRED_FIXTURE_IDS,
    assert_exactly_one_boxed_answer,
    load_required_fixture_payloads,
    problem_from_fixture_payload,
)
from .test_public_api import EXPECTED_TARGET_ANSWERS


ARTIFACT_ROOT = Path("artifacts")


def test_seven_fixture_calibration_reports_required_private_counts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    problems = _required_fixture_problems()

    report = run_bit_calibration(
        problems,
        mode="seven_fixture",
        baseline_answers=EXPECTED_TARGET_ANSWERS,
        proposed_thresholds={"MIN_APPLICABLE_BITS": 12},
        proposed_caps={"MAX_COMPOSITION_EVIDENCE_PER_STEP": 4},
        lock_in_requested=True,
    )

    assert report["dto_kind"] == "private"
    assert report["mode"] == "seven_fixture"
    assert report["config"]["problem_ids"] == list(REQUIRED_FIXTURE_IDS)
    assert report["total_requested"] == 7
    assert report["total_solved"] == 7
    assert report["total_skipped"] == 0
    assert report["total_failed"] == 0
    assert report["pass_fail"]["passed"] is True
    assert report["pass_fail"]["final_answers_preserved"] is True
    assert report["pass_fail"]["no_private_public_leakage"] is True
    assert report["lock_in"]["lock_in_allowed"] is False
    assert report["lock_in"]["reasons"] == ["lock_in_requires_accepted_full"]

    aggregate = report["aggregate_counts"]
    assert aggregate["operation_columns_evaluated"] > 0
    assert aggregate["step_1_pattern_records"] > 0
    assert aggregate["step_2_plus_pattern_records"] > 0
    assert aggregate["local_structural_records"] > 0
    assert aggregate["root_comparison_records"] == 7
    assert "composition_evidence_records" in aggregate
    assert set(report["cap_omissions"]) == {
        "pattern_slice_cap",
        "local_structural_cap",
        "composition_evidence_cap",
    }
    assert set(report["mismatch_counts"]) == {
        "pattern_bits",
        "root_rows",
        "comparison_bits",
    }
    assert report["rewrite_payload_size"]["min_bytes"] > 0
    _assert_required_examples(report)

    for record in report["records"]:
        fixture_id = record["problem_id"]
        assert record["dto_kind"] == "private"
        assert record["status"] == "solved"
        assert record["final_answer"] == EXPECTED_TARGET_ANSWERS[fixture_id]
        assert record["final_answer_changed"] is False
        assert record["disclosure_valid"] is True
        assert record["root_comparison_count"] == 1
        assert record["operation_columns_evaluated"] >= 1
        assert record["average_selected_records_per_column"] > 0

    assert not ARTIFACT_ROOT.exists()


def test_calibration_export_is_explicit_private_artifact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    problems = _required_fixture_problems()

    run_bit_calibration(
        problems,
        mode="seven_fixture",
        calibration_id="phase_12_test",
        baseline_answers=EXPECTED_TARGET_ANSWERS,
        export_report=True,
        export_root=ARTIFACT_ROOT,
    )

    report_path = ARTIFACT_ROOT / "calibration" / "phase_12_test" / "report.json"
    assert report_path.is_file()
    report = json.loads(report_path.read_text())
    assert report["dto_kind"] == "private"
    assert report["total_solved"] == 7
    assert not (ARTIFACT_ROOT / "public").exists()
    assert not (ARTIFACT_ROOT / "private").exists()


def test_accepted_sample_calibration_is_seed_deterministic() -> None:
    problems = _required_fixture_problems()

    first = run_bit_calibration(
        problems,
        mode="accepted_sample",
        sample_size=3,
        random_seed=12,
        baseline_answers=EXPECTED_TARGET_ANSWERS,
    )
    second = run_bit_calibration(
        problems,
        mode="accepted_sample",
        sample_size=3,
        random_seed=12,
        baseline_answers=EXPECTED_TARGET_ANSWERS,
    )

    assert first["config"]["problem_ids"] == second["config"]["problem_ids"]
    assert first["total_requested"] == 3
    assert first["total_solved"] == 3
    assert first["pass_fail"]["passed"] is True
    assert first["lock_in"]["lock_in_allowed"] is False


def test_accepted_sample_calibration_has_deterministic_default_seed() -> None:
    problems = _required_fixture_problems()

    first = run_bit_calibration(
        problems,
        mode="accepted_sample",
        sample_size=3,
        baseline_answers=EXPECTED_TARGET_ANSWERS,
    )
    second = run_bit_calibration(
        tuple(reversed(problems)),
        mode="accepted_sample",
        sample_size=3,
        baseline_answers=EXPECTED_TARGET_ANSWERS,
    )

    assert first["config"]["random_seed"] is None
    assert first["config"]["problem_ids"] == second["config"]["problem_ids"]


def test_accepted_full_calibration_requires_inventory_proof_before_lock_in() -> None:
    report = run_bit_calibration(
        _required_fixture_problems(),
        mode="accepted_full",
        baseline_answers=EXPECTED_TARGET_ANSWERS,
        proposed_thresholds={"MIN_APPLICABLE_ROWS": 3},
        lock_in_requested=True,
    )

    assert report["total_requested"] == 7
    assert report["pass_fail"]["passed"] is True
    assert report["lock_in"]["full_accepted_inventory_proven"] is False
    assert report["lock_in"]["full_accepted_run_completed"] is False
    assert report["lock_in"]["lock_in_allowed"] is False
    assert report["lock_in"]["threshold_changes"] == {"MIN_APPLICABLE_ROWS": 3}
    assert "full_accepted_inventory_not_proven" in report["lock_in"]["reasons"]


def test_accepted_full_caller_inventory_cannot_self_certify_partial_lock_in() -> None:
    report = run_bit_calibration(
        _required_fixture_problems(),
        mode="accepted_full",
        baseline_answers=EXPECTED_TARGET_ANSWERS,
        proposed_thresholds={"MIN_APPLICABLE_ROWS": 3},
        lock_in_requested=True,
        full_accepted_problem_ids=REQUIRED_FIXTURE_IDS,
    )

    assert report["total_requested"] == 7
    assert report["pass_fail"]["passed"] is True
    assert report["lock_in"]["full_accepted_inventory_proven"] is False
    assert report["lock_in"]["full_accepted_run_completed"] is False
    assert report["lock_in"]["lock_in_allowed"] is False
    assert report["lock_in"]["threshold_changes"] == {"MIN_APPLICABLE_ROWS": 3}
    assert "full_accepted_inventory_not_proven" in report["lock_in"]["reasons"]
    assert "caller_supplied_inventory_not_authoritative" in report["lock_in"]["reasons"]


def test_accepted_full_empty_canonical_inventory_cannot_lock_in(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    empty_inventory = tmp_path / "problems.jsonl"
    empty_inventory.write_text("")
    monkeypatch.setattr(
        calibration_module, "CANONICAL_ACCEPTED_PROBLEMS_JSONL", empty_inventory
    )

    report = run_bit_calibration(
        [],
        mode="accepted_full",
        proposed_thresholds={"MIN_APPLICABLE_ROWS": 3},
        lock_in_requested=True,
    )

    assert report["total_requested"] == 0
    assert report["pass_fail"]["passed"] is True
    assert report["lock_in"]["full_accepted_inventory_proven"] is False
    assert report["lock_in"]["full_accepted_run_completed"] is False
    assert report["lock_in"]["lock_in_allowed"] is False
    assert "full_accepted_inventory_not_proven" in report["lock_in"]["reasons"]


def test_threshold_proposals_preserve_public_answers_and_normal_artifact_policy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    problems = _required_fixture_problems()

    report = run_bit_calibration(
        problems,
        mode="seven_fixture",
        baseline_answers=EXPECTED_TARGET_ANSWERS,
        proposed_thresholds={"MIN_APPLICABLE_BITS": 8, "MIN_EXACT_ROWS": 1},
        proposed_caps={"MAX_PATTERN_SLICES_PER_FAMILY": 6},
    )

    assert report["pass_fail"]["final_answers_preserved"] is True
    for problem in problems:
        output = reasoning_bit_manipulation(problem)
        assert_exactly_one_boxed_answer(output, EXPECTED_TARGET_ANSWERS[problem.id])
    assert not ARTIFACT_ROOT.exists()


def test_calibration_rejects_incomplete_seven_fixture_set() -> None:
    with pytest.raises(ValueError, match="seven_fixture calibration requires exactly"):
        run_bit_calibration(_required_fixture_problems()[:-1], mode="seven_fixture")


def test_local_evidence_duplicate_and_single_bit_suppression_remain_deterministic() -> (
    None
):
    for problem in _required_fixture_problems():
        dto = build_bit_manipulation_proof_dto(problem)
        for step in dto.steps:
            for materialization in step.materializations:
                seen_slices: set[tuple[int, int]] = set()
                single_bit_density_records = 0
                for evidence in materialization.validation.local_structural_evidence:
                    slice_key = (
                        evidence.bit_slice.start_bit,
                        evidence.bit_slice.end_bit,
                    )
                    assert slice_key not in seen_slices
                    seen_slices.add(slice_key)
                    if (
                        evidence.family
                        in {
                            "stable_slice_value",
                            "one_support_region",
                            "zero_support_region",
                        }
                        and evidence.bit_slice.width == 1
                    ):
                        single_bit_density_records += 1
                assert single_bit_density_records == 0


def _required_fixture_problems() -> tuple[object, ...]:
    payloads = load_required_fixture_payloads()
    return tuple(
        problem_from_fixture_payload(payloads[fixture_id])
        for fixture_id in REQUIRED_FIXTURE_IDS
    )


def _assert_required_examples(report: dict[str, object]) -> None:
    examples = report["examples"]
    support_level_distribution = report["support_level_distribution"]
    assert examples["pattern_families"]
    assert examples["local_structural"]
    assert examples["root_comparison"]["root_required"]
    assert examples["composition_evidence"]
    assert examples["suppression_reasons"]
    example_keys = {
        family
        for section in examples.values()
        for family, family_examples in section.items()
        if family_examples
    }
    assert set(support_level_distribution) <= example_keys
    for section in examples.values():
        for family_examples in section.values():
            assert 1 <= len(family_examples) <= 3
