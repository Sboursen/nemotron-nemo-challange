"""Private solver boundary tests."""

from __future__ import annotations

from ..investigation_loader import (
    load_investigation_problems,
    select_investigation_problems,
)
from ..private_solver import PrivateSolver, PrivateSolverConfig, PublicLayerBundle
from ..private_solver.formula_replay import build_visible_trace as private_build_trace
from ..private_solver.frontier_audit import (
    coverage_fallback_requests,
    is_public_observable_search_task,
)
from ..private_solver.public_input_builder import build_observation_input
from ..private_solver.stop_conditions import (
    PrebuiltLoopState,
    exhausted_prebuilt_steps,
    materialized_exact_observed_out_candidate,
    materialized_root_expression,
    no_materialization_and_no_visible_coverage,
)
from ..private_solver.trace_updater import (
    apply_materialized_candidates,
    diff_column_name,
    diff_values,
    next_column_name,
)
from ..contracts.schemas import (
    CandidateOutput,
    CandidateRecord,
    DeductionOutput,
    GroundedDeductionSummary,
    GroundedStepSummary,
    ObservationOutput,
    SymbolicJustification,
)
from ..pipeline import StepInput, StepResult
from ..runner import ArtifactWritingRunner
from ..runtime.adapter import build_runtime_problem_request
from ..runtime.visible_trace import build_visible_trace as runtime_build_trace
from ..seeds.coverage import CoverageRequirement
from ..observation.analyzer import analyze_observation


def _problem(problem_id: str):
    return select_investigation_problems(
        load_investigation_problems(), problem_id=problem_id
    )[0]


def _observed_out(problem):
    return [example.output_value for example in problem.examples] + ["?"]


def test_private_solver_solves_prebuilt_public_steps() -> None:
    problem = _problem("0031df9c")
    request = build_runtime_problem_request(problem)
    result = PrivateSolver(validate=True).solve_steps(request.steps)

    assert result.private_diagnostics == {
        "planned_steps": 1,
        "executed_steps": 1,
        "stop_reason": "root_materialized",
    }
    assert result.step_inputs == request.steps
    assert len(result.step_results) == 1
    assert result.validation_errors == []


def test_private_solver_accepts_config_and_public_layer_bundle() -> None:
    calls: list[str] = []

    def recording_analyzer(**kwargs):
        calls.append(kwargs["step_id"])
        return analyze_observation(**kwargs)

    solver = PrivateSolver(
        config=PrivateSolverConfig(validate=True),
        public_layers=PublicLayerBundle(analyze_observation=recording_analyzer),
    )
    result = solver.solve(_problem("0031df9c"))

    assert calls == ["Step_1"]
    assert result.validation_errors == []


def test_private_solver_solve_builds_public_trace_from_private_formula() -> None:
    problem = _problem("01e395d0")
    planned_trace = private_build_trace(problem)
    result = PrivateSolver(validate=True).solve(problem)

    assert [step.step_id for step in planned_trace.steps] == [
        "Step_1",
        "Step_2",
        "Step_3",
    ]
    assert [step.step_id for step in result.step_inputs] == [
        "Step_1",
        "Step_2",
        "Step_3",
    ]
    assert result.private_diagnostics["stop_reason"] == "root_materialized"
    assert all(
        step.columns["OUT"] == _observed_out(problem) for step in result.step_inputs
    )
    assert (
        planned_trace.steps[1].coverage_requirements[0].expression == "XOR(Col_2,Col_3)"
    )
    assert (
        planned_trace.steps[2].coverage_requirements[0].expression == "OR(Col_1,Col_4)"
    )
    assert len(result.step_results) == len(result.step_inputs)
    step1_observation = result.step_results[0].observation
    assert any(
        record.pattern_type == "shifted_slice_equality"
        for record in step1_observation.detector_records
    )
    assert any(
        record.pattern_type == "inverted_shifted_slice_equality"
        for record in step1_observation.detector_records
    )
    assert {
        "SHR_4(IN)",
        "ROTL_3(IN)",
        "NOT_SHL_7(IN)",
    }.issubset({seed.expression for seed in step1_observation.candidate_seeds})
    step1_materialized = {
        candidate.expression
        for candidate in result.step_results[0].candidate_output.candidates
        if candidate.candidate_id
        in result.step_results[0].deduction.materialized_candidate_ids
    }
    assert step1_materialized == {"SHR_4(IN)", "ROTL_3(IN)", "NOT_SHL_7(IN)"}
    assert result.step_inputs[1].columns["Col_1"]
    assert result.step_inputs[1].columns["Diff_Col_1_X_OUT"][-1] == "?"
    assert (
        result.step_results[1].materialized_column_bindings[0]["expression"]
        == "XOR(Col_2,Col_3)"
    )
    assert (
        result.step_results[2].materialized_column_bindings[0]["expression"]
        == "OR(Col_1,Col_4)"
    )


def test_runtime_visible_trace_is_only_a_private_solver_compatibility_wrapper() -> None:
    problem = _problem("0031df9c")
    try:
        runtime_build_trace(problem)
    except RuntimeError as exc:
        assert "PrivateSolver.solve" in str(exc)
    else:  # pragma: no cover - defensive assertion clarity
        raise AssertionError("runtime formula replay should be retired")


def test_private_solver_builds_public_observation_input_dto() -> None:
    problem = _problem("0031df9c")
    step_input = build_runtime_problem_request(problem).steps[0]
    observation_input = build_observation_input(step_input)

    assert observation_input.step_id == "Step_1"
    assert observation_input.columns["OUT"] == _observed_out(problem)
    assert observation_input.example_count == len(problem.examples)
    assert not {
        "gold_answer",
        "chosen_formula",
        "on_formula",
        "private_node_id",
        "hidden_intermediate_target",
    }.intersection(observation_input.__dataclass_fields__)


def test_private_frontier_audit_requires_public_observation_boundary() -> None:
    requirement = CoverageRequirement(
        expression="SHR_1(IN)",
        operator="SHR_1",
        arity=1,
        source_column_ids=["IN"],
    )
    step_input = StepInput(
        step_id="Step_1",
        columns={"IN": ["10101010", "11110000"], "OUT": ["01010101", "?"]},
        example_count=1,
        coverage_requirements=[requirement],
    )

    assert coverage_fallback_requests(step_input) == []
    assert coverage_fallback_requests(
        step_input,
        public_observation_completed=True,
    ) == [requirement]


def test_private_frontier_audit_drops_non_public_probe_discoveries() -> None:
    columns = {
        "IN": ["10101010", "11110000"],
        "OUT": ["01010101", "?"],
        "Col_1": ["00000000", "11111111"],
        "Col_2": ["11110000", "00001111"],
        "Diff_Col_1_X_OUT": ["01010101", "?"],
    }
    safe_requirement = CoverageRequirement(
        expression="XOR(Col_1,Col_2)",
        operator="XOR",
        arity=2,
        source_column_ids=["Col_1", "Col_2"],
    )
    private_alias_requirement = CoverageRequirement(
        expression="XOR(U1,IN)",
        operator="XOR",
        arity=2,
        source_column_ids=["U1", "IN"],
    )
    diff_requirement = CoverageRequirement(
        expression="XOR(Diff_Col_1_X_OUT,IN)",
        operator="XOR",
        arity=2,
        source_column_ids=["Diff_Col_1_X_OUT", "IN"],
    )
    nested_requirement = CoverageRequirement(
        expression="XOR(SHR_1(IN),Col_1)",
        operator="XOR",
        arity=2,
        source_column_ids=["SHR_1(IN)", "Col_1"],
    )

    assert is_public_observable_search_task(
        safe_requirement,
        columns,
        step_id="Step_2",
    )
    assert not is_public_observable_search_task(
        private_alias_requirement,
        columns,
        step_id="Step_2",
    )
    assert not is_public_observable_search_task(
        diff_requirement,
        columns,
        step_id="Step_2",
    )
    assert not is_public_observable_search_task(
        nested_requirement,
        columns,
        step_id="Step_2",
    )

    step_input = StepInput(
        step_id="Step_2",
        columns=columns,
        example_count=1,
        coverage_requirements=[
            safe_requirement,
            private_alias_requirement,
            diff_requirement,
            nested_requirement,
        ],
    )

    assert coverage_fallback_requests(
        step_input,
        public_observation_completed=True,
    ) == [safe_requirement]


def test_private_solver_trace_update_helpers_use_public_col_and_diff_names() -> None:
    columns = {"IN": [], "OUT": [], "Col_1": [], "Diff_Col_1_X_OUT": []}

    assert next_column_name(columns) == "Col_2"
    assert diff_column_name("Col_2") == "Diff_Col_2_X_OUT"
    assert diff_values(
        ["10101010", "11110000", "00001111"],
        ["00101010", "11111111", "?"],
        2,
    ) == ["10000000", "00001111", "?"]


def _candidate_record(
    candidate_id: str,
    *,
    expression: str = "SHR_1(IN)",
    values: list[str],
    target_value: str = "10101010",
    matched_rows: list[str] | None = None,
    excluded_rows: list[str] | None = None,
) -> CandidateRecord:
    return CandidateRecord(
        candidate_id=candidate_id,
        label="Candidate 1",
        expression=expression,
        seed_refs=["S1"],
        observation_refs=["P1"],
        candidate_refs=["CP1"],
        matched_rows=matched_rows or [],
        excluded_rows=excluded_rows or [],
        matched_examples=[],
        excluded_examples=[],
        symbolic_relation="candidate behavior is compared row-by-row against OUT",
        fit_explanation="candidate behavior is summarized from public evidence",
        materialization_value="would expose a grounded intermediate",
        materialization_value_summary={
            "visible_trace_value": values,
            "candidate_target_value": target_value,
        },
    )


def test_apply_materialized_candidates_creates_public_col_and_diff() -> None:
    updated = apply_materialized_candidates(
        columns={
            "IN": ["00000000", "11111111", "10101010"],
            "OUT": ["00001111", "11110000", "?"],
        },
        candidate_output=CandidateOutput(
            step_id="Step_1",
            candidate_pattern_records=[],
            candidate_relation_records=[],
            candidates=[
                _candidate_record(
                    "Step_1_Cand_1",
                    values=["00000111", "11110000"],
                    target_value="01010101",
                )
            ],
        ),
        deduction=DeductionOutput(
            step_id="Step_1",
            materialized_candidate_ids=["Step_1_Cand_1"],
            rejected_candidate_ids=[],
            candidate_decisions=[],
            materialization_groups=[],
            symbolic_justification=SymbolicJustification(
                observation_refs=[], candidate_refs=[], statement=""
            ),
        ),
        example_count=2,
    )

    assert updated["Col_1"] == ["00000111", "11110000", "01010101"]
    assert updated["Diff_Col_1_X_OUT"] == ["00001000", "00000000", "?"]


def _empty_observation(step_id: str) -> ObservationOutput:
    return ObservationOutput(
        step_id=step_id,
        step_kind="unary" if step_id == "Step_1" else "composition",
        detector_records=[],
        relation_records=[],
        pattern_claims=[],
        operation_hypotheses=[],
        candidate_seeds=[],
    )


def _empty_grounded_summary(step_id: str) -> GroundedStepSummary:
    return GroundedStepSummary(
        step_id=step_id,
        observations=[],
        candidate_summaries=[],
        deduction_summary=GroundedDeductionSummary(
            materialized_ids=[],
            rejected_ids=[],
            group_summaries=[],
            justification="",
        ),
        materialized_columns=[],
    )


class RecordingSolver(PrivateSolver):
    def __init__(self):
        super().__init__(validate=False)
        self.seen_columns: list[dict[str, list[str]]] = []

    def run_step(self, step_input: StepInput) -> StepResult:
        self.seen_columns.append(step_input.columns)
        candidate_output = CandidateOutput(
            step_id=step_input.step_id,
            candidate_pattern_records=[],
            candidate_relation_records=[],
            candidates=[],
        )
        deduction = DeductionOutput(
            step_id=step_input.step_id,
            materialized_candidate_ids=[],
            rejected_candidate_ids=[],
            candidate_decisions=[],
            materialization_groups=[],
            symbolic_justification=SymbolicJustification(
                observation_refs=[], candidate_refs=[], statement=""
            ),
        )
        if step_input.step_id == "Step_1":
            candidate_output = CandidateOutput(
                step_id="Step_1",
                candidate_pattern_records=[],
                candidate_relation_records=[],
                candidates=[
                    _candidate_record(
                        "Step_1_Cand_1",
                        values=["00000111", "11110000"],
                        target_value="01010101",
                    )
                ],
            )
            deduction = DeductionOutput(
                step_id="Step_1",
                materialized_candidate_ids=["Step_1_Cand_1"],
                rejected_candidate_ids=[],
                candidate_decisions=[],
                materialization_groups=[],
                symbolic_justification=SymbolicJustification(
                    observation_refs=[], candidate_refs=[], statement=""
                ),
            )
        return StepResult(
            observation=_empty_observation(step_input.step_id),
            candidate_output=candidate_output,
            deduction=deduction,
            grounded_summary=_empty_grounded_summary(step_input.step_id),
        )


def test_private_solver_uses_updated_visible_trace_for_next_step() -> None:
    solver = RecordingSolver()
    result = solver.solve_steps(
        [
            StepInput(
                step_id="Step_1",
                columns={
                    "IN": ["00000000", "11111111", "10101010"],
                    "OUT": ["00001111", "11110000", "?"],
                },
                example_count=2,
            ),
            StepInput(
                step_id="Step_2",
                columns={"IN": [], "OUT": [], "Col_99": ["private"]},
                example_count=2,
            ),
        ]
    )

    assert result.step_inputs[1].columns == solver.seen_columns[1]
    assert "Col_99" not in result.step_inputs[1].columns
    assert result.step_inputs[1].columns["Col_1"] == [
        "00000111",
        "11110000",
        "01010101",
    ]
    assert result.step_inputs[1].columns["Diff_Col_1_X_OUT"] == [
        "00001000",
        "00000000",
        "?",
    ]


def test_private_solver_prebuilt_stop_condition() -> None:
    assert exhausted_prebuilt_steps(
        PrebuiltLoopState(completed_steps=2, planned_steps=2)
    )
    assert not exhausted_prebuilt_steps(
        PrebuiltLoopState(completed_steps=1, planned_steps=2)
    )


def test_stop_condition_detects_materialized_private_root_expression() -> None:
    candidate_output = CandidateOutput(
        step_id="Step_2",
        candidate_pattern_records=[],
        candidate_relation_records=[],
        candidates=[
            _candidate_record(
                "Step_2_Cand_1",
                expression="XOR(Col_2,Col_1)",
                values=["00000000"],
            )
        ],
    )
    deduction = DeductionOutput(
        step_id="Step_2",
        materialized_candidate_ids=["Step_2_Cand_1"],
        rejected_candidate_ids=[],
        candidate_decisions=[],
        materialization_groups=[],
        symbolic_justification=SymbolicJustification(
            observation_refs=[], candidate_refs=[], statement=""
        ),
    )

    assert materialized_root_expression(
        candidate_output=candidate_output,
        deduction=deduction,
        root_expression="XOR(Col_1,Col_2)",
    )


def test_stop_condition_detects_exact_observed_out_with_no_frontier() -> None:
    candidate_output = CandidateOutput(
        step_id="Step_3",
        candidate_pattern_records=[],
        candidate_relation_records=[],
        candidates=[
            _candidate_record(
                "Step_3_Cand_1",
                values=["00000000", "11111111"],
                matched_rows=["Row_0", "Row_1"],
                excluded_rows=[],
            )
        ],
    )
    deduction = DeductionOutput(
        step_id="Step_3",
        materialized_candidate_ids=["Step_3_Cand_1"],
        rejected_candidate_ids=[],
        candidate_decisions=[],
        materialization_groups=[],
        symbolic_justification=SymbolicJustification(
            observation_refs=[], candidate_refs=[], statement=""
        ),
    )

    assert materialized_exact_observed_out_candidate(
        candidate_output=candidate_output,
        deduction=deduction,
        example_count=2,
    )


def test_stop_condition_detects_no_materialization_and_no_visible_coverage() -> None:
    deduction = DeductionOutput(
        step_id="Step_2",
        materialized_candidate_ids=[],
        rejected_candidate_ids=[],
        candidate_decisions=[],
        materialization_groups=[],
        symbolic_justification=SymbolicJustification(
            observation_refs=[], candidate_refs=[], statement=""
        ),
    )
    requirement = CoverageRequirement(
        expression="XOR(Col_1,Col_2)",
        operator="XOR",
        arity=2,
        source_column_ids=["Col_1", "Col_2"],
    )

    assert no_materialization_and_no_visible_coverage(
        deduction=deduction,
        next_coverage_requirements=[requirement],
        columns={"IN": [], "OUT": [], "Col_1": []},
    )
    assert not no_materialization_and_no_visible_coverage(
        deduction=deduction,
        next_coverage_requirements=[requirement],
        columns={"IN": [], "OUT": [], "Col_1": [], "Col_2": []},
    )


class EarlyStopSolver(PrivateSolver):
    def __init__(self):
        super().__init__(validate=False)
        self.seen_steps: list[str] = []

    def run_step(self, step_input: StepInput) -> StepResult:
        self.seen_steps.append(step_input.step_id)
        candidate_output = CandidateOutput(
            step_id=step_input.step_id,
            candidate_pattern_records=[],
            candidate_relation_records=[],
            candidates=[
                _candidate_record(
                    "Step_1_Cand_1",
                    expression="XOR(Col_1,Col_2)",
                    values=["00000000"],
                )
            ],
        )
        deduction = DeductionOutput(
            step_id=step_input.step_id,
            materialized_candidate_ids=["Step_1_Cand_1"],
            rejected_candidate_ids=[],
            candidate_decisions=[],
            materialization_groups=[],
            symbolic_justification=SymbolicJustification(
                observation_refs=[], candidate_refs=[], statement=""
            ),
        )
        return StepResult(
            observation=_empty_observation(step_input.step_id),
            candidate_output=candidate_output,
            deduction=deduction,
            grounded_summary=_empty_grounded_summary(step_input.step_id),
        )


def test_private_solver_stops_when_root_materializes() -> None:
    requirement = CoverageRequirement(
        expression="XOR(Col_1,Col_2)",
        operator="XOR",
        arity=2,
        source_column_ids=["Col_1", "Col_2"],
    )
    solver = EarlyStopSolver()
    result = solver.solve_steps(
        [
            StepInput(
                step_id="Step_1",
                columns={
                    "IN": ["00000000", "10101010"],
                    "OUT": ["00000000", "?"],
                    "Col_1": ["00000000", "10101010"],
                    "Col_2": ["00000000", "10101010"],
                },
                example_count=1,
            ),
            StepInput(
                step_id="Step_2",
                columns={"IN": [], "OUT": []},
                example_count=1,
                coverage_requirements=[requirement],
            ),
        ]
    )

    assert solver.seen_steps == ["Step_1"]
    assert [step.step_id for step in result.step_inputs] == ["Step_1"]
    assert result.private_diagnostics["stop_reason"] == "root_materialized"


def test_artifact_runner_uses_private_solver_boundary(tmp_path) -> None:
    runner = ArtifactWritingRunner(
        artifacts_root=tmp_path / "artifacts",
        logs_root=tmp_path / "logs",
    )

    assert isinstance(runner.private_solver, PrivateSolver)
    assert not hasattr(runner, "pipeline")
