from __future__ import annotations

from procedural_reasoner.cot_renderer import FinalCotStep, render_final_cot
from procedural_reasoner.evidence import build_trace_snapshot
from procedural_reasoner.step_state import (
    GroundedCandidateSummaryRecord,
    GroundedDeductionSummaryRecord,
    GroundedMaterializedColumnRecord,
    GroundedObservationRecord,
    GroundedStepSummaryRecord,
    RewriteStepRecord,
    VisibleColumnRecord,
    build_step_identity,
)


def _col(
    name: str,
    values: list[str],
    idx: int = 1,
    *,
    expression: str | None = None,
) -> VisibleColumnRecord:
    return VisibleColumnRecord(
        column_id=name,
        expression=expression or f"{name}(IN)",
        raw_expression=expression or f"{name}(IN)",
        rows=tuple(values),
        produced_by_step_id="Step_1",
        consumed_node_ids=(idx,),
        source_column_ids=("IN",),
        creation_index=idx,
        diff_column_id=f"Diff_{name}_X_OUT",
    )


def _grounded_summary(
    step_id: str, *columns: GroundedMaterializedColumnRecord
) -> GroundedStepSummaryRecord:
    return GroundedStepSummaryRecord(
        step_id=step_id,
        observations=(
            GroundedObservationRecord(
                entry_id="C1",
                kind="pattern_claim",
                name="",
                evidence_refs=("P1",),
                summary=f"{step_id} keeps the visible mismatch grounded.",
                matched_examples=(
                    "Row_0: source `01010001` vs target `11011101` observed `01 -> 11`",
                ),
                excluded_examples=(),
                exception_analysis="Row_1 still needs additional repair.",
                implication_for_search="Keep the visible transformation family active.",
            ),
        ),
        candidate_summaries=(
            GroundedCandidateSummaryRecord(
                candidate_id=f"{step_id}_Cand_1",
                label="NOT_SHL_7",
                expression="NOT_SHL_7(IN)",
                observation_refs=("C1",),
                candidate_refs=("CR1",),
                summary="The grounded candidate preserves the upper-slice behavior.",
                matched_examples=(
                    "Row_0: candidate `10101110` vs target `11011101` because upper bits stay aligned",
                ),
                excluded_examples=(),
                exception_analysis="A second operator is still needed.",
                implication_for_search="Retain the candidate for materialization.",
            ),
        ),
        deduction_summary=GroundedDeductionSummaryRecord(
            summary=f"{step_id} materializes the grounded eligible set.",
            matched_examples=(
                "Row_0: candidate `1` vs target `1` because the visible trace agrees",
            ),
            excluded_examples=(),
            exception_analysis="No grounded blocker remains at this step.",
            implication_for_search="Commit the eligible candidate outputs as visible columns.",
            materialized_candidate_ids=(f"{step_id}_Cand_1",),
        ),
        materialized_columns=tuple(columns),
    )


def _step(
    *,
    step_number: int,
    materialized_columns: list[VisibleColumnRecord] | None = None,
    narrated_materialized_columns: list[VisibleColumnRecord] | None = None,
    rewrite_step: RewriteStepRecord | None = None,
) -> FinalCotStep:
    step = build_step_identity(step_number)
    narrated_columns = narrated_materialized_columns or []
    grounded_columns = tuple(
        GroundedMaterializedColumnRecord(
            column_id=column.column_id,
            candidate_id=f"{step.token}_Cand_{index}",
            expression=column.expression,
            source_column_ids=column.source_column_ids,
            diff_column_id=column.diff_column_id,
            target_value=column.rows[-1],
        )
        for index, column in enumerate(narrated_columns, start=1)
    )
    return FinalCotStep(
        step_id=step.token,
        trace_snapshot=build_trace_snapshot(
            step,
            in_values=["01010001", "11000011", "10101010"],
            out_values=["00000000", "10000000", "?"],
            materialized_columns=materialized_columns or [],
            example_count=2,
        ),
        materialized_columns=tuple(narrated_columns),
        grounded_step_summary=_grounded_summary(step.token, *grounded_columns),
        rewrite_step=rewrite_step,
    )


def _step_block(cot: str, step_token: str) -> str:
    start = cot.index(f"### {step_token}")
    next_start = cot.find("\n\n### ", start + 1)
    return cot[start:] if next_start == -1 else cot[start:next_start]


def test_render_final_cot_uses_phase09_outer_frame() -> None:
    step_1_cols = [
        _col(
            "Col_1", ["11111110", "01111111", "11111111"], 1, expression="NOT_SHL_7(IN)"
        ),
        _col("Col_2", ["10100010", "10000110", "01101000"], 2, expression="SHL_1(IN)"),
    ]
    cot = render_final_cot(
        target_input="10101010",
        steps=[
            _step(
                step_number=1,
                materialized_columns=[],
                narrated_materialized_columns=step_1_cols,
            ),
            _step(
                step_number=2,
                materialized_columns=step_1_cols,
                narrated_materialized_columns=[
                    _col(
                        "Col_3",
                        ["00000000", "10000000", "10010111"],
                        3,
                        expression="XOR(Col_2, Col_1)",
                    ),
                ],
            ),
        ],
        formula_assembly="The grounded formula applies the materialized columns in order.",
        final_answer="\\boxed{10010111}",
        rewritten_target_problem="Use the grounded steps to derive the target output.",
    )

    assert cot.startswith("### Target_Problem\n\n")
    assert "### Step_1" in cot
    assert "### Step_2" in cot
    assert "#### Visible_Trace" in cot
    assert "#### Candidate_Evaluation" in cot
    assert "#### Materialization_Decision" in cot
    assert "#### Materialized_Columns" in cot
    assert "### Formula_Assembly" in cot
    assert "### Target_Calculation" in cot
    assert cot.strip().endswith("### Final_Answer\n\n\\boxed{10010111}")


def test_render_final_cot_uses_full_visible_snapshot_without_step_column_aliasing() -> (
    None
):
    step_1_cols = [
        _col(
            "Col_1", ["11111110", "01111111", "11111111"], 1, expression="NOT_SHL_7(IN)"
        ),
        _col("Col_2", ["10100010", "10000110", "01101000"], 2, expression="SHL_1(IN)"),
    ]
    cot = render_final_cot(
        target_input="10101010",
        steps=[
            _step(
                step_number=1,
                materialized_columns=[],
                narrated_materialized_columns=step_1_cols,
            ),
            _step(
                step_number=2,
                materialized_columns=step_1_cols,
                narrated_materialized_columns=[
                    _col(
                        "Col_3",
                        ["00000000", "10000000", "10010111"],
                        3,
                        expression="XOR(Col_2, Col_1)",
                    ),
                ],
            ),
        ],
        formula_assembly="Grounded formula assembly.",
        final_answer="\\boxed{10010111}",
    )

    assert "| Row | IN | OUT |" in _step_block(cot, "Step_1")
    step_2_block = _step_block(cot, "Step_2")
    assert (
        "| Row | IN | OUT | Col_1 | Col_2 | Diff_Col_1_X_OUT | Diff_Col_2_X_OUT |"
        in step_2_block
    )
    assert "Step_A" not in cot
    assert "Diff_Step" not in cot
    assert "#### Current Visible Trace" not in cot
    assert "#### Candidate Evaluations" not in cot


def test_render_final_cot_lists_materialized_columns_and_target_calculation_in_order() -> (
    None
):
    step_1_cols = [
        _col(
            "Col_1", ["11111110", "01111111", "11111111"], 1, expression="NOT_SHL_7(IN)"
        ),
        _col("Col_2", ["10100010", "10000110", "01101000"], 2, expression="SHL_1(IN)"),
    ]
    final_col = _col(
        "Col_3", ["00000000", "10000000", "10010111"], 3, expression="XOR(Col_2, Col_1)"
    )
    cot = render_final_cot(
        target_input="10101010",
        steps=[
            _step(
                step_number=1,
                materialized_columns=[],
                narrated_materialized_columns=step_1_cols,
            ),
            _step(
                step_number=2,
                materialized_columns=step_1_cols,
                narrated_materialized_columns=[final_col],
            ),
        ],
        formula_assembly="Grounded formula assembly.",
        final_answer="\\boxed{10010111}",
    )

    assert "`Col_1`" in cot
    assert "`Col_2`" in cot
    assert "`Col_3`" in cot
    assert "- Step_1 / Col_1: `NOT_SHL_7(IN)` -> `11111111`" in cot
    assert "- Step_1 / Col_2: `SHL_1(IN)` -> `01101000`" in cot
    assert "- Step_2 / Col_3: `XOR(Col_2, Col_1)` -> `10010111`" in cot


def test_render_final_cot_uses_rewrite_sections_when_available() -> None:
    step = _step(
        step_number=1,
        narrated_materialized_columns=[
            _col(
                "Col_1",
                ["11111110", "01111111", "11111111"],
                1,
                expression="NOT_SHL_7(IN)",
            )
        ],
        rewrite_step=RewriteStepRecord(
            step_id="Step_1",
            observations="Rewrite observations.",
            candidate_evaluation="Rewrite candidate evaluation.",
            materialization_decision="Rewrite materialization decision.",
        ),
    )
    cot = render_final_cot(
        target_input="10101010",
        steps=[step],
        formula_assembly="Rewrite formula assembly.",
        final_answer="\\boxed{11111111}",
        rewritten_target_problem="Rewrite target problem.",
    )

    assert "Rewrite target problem." in cot
    assert "Rewrite observations." in cot
    assert "Rewrite candidate evaluation." in cot
    assert "Rewrite materialization decision." in cot
    assert "Rewrite formula assembly." in cot
