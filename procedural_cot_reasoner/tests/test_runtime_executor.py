"""Runtime executor tests."""

from __future__ import annotations

import json

from ..investigation_loader import (
    load_investigation_problems,
    select_investigation_problems,
)
from ..rewrite.adapter import RewriteConfig
from ..runner import ArtifactWritingRunner
from ..runtime.executor import run_investigation_batch, run_investigation_problem


def _unary_problem():
    return select_investigation_problems(
        load_investigation_problems(), problem_id="0031df9c"
    )[0]


def test_single_investigation_problem_writes_artifacts(tmp_path) -> None:
    runner = ArtifactWritingRunner(
        rewrite_config=RewriteConfig(enabled=False),
        artifacts_root=tmp_path / "artifacts",
        logs_root=tmp_path / "logs",
    )
    result = run_investigation_problem(_unary_problem(), runner=runner, run_id="fixed")
    assert (result.paths.run_dir / "grounded_problem_summary.json").exists()
    assert (result.paths.run_dir / "final_markdown.md").exists()
    assert (result.paths.run_dir / "steps" / "Step_1" / "observation.json").exists()
    assert result.pipeline_result.step_results


def test_batch_writes_summary_files(tmp_path) -> None:
    runner = ArtifactWritingRunner(
        rewrite_config=RewriteConfig(enabled=False),
        artifacts_root=tmp_path / "unused",
        logs_root=tmp_path / "logs",
    )
    summary = run_investigation_batch(
        [_unary_problem()],
        runner=runner,
        batch_id="batch",
        batch_root=tmp_path / "batches",
    )
    assert summary.attempted == 1
    assert summary.succeeded == 1
    assert summary.failed == 0
    run_rows = [
        json.loads(line)
        for line in summary.run_summary_path.read_text(encoding="utf-8").splitlines()
    ]
    cot_rows = [
        json.loads(line)
        for line in summary.problems_with_cot_path.read_text(
            encoding="utf-8"
        ).splitlines()
    ]
    assert run_rows[0]["rewrite_mode"] == "disabled"
    assert run_rows[0]["validation_error_count"] >= 0
    assert cot_rows[0]["id"] == "0031df9c"
    assert cot_rows[0]["artifact_dir"].startswith("runs/")
