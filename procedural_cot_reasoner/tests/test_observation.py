"""Observation and seed boundary tests."""

from __future__ import annotations

from ..contracts.schemas import OperationHypothesis, PatternClaim
from ..contracts.schemas import DetectorRecord
from ..observation.analyzer import _composition_source_columns
from ..observation.analyzer import _attach_observation_examples
from ..observation.analyzer import analyze_observation
from ..observation.claim_builder import build_step2_claims
from ..observation.detectors import run_detectors
from ..observation.slice_patterns import detect_step1_slice_patterns
from ..seeds.planner import finalize_observation_output


def _step2_detector(
    pattern_id: str,
    pattern_type: str,
    *,
    source_column_ids: list[str],
    condition_column_id: str | None = None,
    condition_value: int | None = None,
    reference_column_id: str | None = None,
    selector_column_id: str | None = None,
    true_source_column_id: str | None = None,
    false_source_column_id: str | None = None,
    consensus_column_ids: list[str] | None = None,
) -> DetectorRecord:
    return DetectorRecord(
        pattern_id=pattern_id,
        pattern_type=pattern_type,  # type: ignore[arg-type]
        source_column_ids=source_column_ids,
        target_column_id="OUT",
        supported_rows=["Row_0", "Row_1", "Row_2"],
        excluded_rows=[],
        matched_examples=[],
        excluded_examples=[],
        relationship_text=f"{pattern_type} evidence",
        mechanism_hint=f"{pattern_type} mechanism",
        condition_column_id=condition_column_id,
        condition_value=condition_value,
        reference_column_id=reference_column_id,
        selector_column_id=selector_column_id,
        true_source_column_id=true_source_column_id,
        false_source_column_id=false_source_column_id,
        consensus_column_ids=consensus_column_ids,
    )


def _conditional_xor_out(
    reference_values: list[str], condition_values: list[str]
) -> list[str]:
    return [
        "".join(
            ref_bit if cond_bit == "0" else ("0" if ref_bit == "1" else "1")
            for ref_bit, cond_bit in zip(reference, condition, strict=True)
        )
        for reference, condition in zip(reference_values, condition_values, strict=True)
    ]


def _selector_out(
    selector_values: list[str], true_values: list[str], false_values: list[str]
) -> list[str]:
    return [
        "".join(
            true_bit if selector_bit == "1" else false_bit
            for selector_bit, true_bit, false_bit in zip(
                selector, true_value, false_value, strict=True
            )
        )
        for selector, true_value, false_value in zip(
            selector_values, true_values, false_values, strict=True
        )
    ]


def _majority_out(
    a_values: list[str], b_values: list[str], c_values: list[str]
) -> list[str]:
    return [
        "".join(
            "1" if int(a_bit) + int(b_bit) + int(c_bit) >= 2 else "0"
            for a_bit, b_bit, c_bit in zip(a_value, b_value, c_value, strict=True)
        )
        for a_value, b_value, c_value in zip(a_values, b_values, c_values, strict=True)
    ]


def test_unary_plain_shift_without_wraparound_emits_only_shift_hypothesis() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={
            "IN": ["00000001", "00000010", "00000100"],
            "OUT": ["00000010", "00000100", "00001000"],
        },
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
    assert len(analysis.pattern_claims) == 1
    assert [
        hypothesis.primary_family for hypothesis in analysis.operation_hypotheses
    ] == ["shift_left"]
    observation = finalize_observation_output(analysis)
    assert [seed.expression for seed in observation.candidate_seeds] == ["SHL_1(IN)"]


def test_raw_step1_patterns_use_slice_detector_names() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={
            "IN": ["10101010", "01010101", "11110000"],
            "OUT": ["10101010", "10101010", "00001111"],
        },
        example_count=3,
        pattern_records=[
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "same",
                "operation_hint": "same-position slice movement",
                "source_start": 0,
                "target_start": 0,
                "width": 4,
                "supported_rows": (0, 1),
                "excluded_rows": (2,),
            },
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "same",
                "operation_hint": "left-by-1 slice movement",
                "source_start": 1,
                "target_start": 0,
                "width": 4,
                "supported_rows": (0, 1),
                "excluded_rows": (2,),
            },
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "inverted",
                "operation_hint": "inverted left-by-1 slice movement",
                "source_start": 1,
                "target_start": 0,
                "width": 4,
                "supported_rows": (0, 1),
                "excluded_rows": (2,),
            },
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "constant",
                "operation_hint": "constant-000 target region",
                "target_start": 0,
                "width": 3,
                "supported_rows": (0, 1),
                "excluded_rows": (2,),
            },
        ],
    )

    assert [record.pattern_type for record in analysis.detector_records] == [
        "same_slice_equality",
        "shifted_slice_equality",
        "inverted_shifted_slice_equality",
        "constant_region",
    ]


def test_unary_wraparound_evidence_enables_rotate_hypothesis() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={
            "IN": ["10000000", "01000000", "00100000"],
            "OUT": ["00000001", "10000000", "01000000"],
        },
        example_count=3,
        pattern_records=[
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "same",
                "operation_hint": "left-by-1 slice movement",
                "supported_rows": (0, 1, 2),
                "excluded_rows": (),
            },
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "same",
                "operation_hint": "right-by-7 slice movement",
                "supported_rows": (0, 1, 2),
                "excluded_rows": (),
            },
        ],
    )

    hypothesis_search_hints = {
        hypothesis.search_hint for hypothesis in analysis.operation_hypotheses
    }
    assert "instantiate ROTL_1(IN)" in hypothesis_search_hints
    observation = finalize_observation_output(analysis)
    seed_expressions = {seed.expression for seed in observation.candidate_seeds}
    assert "ROTL_1(IN)" in seed_expressions


def test_unary_negated_rotate_contrast_requires_wraparound_evidence() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={
            "IN": ["00000001", "00000010", "00000100"],
            "OUT": ["11111101", "11111011", "11110111"],
        },
        example_count=3,
        pattern_records=[
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "inverted",
                "operation_hint": "inverted left-by-1 slice movement",
                "supported_rows": (0, 1, 2),
                "excluded_rows": (),
            }
        ],
    )

    observation = finalize_observation_output(analysis)
    seed_expressions = {seed.expression for seed in observation.candidate_seeds}
    assert "NOT_SHL_1(IN)" in seed_expressions
    assert "NOT_ROTL_1(IN)" not in seed_expressions


def test_unary_constant_left_edge_supports_right_shift_hypothesis() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={
            "IN": ["10101010", "01010101", "11110000"],
            "OUT": ["00011111", "00000000", "00010101"],
        },
        example_count=3,
        pattern_records=[
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "constant",
                "operation_hint": "constant-000 target region",
                "target_start": 0,
                "width": 3,
                "constant_value": "000",
                "supported_rows": (0, 1, 2),
                "excluded_rows": (),
            }
        ],
    )

    hypothesis = analysis.operation_hypotheses[0]
    assert hypothesis.primary_family == "shift_right"
    assert hypothesis.parameter_hint is not None
    assert hypothesis.parameter_hint.value == 3
    observation = finalize_observation_output(analysis)
    assert [seed.expression for seed in observation.candidate_seeds] == ["SHR_3(IN)"]


def test_unary_constant_right_edge_supports_fused_negated_shift() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={
            "IN": ["10101010", "01010101", "11110000"],
            "OUT": ["10100111", "01010111", "00001111"],
        },
        example_count=3,
        pattern_records=[
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "constant",
                "operation_hint": "constant-111 target region",
                "target_start": 5,
                "width": 3,
                "constant_value": "111",
                "supported_rows": (0, 1, 2),
                "excluded_rows": (),
            }
        ],
    )

    hypothesis = analysis.operation_hypotheses[0]
    assert hypothesis.primary_family == "shift_left"
    assert hypothesis.qualifiers == ["negated"]
    observation = finalize_observation_output(analysis)
    assert [seed.expression for seed in observation.candidate_seeds] == [
        "NOT_SHL_3(IN)"
    ]


def test_unary_interior_constant_region_preserves_hypothesis_without_seed() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={
            "IN": ["10101010", "01010101", "11110000"],
            "OUT": ["11000111", "01000101", "10000110"],
        },
        example_count=3,
        pattern_records=[
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "constant",
                "operation_hint": "constant-000 target region",
                "target_start": 2,
                "width": 3,
                "constant_value": "000",
                "supported_rows": (0, 1, 2),
                "excluded_rows": (),
            }
        ],
    )

    assert [
        hypothesis.primary_family for hypothesis in analysis.operation_hypotheses
    ] == ["constant"]
    assert analysis.operation_hypotheses[0].search_hint == (
        "preserve stable constant target-region evidence"
    )
    observation = finalize_observation_output(analysis)
    assert observation.candidate_seeds == []


def test_step1_slice_detector_feeds_constant_region_support_hypotheses() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={
            "IN": ["10101010", "01010101", "11110000"],
            "OUT": ["00011111", "00000000", "00010101"],
        },
        example_count=3,
    )
    observation = finalize_observation_output(analysis)

    assert any(
        record.pattern_type == "constant_region"
        and record.target_range is not None
        and record.target_range["bit_labels"] == "b7..b5"
        for record in observation.detector_records
    )
    assert any(seed.expression == "SHR_3(IN)" for seed in observation.candidate_seeds)


def test_observation_examples_are_populated_deterministically() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={
            "IN": ["00000001", "00000010", "00000100"],
            "OUT": ["00000010", "00000100", "00001000"],
        },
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
    claim = analysis.pattern_claims[0]
    assert [example.row_id for example in claim.matched_examples] == [
        "Row_0",
        "Row_1",
        "Row_2",
    ]


def test_hypothesis_examples_anchor_to_their_own_claim_source_columns() -> None:
    claims = [
        PatternClaim(
            claim_id="C1",
            claim_kind="unary_transform",
            evidence_refs=["P1"],
            source_column_ids=["A"],
            target_column_id="OUT",
            supported_rows=["Row_0"],
            excluded_rows=[],
            matched_examples=[],
            excluded_examples=[],
            claim_summary="claim on A",
            search_hint="hint A",
        ),
        PatternClaim(
            claim_id="C2",
            claim_kind="unary_transform",
            evidence_refs=["P2"],
            source_column_ids=["B"],
            target_column_id="OUT",
            supported_rows=["Row_1"],
            excluded_rows=[],
            matched_examples=[],
            excluded_examples=[],
            claim_summary="claim on B",
            search_hint="hint B",
        ),
    ]
    hypotheses = [
        OperationHypothesis(
            hypothesis_id="H1",
            anchor_claim_id="C1",
            name="hyp A",
            primary_family="shift_left",
            qualifiers=[],
            parameter_hint=None,
            evidence_refs=["P1"],
            supported_rows=["Row_0"],
            excluded_rows=[],
            matched_examples=[],
            excluded_examples=[],
            transformation_note="hypothesis on A",
            search_hint="search A",
        ),
        OperationHypothesis(
            hypothesis_id="H2",
            anchor_claim_id="C2",
            name="hyp B",
            primary_family="shift_left",
            qualifiers=[],
            parameter_hint=None,
            evidence_refs=["P2"],
            supported_rows=["Row_1"],
            excluded_rows=[],
            matched_examples=[],
            excluded_examples=[],
            transformation_note="hypothesis on B",
            search_hint="search B",
        ),
    ]
    _, updated_hypotheses = _attach_observation_examples(
        claims,
        hypotheses,
        columns={
            "A": ["10101010", "11110000"],
            "B": ["00001111", "01010101"],
            "OUT": ["10101010", "01010101"],
        },
    )
    assert updated_hypotheses[0].matched_examples[0].source_values == {"A": "10101010"}
    assert updated_hypotheses[1].matched_examples[0].source_values == {"B": "01010101"}


def test_step1_slice_detector_records_support_and_exclusion_rows() -> None:
    detector_records, unary_records = detect_step1_slice_patterns(
        columns={
            "IN": ["10110000", "11100000", "00110000", "00001111"],
            "OUT": ["00001011", "00001110", "00000000", "00001111"],
        },
        example_count=4,
    )

    high_to_low = next(
        record
        for record in detector_records
        if record.pattern_type == "shifted_slice_equality"
        and record.source_range is not None
        and record.source_range["start_index"] == 0
        and record.source_range["width"] == 4
        and record.target_range is not None
        and record.target_range["start_index"] == 4
    )
    assert high_to_low.supported_rows == ["Row_0", "Row_1"]
    assert high_to_low.excluded_rows == ["Row_2", "Row_3"]
    assert high_to_low.source_range["bit_labels"] == "b7..b4"
    assert high_to_low.source_range["machine_indices"] == [0, 1, 2, 3]
    assert high_to_low.source_range["machine_slice"] == "value[0:4]"
    assert high_to_low.target_range["bit_labels"] == "b3..b0"
    assert "value[0:4]" in high_to_low.relationship_text
    assert "value[4:8]" in high_to_low.relationship_text
    assert high_to_low.pattern_id in {record.pattern_id for record in unary_records}


def test_step1_slice_detector_marks_wraparound_compatible_public_hints() -> None:
    detector_records, _ = detect_step1_slice_patterns(
        columns={
            "IN": ["10000000", "01000000", "00100000"],
            "OUT": ["00000001", "10000000", "01000000"],
        },
        example_count=3,
    )

    rotate_like_records = [
        record
        for record in detector_records
        if "wraparound-compatible" in record.mechanism_hint
    ]
    assert rotate_like_records
    assert any(
        "rotate-like wraparound" in record.relationship_text
        and record.source_range is not None
        and record.target_range is not None
        for record in rotate_like_records
    )


def test_raw_step1_patterns_preserve_public_range_payloads() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={
            "IN": ["10101010", "01010101"],
            "OUT": ["00101010", "00010101"],
        },
        example_count=2,
        pattern_records=[
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "same",
                "operation_hint": "right-by-2 slice movement",
                "source_start": 0,
                "target_start": 2,
                "width": 4,
                "supported_rows": (0, 1),
                "excluded_rows": (),
            }
        ],
    )

    detector = analysis.detector_records[0]
    assert detector.source_range == {
        "start_index": 0,
        "width": 4,
        "end_index_exclusive": 4,
        "machine_indices": [0, 1, 2, 3],
        "machine_slice": "value[0:4]",
        "bit_labels": "b7..b4",
    }
    assert detector.target_range == {
        "start_index": 2,
        "width": 4,
        "end_index_exclusive": 6,
        "machine_indices": [2, 3, 4, 5],
        "machine_slice": "value[2:6]",
        "bit_labels": "b5..b2",
    }


def test_step1_slice_detector_suppresses_contained_weaker_records() -> None:
    detector_records, _ = detect_step1_slice_patterns(
        columns={
            "IN": ["10110000", "11100000", "00110000"],
            "OUT": ["00001011", "00001110", "00000011"],
        },
        example_count=3,
    )

    shifted_records = [
        record
        for record in detector_records
        if record.pattern_type == "shifted_slice_equality"
        and record.source_range is not None
        and record.target_range is not None
        and record.source_range["start_index"] == 0
        and record.target_range["start_index"] == 4
    ]
    assert [record.source_range["width"] for record in shifted_records] == [4]


def test_step1_public_recognizer_feeds_hypothesis_seeds_without_raw_patterns() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={
            "IN": ["10110000", "11100000", "00110000"],
            "OUT": ["00001011", "00001110", "00000011"],
        },
        example_count=3,
    )
    observation = finalize_observation_output(analysis)

    assert any(
        record.pattern_type == "shifted_slice_equality"
        for record in observation.detector_records
    )
    assert any(seed.expression == "SHR_4(IN)" for seed in observation.candidate_seeds)


def test_candidate_planner_only_sees_finalized_public_seeds() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={"IN": ["00000001", "00000010"], "OUT": ["00000010", "00000100"]},
        example_count=2,
        pattern_records=[
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "same",
                "operation_hint": "left-by-1 slice movement",
                "supported_rows": (0, 1),
                "excluded_rows": (),
            }
        ],
    )
    assert analysis.proposed_seeds
    observation = finalize_observation_output(analysis)
    assert [seed.seed_id for seed in observation.candidate_seeds] == ["S1"]


def test_seed_planner_owns_final_public_seed_ids_and_unary_operator_tokens() -> None:
    analysis = analyze_observation(
        step_id="Step_1",
        columns={"IN": ["00000001", "00000010"], "OUT": ["00000010", "00000100"]},
        example_count=2,
        pattern_records=[
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "same",
                "operation_hint": "left-by-1 slice movement",
                "supported_rows": (0, 1),
                "excluded_rows": (),
            }
        ],
    )
    assert all(not hasattr(seed, "seed_id") for seed in analysis.proposed_seeds)
    observation = finalize_observation_output(analysis)
    assert [seed.operator for seed in observation.candidate_seeds] == ["SHL_1"]


def test_grouped_step2_claim_rows_are_recomputed_not_naively_union_merged() -> None:
    detectors = [
        DetectorRecord(
            pattern_id="P1",
            pattern_type="conditional_follow_pattern",
            source_column_ids=["A", "B"],
            target_column_id="OUT",
            supported_rows=["Row_0", "Row_1"],
            excluded_rows=["Row_2"],
            matched_examples=[],
            excluded_examples=[],
            relationship_text="follow branch",
            mechanism_hint="follow branch",
            condition_column_id="B",
            condition_value=0,
            reference_column_id="A",
        ),
        DetectorRecord(
            pattern_id="P2",
            pattern_type="conditional_invert_pattern",
            source_column_ids=["A", "B"],
            target_column_id="OUT",
            supported_rows=["Row_2"],
            excluded_rows=["Row_1"],
            matched_examples=[],
            excluded_examples=[],
            relationship_text="invert branch",
            mechanism_hint="invert branch",
            condition_column_id="B",
            condition_value=1,
            reference_column_id="A",
        ),
    ]
    claims, _, _ = build_step2_claims(detectors)
    assert claims[0].supported_rows == ["Row_0"]
    assert claims[0].excluded_rows == []


def test_step2_follow_invert_bundle_maps_to_direct_xor_seed() -> None:
    _, hypotheses, seeds = build_step2_claims(
        [
            _step2_detector(
                "P1",
                "conditional_follow_pattern",
                source_column_ids=["Col_1", "Col_2"],
                condition_column_id="Col_2",
                condition_value=0,
                reference_column_id="Col_1",
            ),
            _step2_detector(
                "P2",
                "conditional_invert_pattern",
                source_column_ids=["Col_1", "Col_2"],
                condition_column_id="Col_2",
                condition_value=1,
                reference_column_id="Col_1",
            ),
        ]
    )

    assert hypotheses[0].primary_family == "xor"
    assert [seed.expression for seed in seeds] == ["XOR(Col_1,Col_2)"]


def test_step2_boolean_dual_bundle_does_not_emit_unary_wrapper_seed() -> None:
    _, hypotheses, seeds = build_step2_claims(
        [
            _step2_detector(
                "P1",
                "conditional_follow_pattern",
                source_column_ids=["Col_1", "Col_2"],
                condition_column_id="Col_2",
                condition_value=1,
                reference_column_id="Col_1",
            ),
            _step2_detector(
                "P2",
                "conditional_invert_pattern",
                source_column_ids=["Col_1", "Col_2"],
                condition_column_id="Col_2",
                condition_value=0,
                reference_column_id="Col_1",
            ),
        ]
    )

    assert hypotheses[0].primary_family == "xor"
    assert seeds == []


def test_step2_force_follow_bundles_map_only_direct_and_or_seeds() -> None:
    _, _, and_seeds = build_step2_claims(
        [
            _step2_detector(
                "P1",
                "conditional_force_zero_pattern",
                source_column_ids=["Col_1"],
                condition_column_id="Col_2",
                condition_value=0,
            ),
            _step2_detector(
                "P2",
                "conditional_follow_pattern",
                source_column_ids=["Col_1", "Col_2"],
                condition_column_id="Col_2",
                condition_value=1,
                reference_column_id="Col_1",
            ),
        ]
    )
    _, _, or_seeds = build_step2_claims(
        [
            _step2_detector(
                "P1",
                "conditional_follow_pattern",
                source_column_ids=["Col_1", "Col_2"],
                condition_column_id="Col_2",
                condition_value=0,
                reference_column_id="Col_1",
            ),
            _step2_detector(
                "P2",
                "conditional_force_one_pattern",
                source_column_ids=["Col_2"],
                condition_column_id="Col_2",
                condition_value=1,
            ),
        ]
    )
    _, and_dual_hypotheses, and_dual_seeds = build_step2_claims(
        [
            _step2_detector(
                "P1",
                "conditional_force_zero_pattern",
                source_column_ids=["Col_1"],
                condition_column_id="Col_2",
                condition_value=1,
            ),
            _step2_detector(
                "P2",
                "conditional_follow_pattern",
                source_column_ids=["Col_1", "Col_2"],
                condition_column_id="Col_2",
                condition_value=0,
                reference_column_id="Col_1",
            ),
        ]
    )

    assert [seed.expression for seed in and_seeds] == ["AND(Col_1,Col_2)"]
    assert [seed.expression for seed in or_seeds] == ["OR(Col_1,Col_2)"]
    assert and_dual_hypotheses[0].primary_family == "and"
    assert and_dual_seeds == []


def test_step2_selector_and_consensus_records_map_to_choice_and_maj_seeds() -> None:
    _, _, choice_seeds = build_step2_claims(
        [
            _step2_detector(
                "P1",
                "selector_split_pattern",
                source_column_ids=["Col_1", "Col_2", "Col_3"],
                selector_column_id="Col_1",
                true_source_column_id="Col_2",
                false_source_column_id="Col_3",
            )
        ]
    )
    _, _, maj_seeds = build_step2_claims(
        [
            _step2_detector(
                "P1",
                "consensus_pattern",
                source_column_ids=["Col_1", "Col_2", "Col_3"],
                consensus_column_ids=["Col_1", "Col_2", "Col_3"],
            )
        ]
    )

    assert [seed.expression for seed in choice_seeds] == ["CHOICE(Col_1,Col_2,Col_3)"]
    assert [seed.expression for seed in maj_seeds] == ["MAJ(Col_1,Col_2,Col_3)"]


def test_step2_composition_seed_surface_has_no_negated_binary_or_ternary_ops() -> None:
    _, _, seeds = build_step2_claims(
        [
            _step2_detector(
                "P1",
                "conditional_follow_pattern",
                source_column_ids=["Col_1", "Col_2"],
                condition_column_id="Col_2",
                condition_value=0,
                reference_column_id="Col_1",
            ),
            _step2_detector(
                "P2",
                "conditional_invert_pattern",
                source_column_ids=["Col_1", "Col_2"],
                condition_column_id="Col_2",
                condition_value=1,
                reference_column_id="Col_1",
            ),
            _step2_detector(
                "P3",
                "selector_split_pattern",
                source_column_ids=["Col_1", "Col_2", "Col_3"],
                selector_column_id="Col_1",
                true_source_column_id="Col_2",
                false_source_column_id="Col_3",
            ),
            _step2_detector(
                "P4",
                "consensus_pattern",
                source_column_ids=["Col_1", "Col_2", "Col_3"],
                consensus_column_ids=["Col_1", "Col_2", "Col_3"],
            ),
        ]
    )

    allowed_composition_ops = {"AND", "OR", "XOR", "CHOICE", "MAJ"}
    assert seeds
    assert all(seed.operator in allowed_composition_ops for seed in seeds)
    assert all(not seed.operator.startswith("NOT_") for seed in seeds)


def test_step2_composition_source_columns_exclude_in_out_and_diff_columns() -> None:
    assert _composition_source_columns(
        {
            "IN": [],
            "OUT": [],
            "Diff_Col_1_X_OUT": [],
            "Col_2": [],
            "Col_1": [],
        }
    ) == ["Col_1", "Col_2"]


def test_step2_analyzer_uses_col_n_sources_and_attaches_detector_examples() -> None:
    reference_values = ["10101010", "11001100", "11110000"]
    condition_values = ["00001111", "00111100", "01010101"]
    analysis = analyze_observation(
        step_id="Step_2",
        columns={
            "IN": ["00000000", "00000000", "00000000"],
            "Col_1": reference_values,
            "Col_2": condition_values,
            "Diff_Col_1_X_OUT": ["11111111", "11111111", "11111111"],
            "OUT": _conditional_xor_out(reference_values, condition_values),
        },
        example_count=3,
    )

    assert analysis.detector_records
    assert all(
        source_id.startswith("Col_") and not source_id.startswith("Diff_Col_")
        for record in analysis.detector_records
        for source_id in record.source_column_ids
    )
    assert all(record.matched_examples for record in analysis.detector_records)
    assert all(
        not hasattr(record, "candidate_target_value")
        and not hasattr(record, "fit_score")
        and not hasattr(record, "exact_rows")
        for record in analysis.detector_records
    )


def test_step2_detectors_enforce_minimum_applicable_rows() -> None:
    records = run_detectors(
        columns={
            "Col_1": ["00001111", "11110000"],
            "OUT": ["00001111", "11110000"],
        },
        target_column="OUT",
        source_column_ids=["Col_1"],
        example_count=2,
    )

    assert records == []


def test_step2_conditional_follow_invert_and_force_detector_families() -> None:
    reference_values = ["10101010", "11001100", "11110000"]
    condition_values = ["00001111", "00111100", "01010101"]
    xor_records = run_detectors(
        columns={
            "Col_1": reference_values,
            "Col_2": condition_values,
            "OUT": _conditional_xor_out(reference_values, condition_values),
        },
        target_column="OUT",
        source_column_ids=["Col_1", "Col_2"],
        example_count=3,
    )

    assert any(
        record.pattern_type == "conditional_follow_pattern"
        and record.condition_column_id == "Col_2"
        and record.condition_value == 0
        and record.reference_column_id == "Col_1"
        for record in xor_records
    )
    assert any(
        record.pattern_type == "conditional_invert_pattern"
        and record.condition_column_id == "Col_2"
        and record.condition_value == 1
        and record.reference_column_id == "Col_1"
        for record in xor_records
    )

    force_records = run_detectors(
        columns={
            "Col_2": condition_values,
            "OUT": condition_values,
        },
        target_column="OUT",
        source_column_ids=["Col_2"],
        example_count=3,
    )
    assert {record.pattern_type for record in force_records} >= {
        "conditional_force_zero_pattern",
        "conditional_force_one_pattern",
    }


def test_step2_selector_and_consensus_detector_families() -> None:
    selector_values = ["00001111", "00111100", "01010101"]
    true_values = ["10101010", "11110000", "11001100"]
    false_values = ["01010101", "00001111", "00110011"]
    selector_records = run_detectors(
        columns={
            "Col_1": selector_values,
            "Col_2": true_values,
            "Col_3": false_values,
            "OUT": _selector_out(selector_values, true_values, false_values),
        },
        target_column="OUT",
        source_column_ids=["Col_1", "Col_2", "Col_3"],
        example_count=3,
    )
    assert any(
        record.pattern_type == "selector_split_pattern"
        and record.selector_column_id == "Col_1"
        for record in selector_records
    )

    a_values = ["10101010", "11110000", "11001100"]
    b_values = ["10001010", "11111100", "01001100"]
    c_values = ["00101011", "01110000", "11011100"]
    consensus_records = run_detectors(
        columns={
            "Col_1": a_values,
            "Col_2": b_values,
            "Col_3": c_values,
            "OUT": _majority_out(a_values, b_values, c_values),
        },
        target_column="OUT",
        source_column_ids=["Col_1", "Col_2", "Col_3"],
        example_count=3,
    )
    assert any(
        record.pattern_type == "consensus_pattern" for record in consensus_records
    )


def test_step2_selector_detector_tests_swapped_branch_orientation() -> None:
    selector_values = ["00001111", "00111100", "01010101"]
    false_values = ["01010101", "00001111", "00110011"]
    true_values = ["10101010", "11110000", "11001100"]

    selector_records = run_detectors(
        columns={
            "Col_1": selector_values,
            "Col_2": false_values,
            "Col_3": true_values,
            "OUT": _selector_out(selector_values, true_values, false_values),
        },
        target_column="OUT",
        source_column_ids=["Col_1", "Col_2", "Col_3"],
        example_count=3,
    )

    assert any(
        record.pattern_type == "selector_split_pattern"
        and record.selector_column_id == "Col_1"
        and record.true_source_column_id == "Col_3"
        and record.false_source_column_id == "Col_2"
        for record in selector_records
    )
