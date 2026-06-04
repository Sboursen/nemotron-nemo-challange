from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

import pytest

from reasoners.bit_manipulation import reasoning_bit_manipulation
from reasoners.bit_manipulation import debug_export as debug_export_module
from reasoners.bit_manipulation.debug_export import export_bit_debug_artifacts

from .fixtures import (
    REQUIRED_FIXTURE_IDS,
    assert_exactly_one_boxed_answer,
    load_required_fixture_payloads,
    problem_from_fixture_payload,
)
from .test_public_api import EXPECTED_TARGET_ANSWERS


ARTIFACT_ROOT = Path("artifacts")
PUBLIC_STEP_FILES = {
    "step_dto.json",
    "visible_trace_before.json",
    "materializations.json",
    "pattern_evidence.json",
    "visible_pattern_observations.json",
    "calculations.json",
    "validation.json",
    "visible_trace_delta.json",
}
PHASE_13_STEP_FILES = {
    "operation_introductions.json",
    "operation_pattern_validation_target.json",
    "operation_pattern_validation.json",
}
PHASE_13_ROOT_STEP_FILES = {
    "root_output_validation_target.json",
    "root_output_validation.json",
    "target_formula_replay.json",
}
PHASE_13_PUBLIC_OBSERVATION_PROOF_FILES = {
    "pattern_evidence.json",
    "visible_pattern_observations.json",
}
FORBIDDEN_PHASE_13_PUBLIC_AGGREGATE_KEYS = {
    "coverage",
    "branch_coverage",
    "coverage_ratio",
    "applicable_bit_count",
    "matched_bit_count",
    "mismatched_bit_count",
    "mismatch_count",
    "score",
    "threshold",
    "ranking",
    "rejected_alternatives",
    "support_level",
}
FORBIDDEN_0EC17D2E_PUBLIC_BRANCH_COUNTS = {27, 29, 56, "27", "29", "56"}


def test_normal_public_api_still_writes_no_artifacts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    payload = load_required_fixture_payloads()[REQUIRED_FIXTURE_IDS[0]]

    assert_exactly_one_boxed_answer(
        reasoning_bit_manipulation(problem_from_fixture_payload(payload)),
        EXPECTED_TARGET_ANSWERS[REQUIRED_FIXTURE_IDS[0]],
    )

    assert not ARTIFACT_ROOT.exists()


def test_debug_export_writes_public_and_private_separated_artifacts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    fixture_id = REQUIRED_FIXTURE_IDS[0]
    payload = load_required_fixture_payloads()[fixture_id]

    status = export_bit_debug_artifacts(
        problem_from_fixture_payload(payload), export_root=ARTIFACT_ROOT
    )

    assert status["status"] == "solved"
    assert (
        status["boxed_final_answer"]
        == f"\\boxed{{{EXPECTED_TARGET_ANSWERS[fixture_id]}}}"
    )
    public_dir = ARTIFACT_ROOT / "public" / fixture_id
    private_dir = ARTIFACT_ROOT / "private" / fixture_id
    assert public_dir.is_dir()
    assert private_dir.is_dir()
    assert (ARTIFACT_ROOT / "status" / f"{fixture_id}.json").is_file()

    proof = _read_json(public_dir / "bit_proof_dto.json")
    rewrite = _read_json(public_dir / "rewrite_input.json")
    render_status = _read_json(public_dir / "render_status.json")
    rendered = (public_dir / "rendered_cot.md").read_text()

    assert proof["dto_kind"] == "public"
    assert proof["problem_id"] == fixture_id
    assert proof["final_answer"] == EXPECTED_TARGET_ANSWERS[fixture_id]
    assert rewrite["dto_kind"] == "public"
    assert "problem_id" not in rewrite
    assert render_status["dto_kind"] == "public"
    assert render_status["valid"] is True
    assert rendered.count("\\boxed{") == 1
    assert not _contains_private_dto(proof)
    assert not _contains_private_dto(rewrite)

    private_debug = _read_json(private_dir / "solver_debug.json")
    assert private_debug["dto_kind"] == "private"
    assert private_debug["problem_id"] == fixture_id


def test_public_step_exports_are_derived_views_with_expected_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    fixture_id = "00066667"
    payload = load_required_fixture_payloads()[fixture_id]

    export_bit_debug_artifacts(
        problem_from_fixture_payload(payload), export_root=ARTIFACT_ROOT
    )

    public_dir = ARTIFACT_ROOT / "public" / fixture_id
    proof = _read_json(public_dir / "bit_proof_dto.json")
    for step in proof["steps"]:
        step_dir = public_dir / "steps" / step["step_id"]
        expected = _expected_step_files(step, proof["root_column_id"])
        if step["candidate_frontier_validation"] is not None:
            expected.add("frontier_composition_evidence.json")
        assert {path.name for path in step_dir.iterdir()} == expected

        step_dto = _read_json(step_dir / "step_dto.json")
        materializations = _read_json(step_dir / "materializations.json")
        visible_before = _read_json(step_dir / "visible_trace_before.json")
        validation = _read_json(step_dir / "validation.json")

        assert step_dto == step
        assert materializations == step["materializations"]
        assert (
            visible_before["visible_columns_before"] == step["visible_columns_before"]
        )
        assert visible_before["column_justification_card_refs"] == [
            materialization["column_id"]
            for prior_step in proof["steps"]
            if prior_step["step_id"] < step["step_id"]
            for materialization in prior_step["materializations"]
        ]
        assert visible_before["column_justification_cards"] == [
            materialization["visible_trace_delta"]["column_justification_card"]
            for prior_step in proof["steps"]
            if prior_step["step_id"] < step["step_id"]
            for materialization in prior_step["materializations"]
        ]
        assert validation["validation"] == [
            materialization["validation"]
            for materialization in step["materializations"]
        ]


def test_0ec17d2e_step_4_exports_phase_13_separated_artifacts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    fixture_id = "0ec17d2e"
    payload = load_required_fixture_payloads()[fixture_id]

    export_bit_debug_artifacts(
        problem_from_fixture_payload(payload), export_root=ARTIFACT_ROOT
    )

    public_dir = ARTIFACT_ROOT / "public" / fixture_id
    step_dir = public_dir / "steps" / "Step_4"
    proof = _read_json(public_dir / "bit_proof_dto.json")
    step_4 = next(step for step in proof["steps"] if step["step_id"] == "Step_4")
    root_materialization = next(
        materialization
        for materialization in step_4["materializations"]
        if materialization["column_id"] == proof["root_column_id"]
    )

    assert PHASE_13_STEP_FILES | PHASE_13_ROOT_STEP_FILES <= {
        path.name for path in step_dir.iterdir()
    }

    observations = _read_json(step_dir / "visible_pattern_observations.json")
    introductions = _read_json(step_dir / "operation_introductions.json")
    operation_target = _read_json(step_dir / "operation_pattern_validation_target.json")
    operation_validation = _read_json(step_dir / "operation_pattern_validation.json")
    root_target = _read_json(step_dir / "root_output_validation_target.json")
    root_validation = _read_json(step_dir / "root_output_validation.json")
    replay = _read_json(step_dir / "target_formula_replay.json")
    visible_delta = _read_json(step_dir / "visible_trace_delta.json")

    assert observations["visible_pattern_observations"] == [
        {
            "candidate_id": materialization["candidate_id"],
            "column_id": materialization["column_id"],
            "visible_pattern_observations": materialization["hypothesis"][
                "visible_pattern_observations"
            ],
        }
        for materialization in step_4["materializations"]
    ]
    assert introductions["operation_introductions"] == [
        {
            "candidate_id": materialization["candidate_id"],
            "column_id": materialization["column_id"],
            "operation_introduction": materialization["operation_introduction"],
        }
        for materialization in step_4["materializations"]
        if materialization["operation_introduction"] is not None
    ]
    assert operation_target["operation_pattern_validation_targets"] == [
        {
            "candidate_id": materialization["candidate_id"],
            "column_id": materialization["column_id"],
            "operation_pattern_validation_target": materialization["validation"][
                "operation_pattern_validation"
            ]["target"],
        }
        for materialization in step_4["materializations"]
        if materialization["validation"]["operation_pattern_validation"] is not None
    ]
    assert operation_validation["operation_pattern_validation"] == [
        {
            "candidate_id": materialization["candidate_id"],
            "column_id": materialization["column_id"],
            "operation_pattern_validation": materialization["validation"][
                "operation_pattern_validation"
            ],
        }
        for materialization in step_4["materializations"]
        if materialization["validation"]["operation_pattern_validation"] is not None
    ]
    assert root_target["root_output_validation_targets"] == [
        {
            "candidate_id": root_materialization["candidate_id"],
            "column_id": root_materialization["column_id"],
            "root_output_validation_target": root_materialization["validation"][
                "root_output_validation_target"
            ],
        }
    ]
    assert root_validation["root_output_validation"] == [
        {
            "candidate_id": root_materialization["candidate_id"],
            "column_id": root_materialization["column_id"],
            "root_output_validation": root_materialization["validation"][
                "root_output_validation"
            ],
        }
    ]
    assert replay["target_formula_replay"] == proof["target_formula_replay"]
    assert replay["target_formula_replay"]["final_column_id"] == proof["root_column_id"]
    assert not (public_dir / "steps" / "Step_5").exists()
    assert (
        visible_delta["visible_trace_delta"]
        == root_materialization["visible_trace_delta"]
    )
    assert (
        visible_delta["visible_trace_delta"]["column_justification_card"]
        == (root_materialization["visible_trace_delta"]["column_justification_card"])
    )


def test_01e395d0_rendered_cot_links_candidate_1_to_prior_visible_observation() -> None:
    fixture_id = "01e395d0"
    artifact_root = (
        Path(__file__).resolve().parents[1]
        / ".tmp"
        / "test-rendered-cot-visible-observation"
    )
    shutil.rmtree(artifact_root, ignore_errors=True)
    payload = load_required_fixture_payloads()[fixture_id]

    status = export_bit_debug_artifacts(
        problem_from_fixture_payload(payload), export_root=artifact_root
    )

    assert status["status"] == "solved"
    rendered = (artifact_root / "public" / fixture_id / "rendered_cot.md").read_text()
    errors: list[str] = []
    observations_heading = "### Visible Observations From Visible Trace"
    candidate_match = re.search(r"Candidate[_ ]1[^\n]*Col_1[^\n]*SHR_4\(IN\)", rendered)

    if observations_heading not in rendered:
        errors.append(
            "rendered markdown must contain Step 1 visible observations heading"
        )
    if candidate_match is None:
        errors.append("rendered markdown must contain Candidate 1 Col_1 = SHR_4(IN)")
    if observations_heading in rendered and candidate_match is not None:
        assert rendered.index(observations_heading) < candidate_match.start(), (
            "Step 1 visible observations must appear before Candidate 1 is explained"
        )

    candidate_section = (
        _candidate_section(rendered, candidate_match.start())
        if candidate_match is not None
        else ""
    )
    for required in ("IO_VPO_4", "shifted_bit_equality"):
        if required not in candidate_section:
            errors.append(f"Candidate 1 must link to visible observation {required}")
    for forbidden in ("constant_region", "VPO_1_1", "VPO_1_2"):
        if forbidden in candidate_section:
            errors.append(
                f"Candidate 1 must not use {forbidden} as linked visible proof"
            )

    assert not errors, "; ".join(errors)


def test_01e395d0_rendered_cot_starts_with_visible_observation_row_table() -> None:
    fixture_id = "01e395d0"
    artifact_root = (
        Path(__file__).resolve().parents[1]
        / ".tmp"
        / "test-rendered-cot-visible-observation-table"
    )
    shutil.rmtree(artifact_root, ignore_errors=True)
    payload = load_required_fixture_payloads()[fixture_id]

    status = export_bit_debug_artifacts(
        problem_from_fixture_payload(payload), export_root=artifact_root
    )

    assert status["status"] == "solved"
    rendered = (artifact_root / "public" / fixture_id / "rendered_cot.md").read_text()
    observations_heading = "### Visible Observations From Visible Trace"
    candidate_heading = "#### Candidate 1"
    assert observations_heading in rendered
    assert candidate_heading in rendered

    visible_observations = rendered[
        rendered.index(observations_heading) : rendered.index(candidate_heading)
    ]
    for forbidden in (
        "Visible pattern observations:",
        "Pattern bundle",
        "constant_region",
        "VPO_1_1",
        "VPO_1_2",
    ):
        assert forbidden not in visible_observations

    io_vpo_4_match = re.search(
        r"IO_VPO_4(?P<block>.*?)(?=\n(?:#+\s+|IO_VPO_\d+|#### Candidate 1)|\Z)",
        visible_observations,
        flags=re.DOTALL,
    )
    assert io_vpo_4_match is not None
    io_vpo_4 = "IO_VPO_4" + io_vpo_4_match.group("block")
    assert "shifted_bit_equality" in io_vpo_4
    for row_number in range(1, 9):
        assert f"Row_{row_number}" in io_vpo_4
    assert "Support status: partial (7/8)" in io_vpo_4
    for row_id in ("Row_1", "Row_2", "Row_8"):
        assert re.search(
            rf"{row_id}[^\n]*match/true", io_vpo_4, flags=re.IGNORECASE
        )
    assert re.search(r"Row_3[^\n]*mismatch/false", io_vpo_4, flags=re.IGNORECASE)
    assert (
        "- IO_VPO_7 | inverted_shifted_bit_equality | Col_3 = NOT_SHL_7(IN)"
        in visible_observations
    )
    assert "Support status: partial (0/0)" not in visible_observations


def test_skipped_debug_export_writes_private_failure_but_no_public_proof(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    status = export_bit_debug_artifacts(object(), export_root=ARTIFACT_ROOT)

    assert status["status"] == "skipped"
    assert status["created_public_dto"] is False
    assert status["created_rewrite_input"] is False
    assert status["created_private_debug"] is True
    assert not (ARTIFACT_ROOT / "public" / "unknown").exists()
    assert (ARTIFACT_ROOT / "private" / "unknown" / "failure.json").is_file()


def test_debug_export_skips_when_render_validation_fails_without_rendered_cot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    fixture_id = REQUIRED_FIXTURE_IDS[0]
    payload = load_required_fixture_payloads()[fixture_id]
    monkeypatch.setattr(
        debug_export_module,
        "validate_rendered_rewrite",
        lambda _rendered, _rewrite_input: ("simulated render validation failure",),
    )

    status = export_bit_debug_artifacts(
        problem_from_fixture_payload(payload), export_root=ARTIFACT_ROOT
    )

    assert status["status"] == "skipped"
    assert status["stage"] == "render_validation"
    assert status["code"] == "deterministic_render_validation_failed"
    public_dir = ARTIFACT_ROOT / "public" / fixture_id
    assert not (public_dir / "rendered_cot.md").exists()
    assert not (public_dir / "render_status.json").exists()
    assert (ARTIFACT_ROOT / "private" / fixture_id / "failure.json").is_file()


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_required_fixture_sweep_exports_separated_public_private_artifacts(
    fixture_id: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    payload = load_required_fixture_payloads()[fixture_id]

    status = export_bit_debug_artifacts(
        problem_from_fixture_payload(payload), export_root=ARTIFACT_ROOT
    )

    assert status["status"] == "solved"
    assert (ARTIFACT_ROOT / "public" / fixture_id / "bit_proof_dto.json").is_file()
    assert (ARTIFACT_ROOT / "public" / fixture_id / "rewrite_input.json").is_file()
    assert (ARTIFACT_ROOT / "private" / fixture_id / "solver_debug.json").is_file()
    assert (
        status["boxed_final_answer"]
        == f"\\boxed{{{EXPECTED_TARGET_ANSWERS[fixture_id]}}}"
    )


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_phase_13_public_observation_proof_exports_omit_private_aggregate_stats(
    fixture_id: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    payload = load_required_fixture_payloads()[fixture_id]

    status = export_bit_debug_artifacts(
        problem_from_fixture_payload(payload), export_root=ARTIFACT_ROOT
    )

    assert status["status"] == "solved"
    public_steps_dir = ARTIFACT_ROOT / "public" / fixture_id / "steps"
    for step_dir in public_steps_dir.iterdir():
        for filename in PHASE_13_PUBLIC_OBSERVATION_PROOF_FILES:
            payload = _read_json(step_dir / filename)
            keys = _all_keys(payload)
            assert not (keys & FORBIDDEN_PHASE_13_PUBLIC_AGGREGATE_KEYS)
            if fixture_id == "0ec17d2e":
                scalar_values = set(_all_scalar_values(payload))
                assert not (scalar_values & FORBIDDEN_0EC17D2E_PUBLIC_BRANCH_COUNTS)


def _read_json(path: Path) -> dict[str, Any] | list[Any]:
    return json.loads(path.read_text())


def _expected_step_files(step: dict[str, Any], root_column_id: str) -> set[str]:
    expected = set(PUBLIC_STEP_FILES)
    if any(
        materialization["operation_introduction"] is not None
        for materialization in step["materializations"]
    ):
        expected |= PHASE_13_STEP_FILES
    if any(
        materialization["validation"]["root_output_validation"] is not None
        for materialization in step["materializations"]
    ):
        expected |= PHASE_13_ROOT_STEP_FILES
    if any(
        materialization["column_id"] == root_column_id
        for materialization in step["materializations"]
    ):
        expected.add("target_formula_replay.json")
    return expected


def _contains_private_dto(value: Any) -> bool:
    if isinstance(value, dict):
        return value.get("dto_kind") == "private" or any(
            _contains_private_dto(child) for child in value.values()
        )
    if isinstance(value, list):
        return any(_contains_private_dto(child) for child in value)
    return False


def _candidate_section(rendered: str, start: int) -> str:
    next_candidate = re.search(
        r"\n(?:[-*] |#+\s*)?Candidate[_ ]\d+", rendered[start + 1 :]
    )
    if next_candidate is None:
        return rendered[start:]
    return rendered[start : start + 1 + next_candidate.start()]


def _all_keys(value: Any) -> set[str]:
    if isinstance(value, dict):
        return set(value) | set().union(*(_all_keys(child) for child in value.values()))
    if isinstance(value, list):
        return set().union(*(_all_keys(child) for child in value), set())
    return set()


def _all_scalar_values(value: Any) -> tuple[Any, ...]:
    if isinstance(value, dict):
        return tuple(
            child for item in value.values() for child in _all_scalar_values(item)
        )
    if isinstance(value, list):
        return tuple(child for item in value for child in _all_scalar_values(item))
    return (value,)
