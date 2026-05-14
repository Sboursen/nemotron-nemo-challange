"""Tests for phase packet rendering."""

from __future__ import annotations

from dataclasses import replace

from procedural_reasoner.candidates import VisibleCandidate
from procedural_reasoner.evidence import build_candidate_evidence_bundle
from procedural_reasoner.renderer import (
    render_candidate_packet,
    render_candidate_packet_from_records,
    render_observation_packet,
)
from procedural_reasoner.step_state import CandidateRecord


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
        previous_steps={"Step_Z": ["10110001", "11110000", "10101010"]},
        example_count=2,
        target_expression="NOT_SHL_7(IN)",
    )
    assert "#### Step_A" in packet
    assert "#### Active Target Metadata" not in packet
    assert "Target step label: `Step_A`" not in packet
    assert "Target step expression: `NOT_SHL_7(IN)`" not in packet
    assert "#### Current Visible Trace" in packet
    assert "| Row | IN | OUT | Step_Z | Diff_Step_Z_OUT |" in packet
    assert "Current-State Diff Columns" not in packet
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
        example_count=2,
        target_expression="NOT_SHL_7(IN)",
    )
    assert "#### Step_A" in packet
    assert "#### Active Target Metadata" not in packet
    assert "Target step label: `Step_A`" not in packet
    assert "Target step expression: `NOT_SHL_7(IN)`" not in packet
    assert "#### Candidate Label: `NOT_SHL_7`" in packet
    assert "Expression: `NOT_SHL_7(IN)`" in packet
    assert "| Row | IN | NOT_SHL_7(IN) |" in packet
    assert "**NOT_SHL_7**" in packet
    assert "**NOT**" not in packet
    assert "**SHL_7**" not in packet
    assert "Diff_Step_A_OUT" not in packet
    assert "Observation refs:" in packet
    assert "Candidate-local pattern definitions:" in packet
    assert "Candidate-local relation evidence:" in packet


def test_candidate_packet_includes_pattern_summaries() -> None:
    packet = render_candidate_packet(
        step_number=1,
        step_label="Step A",
        shown_candidates=[_candidate()],
        in_values=["10110001", "11110000", "10101010"],
        out_values=["10101110", "00010010", "?"],
        previous_steps={},
        example_count=2,
        target_expression="NOT_SHL_7(IN)",
    )
    assert "Pattern CP1:" in packet
    assert "Relation CR1" in packet


def test_candidate_packet_from_records_uses_semantic_definition_keys() -> None:
    packet = render_candidate_packet_from_records(
        step_token="Step_A",
        target_expression="NOT_SHL_7(IN)",
        shown_candidates=[
            CandidateRecord(
                label="NOT_SHL_7",
                expression="semantic-candidate",
                values=("10101110", "00010010", "?"),
                operator="NOT_SHL",
                base_operator="SHL",
                amount=7,
                is_negated=True,
                definition_key="NOT_SHL_7",
                definition_keys=("NOT_SHL_7",),
                source_labels=("IN",),
                source_expressions=("IN",),
                is_on_formula=True,
                consumed_node_ids=(2, 3),
                source_node_ids=(2, 3),
            )
        ],
        in_values=["10110001", "11110000", "10101010"],
        out_values=["10101110", "00010010", "?"],
        previous_steps={},
        example_count=2,
    )
    assert "Target step label: `Step_A`" not in packet
    assert "Target step expression: `NOT_SHL_7(IN)`" not in packet
    assert "**NOT_SHL_7**" in packet
    assert "**NOT**" not in packet
    assert "**SHL_7**" not in packet


def test_candidate_packet_groups_cross_phase_and_local_refs_per_candidate() -> None:
    candidate = _candidate()
    bundle = replace(
        build_candidate_evidence_bundle(
            candidate_label=candidate.label,
            candidate_expression=candidate.expression,
            candidate_values=candidate.values,
            in_values=["10110001", "11110000", "10101010"],
            out_values=["10101110", "00010010", "?"],
            previous_steps={},
            example_count=2,
        ),
        observation_refs=("P1", "R1", "C1", "H1"),
    )
    packet = render_candidate_packet_from_records(
        step_token="Step_A",
        target_expression="NOT_SHL_7(IN)",
        shown_candidates=[
            CandidateRecord(
                **{**_candidate_record_dict(candidate), "evidence_bundle": bundle}
            )
        ],
        in_values=["10110001", "11110000", "10101010"],
        out_values=["10101110", "00010010", "?"],
        previous_steps={},
        example_count=2,
    )
    assert "Observation refs: P1, R1, C1, H1" in packet
    assert "Pattern CP1:" in packet
    assert "Relation CR1" in packet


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
        example_count=2,
        target_expression="ROTL_5(IN)",
    )
    assert "ROTL_5(IN) b2..b0 -> OUT b2..b0" in packet
    assert "IN b5..b3 -> OUT b2..b0" not in packet


def test_candidate_packet_omits_basis_notes_even_with_step_sources() -> None:
    packet = render_candidate_packet(
        step_number=2,
        step_label="Step B",
        shown_candidates=[
            VisibleCandidate(
                label="ROTL_1",
                expression="ROTL_1(Step_A)",
                values=["01100011", "11100001", "?"],
                operator="ROTL",
                amount=1,
                is_on_formula=True,
                consumed_node_ids=(4,),
                source_node_ids=(3,),
            )
        ],
        in_values=["10110001", "11110000", "10101010"],
        out_values=["10101110", "00010010", "?"],
        previous_steps={"Step_A": ["10110001", "11110000", "10101010"]},
        example_count=2,
        target_expression="ROTL_1(Step_A)",
    )
    assert "Basis:" not in packet
    assert "Diff_OUT" not in packet


def _candidate_record_dict(candidate: VisibleCandidate) -> dict[str, object]:
    return {
        "label": candidate.label,
        "expression": candidate.expression,
        "values": tuple(candidate.values),
        "operator": candidate.operator,
        "base_operator": "SHL",
        "amount": candidate.amount,
        "is_negated": True,
        "definition_key": "NOT_SHL_7",
        "definition_keys": ("NOT_SHL_7",),
        "source_labels": ("IN",),
        "source_expressions": ("IN",),
        "is_on_formula": candidate.is_on_formula,
        "consumed_node_ids": candidate.consumed_node_ids,
        "source_node_ids": candidate.source_node_ids,
    }
