"""Artifact-writing runner tests."""

from __future__ import annotations

import json

import pytest

from ..core.bit_ops import shl
from ..investigation_loader import (
    load_investigation_problems,
    select_investigation_problems,
)
from ..pipeline import StepInput
from ..rewrite.adapter import RewriteConfig
from ..rewrite.client import RewriteClient
from ..runner import ArtifactWritingRunner


def _problem(problem_id: str):
    return select_investigation_problems(
        load_investigation_problems(), problem_id=problem_id
    )[0]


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
            lines = [f"# rewritten {summary.problem_id}"]
            for step_summary in summary.step_summaries:
                lines.append(step_summary.step_id)
                lines.extend(
                    observation.claim_id for observation in step_summary.observations
                )
                for candidate in step_summary.candidate_summaries:
                    lines.append(
                        f"{candidate.candidate_id} {candidate.decision}/{candidate.decision_basis}"
                    )
                for group in step_summary.deduction_summary.groups:
                    lines.append(str(group["group_id"]))
            lines.append(str(summary.final_answer_path.get("column_id", "")))
            lines.append(f"Answer: {summary.final_answer}")
            return "\n".join(lines)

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
        run_id="fixed-run",
    )

    run_dir = result.paths.run_dir
    assert result.pipeline_result.final_text.startswith("# rewritten step1")
    assert run_dir.parent == artifacts_root
    assert json.loads((run_dir / "status.json").read_text())["status"] == "success"
    assert (run_dir / "grounded_problem_summary.json").exists()
    assert (run_dir / "final_markdown.md").read_text().startswith("# rewritten step1")
    assert (run_dir / "private" / "solver_diagnostics.json").exists()
    assert (run_dir / "steps" / "Step_1" / "observation.json").exists()
    assert (run_dir / "steps" / "Step_1" / "candidate_output.json").exists()
    assert (run_dir / "rewrite" / "rewrite_prompt.md").exists()
    assert (
        (run_dir / "rewrite" / "rewrite_response.md")
        .read_text()
        .startswith("# rewritten step1")
    )
    assert result.paths.log_file.exists()


def test_runner_can_execute_investigation_problem_via_private_solver(tmp_path) -> None:
    problem = _problem("0031df9c")
    runner = ArtifactWritingRunner(
        rewrite_config=RewriteConfig(enabled=False),
        artifacts_root=tmp_path / "artifacts",
        logs_root=tmp_path / "logs",
    )
    result = runner.run_problem(problem, run_id="problem-run")

    request = json.loads((result.paths.run_dir / "request.json").read_text())
    grounded = json.loads(
        (result.paths.run_dir / "grounded_problem_summary.json").read_text()
    )
    assert request["final_formula"] == ""
    assert request["target_value"] == ""
    assert request["final_answer"] == ""
    assert grounded["final_answer_path"]["source"] == "materialized_public_column"
    assert grounded["final_answer"] == grounded["final_answer_path"]["final_answer"]
    assert grounded["final_answer"] == problem.gold_answer
    assert (result.paths.run_dir / "steps" / "Step_1" / "input.json").exists()
    assert result.pipeline_result.step_results


def test_01e395d0_artifact_regression_materializes_public_proof_path(tmp_path) -> None:
    problem = _problem("01e395d0")
    runner = ArtifactWritingRunner(
        rewrite_config=RewriteConfig(enabled=False),
        artifacts_root=tmp_path / "artifacts",
        logs_root=tmp_path / "logs",
    )
    result = runner.run_problem(problem, run_id="regression-run")
    run_dir = result.paths.run_dir

    step1_input = json.loads((run_dir / "steps" / "Step_1" / "input.json").read_text())
    step2_input = json.loads((run_dir / "steps" / "Step_2" / "input.json").read_text())
    step3_input = json.loads((run_dir / "steps" / "Step_3" / "input.json").read_text())
    observed_out = [example.output_value for example in problem.examples] + ["?"]
    assert step1_input["columns"]["OUT"] == observed_out
    assert step2_input["columns"]["OUT"] == observed_out
    assert step3_input["columns"]["OUT"] == observed_out
    assert "Col_1" in step2_input["columns"]
    assert "Diff_Col_1_X_OUT" in step2_input["columns"]

    public_artifact_text = "\n".join(
        path.read_text()
        for path in [
            run_dir / "grounded_problem_summary.json",
            run_dir / "steps" / "Step_1" / "input.json",
            run_dir / "steps" / "Step_1" / "observation.json",
            run_dir / "steps" / "Step_1" / "candidate_output.json",
            run_dir / "steps" / "Step_1" / "deduction.json",
            run_dir / "steps" / "Step_2" / "input.json",
            run_dir / "steps" / "Step_2" / "observation.json",
            run_dir / "steps" / "Step_2" / "candidate_output.json",
            run_dir / "steps" / "Step_2" / "deduction.json",
            run_dir / "steps" / "Step_3" / "input.json",
            run_dir / "steps" / "Step_3" / "candidate_output.json",
            run_dir / "steps" / "Step_3" / "deduction.json",
        ]
    )
    assert "U1" not in public_artifact_text
    assert "U2" not in public_artifact_text
    assert "C1" in public_artifact_text  # public claim namespace is allowed.
    assert '"private_node_id"' not in public_artifact_text
    assert '"chosen_formula"' not in public_artifact_text
    assert '"gold_answer"' not in public_artifact_text

    step1_observation = json.loads(
        (run_dir / "steps" / "Step_1" / "observation.json").read_text()
    )
    step1_detector_types = {
        record["pattern_type"] for record in step1_observation["detector_records"]
    }
    assert "shifted_slice_equality" in step1_detector_types
    assert "inverted_shifted_slice_equality" in step1_detector_types
    assert {
        "SHR_4(IN)",
        "ROTL_3(IN)",
        "NOT_SHL_7(IN)",
    }.issubset({seed["expression"] for seed in step1_observation["candidate_seeds"]})

    step1_candidates = json.loads(
        (run_dir / "steps" / "Step_1" / "candidate_output.json").read_text()
    )
    step1_deduction = json.loads(
        (run_dir / "steps" / "Step_1" / "deduction.json").read_text()
    )
    materialized_step1 = {
        candidate["expression"]
        for candidate in step1_candidates["candidates"]
        if candidate["candidate_id"] in step1_deduction["materialized_candidate_ids"]
    }
    assert materialized_step1 == {"SHR_4(IN)", "ROTL_3(IN)", "NOT_SHL_7(IN)"}
    assert any(
        candidate["total_matching_bits"] > 0 and candidate["stable_matching_slices"]
        for candidate in step1_candidates["candidates"]
    )

    step2_observation = json.loads(
        (run_dir / "steps" / "Step_2" / "observation.json").read_text()
    )
    assert any(
        record["pattern_type"].startswith("conditional_")
        or record["pattern_type"] in {"selector_split_pattern", "consensus_pattern"}
        for record in step2_observation["detector_records"]
    )
    assert all(
        record["pattern_type"] != "xor_match_pattern"
        for record in step2_observation["detector_records"]
    )

    step2_candidates = json.loads(
        (run_dir / "steps" / "Step_2" / "candidate_output.json").read_text()
    )
    xor_candidate = next(
        candidate
        for candidate in step2_candidates["candidates"]
        if candidate["expression"] == "XOR(Col_2,Col_3)"
    )
    assert xor_candidate["candidate_xor_diff_rows"]
    assert xor_candidate["residual_summary"]
    assert xor_candidate["complementarity_summary"]

    grounded = json.loads((run_dir / "grounded_problem_summary.json").read_text())
    assert grounded["final_answer"] == "01011101"
    assert grounded["final_answer_path"] == {
        "source": "materialized_public_column",
        "step_id": "Step_3",
        "column_id": "Col_6",
        "candidate_id": "Step_3_Cand_23",
        "expression": "OR(Col_1,Col_4)",
        "target_row_index": len(problem.examples),
        "final_answer": "01011101",
        "seed_refs": ["S24"],
        "observation_refs": ["C25", "H25", "P3", "P6", "R2"],
        "candidate_refs": ["CP45", "CR46"],
    }
    step3_summary = next(
        step for step in grounded["step_summaries"] if step["step_id"] == "Step_3"
    )
    assert (
        step3_summary["materialized_column_bindings"][0]["expression"]
        == "OR(Col_1,Col_4)"
    )
    assert (
        step3_summary["materialized_column_bindings"][0]["target_value"] == "01011101"
    )


def test_runner_keeps_private_solver_diagnostics_separate(tmp_path) -> None:
    runner = ArtifactWritingRunner(
        rewrite_config=RewriteConfig(enabled=False),
        artifacts_root=tmp_path / "artifacts",
        logs_root=tmp_path / "logs",
    )
    result = runner.run(
        problem_id="step1",
        target_input="11110000",
        steps=[_step1_input()],
        run_id="diagnostics-run",
    )

    run_dir = result.paths.run_dir
    diagnostics = json.loads(
        (run_dir / "private" / "solver_diagnostics.json").read_text()
    )
    assert diagnostics == {
        "executed_steps": 1,
        "planned_steps": 1,
        "stop_reason": "observed_out_materialized_no_frontier",
    }

    public_artifact_paths = [
        run_dir / "status.json",
        run_dir / "grounded_problem_summary.json",
        run_dir / "steps" / "Step_1" / "input.json",
        run_dir / "steps" / "Step_1" / "observation.json",
        run_dir / "steps" / "Step_1" / "candidate_output.json",
        run_dir / "steps" / "Step_1" / "deduction.json",
        run_dir / "steps" / "Step_1" / "grounded_step_summary.json",
    ]
    for artifact_path in public_artifact_paths:
        text = artifact_path.read_text()
        assert "private_diagnostics" not in text
        assert "stop_reason" not in text
        assert "private_probe" not in text
        assert "probe_status" not in text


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
