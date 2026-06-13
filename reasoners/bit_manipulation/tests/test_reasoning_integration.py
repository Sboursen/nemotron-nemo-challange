from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import reasoning
import pytest
from reasoners.bit_manipulation.dto import build_bit_manipulation_proof_dto
from reasoners.bit_manipulation.errors import BitReasonerHardFail
from reasoners.bit_manipulation.solver import reasoning_bit_manipulation
from reasoners.store_types import Example, Problem

from .fixtures import (
    EXPECTED_INVALID_EXCLUDED_FAMILY_BUCKETS,
    EXPECTED_INVALID_EXCLUDED_FIXTURE_IDS,
    classify_invalid_excluded_fixtures,
    REQUIRED_FIXTURE_IDS,
    assert_exactly_one_boxed_answer,
    load_canonical_fixture_payloads,
    load_required_fixture_payloads,
    problem_from_fixture_payload,
    select_validated_correct_fixture_targets,
    sweep_validated_correct_accepted_public_outputs,
)
from .test_public_api import EXPECTED_TARGET_ANSWERS


ARTIFACT_ROOT = Path(".tmp/bit-manipulation-reasoner")
PRIVATE_RENDER_TERMS = (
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


def test_reasoning_py_uses_public_bit_manipulation_import_path() -> None:
    assert reasoning.GENERATORS["bit_manipulation"] is reasoning_bit_manipulation


def test_solver_import_boundary_does_not_load_optional_tooling() -> None:
    script = """
import sys
from reasoners.bit_manipulation.solver import reasoning_bit_manipulation

optional_modules = (
    "reasoners.bit_manipulation.debug_export",
    "reasoners.bit_manipulation.batch",
    "reasoners.bit_manipulation.calibration",
)
loaded = [name for name in optional_modules if name in sys.modules]
if loaded:
    raise SystemExit(f"optional tooling imported on solver path: {loaded}")
if reasoning_bit_manipulation is None:
    raise SystemExit("solver import failed")
"""

    result = subprocess.run(
        [sys.executable, "-c", script],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr or result.stdout


def test_repo_problem_adapter_uses_only_id_for_canonical_lookup() -> None:
    payload = load_required_fixture_payloads()["0031df9c"]
    poisoned_problem = Problem(
        id=str(payload["id"]),
        category="bit_manipulation",
        examples=[Example("00000000", "11111111")],
        question="11111111",
        answer="not-the-canonical-answer",
        prompt="chosen_formula gold_answer prediction problem_id private debug",
    )

    output = reasoning_bit_manipulation(poisoned_problem)

    assert_exactly_one_boxed_answer(output, EXPECTED_TARGET_ANSWERS["0031df9c"])
    assert output is not None
    lower_output = output.lower()
    assert "not-the-canonical-answer" not in output
    assert not any(term.lower() in lower_output for term in PRIVATE_RENDER_TERMS)


def test_none_response_remains_reasoning_rule_unknown_compatible() -> None:
    missing_problem = Problem(
        id="not-a-bit-investigation-id",
        category="bit_manipulation",
        examples=[],
        question="",
        answer="",
    )

    assert reasoning.GENERATORS["bit_manipulation"](missing_problem) is None


def test_phase_19_category_scoped_reasoning_refresh_writes_selected_and_preserves_unselected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    problems_index = tmp_path / "problems.jsonl"
    reasoning_dir = tmp_path / "reasoning"
    investigations_dir = tmp_path / "investigations"
    reasoning_dir.mkdir()
    (reasoning_dir / "bit-ok.txt").write_text("stale legacy bit reasoning")
    (reasoning_dir / "cipher-keep.txt").write_text("existing cipher reasoning")
    _write_jsonl(
        problems_index,
        [
            {
                "id": "bit-ok",
                "category": "bit_manipulation",
                "status": "rule_unknown",
                "submission": "",
            },
            {
                "id": "cipher-keep",
                "category": "cipher",
                "status": "hypothesis_formed",
                "submission": "old",
            },
        ],
    )

    loaded_problems = {
        "bit-ok": Problem(
            id="bit-ok",
            category="bit_manipulation",
            examples=[],
            question="",
            answer="1010",
        ),
        "cipher-keep": Problem(
            id="cipher-keep",
            category="cipher",
            examples=[],
            question="",
            answer="abc",
        ),
    }
    called_ids: list[str] = []

    def bit_generator(problem: Problem) -> str:
        called_ids.append(problem.id)
        return "## Visible trace\n## Formula Search\n\\boxed{1010}"

    def unexpected_generator(problem: Problem) -> str:
        raise AssertionError(f"non-selected generator was called for {problem.id}")

    monkeypatch.setattr(reasoning, "PROBLEMS_INDEX", problems_index)
    monkeypatch.setattr(reasoning, "REASONING_DIR", reasoning_dir)
    monkeypatch.setattr(reasoning, "INVESTIGATIONS_DIR", investigations_dir)
    monkeypatch.setattr(
        reasoning,
        "GENERATORS",
        {"bit_manipulation": bit_generator, "cipher": unexpected_generator},
    )
    monkeypatch.setattr(
        reasoning.Problem,
        "load_from_json",
        classmethod(lambda cls, pid: loaded_problems[pid]),
    )
    monkeypatch.setattr(sys, "argv", ["reasoning.py", "--category", "bit_manipulation"])

    reasoning.main()

    assert called_ids == ["bit-ok"]
    assert (reasoning_dir / "bit-ok.txt").read_text() == (
        "## Visible trace\n## Formula Search\n\\boxed{1010}"
    )
    assert (reasoning_dir / "cipher-keep.txt").read_text() == "existing cipher reasoning"
    assert _read_jsonl(problems_index) == [
        {
            "id": "bit-ok",
            "category": "bit_manipulation",
            "status": "rule_found",
            "submission": "1010",
        },
        {
            "id": "cipher-keep",
            "category": "cipher",
            "status": "hypothesis_formed",
            "submission": "old",
        },
    ]


def test_phase_19_category_scoped_reasoning_removes_stale_selected_files_on_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    problems_index = tmp_path / "problems.jsonl"
    reasoning_dir = tmp_path / "reasoning"
    investigations_dir = tmp_path / "investigations"
    reasoning_dir.mkdir()
    (reasoning_dir / "bit-none.txt").write_text("stale none reasoning")
    (reasoning_dir / "bit-wrong.txt").write_text("stale wrong reasoning")
    (reasoning_dir / "cipher-keep.txt").write_text("existing cipher reasoning")
    _write_jsonl(
        problems_index,
        [
            {"id": "bit-none", "category": "bit_manipulation"},
            {"id": "bit-wrong", "category": "bit_manipulation"},
            {
                "id": "cipher-keep",
                "category": "cipher",
                "status": "rule_found",
                "submission": "abc",
            },
        ],
    )
    loaded_problems = {
        "bit-none": Problem(
            id="bit-none",
            category="bit_manipulation",
            examples=[],
            question="",
            answer="1111",
        ),
        "bit-wrong": Problem(
            id="bit-wrong",
            category="bit_manipulation",
            examples=[],
            question="",
            answer="1111",
        ),
    }

    def bit_generator(problem: Problem) -> str | None:
        if problem.id == "bit-none":
            return None
        return "## Visible trace\n\\boxed{0000}"

    monkeypatch.setattr(reasoning, "PROBLEMS_INDEX", problems_index)
    monkeypatch.setattr(reasoning, "REASONING_DIR", reasoning_dir)
    monkeypatch.setattr(reasoning, "INVESTIGATIONS_DIR", investigations_dir)
    monkeypatch.setattr(reasoning, "GENERATORS", {"bit_manipulation": bit_generator})
    monkeypatch.setattr(
        reasoning.Problem,
        "load_from_json",
        classmethod(lambda cls, pid: loaded_problems[pid]),
    )
    monkeypatch.setattr(sys, "argv", ["reasoning.py", "--category", "bit_manipulation"])

    reasoning.main()

    assert not (reasoning_dir / "bit-none.txt").exists()
    assert not (reasoning_dir / "bit-wrong.txt").exists()
    assert (reasoning_dir / "cipher-keep.txt").read_text() == "existing cipher reasoning"
    assert _read_jsonl(problems_index) == [
        {
            "id": "bit-none",
            "category": "bit_manipulation",
            "status": "rule_unknown",
            "submission": "",
        },
        {
            "id": "bit-wrong",
            "category": "bit_manipulation",
            "status": "rule_unknown",
            "submission": "0000",
        },
        {
            "id": "cipher-keep",
            "category": "cipher",
            "status": "rule_found",
            "submission": "abc",
        },
    ]


def test_required_fixture_sweep_uses_repo_problem_shape_and_clean_output() -> None:
    payloads = load_required_fixture_payloads()

    for fixture_id in REQUIRED_FIXTURE_IDS:
        output = reasoning_bit_manipulation(
            problem_from_fixture_payload(payloads[fixture_id])
        )

        assert_exactly_one_boxed_answer(output, EXPECTED_TARGET_ANSWERS[fixture_id])
        assert output is not None
        assert len(re.findall(r"\\boxed\{[^{}]+\}", output)) == 1
        lower_output = output.lower()
        assert not any(term.lower() in lower_output for term in PRIVATE_RENDER_TERMS)


def test_required_fixture_sweep_writes_no_normal_artifacts() -> None:
    payloads = load_required_fixture_payloads()

    before = _artifact_snapshot()
    for fixture_id in REQUIRED_FIXTURE_IDS:
        reasoning_bit_manipulation(problem_from_fixture_payload(payloads[fixture_id]))
    after = _artifact_snapshot()

    assert after == before


def test_fixture_sweep_target_selection_reports_accepted_target_and_invalid_exclusions() -> None:
    payloads = load_canonical_fixture_payloads()

    report = select_validated_correct_fixture_targets(payloads)

    assert set(REQUIRED_FIXTURE_IDS).issubset(report.accepted_target_ids)
    assert all(
        payloads[fixture_id]["validated_correct"] is True
        and payloads[fixture_id]["correct"] is True
        for fixture_id in report.accepted_target_ids
    )
    assert report.accepted_render_target_count == len(payloads) - 23
    assert report.invalid_excluded_ids == EXPECTED_INVALID_EXCLUDED_FIXTURE_IDS
    assert report.invalid_excluded_count == 23
    assert set(report.accepted_target_ids).isdisjoint(report.invalid_excluded_ids)
    assert report.as_public_report() == {
        "accepted_render_target_count": len(payloads) - 23,
        "invalid_excluded_count": 23,
        "invalid_excluded_ids": EXPECTED_INVALID_EXCLUDED_FIXTURE_IDS,
        "invalid_exclusion_reason": "input_acceptance_gate",
    }


def test_invalid_excluded_fixture_inventory_is_input_acceptance_gated() -> None:
    payloads = load_required_fixture_payloads(ids=EXPECTED_INVALID_EXCLUDED_FIXTURE_IDS)
    classifications = classify_invalid_excluded_fixtures(payloads)

    assert tuple(classifications) == EXPECTED_INVALID_EXCLUDED_FIXTURE_IDS
    assert set(classifications).isdisjoint(REQUIRED_FIXTURE_IDS)
    assert Counter(
        classification["phase_label"] for classification in classifications.values()
    ) == EXPECTED_INVALID_EXCLUDED_FAMILY_BUCKETS
    for fixture_id, classification in classifications.items():
        payload = payloads[fixture_id]
        assert classification["exclusion_reason"] == "input_acceptance_gate"
        assert classification["validated_correct"] is False
        assert classification["correct"] is False
        assert classification["phase_label"] == payload["phase_label"]
        with pytest.raises(BitReasonerHardFail) as exc_info:
            build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
        assert exc_info.value.failure.problem_id == fixture_id
        assert exc_info.value.failure.code == "input_not_validated_correct"
        assert exc_info.value.failure.message == (
            "Bit-manipulation investigation row is not an accepted validated row."
        )


def test_full_validated_correct_accepted_fixture_sweep_public_output_gate() -> None:
    payloads = load_canonical_fixture_payloads()

    report = sweep_validated_correct_accepted_public_outputs(payloads)

    assert report.invalid_excluded_count == 23
    assert report.target_selection.invalid_excluded_ids == EXPECTED_INVALID_EXCLUDED_FIXTURE_IDS
    assert report.rendered_output_count == report.accepted_target_count
    assert report.none_output_count == 0, report.failure_summary()
    assert report.boxed_mismatch_count == 0, report.failure_summary()
    assert report.multibox_output_count == 0, report.failure_summary()
    assert report.validation_error_count == 0, report.failure_summary()
    assert report.old_report_debug_output_count == 0, report.failure_summary()


def _artifact_snapshot() -> set[Path]:
    if not ARTIFACT_ROOT.exists():
        return set()
    return {path.relative_to(ARTIFACT_ROOT) for path in ARTIFACT_ROOT.rglob("*")}


def _write_jsonl(path: Path, entries: list[dict[str, object]]) -> None:
    with path.open("w") as f:
        for entry in entries:
            f.write(json.dumps(entry) + "\n")


def _read_jsonl(path: Path) -> list[dict[str, object]]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]
