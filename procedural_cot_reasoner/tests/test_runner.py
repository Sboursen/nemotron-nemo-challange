"""Artifact-writing runner tests."""

from __future__ import annotations

import json

import pytest

from ..core.bit_ops import shl
from ..pipeline import StepInput
from ..rewrite.adapter import RewriteConfig
from ..rewrite.client import RewriteClient
from ..runner import ArtifactWritingRunner


def _step1_input() -> StepInput:
    in_values = ["00000001", "00000010", "00000100"]
    out_values = [shl(value, 1) for value in in_values]
    return StepInput(
        step_id="Step_1",
        columns={"IN": in_values + ["11110000"], "OUT": out_values + ["?"]},
        example_count=3,
        pattern_records=[
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "same",
                "operation_hint": "left-by-1 slice movement",
                "supported_rows": (0, 1, 2),
                "excluded_rows": (),
            }
        ],
    )


def test_runner_writes_success_artifacts_and_rewrite_files(tmp_path) -> None:
    class StubClient:
        def __init__(self) -> None:
            self.call_count = 0

        def rewrite_markdown(self, *, prompt: str, summary) -> str:
            self.call_count += 1
            return f"# rewritten\n\n{summary.problem_id}"

    artifacts_root = tmp_path / "artifacts"
    logs_root = tmp_path / "logs"
    client: RewriteClient = StubClient()
    runner = ArtifactWritingRunner(
        rewrite_config=RewriteConfig(enabled=True),
        rewrite_client=client,
        artifacts_root=artifacts_root,
        logs_root=logs_root,
    )
    result = runner.run(
        problem_id="step1",
        target_input="11110000",
        steps=[_step1_input()],
        final_formula="SHL_1",
        target_value=shl("11110000", 1),
        final_answer=shl("11110000", 1),
        run_id="fixed-run",
    )

    run_dir = result.paths.run_dir
    assert result.pipeline_result.final_text == "# rewritten\n\nstep1"
    assert run_dir.parent == artifacts_root
    assert json.loads((run_dir / "status.json").read_text())["status"] == "success"
    assert (run_dir / "grounded_problem_summary.json").exists()
    assert (run_dir / "final_markdown.md").read_text() == "# rewritten\n\nstep1"
    assert (run_dir / "steps" / "Step_1" / "observation.json").exists()
    assert (run_dir / "steps" / "Step_1" / "candidate_output.json").exists()
    assert (run_dir / "rewrite" / "rewrite_prompt.md").exists()
    assert (
        run_dir / "rewrite" / "rewrite_response.md"
    ).read_text() == "# rewritten\n\nstep1"
    assert result.paths.log_file.exists()


def test_runner_writes_failure_metadata_on_rewrite_error(tmp_path) -> None:
    runner = ArtifactWritingRunner(
        rewrite_config=RewriteConfig(enabled=True, missing_client_policy="error"),
        artifacts_root=tmp_path / "artifacts",
        logs_root=tmp_path / "logs",
    )

    with pytest.raises(RuntimeError, match="no compatible Ollama-style rewrite client"):
        runner.run(
            problem_id="step1",
            target_input="11110000",
            steps=[_step1_input()],
            final_formula="SHL_1",
            target_value=shl("11110000", 1),
            final_answer=shl("11110000", 1),
            run_id="failed-run",
        )

    run_dir = tmp_path / "artifacts" / "failed-run-step1"
    failure = json.loads((run_dir / "failure.json").read_text())
    status = json.loads((run_dir / "status.json").read_text())
    assert failure["status"] == "failed"
    assert failure["error_type"] == "RuntimeError"
    assert status["status"] == "failed"
    assert (run_dir / "grounded_problem_summary.json").exists()
    assert (run_dir / "steps" / "Step_1" / "deduction.json").exists()


def test_runner_rejects_legacy_artifact_roots(tmp_path) -> None:
    legacy_root = tmp_path / "procedural_reasoner" / ".tmp" / "artifacts"
    with pytest.raises(ValueError, match="legacy procedural_reasoner/.tmp"):
        ArtifactWritingRunner(artifacts_root=legacy_root)
