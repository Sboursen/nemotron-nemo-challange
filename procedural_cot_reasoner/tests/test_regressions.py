"""Broader public/private regression coverage."""

from __future__ import annotations

from dataclasses import asdict
import json

import pytest

from ..core.bit_ops import xor_bits
from ..core.evaluator import Evaluator
from ..core.formula import parse_formula
from ..grounding.final_answer import derive_public_final_answer_path
from ..investigation_loader import (
    load_investigation_problems,
    select_investigation_problems,
)
from ..pipeline import Pipeline, StepInput
from ..private_solver import PrivateSolver
from ..rewrite.adapter import RewriteConfig
from ..runner import ArtifactWritingRunner
from ..runtime.models import InvestigationExample, InvestigationProblem


def _problem(problem_id: str) -> InvestigationProblem:
    return select_investigation_problems(
        load_investigation_problems(), problem_id=problem_id
    )[0]


def _synthetic_problem(
    *,
    problem_id: str,
    formula: str,
    inputs: list[str],
    target: str,
) -> InvestigationProblem:
    node = parse_formula(formula)
    outputs = Evaluator(inputs).evaluate_formula(node)
    gold_answer = Evaluator([*inputs, target]).evaluate_formula(node)[-1]
    return InvestigationProblem(
        id=problem_id,
        examples=[
            InvestigationExample(input_value=input_value, output_value=output_value)
            for input_value, output_value in zip(inputs, outputs, strict=True)
        ],
        target=target,
        gold_answer=gold_answer,
        phase_label="synthetic_regression",
        chosen_formula=formula,
    )


def _assert_public_solver_result(problem: InvestigationProblem) -> dict[str, object]:
    result = PrivateSolver(validate=True).solve(problem)
    assert result.validation_errors == []
    observed_out = [example.output_value for example in problem.examples] + ["?"]
    assert [step.columns["OUT"] for step in result.step_inputs] == [
        observed_out for _ in result.step_inputs
    ]
    final_path = derive_public_final_answer_path(
        step_inputs=result.step_inputs,
        step_results=result.step_results,
    )
    assert final_path["source"] == "materialized_public_column"
    assert final_path["final_answer"] == problem.gold_answer
    assert result.private_diagnostics["stop_reason"] in {
        "root_materialized",
        "observed_out_materialized_no_frontier",
        "prebuilt_steps_exhausted",
    }

    public_payload = json.dumps(
        {
            "step_inputs": [asdict(step_input) for step_input in result.step_inputs],
            "step_results": [
                asdict(step_result) for step_result in result.step_results
            ],
        },
        sort_keys=True,
    )
    assert "U1" not in public_payload
    assert "U2" not in public_payload
    assert '"chosen_formula"' not in public_payload
    assert '"gold_answer"' not in public_payload
    assert '"private_node_id"' not in public_payload
    return final_path


@pytest.mark.parametrize(
    ("problem_id", "expected_steps", "expected_expression", "expected_stop_reason"),
    [
        ("0031df9c", ["Step_1"], "ROTL_6(IN)", "root_materialized"),
        ("00066667", ["Step_1", "Step_2"], "XOR(Col_1,Col_2)", "root_materialized"),
        (
            "000b53cf",
            ["Step_1", "Step_2"],
            "CHOICE(Col_2,Col_1,Col_3)",
            "observed_out_materialized_no_frontier",
        ),
        ("01d894fb", ["Step_1", "Step_2"], "AND(Col_1,Col_2)", "root_materialized"),
        (
            "004ef7c7",
            ["Step_1", "Step_2", "Step_3"],
            "OR(Col_1,Col_4)",
            "root_materialized",
        ),
    ],
)
def test_investigation_regressions_cover_key_formula_shapes(
    problem_id: str,
    expected_steps: list[str],
    expected_expression: str,
    expected_stop_reason: str,
) -> None:
    problem = _problem(problem_id)
    result = PrivateSolver(validate=True).solve(problem)
    final_path = derive_public_final_answer_path(
        step_inputs=result.step_inputs,
        step_results=result.step_results,
    )

    assert result.validation_errors == []
    assert [step.step_id for step in result.step_inputs] == expected_steps
    assert result.private_diagnostics["stop_reason"] == expected_stop_reason
    assert final_path["expression"] == expected_expression
    assert final_path["final_answer"] == problem.gold_answer


def test_composition_only_public_step_regression() -> None:
    col_1 = ["00001111", "11110000", "10101010", "01010101"]
    col_2 = ["00110011", "01010101", "11110000", "00001111"]
    out_values = [
        xor_bits(left, right) for left, right in zip(col_1, col_2, strict=True)
    ]
    step_result = Pipeline(
        validate=True, rewrite_config=RewriteConfig(enabled=False)
    ).run_step(
        StepInput(
            step_id="Step_2",
            columns={
                "IN": ["00000000"] * 5,
                "OUT": [*out_values, "?"],
                "Col_1": [*col_1, "11111111"],
                "Col_2": [*col_2, "00000000"],
            },
            example_count=4,
        )
    )

    assert step_result.validation_errors == []
    assert [seed.expression for seed in step_result.observation.candidate_seeds] == [
        "XOR(Col_1,Col_2)"
    ]
    assert [
        candidate.expression for candidate in step_result.candidate_output.candidates
    ] == ["XOR(Col_1,Col_2)"]
    assert step_result.deduction.materialized_candidate_ids == ["Step_2_Cand_1"]


def test_no_useful_slice_evidence_uses_coverage_only_fallback_honestly() -> None:
    problem = _synthetic_problem(
        problem_id="coverage-only-unary",
        formula="SHR1(IN)",
        inputs=["10101010"],
        target="11110000",
    )
    result = PrivateSolver(validate=True).solve(problem)
    step_result = result.step_results[0]
    final_path = derive_public_final_answer_path(
        step_inputs=result.step_inputs,
        step_results=result.step_results,
    )

    assert result.validation_errors == []
    assert step_result.observation.detector_records == []
    assert [
        (seed.expression, seed.seed_kind, seed.coverage_required)
        for seed in step_result.observation.candidate_seeds
    ] == [("SHR_1(IN)", "coverage", True)]
    assert step_result.deduction.materialized_candidate_ids == ["Step_1_Cand_1"]
    assert final_path["final_answer"] == problem.gold_answer


def test_repeated_equivalent_subexpression_regression_reaches_public_root() -> None:
    problem = _synthetic_problem(
        problem_id="repeated-equivalent-subexpression",
        formula="XOR(SHL1(IN),SHL1(IN))",
        inputs=["00000001", "11110000", "10101010"],
        target="11001100",
    )
    final_path = _assert_public_solver_result(problem)

    assert final_path["expression"] == "XOR(Col_1,Col_1)"
    assert final_path["final_answer"] == "00000000"


def test_runner_regressions_cover_rewrite_disabled_and_fake_client_enabled(
    tmp_path,
) -> None:
    disabled_problem = _problem("0031df9c")
    disabled_runner = ArtifactWritingRunner(
        rewrite_config=RewriteConfig(enabled=False),
        artifacts_root=tmp_path / "disabled-artifacts",
        logs_root=tmp_path / "disabled-logs",
    )
    disabled_result = disabled_runner.run_problem(
        disabled_problem,
        run_id="rewrite-disabled-regression",
    )
    disabled_summary = json.loads(
        (disabled_result.paths.run_dir / "grounded_problem_summary.json").read_text()
    )
    assert disabled_summary["final_answer"] == disabled_problem.gold_answer
    assert "## Final Answer" in disabled_result.pipeline_result.final_text

    class PublicTokenRewriteClient:
        def rewrite_markdown(self, *, prompt: str, summary) -> str:
            assert "GroundedProblemSummary" in prompt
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
                lines.extend(step_summary.deduction_summary.materialized_ids)
                lines.extend(step_summary.deduction_summary.rejected_ids)
                for group in step_summary.deduction_summary.groups:
                    lines.append(str(group["group_id"]))
            lines.append(str(summary.final_answer_path.get("candidate_id", "")))
            lines.append(str(summary.final_answer_path.get("column_id", "")))
            lines.append(f"Answer: {summary.final_answer}")
            return "\n".join(lines)

    enabled_problem = _problem("00066667")
    enabled_runner = ArtifactWritingRunner(
        rewrite_config=RewriteConfig(enabled=True),
        rewrite_client=PublicTokenRewriteClient(),
        artifacts_root=tmp_path / "enabled-artifacts",
        logs_root=tmp_path / "enabled-logs",
    )
    enabled_result = enabled_runner.run_problem(
        enabled_problem,
        run_id="rewrite-client-regression",
    )
    enabled_summary = json.loads(
        (enabled_result.paths.run_dir / "grounded_problem_summary.json").read_text()
    )
    assert enabled_summary["final_answer"] == enabled_problem.gold_answer
    assert enabled_result.pipeline_result.final_text.startswith("# rewritten 00066667")
