from __future__ import annotations

from procedural_reasoner.candidates import VisibleCandidate
from procedural_reasoner.llm_renderer import (
    render_llm_candidate_packet,
    render_llm_observation_packet,
    summarize_patterns,
)
from procedural_reasoner.step_state import VisibleColumnRecord


def _col(name: str, values: list[str], idx: int = 1) -> VisibleColumnRecord:
    return VisibleColumnRecord(
        column_id=name,
        expression=f"{name}(IN)",
        raw_expression=f"{name}(IN)",
        rows=tuple(values),
        produced_by_step_id="Step_1",
        consumed_node_ids=(idx,),
        source_column_ids=("IN",),
        creation_index=idx,
        diff_column_id=f"Diff_{name}_X_OUT",
    )


def _visible_candidate() -> VisibleCandidate:
    return VisibleCandidate(
        label="NOT_SHL_7",
        expression="NOT_SHL_7(IN)",
        rows=["00000000", "00000000", "?"],
        operator="NOT_SHL",
        amount=7,
        is_on_formula=True,
        consumed_node_ids=(1, 2),
        source_node_ids=(1, 2),
    )


def test_summarize_patterns_returns_explicit_pattern_lines() -> None:
    lines = summarize_patterns(
        {"IN": ["01010001", "11000011"], "OUT": ["01010001", "11000011"]},
        example_count=2,
    )
    assert lines
    assert lines[0].startswith("Pattern P")


def test_render_llm_observation_packet() -> None:
    packet = render_llm_observation_packet(
        step_number=1,
        step_label="Step 1",
        in_values=["10110001", "11110000", "10101010"],
        out_values=["10101110", "00010010", "?"],
        materialized_columns=[_col("Col_1", ["01010001", "11000011", "10101010"])],
        example_count=2,
    )
    assert "#### Step_1" in packet
    assert "Target step label: `Step_1`" not in packet
    assert "Target step expression: `ROTL_1(Col_1)`" not in packet
    assert "Current Visible Trace" in packet
    assert "Diff_Col_1_X_OUT" in packet
    assert "Pattern P1:" in packet
    assert "Candidate Expression" not in packet


def test_render_llm_candidate_packet() -> None:
    packet = render_llm_candidate_packet(
        step_number=1,
        step_label="Step A",
        shown_candidates=[_visible_candidate()],
        in_values=["10011011", "01111011", "00000010"],
        out_values=["10101011", "10110111", "?"],
        materialized_columns=[],
        example_count=2,
    )
    assert "#### Step_1" in packet
    assert "Target step label: `Step_1`" not in packet
    assert "Target step expression: `NOT_SHL_7(IN)`" not in packet
    assert "#### Candidate ID: `Step_1_Cand_1`" in packet
    assert "Label: `NOT_SHL_7`" in packet
    assert "Expression: `NOT_SHL_7(IN)`" in packet
    assert "Pattern CP1:" in packet
    assert "Relation CR1" in packet
