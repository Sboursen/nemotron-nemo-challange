from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from reasoners.bit_manipulation import batch as batch_module
from reasoners.bit_manipulation.batch import export_bit_debug_batch

from .fixtures import (
    REQUIRED_FIXTURE_IDS,
    load_required_fixture_payloads,
    problem_from_fixture_payload,
)
from .test_public_api import EXPECTED_TARGET_ANSWERS


ARTIFACT_ROOT = Path("artifacts")


def test_batch_export_writes_summary_solved_and_skipped_records(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    payloads = load_required_fixture_payloads()
    solved_id = REQUIRED_FIXTURE_IDS[0]

    summary = export_bit_debug_batch(
        [problem_from_fixture_payload(payloads[solved_id]), object()],
        batch_id="phase_11_test",
        export_root=ARTIFACT_ROOT,
    )

    batch_dir = ARTIFACT_ROOT / "batches" / "phase_11_test"
    assert summary["total_requested"] == 2
    assert summary["solved_count"] == 1
    assert summary["skipped_count"] == 1
    assert summary["failed_count"] == 0
    assert summary["counts_by_stage"]["complete"] == 1
    assert sum(summary["counts_by_stage"].values()) == 2
    assert sum(summary["counts_by_code"].values()) == 1

    request = _read_json(batch_dir / "batch_request.json")
    failure_summary = _read_json(batch_dir / "failure_summary.json")
    run_summary = _read_jsonl(batch_dir / "run_summary.jsonl")
    solved = _read_jsonl(batch_dir / "solved.jsonl")
    skipped = _read_jsonl(batch_dir / "skipped.jsonl")

    assert request["dto_kind"] == "public"
    assert request["requested_problem_ids"] == [solved_id, "unknown"]
    assert failure_summary == summary
    assert len(run_summary) == 2
    assert solved == [
        {
            "dto_kind": "public",
            "batch_id": "phase_11_test",
            "problem_id": solved_id,
            "boxed_final_answer": f"\\boxed{{{EXPECTED_TARGET_ANSWERS[solved_id]}}}",
            "root_column_id": run_summary[0]["root_column_id"],
            "public_artifact_dir": str(ARTIFACT_ROOT / "public" / solved_id),
            "render_valid": True,
        }
    ]
    assert skipped[0]["dto_kind"] == "public"
    assert skipped[0]["problem_id"] == "unknown"
    assert summary["counts_by_stage"][skipped[0]["stage"]] == 1
    assert summary["counts_by_code"][skipped[0]["code"]] == 1
    assert not (ARTIFACT_ROOT / "public" / "unknown").exists()


def test_batch_export_uses_status_render_valid_instead_of_hardcoding_true(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    def fake_export(
        problem: object,
        *,
        export_root: Path | str | None = ARTIFACT_ROOT,
        export_private: bool = True,
    ) -> dict[str, Any]:
        return {
            "dto_kind": "public",
            "problem_id": "fake_problem",
            "status": "solved",
            "stage": "complete",
            "code": None,
            "public_artifact_dir": str(Path(export_root) / "public" / "fake_problem"),
            "private_artifact_dir": None,
            "boxed_final_answer": "\\boxed{00000000}",
            "created_public_dto": True,
            "created_rewrite_input": True,
            "created_private_debug": export_private,
            "root_column_id": "Col_1",
            "render_valid": False,
        }

    monkeypatch.setattr(batch_module, "export_bit_debug_artifacts", fake_export)

    export_bit_debug_batch(
        [object()], batch_id="render_status_test", export_root=ARTIFACT_ROOT
    )

    solved = _read_jsonl(
        ARTIFACT_ROOT / "batches" / "render_status_test" / "solved.jsonl"
    )
    assert solved[0]["render_valid"] is False


def test_batch_export_sanitizes_batch_id_path_component(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    summary = export_bit_debug_batch(
        [], batch_id="../unsafe batch", export_root=ARTIFACT_ROOT
    )

    assert summary["batch_id"] == "../unsafe batch"
    assert (ARTIFACT_ROOT / "batches" / "unsafe_batch" / "batch_request.json").is_file()
    assert not (ARTIFACT_ROOT / "unsafe batch").exists()


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text().splitlines() if line]
