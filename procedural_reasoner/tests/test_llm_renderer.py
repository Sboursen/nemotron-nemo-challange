from __future__ import annotations

from procedural_reasoner.candidates import VisibleCandidate
from procedural_reasoner.llm_renderer import (
    render_llm_candidate_packet,
    render_llm_observation_packet,
    summarize_patterns,
)


def _visible_candidate() -> VisibleCandidate:
    return VisibleCandidate(
        label="NOT_SHL_7",
        expression="NOT_SHL_7(IN)",
        values=["00000000", "00000000", "?"],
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
        step_number=2,
        step_label="Step B",
        in_values=["01010001", "11000011", "10101010"],
        out_values=["00000000", "10000000", "?"],
        previous_steps={"Step_A": ["01010001", "11000011", "10101010"]},
        example_count=2,
        target_expression="ROTL_1(Step_A)",
    )
    assert "#### Step_B" in packet
    assert "Target step label: `Step_B`" not in packet
    assert "Target step expression: `ROTL_1(Step_A)`" not in packet
    assert "Current Visible Trace" in packet
    assert "Diff_Step_A_OUT" in packet
    assert "Pattern P1:" in packet
    assert "Candidate Expression" not in packet


def test_render_llm_candidate_packet() -> None:
    packet = render_llm_candidate_packet(
        step_number=1,
        step_label="Step A",
        shown_candidates=[_visible_candidate()],
        in_values=["01010001", "11000011", "10101010"],
        out_values=["00000000", "10000000", "?"],
        previous_steps={},
        example_count=2,
        target_expression="NOT_SHL_7(IN)",
    )
    assert "#### Step_A" in packet
    assert "Target step label: `Step_A`" not in packet
    assert "Target step expression: `NOT_SHL_7(IN)`" not in packet
    assert "#### Candidate Label: `NOT_SHL_7`" in packet
    assert "Expression: `NOT_SHL_7(IN)`" in packet
    assert "Pattern CP1:" in packet
    assert "Relation CR1" in packet
