"""Tests for phase packet rendering."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import replace

from procedural_reasoner.candidates import VisibleCandidate
from procedural_reasoner.evidence import (
    build_candidate_evidence_bundle,
    build_observation_evidence_bundle,
    build_trace_snapshot,
)
from procedural_reasoner.renderer import (
    build_candidate_phase_input,
    build_deduction_phase_input,
    build_observation_phase_input,
    project_candidate_input_for_prompt,
    project_observation_input_for_prompt,
    render_candidate_packet,
    render_candidate_packet_from_records,
    render_candidate_packet_from_input,
    render_deduction_packet_from_input,
    render_observation_packet,
    render_observation_packet_from_input,
)
from procedural_reasoner.step_state import (
    CandidateRecord,
    ObservationRecord,
    VisibleColumnRecord,
    build_step_identity,
)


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


def _candidate() -> VisibleCandidate:
    return VisibleCandidate(
        label="NOT_SHL_7",
        expression="NOT_SHL_7(IN)",
        rows=["10101110", "00010010", "?"],
        operator="NOT_SHL",
        amount=7,
        is_on_formula=True,
        consumed_node_ids=(2, 3),
        source_node_ids=(2, 3),
        raw_expression="NOT_SHL_7(IN)",
    )


def _pattern_definition(
    pattern_id: str,
    pattern_type: str,
    *,
    source_column: str = "IN",
    target_column: str = "OUT",
    source_bits: str = "b7..b4",
    target_bits: str = "b7..b4",
    operation_hint: str = "keep high slice",
    supported_rows: list[int] | None = None,
    matched_count: int = 3,
    excluded_count: int = 3,
) -> dict[str, object]:
    supported_rows = supported_rows or [0, 1]
    return {
        "pattern_id": pattern_id,
        "pattern_type": pattern_type,
        "short_pattern_name": pattern_type,
        "source_column": source_column,
        "target_column": target_column,
        "source_bits": source_bits,
        "target_bits": target_bits,
        "transform_kind": "copy",
        "relationship_text": f"{pattern_id} relation",
        "bit_mapping": f"{source_bits} -> {target_bits}",
        "operation_hint": operation_hint,
        "supported_rows": supported_rows,
        "excluded_rows": [2],
        "matched_examples": [
            {
                "row_id": f"Row_{index}",
                "source_value": f"src_{pattern_id}_{index}",
                "target_value": f"tgt_{pattern_id}_{index}",
                "observed_bits": f"bits_{pattern_id}_{index}",
            }
            for index in range(matched_count)
        ],
        "excluded_examples": [
            {
                "row_id": f"Row_{index}",
                "source_value": f"xsrc_{pattern_id}_{index}",
                "target_value": f"xtgt_{pattern_id}_{index}",
                "observed_bits": f"xbits_{pattern_id}_{index}",
            }
            for index in range(excluded_count)
        ],
    }


def _relation_evidence(
    relation_id: str,
    *,
    rows: list[int],
    bits: list[str],
    zero_blocks: list[tuple[list[int], list[str]]] | None = None,
) -> dict[str, object]:
    block_defs = zero_blocks or [(rows, bits)]
    return {
        "relation_id": relation_id,
        "relation_key": f"Diff_{relation_id}",
        "source_column": "candidate",
        "target_column": "OUT",
        "comparison": "xor_zero_match",
        "exact_rows": rows,
        "near_rows_1": [],
        "near_rows_2": [],
        "max_zero_blocks": [
            {"row_indices": row_indices, "bit_labels": bit_labels}
            for row_indices, bit_labels in block_defs
        ],
        "matched_examples": [
            {
                "row_id": "Row_0",
                "source_value": relation_id,
                "target_value": "OUT",
                "observed_bits": "00000000",
            }
        ],
        "excluded_examples": [],
        "analysis": {
            "example_count": 2,
            "maximal_zero_diff_blocks": [],
            "exact_row_indices": rows,
        },
    }


def test_observation_packet_is_candidate_blind_and_contains_patterns() -> None:
    packet = render_observation_packet(
        step_number=1,
        step_label="Step 1",
        in_values=["10110001", "11110000", "10101010"],
        out_values=["10101110", "00010010", "?"],
        materialized_columns=[_col("Col_1", ["10110001", "11110000", "10101010"])],
        example_count=2,
    )
    assert "#### Step_1" in packet
    assert "#### Active Target Metadata" not in packet
    assert "Target step label: `Step_1`" not in packet
    assert "Target step expression: `NOT_SHL_7(IN)`" not in packet
    assert "#### Current Visible Trace" in packet
    assert "| Row ID | IN | OUT | Col_1 | Diff_Col_1_X_OUT |" in packet
    assert "Current-State Diff Columns" not in packet
    assert "Explicit Pattern Summaries" in packet
    assert "Pattern P1:" in packet
    assert "Candidate Expression" not in packet
    assert "OUT b1..b0 -> IN" not in packet


def test_candidate_packet_uses_simplified_table_and_operator_definition() -> None:
    packet = render_candidate_packet(
        step_number=1,
        step_label="Step 1",
        shown_candidates=[_candidate()],
        in_values=["10110001", "11110000", "10101010"],
        out_values=["10101110", "00010010", "?"],
        materialized_columns=[],
        example_count=2,
    )
    assert "#### Step_1" in packet
    assert "#### Active Target Metadata" not in packet
    assert "Target step label: `Step_1`" not in packet
    assert "Target step expression: `NOT_SHL_7(IN)`" not in packet
    assert "#### Candidate ID: `Step_1_Cand_1`" in packet
    assert "Label: `NOT_SHL_7`" in packet
    assert "Expression: `NOT_SHL_7(IN)`" in packet
    assert "| Row ID | IN | NOT_SHL_7(IN) |" in packet
    assert "**NOT_SHL_7**" in packet
    assert "**NOT**" not in packet
    assert "**SHL_7**" not in packet
    assert "Diff_Col_1_X_OUT" not in packet
    assert "Observation refs:" in packet
    assert "Candidate-local pattern definitions:" in packet
    assert "Candidate-local relation evidence:" in packet


def test_candidate_packet_includes_pattern_summaries() -> None:
    packet = render_candidate_packet(
        step_number=1,
        step_label="Step 1",
        shown_candidates=[_candidate()],
        in_values=["10110001", "11110000", "10101010"],
        out_values=["10101110", "00010010", "?"],
        materialized_columns=[],
        example_count=2,
    )
    assert "Pattern CP1:" in packet
    assert "Relation CR1" in packet


def test_candidate_packet_from_records_uses_semantic_definition_keys() -> None:
    packet = render_candidate_packet_from_records(
        step_token="Step_1",
        shown_candidates=[
            CandidateRecord(
                candidate_id="Step_1_Cand_1",
                label="NOT_SHL_7",
                expression="semantic-candidate",
                raw_expression="NOT_SHL_7(IN)",
                rows=("10101110", "00010010", "?"),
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
        materialized_columns=[],
        example_count=2,
    )
    assert "Target step label: `Step_1`" not in packet
    assert "Target step expression: `NOT_SHL_7(IN)`" not in packet
    assert "**NOT_SHL_7**" in packet
    assert "**NOT**" not in packet
    assert "**SHL_7**" not in packet


def test_candidate_packet_groups_cross_phase_and_local_refs_per_candidate() -> None:
    candidate = _candidate()
    observation_bundle = build_observation_evidence_bundle(
        build_trace_snapshot(
            build_step_identity(1),
            in_values=["10110001", "11110000", "10101010"],
            out_values=["10101110", "00010010", "?"],
            materialized_columns=[],
            example_count=2,
        )
    )
    observation_output = {
        "observations": {
            "pattern_claims": [
                {
                    "claim_id": "C1",
                    "evidence_refs": ["P1"],
                    "summary": "Observation-backed claim.",
                }
            ],
            "operation_hypotheses": [
                {
                    "hypothesis_id": "H1",
                    "summary": "Observation-backed hypothesis summary.",
                    "evidence_refs": ["P1", "C1"],
                    "transformation_description": "Observation-backed hypothesis.",
                }
            ],
        }
    }
    bundle = replace(
        build_candidate_evidence_bundle(
            candidate_label=candidate.label,
            candidate_expression=candidate.expression,
            candidate_values=candidate.rows,
            in_values=["10110001", "11110000", "10101010"],
            out_values=["10101110", "00010010", "?"],
            materialized_columns=[],
            example_count=2,
        ),
        observation_refs=("P1", "C1", "H1"),
    )
    packet = render_candidate_packet_from_records(
        step_token="Step_1",
        shown_candidates=[
            CandidateRecord(
                **{**_candidate_record_dict(candidate), "evidence_bundle": bundle}
            )
        ],
        in_values=["10110001", "11110000", "10101010"],
        out_values=["10101110", "00010010", "?"],
        materialized_columns=[],
        example_count=2,
        observation_output=observation_output,
        observation_evidence_bundle=observation_bundle,
    )
    assert "Observation refs: P1, C1, H1" in packet
    assert "Referenced observation synthesis:" in packet
    assert "Referenced observation evidence:" in packet
    assert "Pattern CP1:" in packet
    assert "Relation CR1" in packet


def test_candidate_packet_avoids_repeating_global_in_to_out_patterns() -> None:
    candidate = VisibleCandidate(
        label="ROTL_5",
        expression="ROTL_5(IN)",
        rows=["01110011", "01101111", "01000000"],
        operator="ROTL",
        amount=5,
        is_on_formula=True,
        consumed_node_ids=(1,),
        source_node_ids=(1,),
    )
    packet = render_candidate_packet(
        step_number=1,
        step_label="Step 1",
        shown_candidates=[candidate],
        in_values=["10011011", "01111011", "00000010"],
        out_values=["10101011", "10110111", "?"],
        materialized_columns=[],
        example_count=2,
    )
    assert "ROTL_5(IN) b2..b0 -> OUT b2..b0" in packet
    assert "IN b5..b3 -> OUT b2..b0" not in packet


def test_candidate_packet_omits_basis_notes_even_with_step_sources() -> None:
    packet = render_candidate_packet(
        step_number=2,
        step_label="Step 2",
        shown_candidates=[
            VisibleCandidate(
                label="ROTL_1",
                expression="ROTL_1(Col_1)",
                rows=["01100011", "11100001", "?"],
                operator="ROTL",
                amount=1,
                is_on_formula=True,
                consumed_node_ids=(4,),
                source_node_ids=(3,),
                raw_expression="ROTL_1(SHL_1(IN))",
            )
        ],
        in_values=["10110001", "11110000", "10101010"],
        out_values=["10101110", "00010010", "?"],
        materialized_columns=[_col("Col_1", ["10110001", "11110000", "10101010"])],
        example_count=2,
    )
    assert "Basis:" not in packet
    assert "Diff_OUT" not in packet


def test_observation_packet_from_input_renders_row_based_dto() -> None:
    observation_record = ObservationRecord(
        step=build_step_identity(1),
        evidence_bundle=build_observation_evidence_bundle(
            build_trace_snapshot(
                build_step_identity(1),
                in_values=["10110001", "11110000", "10101010"],
                out_values=["10101110", "00010010", "?"],
                materialized_columns=[
                    _col("Col_1", ["10110001", "11110000", "10101010"])
                ],
                example_count=2,
            )
        ),
    )
    observation_input = build_observation_phase_input(observation_record)

    packet = render_observation_packet_from_input(observation_input)

    assert "#### Step_1" in packet
    assert "#### Current Visible Trace" in packet
    assert "| Row ID | IN | OUT | Col_1 | Diff_Col_1_X_OUT |" in packet
    assert "#### Step-Shared Pattern Definitions" in packet
    assert "#### Step-Shared Relation Evidence" in packet


def test_candidate_and_deduction_packets_render_from_dtos() -> None:
    candidate = _candidate()
    observation_record = ObservationRecord(
        step=build_step_identity(1),
        evidence_bundle=build_observation_evidence_bundle(
            build_trace_snapshot(
                build_step_identity(1),
                in_values=["10110001", "11110000", "10101010"],
                out_values=["10101110", "00010010", "?"],
                materialized_columns=[],
                example_count=2,
            )
        ),
    )
    observation_input = build_observation_phase_input(observation_record)
    observation_output = {
        "observations": {
            "pattern_claims": [
                {
                    "claim_id": "C1",
                    "evidence_refs": ["P1"],
                    "summary": "Row_0 keeps the high-bit mismatch visible.",
                }
            ],
            "operation_hypotheses": [
                {
                    "hypothesis_id": "H1",
                    "summary": "Row_0 keeps most visible structure while only the upper slice changes.",
                    "evidence_refs": ["P1", "C1"],
                    "transformation_description": "Observation-backed hypothesis.",
                }
            ],
        }
    }
    candidate_record = CandidateRecord(
        **{
            **_candidate_record_dict(candidate),
            "evidence_bundle": replace(
                build_candidate_evidence_bundle(
                    candidate_label=candidate.label,
                    candidate_expression=candidate.expression,
                    candidate_values=candidate.rows,
                    in_values=["10110001", "11110000", "10101010"],
                    out_values=["10101110", "00010010", "?"],
                    materialized_columns=[],
                    example_count=2,
                ),
                observation_refs=("P1", "C1", "H1"),
            ),
        }
    )
    candidate_input = build_candidate_phase_input(
        step_id="Step_1",
        observation_output=observation_output,
        shown_candidates=[candidate_record],
        in_values=["10110001", "11110000", "10101010"],
        out_values=["10101110", "00010010", "?"],
        materialized_columns=[],
        example_count=2,
    )

    candidate_packet = render_candidate_packet_from_input(
        candidate_input,
        observation_input=observation_input,
    )

    assert "#### Candidate Rows" in candidate_packet
    assert "| Row ID | IN | OUT | NOT_SHL_7(IN) |" in candidate_packet
    assert "Referenced observation evidence:" in candidate_packet
    assert "Candidate-local relation evidence:" in candidate_packet

    deduction_input = build_deduction_phase_input(
        step_id="Step_1",
        is_final_step=False,
        observation_output=observation_output,
        candidate_output={
            "candidates": [
                {
                    "candidate_id": "Step_1_Cand_1",
                    "label": "NOT_SHL_7",
                    "expression": "NOT_SHL_7(IN)",
                    "summary": "Row_0 preserves the lower slice while leaving a structured top-bit mismatch.",
                    "observation_refs": ["P1", "C1", "H1"],
                    "candidate_refs": ["CP1", "CR1"],
                    "matched_examples": [
                        {
                            "row_id": "Row_0",
                            "candidate_value": "10101110",
                            "target_value": "10101110",
                            "why_it_matches": "Row_0 is exact.",
                        }
                    ],
                    "excluded_examples": [],
                    "exception_analysis": "Row_target stays unresolved until materialization.",
                    "implication_for_search": "Keep this candidate eligible.",
                }
            ]
        },
        candidates=candidate_input["candidates"],
        eligible_candidate_ids=["Step_1_Cand_1"],
        non_eligible_contrast_candidate_id=None,
    )

    deduction_packet = render_deduction_packet_from_input(
        deduction_input,
        candidate_input=candidate_input,
        observation_input=observation_input,
    )

    assert "#### Candidate Roles" in deduction_packet
    assert "role=`eligible`" in deduction_packet
    assert "#### Candidate Evaluation: `Step_1_Cand_1`" in deduction_packet
    assert "Referenced candidate-local evidence:" in deduction_packet


def test_observation_prompt_projection_applies_phase_14_caps_without_mutating_canonical_input() -> (
    None
):
    same_position_patterns = [
        _pattern_definition(
            f"P_same_{index}",
            "same_position_slice_equality",
            source_bits=f"b{7 - index}..b{4 - index}",
            target_bits=f"b{7 - index}..b{4 - index}",
            operation_hint=f"same-{index}",
        )
        for index in range(12)
    ]
    inverted_patterns = [
        _pattern_definition(
            f"P_inv_{index}",
            "inverted_shifted_slice_equality",
            source_bits=f"b{7 - index}..b{5 - index}",
            target_bits=f"b{2 + index}..b{index}",
            operation_hint=f"invert-{index}",
        )
        for index in range(12)
    ]
    constant_patterns = [
        _pattern_definition(
            f"P_const_{index}",
            "constant_region",
            source_bits=f"b{7 - index}",
            target_bits=f"b{7 - index}",
            operation_hint=f"constant-{index}",
        )
        for index in range(7)
    ]
    observation_input = {
        "step_id": "Step_1",
        "visible_columns": [
            {"column_id": "IN", "kind": "input"},
            {"column_id": "OUT", "kind": "output"},
        ],
        "rows": [
            {
                "row_id": "Row_0",
                "kind": "example",
                "cells": {"IN": "00000000", "OUT": "11111111"},
            },
            {
                "row_id": "Row_target",
                "kind": "target",
                "cells": {"IN": "10101010", "OUT": "?"},
            },
        ],
        "pattern_definitions": [
            *constant_patterns,
            *same_position_patterns,
            *inverted_patterns,
            _pattern_definition("P_keep", "other_pattern_type"),
            _pattern_definition("P_drop_duplicate", "duplicate_column"),
        ],
        "relation_evidence": [_relation_evidence("R1", rows=[0], bits=["b0"])],
    }
    canonical_input = deepcopy(observation_input)

    projected = project_observation_input_for_prompt(observation_input)

    assert observation_input == canonical_input
    assert projected["rows"] == canonical_input["rows"]
    projected_pattern_ids = [
        pattern["pattern_id"] for pattern in projected["pattern_definitions"]
    ]
    same_position_patterns = [
        pattern
        for pattern in projected["pattern_definitions"]
        if pattern["pattern_type"] == "same_position_slice_equality"
    ]
    inverted_patterns = [
        pattern
        for pattern in projected["pattern_definitions"]
        if pattern["pattern_type"] == "inverted_shifted_slice_equality"
    ]
    constant_region_patterns = [
        pattern
        for pattern in projected["pattern_definitions"]
        if pattern["pattern_type"] == "constant_region"
    ]
    assert projected_pattern_ids[:5] == [
        "P_const_0",
        "P_const_1",
        "P_const_2",
        "P_const_3",
        "P_const_4",
    ]
    assert projected_pattern_ids[-1] == "P_keep"
    assert "P_drop_duplicate" not in projected_pattern_ids
    assert len(same_position_patterns) == 10
    assert len(inverted_patterns) == 10
    assert len(constant_region_patterns) == 5
    assert all(
        len(pattern["matched_examples"]) <= 2
        for pattern in projected["pattern_definitions"]
    )
    assert all(
        len(pattern["excluded_examples"]) <= 2
        for pattern in projected["pattern_definitions"]
    )
    assert "analysis" not in projected["relation_evidence"][0]
    assert projected["relation_evidence"][0]["relation_id"] == "R1"


def test_observation_prompt_projection_preserves_tuple_backed_pattern_examples() -> (
    None
):
    observation_input = {
        "step_id": "Step_1",
        "visible_columns": [],
        "rows": [],
        "pattern_definitions": [
            {
                **_pattern_definition("P_tuple", "same_position_slice_equality"),
                "matched_examples": (
                    {
                        "row_id": "Row_0",
                        "source_value": "src_0",
                        "target_value": "tgt_0",
                        "observed_bits": "bits_0",
                    },
                    {
                        "row_id": "Row_1",
                        "source_value": "src_1",
                        "target_value": "tgt_1",
                        "observed_bits": "bits_1",
                    },
                    {
                        "row_id": "Row_2",
                        "source_value": "src_2",
                        "target_value": "tgt_2",
                        "observed_bits": "bits_2",
                    },
                ),
                "excluded_examples": (
                    {"row_id": "Row_target", "source_value": "x0"},
                    {"row_id": "Row_3", "source_value": "x1"},
                    {"row_id": "Row_4", "source_value": "x2"},
                ),
            }
        ],
        "relation_evidence": [],
    }
    canonical_input = deepcopy(observation_input)

    projected = project_observation_input_for_prompt(observation_input)

    assert observation_input == canonical_input
    assert projected["pattern_definitions"][0]["matched_examples"] == [
        {
            "row_id": "Row_0",
            "source_value": "src_0",
            "target_value": "tgt_0",
            "observed_bits": "bits_0",
        },
        {
            "row_id": "Row_1",
            "source_value": "src_1",
            "target_value": "tgt_1",
            "observed_bits": "bits_1",
        },
    ]
    assert projected["pattern_definitions"][0]["excluded_examples"] == [
        {"row_id": "Row_target", "source_value": "x0"},
        {"row_id": "Row_3", "source_value": "x1"},
    ]


def test_deduction_phase_input_keeps_only_eligible_and_explicit_contrast_candidates() -> (
    None
):
    deduction_input = build_deduction_phase_input(
        step_id="Step_1",
        is_final_step=False,
        observation_output={"observations": {}},
        candidate_output={"candidates": []},
        candidates=[
            {
                "candidate_id": "Step_1_Cand_1",
                "expression": "NOT_SHL_7(IN)",
            },
            {
                "candidate_id": "Step_1_Cand_2",
                "expression": "SHL_1(IN)",
            },
            {
                "candidate_id": "Step_1_Cand_3",
                "expression": "ROTL_1(IN)",
            },
            {
                "candidate_id": "Step_1_Cand_4",
                "expression": "SHR_1(IN)",
            },
        ],
        eligible_candidate_ids=["Step_1_Cand_1", "Step_1_Cand_2"],
        non_eligible_contrast_candidate_id="Step_1_Cand_3",
    )

    assert deduction_input["candidates"] == [
        {
            "candidate_id": "Step_1_Cand_1",
            "expression": "NOT_SHL_7(IN)",
            "role": "eligible",
        },
        {
            "candidate_id": "Step_1_Cand_2",
            "expression": "SHL_1(IN)",
            "role": "eligible",
        },
        {
            "candidate_id": "Step_1_Cand_3",
            "expression": "ROTL_1(IN)",
            "role": "non_eligible_contrast",
        },
    ]


def test_candidate_prompt_projection_applies_relation_guardrails_and_preserves_canonical_input() -> (
    None
):
    candidate_input = {
        "step_id": "Step_1",
        "observation_output": {"observations": {}},
        "candidates": [
            {
                "candidate_id": "Step_1_Cand_1",
                "label": "Candidate",
                "expression": "Candidate(IN)",
                "source_column_ids": ["IN", "Col_1"],
                "rows": [
                    {
                        "row_id": "Row_0",
                        "kind": "example",
                        "cells": {
                            "IN": "0",
                            "Col_1": "0",
                            "OUT": "1",
                            "Candidate(IN)": "1",
                        },
                    },
                    {
                        "row_id": "Row_target",
                        "kind": "target",
                        "cells": {
                            "IN": "1",
                            "Col_1": "1",
                            "OUT": "?",
                            "Candidate(IN)": "0",
                        },
                    },
                ],
                "observation_refs": ["P1", "C1"],
                "pattern_definitions": [
                    _pattern_definition("CP_drop", "duplicate_column"),
                    _pattern_definition(
                        "CP1", "same_position_slice_equality", supported_rows=[0, 1]
                    ),
                    _pattern_definition(
                        "CP2", "same_position_slice_equality", supported_rows=[0, 1]
                    ),
                    _pattern_definition(
                        "CP3",
                        "same_position_slice_equality",
                        source_bits="b6..b3",
                        target_bits="b6..b3",
                    ),
                    _pattern_definition(
                        "CP4",
                        "same_position_slice_equality",
                        source_bits="b5..b2",
                        target_bits="b5..b2",
                    ),
                    _pattern_definition(
                        "CP5",
                        "inverted_shifted_slice_equality",
                        source_bits="b7..b5",
                        target_bits="b2..b0",
                    ),
                    _pattern_definition(
                        "CP6",
                        "inverted_shifted_slice_equality",
                        source_bits="b6..b4",
                        target_bits="b3..b1",
                    ),
                    _pattern_definition(
                        "CP7",
                        "inverted_shifted_slice_equality",
                        source_bits="b5..b3",
                        target_bits="b4..b2",
                    ),
                    _pattern_definition(
                        "CP8",
                        "inverted_shifted_slice_equality",
                        source_bits="b4..b2",
                        target_bits="b5..b3",
                    ),
                    _pattern_definition("CP_keep", "other_pattern_type"),
                ],
                "relation_evidence": [
                    _relation_evidence("CR1", rows=[0], bits=["b0"]),
                    _relation_evidence("CR2", rows=[2], bits=["b2"]),
                    _relation_evidence("CR3", rows=[0], bits=["b1"]),
                    _relation_evidence("CR4", rows=[1], bits=["b0"]),
                    _relation_evidence("CR5", rows=[1], bits=["b3"]),
                    _relation_evidence("CR6", rows=[3], bits=["b3"]),
                ],
            }
        ],
    }
    canonical_input = deepcopy(candidate_input)

    projected = project_candidate_input_for_prompt(candidate_input)
    projected_candidate = projected["candidates"][0]

    assert candidate_input == canonical_input
    assert projected_candidate["rows"] == canonical_input["candidates"][0]["rows"]
    assert projected_candidate["observation_refs"] == ["P1", "C1"]
    assert [
        pattern["pattern_id"] for pattern in projected_candidate["pattern_definitions"]
    ] == ["CP1", "CP3", "CP4", "CP5", "CP6", "CP7", "CP_keep"]
    same_position_patterns = [
        pattern
        for pattern in projected_candidate["pattern_definitions"]
        if pattern["pattern_type"] == "same_position_slice_equality"
    ]
    inverted_patterns = [
        pattern
        for pattern in projected_candidate["pattern_definitions"]
        if pattern["pattern_type"] == "inverted_shifted_slice_equality"
    ]
    assert len(same_position_patterns) == 3
    assert len(inverted_patterns) == 3
    assert [
        relation["relation_id"] for relation in projected_candidate["relation_evidence"]
    ] == ["CR1", "CR3", "CR4", "CR5", "CR6"]
    assert all(
        "analysis" not in relation
        for relation in projected_candidate["relation_evidence"]
    )


def _candidate_record_dict(candidate: VisibleCandidate) -> dict[str, object]:
    return {
        "candidate_id": "Step_1_Cand_1",
        "label": candidate.label,
        "expression": candidate.expression,
        "raw_expression": candidate.raw_expression,
        "rows": tuple(candidate.rows),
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
