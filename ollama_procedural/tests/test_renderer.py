"""Tests for phase packet rendering."""

from __future__ import annotations

from ollama_procedural.candidates import VisibleCandidate
from ollama_procedural.renderer import render_candidate_packet, render_observation_packet


def _candidate() -> VisibleCandidate:
    return VisibleCandidate(
        label="NOT_SHL_7",
        expression="NOT_SHL_7(IN)",
        values=["10101110", "00010010", "?"],
        operator="NOT_SHL",
        amount=7,
        is_on_formula=True,
        consumed_node_ids=(2, 3),
        source_node_ids=(2, 3),
    )


def test_observation_packet_is_candidate_blind_and_contains_patterns() -> None:
    packet = render_observation_packet(
        step_number=1,
        step_label="Step A",
        in_values=["10110001", "11110000", "10101010"],
        out_values=["10101110", "00010010", "?"],
        previous_steps={"Step Z": ["10110001", "11110000", "10101010"]},
        example_count=2,
    )
    assert "#### Current Visible Trace" in packet
    assert "Current-State Diff Columns" in packet
    assert "Explicit Pattern Summaries" in packet
    assert "Pattern P1:" in packet
    assert "Candidate Expression" not in packet
    assert "OUT b1..b0 -> IN" not in packet


def test_candidate_packet_uses_simplified_table_and_operator_definition() -> None:
    packet = render_candidate_packet(
        step_number=1,
        step_label="Step A",
        shown_candidates=[_candidate()],
        in_values=["10110001", "11110000", "10101010"],
        out_values=["10101110", "00010010", "?"],
        previous_steps={},
        previous_step_expressions={},
        example_count=2,
    )
    assert "#### Candidate Expression: NOT_SHL_7(IN)" in packet
    assert "| Row | IN | NOT_SHL_7(IN) |" in packet
    assert "**NOT_SHL_7**" in packet or "Pattern P1:" in packet
    assert "### Step A" in packet
    assert "Diff_Step A" not in packet


def test_candidate_packet_includes_pattern_summaries() -> None:
    packet = render_candidate_packet(
        step_number=1,
        step_label="Step A",
        shown_candidates=[_candidate()],
        in_values=["10110001", "11110000", "10101010"],
        out_values=["10101110", "00010010", "?"],
        previous_steps={},
        previous_step_expressions={},
        example_count=2,
    )
    assert "Pattern P1:" in packet
    assert "Secondary diff evidence:" in packet


def test_candidate_packet_avoids_repeating_global_in_to_out_patterns() -> None:
    candidate = VisibleCandidate(
        label="ROTL_5",
        expression="ROTL_5(IN)",
        values=["01110011", "01101111", "01000000"],
        operator="ROTL",
        amount=5,
        is_on_formula=True,
        consumed_node_ids=(1,),
        source_node_ids=(1,),
    )
    packet = render_candidate_packet(
        step_number=1,
        step_label="Step A",
        shown_candidates=[candidate],
        in_values=["10011011", "01111011", "00000010"],
        out_values=["10101011", "10110111", "?"],
        previous_steps={},
        previous_step_expressions={},
        example_count=2,
    )
    assert "ROTL_5(IN) b2..b0 -> OUT b2..b0" in packet
    assert "IN b5..b3 -> OUT b2..b0" not in packet
