from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from reasoners.bit_manipulation import reasoning_bit_manipulation
from reasoners.bit_manipulation.calculation import ComputedColumn, ComputedRowValue
from reasoners.bit_manipulation.dto import (
    build_bit_manipulation_proof_dto,
    serialize_bit_proof_dto,
)
from reasoners.bit_manipulation.input import (
    BitInvestigationExample,
    BitInvestigationMetadata,
    BitInvestigationProblem,
)
from reasoners.bit_manipulation.formula import evaluate_formula, parse_formula
from reasoners.bit_manipulation.patterns import PatternEvidenceBuilder

from .fixtures import (
    REQUIRED_FIXTURE_IDS,
    assert_exactly_one_boxed_answer,
    load_required_fixture_payloads,
    problem_from_fixture_payload,
)


EXPECTED_TARGET_ANSWERS = {
    "0031df9c": "00110100",
    "00066667": "10010111",
    "000b53cf": "01000011",
    "01d894fb": "11000000",
    "004ef7c7": "11111111",
    "01e395d0": "01011101",
    "0ec17d2e": "00111111",
}

STEP_1_FAMILIES = {
    "same_slice_equality",
    "inverted_slice_equality",
    "shifted_slice_equality",
    "inverted_shifted_slice_equality",
    "constant_region",
}
COMPOSITION_FAMILIES = {
    "conditional_follow_pattern",
    "conditional_invert_pattern",
    "conditional_force_zero_pattern",
    "conditional_force_one_pattern",
    "selector_split_pattern",
    "consensus_pattern",
    "truth_table_signature_pattern",
    "xor_difference_pattern",
    "one_support_intersection_pattern",
    "zero_support_intersection_pattern",
}
FORBIDDEN_HYPOTHESIS_FIELDS = {
    "transformation_note",
    "search_hint",
    "claim_summary",
    "relationship_text",
    "mechanism_hint",
    "explanatory_note",
    "why_it_matches",
}


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_every_materialized_column_has_public_pattern_evidence_and_hypothesis(
    fixture_id: str,
) -> None:
    payload = load_required_fixture_payloads()[fixture_id]

    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )

    assert serialized["final_answer"] == EXPECTED_TARGET_ANSWERS[fixture_id]
    pb_ids: list[str] = []
    for materialization in _materializations(serialized):
        hypothesis = materialization["hypothesis"]
        assert hypothesis["dto_kind"] == "public"
        assert hypothesis["step_id"] == materialization["step_id"]
        assert hypothesis["candidate_id"] == materialization["candidate_id"]
        assert hypothesis["result_column_id"] == materialization["column_id"]
        assert hypothesis["expression"] == materialization["expression"]
        assert hypothesis["operator"] == materialization["operator"]
        assert tuple(hypothesis["source_refs"]) == tuple(materialization["source_refs"])
        assert hypothesis["computed_column_ref"] == materialization["column_id"]
        validation_ids = {
            evidence["evidence_id"]
            for evidence in materialization["validation"]["local_structural_evidence"]
        }
        assert hypothesis["validation_ref"] in validation_ids
        assert hypothesis["pattern_bundles"]
        assert hypothesis["pattern_evidence"]
        pattern_evidence_ids = {
            evidence["evidence_id"] for evidence in hypothesis["pattern_evidence"]
        }
        assert pattern_evidence_ids <= set(hypothesis["evidence_refs"])
        assert set(hypothesis).isdisjoint(FORBIDDEN_HYPOTHESIS_FIELDS)
        assert all(
            re.fullmatch(r"(?:PE|PB|VE|CE|CMP)_[1-9][0-9]*", ref)
            for ref in hypothesis["evidence_refs"]
        )
        assert all(
            re.fullmatch(r"PE_[1-9][0-9]*", ref)
            for evidence in hypothesis["pattern_bundles"]
            for ref in evidence["evidence_ids"]
        )
        pb_ids.extend(bundle["bundle_id"] for bundle in hypothesis["pattern_bundles"])

    evidence_ids = list(_all_evidence_ids(serialized))
    assert len(evidence_ids) == len(set(evidence_ids))
    pe_ids = [
        evidence_id for evidence_id in evidence_ids if evidence_id.startswith("PE_")
    ]
    assert sorted(pe_ids, key=_evidence_sort) == [
        f"PE_{index}" for index in range(1, len(pe_ids) + 1)
    ]
    assert pb_ids == [f"PB_{index}" for index in range(1, len(pb_ids) + 1)]


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_step_1_observations_are_visible_state_only_and_linked(
    fixture_id: str,
) -> None:
    payload = load_required_fixture_payloads()[fixture_id]
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )

    step_1 = serialized["steps"][0]
    for materialization in step_1["materializations"]:
        observations = materialization["hypothesis"]["visible_pattern_observations"]
        observation_ids = [item["observation_id"] for item in observations]

        assert observations
        assert materialization["operation_introduction"] is not None
        assert materialization["operation_introduction"]["linked_observation_ids"] == (
            observation_ids
        )
        assert materialization["validation"]["operation_pattern_validation"] is not None
        assert (
            materialization["validation"]["operation_pattern_validation"]["target"][
                "linked_observation_ids"
            ]
            == observation_ids
        )
        assert (
            materialization["validation"]["operation_pattern_validation"]["result"][
                "linked_observation_ids"
            ]
            == observation_ids
        )
        assert (
            materialization["validation"]["operation_pattern_validation"]["result"][
                "all_observed_bits_realized"
            ]
            is True
        )
        for observation in observations:
            _assert_step_1_visible_observation_contract(
                observation, materialization["column_id"]
            )


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_non_root_step_2_3_materializations_have_visible_observations_and_operation_validation(
    fixture_id: str,
) -> None:
    payload = load_required_fixture_payloads()[fixture_id]
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )
    plan_order = {
        node["column_id"]: index for index, node in enumerate(serialized["column_plan"])
    }

    checked = 0
    for step in serialized["steps"]:
        if step["step_id"] not in {"Step_2", "Step_3"}:
            continue
        same_wave_candidates = {
            item["candidate_id"] for item in step["materializations"]
        }
        for materialization in step["materializations"]:
            if materialization["column_id"] == serialized["root_column_id"]:
                continue
            checked += 1
            observations = materialization["hypothesis"]["visible_pattern_observations"]
            observation_ids = [item["observation_id"] for item in observations]
            introduction = materialization["operation_introduction"]
            validation = materialization["validation"]
            operation_validation = validation["operation_pattern_validation"]

            assert observations
            assert introduction is not None
            assert introduction["linked_observation_ids"] == observation_ids
            assert operation_validation is not None
            assert operation_validation["target"]["linked_observation_ids"] == (
                observation_ids
            )
            assert operation_validation["result"]["linked_observation_ids"] == (
                observation_ids
            )
            assert operation_validation["result"]["all_observed_bits_realized"] is True
            assert validation["root_output_validation_target"] is None
            assert validation["root_output_validation"] is None

            materialized_column_id = materialization["column_id"]
            future_columns = {
                column_id
                for column_id, index in plan_order.items()
                if index > plan_order[materialized_column_id]
            }
            for observation in observations:
                _assert_step_2_3_visible_observation_contract(
                    observation=observation,
                    materialized_column_id=materialized_column_id,
                    visible_columns_before=step["visible_columns_before"],
                    same_wave_candidates=same_wave_candidates,
                    future_columns=future_columns,
                )

    expected_intermediates = {
        "004ef7c7": 1,
        "01e395d0": 1,
        "0ec17d2e": 3,
    }.get(fixture_id, 0)
    assert checked == expected_intermediates


def test_pattern_row_evidence_detects_candidate_value_mismatch() -> None:
    column = _bad_xor_column()

    hypothesis = PatternEvidenceBuilder(support_row_count=1).build_hypothesis(
        step_id="Step_2",
        candidate_id="candidate_1",
        column=column,
        visible_columns_before=("A", "B"),
    )

    assert any(
        evidence.support_level == "diagnostic"
        for evidence in hypothesis.pattern_evidence
    )
    row_evidence = next(
        evidence.row_evidence[0]
        for evidence in hypothesis.pattern_evidence
        if evidence.family == "conditional_invert_pattern"
    )
    assert row_evidence.candidate_value == "00000000"
    assert row_evidence.expected_value == "11111111"
    assert row_evidence.matched is False
    assert row_evidence.mismatch_bits == (7, 6, 5, 4, 3, 2, 1, 0)


def test_fallback_evidence_detects_candidate_value_mismatch() -> None:
    hypothesis = PatternEvidenceBuilder(support_row_count=1).build_hypothesis(
        step_id="Step_2",
        candidate_id="candidate_1",
        column=_bad_xor_column(),
        visible_columns_before=("A", "B"),
    )
    bundle_detail = hypothesis.pattern_bundles[0].fallback_evidence

    truth_signature = next(
        detail
        for detail in bundle_detail
        if "TruthTableSignature" in type(detail).__name__
    )
    xor_detail = next(
        detail
        for detail in bundle_detail
        if "XorDifferencePatternEvidence" in type(detail).__name__
    )
    xor_orientations = {
        detail.orientation
        for detail in bundle_detail
        if "XorDifferencePatternEvidence" in type(detail).__name__
    }
    assert truth_signature.match_count == 0
    assert truth_signature.mismatch_count == 8
    assert xor_detail.matched_bit_count == 0
    assert xor_detail.mismatched_bit_count == 8
    assert xor_detail.row_summaries[0].expected_value == "11111111"
    assert xor_orientations == {
        "result_xor_left_equals_right",
        "result_xor_right_equals_left",
    }
    assert all(
        evidence.support_level == "diagnostic"
        for evidence in hypothesis.pattern_evidence
        if evidence.family
        in {"truth_table_signature_pattern", "xor_difference_pattern"}
    )
    assert {
        detail.evidence_id for detail in bundle_detail if hasattr(detail, "evidence_id")
    } <= set(hypothesis.evidence_refs)


def test_symmetric_binary_pattern_evidence_scores_operand_orientation() -> None:
    column = ComputedColumn(
        dto_kind="public",
        column_id="C_or",
        expression="OR(A,B)",
        operator="OR",
        source_refs=("A", "B"),
        row_values=(
            ComputedRowValue(
                dto_kind="public",
                row_id="Row_1",
                is_query_row=False,
                source_values={"A": "11110000", "B": "11111111"},
                computed_value="11111111",
                bit_calculations=(),
            ),
            ComputedRowValue(
                dto_kind="public",
                row_id="Row_2",
                is_query_row=False,
                source_values={"A": "11110000", "B": "11111111"},
                computed_value="11111111",
                bit_calculations=(),
            ),
            ComputedRowValue(
                dto_kind="public",
                row_id="Row_3",
                is_query_row=False,
                source_values={"A": "11110000", "B": "11111111"},
                computed_value="11111111",
                bit_calculations=(),
            ),
        ),
        computed_query_value="11111111",
    )

    hypothesis = PatternEvidenceBuilder(support_row_count=3).build_hypothesis(
        step_id="Step_2",
        candidate_id="candidate_1",
        column=column,
        visible_columns_before=("A", "B"),
    )

    follow = next(
        evidence
        for evidence in hypothesis.pattern_evidence
        if evidence.family == "conditional_follow_pattern"
    )
    roles = {role.role: role.source_ref for role in follow.role_binding.source_roles}
    assert roles == {"left_operand": "B", "right_operand": "A"}
    assert follow.coverage.applicable_bit_count == 12


def test_branch_mismatch_reason_uses_contract_limitation_value() -> None:
    hypothesis = PatternEvidenceBuilder(support_row_count=1).build_hypothesis(
        step_id="Step_2",
        candidate_id="candidate_1",
        column=_bad_xor_column(),
        visible_columns_before=("A", "B"),
    )

    reasons = {
        branch.missing_reason
        for evidence in hypothesis.pattern_evidence
        for branch in evidence.branch_coverage
        if branch.missing_reason is not None
    }
    assert "semantic_mismatch" not in reasons
    assert "bit_mismatch_present" in reasons


def test_not_rotl_unary_evidence_uses_inverted_wraparound_mapping() -> None:
    column = ComputedColumn(
        dto_kind="public",
        column_id="C_not_rotl",
        expression="NOT_ROTL_3(IN)",
        operator="ROTL",
        source_refs=("IN",),
        row_values=(
            ComputedRowValue(
                dto_kind="public",
                row_id="Row_1",
                is_query_row=False,
                source_values={"IN": "10110010"},
                computed_value="01101010",
                bit_calculations=(),
            ),
        ),
        computed_query_value="00000000",
    )

    hypothesis = PatternEvidenceBuilder(support_row_count=1).build_hypothesis(
        step_id="Step_1",
        candidate_id="candidate_1",
        column=column,
        visible_columns_before=(),
    )

    assert {evidence.family for evidence in hypothesis.pattern_evidence} == {
        "inverted_shifted_slice_equality"
    }
    assert all(
        mapping.mapping_kind == "inverted_shifted"
        for evidence in hypothesis.pattern_evidence
        for mapping in evidence.unary_mapping
    )


def test_rotate_evidence_uses_wraparound_not_fill_constants_and_caps_coincidental_constants() -> (
    None
):
    payload = load_required_fixture_payloads()["0031df9c"]

    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )
    materialization = serialized["steps"][0]["materializations"][0]
    hypothesis = materialization["hypothesis"]

    assert materialization["operator"] == "ROTL"
    assert {evidence["family"] for evidence in hypothesis["pattern_evidence"]} == {
        "shifted_slice_equality"
    }
    assert all(
        mapping["mapping_kind"] == "wraparound"
        for evidence in hypothesis["pattern_evidence"]
        for mapping in evidence["unary_mapping"]
    )
    assert not any(
        evidence["family"] == "constant_region"
        for evidence in hypothesis["pattern_evidence"]
    )
    for evidence in hypothesis["pattern_evidence"]:
        for slice_summary in evidence["slice_summary"]:
            if slice_summary["coincidental_constant_possible"]:
                assert slice_summary["support_level"] in {"partial", "diagnostic"}


@pytest.mark.parametrize(
    ("fixture_id", "operator", "families"),
    [
        (
            "00066667",
            "XOR",
            {"conditional_follow_pattern", "conditional_invert_pattern"},
        ),
        (
            "01d894fb",
            "AND",
            {"conditional_force_zero_pattern", "conditional_follow_pattern"},
        ),
        (
            "004ef7c7",
            "OR",
            {"conditional_follow_pattern", "conditional_force_one_pattern"},
        ),
        ("000b53cf", "CHOICE", {"selector_split_pattern"}),
        (
            "0ec17d2e",
            "OR",
            {"conditional_follow_pattern", "conditional_force_one_pattern"},
        ),
    ],
)
def test_composition_primary_families_and_support_levels_follow_contract(
    fixture_id: str, operator: str, families: set[str]
) -> None:
    payload = load_required_fixture_payloads()[fixture_id]
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )

    matches = [
        materialization
        for materialization in _materializations(serialized)
        if materialization["operator"] == operator
        and materialization["step_id"] != "Step_1"
    ]
    assert matches
    materialization = matches[-1]
    evidence_by_family = {
        evidence["family"]: evidence
        for evidence in materialization["hypothesis"]["pattern_evidence"]
    }
    assert families <= set(evidence_by_family)
    for family in families:
        evidence = evidence_by_family[family]
        assert evidence["support_level"] in {"direct", "partial", "diagnostic"}
        assert evidence["coverage"]["applicable_row_count"] <= len(
            serialized["support_rows"]
        )
        assert evidence["coverage"]["applicable_bit_count"] <= (
            len(serialized["support_rows"]) * 8
        )
        assert evidence["coverage"]["mismatched_bit_count"] == 0
        assert all(
            branch["support_level"] != "direct" or branch["mismatched_bit_count"] == 0
            for branch in evidence["branch_coverage"]
        )


def test_0ec17d2e_step_4_visible_observations_target_out_with_row_1_bit_evidence() -> (
    None
):
    payload = load_required_fixture_payloads()["0ec17d2e"]

    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )

    step_4 = next(step for step in serialized["steps"] if step["step_id"] == "Step_4")
    materialization = step_4["materializations"][0]
    observations = {
        observation["family"]: observation
        for observation in materialization["hypothesis"]["visible_pattern_observations"]
    }

    assert step_4["visible_columns_before"] == [
        "Col_1",
        "Col_2",
        "Col_3",
        "Col_4",
        "Col_5",
        "Col_6",
        "Col_7",
    ]
    assert materialization["operator"] == "XOR"
    assert materialization["source_refs"] == ["Col_6", "Col_7"]
    assert set(observations) == {
        "conditional_follow_pattern",
        "conditional_invert_pattern",
    }

    follow = observations["conditional_follow_pattern"]
    invert = observations["conditional_invert_pattern"]
    for observation in (follow, invert):
        assert observation["visible_columns_before"] == step_4["visible_columns_before"]
        assert observation["visible_sources"] == ["Col_6", "Col_7"]
        assert observation["visible_target"] == "OUT"
        assert "coverage" not in observation
        assert "branch_coverage" not in observation
        assert "applicable_bit_count" not in observation
        assert "expression" not in observation
        assert "operator" not in observation

    assert follow["role_binding"] == {
        "condition_ref": "Col_7",
        "condition_value": "0",
        "reference_ref": "Col_6",
        "target_ref": "OUT",
    }
    assert invert["role_binding"] == {
        "condition_ref": "Col_7",
        "condition_value": "1",
        "reference_ref": "Col_6",
        "target_ref": "OUT",
    }
    assert _row_slice(follow, "Row_1") == {
        "dto_kind": "public",
        "evidence_ref": "VPO_1:Row_1:slice",
        "observation_id": "VPO_1",
        "row_id": "Row_1",
        "visible_source_refs": ["Col_6", "Col_7"],
        "visible_target_ref": "OUT",
        "bit_labels": ["b7", "b6", "b4"],
        "source_bits_by_ref": {
            "Col_6": ["0", "1", "1"],
            "Col_7": ["0", "0", "0"],
        },
        "target_bits": ["0", "1", "1"],
        "relation": "OUT follows Col_6 where Col_7 is 0",
    }
    assert _row_slice(invert, "Row_1") == {
        "dto_kind": "public",
        "evidence_ref": "VPO_2:Row_1:slice",
        "observation_id": "VPO_2",
        "row_id": "Row_1",
        "visible_source_refs": ["Col_6", "Col_7"],
        "visible_target_ref": "OUT",
        "bit_labels": ["b5", "b3", "b2", "b1", "b0"],
        "source_bits_by_ref": {
            "Col_6": ["0", "0", "0", "0", "1"],
            "Col_7": ["1", "1", "1", "1", "1"],
        },
        "target_bits": ["1", "1", "1", "1", "0"],
        "relation": "OUT is NOT Col_6 where Col_7 is 1",
    }
    assert [
        (bit["bit_label"], bit["source_bits_by_ref"]["Col_6"], bit["target_bit"])
        for bit in follow["public_evidence_bits"]
        if bit["row_id"] == "Row_1"
    ] == [
        ("b7", "0", "0"),
        ("b6", "1", "1"),
        ("b4", "1", "1"),
    ]
    assert [
        (bit["bit_label"], bit["source_bits_by_ref"]["Col_6"], bit["target_bit"])
        for bit in invert["public_evidence_bits"]
        if bit["row_id"] == "Row_1"
    ] == [
        ("b5", "0", "1"),
        ("b3", "0", "1"),
        ("b2", "0", "1"),
        ("b1", "0", "1"),
        ("b0", "1", "0"),
    ]


def test_fallback_evidence_is_public_capped_and_lower_preference() -> None:
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(
            BitInvestigationProblem(
                id="phase7_fallback_contract",
                examples=(
                    BitInvestigationExample(
                        row_id="Row_1",
                        input_value="00000000",
                        output_value="11111111",
                    ),
                ),
                target_input="10101010",
                chosen_formula="XOR(IN,NOT(IN))",
                phase_label="test",
                solved_phase=7,
                original_prompt=None,
                artifact_metadata=BitInvestigationMetadata(
                    source_path="",
                    line_number=1,
                    gold_answer=None,
                    prediction=None,
                    correct=True,
                    validated_correct=True,
                    formula_replay_error=None,
                ),
            )
        )
    )

    fallback_evidence = [
        evidence
        for materialization in _materializations(serialized)
        for evidence in materialization["hypothesis"]["pattern_evidence"]
        if evidence["family"]
        in {
            "truth_table_signature_pattern",
            "xor_difference_pattern",
            "one_support_intersection_pattern",
            "zero_support_intersection_pattern",
        }
    ]
    assert fallback_evidence
    assert all(
        evidence["support_level"] == "fallback" for evidence in fallback_evidence
    )
    assert all(
        re.fullmatch(r"PE_[1-9][0-9]*", evidence["evidence_id"])
        for evidence in fallback_evidence
    )
    evidence_ids = [
        evidence_id
        for evidence in fallback_evidence
        for evidence_id in _all_evidence_ids(evidence)
    ]
    assert len(evidence_ids) == len(set(evidence_ids))
    dto_evidence_ids = _all_evidence_ids(serialized)
    assert len(dto_evidence_ids) == len(set(dto_evidence_ids))
    bundle_fallback = [
        detail
        for materialization in _materializations(serialized)
        for bundle in materialization["hypothesis"]["pattern_bundles"]
        for detail in bundle["fallback_evidence"]
    ]
    assert any("source_tuple" in detail for detail in bundle_fallback)
    assert any("orientation" in detail for detail in bundle_fallback)


def test_weak_composition_branch_is_not_direct_and_marks_non_applicable_rows() -> None:
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(
            BitInvestigationProblem(
                id="phase7_weak_branch_contract",
                examples=(
                    BitInvestigationExample(
                        row_id="Row_1",
                        input_value="00000001",
                        output_value="10000001",
                    ),
                    BitInvestigationExample(
                        row_id="Row_2",
                        input_value="00000000",
                        output_value="00000000",
                    ),
                    BitInvestigationExample(
                        row_id="Row_3",
                        input_value="00000010",
                        output_value="00000010",
                    ),
                ),
                target_input="00000100",
                chosen_formula="XOR(IN,SHL_7(IN))",
                phase_label="test",
                solved_phase=7,
                original_prompt=None,
                artifact_metadata=BitInvestigationMetadata(
                    source_path="",
                    line_number=1,
                    gold_answer=None,
                    prediction=None,
                    correct=True,
                    validated_correct=True,
                    formula_replay_error=None,
                ),
            )
        )
    )

    xor_materialization = [
        materialization
        for materialization in _materializations(serialized)
        if materialization["operator"] == "XOR"
    ][0]
    invert_evidence = {
        evidence["family"]: evidence
        for evidence in xor_materialization["hypothesis"]["pattern_evidence"]
    }["conditional_invert_pattern"]

    assert invert_evidence["support_level"] == "partial"
    assert invert_evidence["coverage"]["applicable_row_count"] == 2
    assert invert_evidence["coverage"]["applicable_bit_count"] == 2
    assert invert_evidence["coverage"]["non_applicable_bit_count"] == 22
    assert [row["applicable"] for row in invert_evidence["row_evidence"]] == [
        True,
        False,
        True,
    ]
    assert invert_evidence["branch_coverage"][0]["missing_reason"] == (
        "weak_branch_coverage"
    )
    assert invert_evidence["branch_coverage"][0]["support_level"] == "partial"


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_validation_summary_counts_emitted_public_evidence_and_support_levels(
    fixture_id: str,
) -> None:
    payload = load_required_fixture_payloads()[fixture_id]
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )

    summary = serialized["validation_summary"]
    assert summary["evidence_id_count_by_family"] == _evidence_id_counts(serialized)
    assert summary["support_level_counts"] == _support_level_counts(serialized)
    assert summary["evidence_id_count_by_family"]
    assert summary["support_level_counts"]


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_pattern_evidence_public_boundary_and_normal_api_artifact_policy(
    fixture_id: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    payload = load_required_fixture_payloads()[fixture_id]

    output = reasoning_bit_manipulation(problem_from_fixture_payload(payload))
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )

    assert_exactly_one_boxed_answer(output, EXPECTED_TARGET_ANSWERS[fixture_id])
    assert not list(tmp_path.iterdir())
    scalar_strings = tuple(_scalar_strings(serialized))
    assert not any(
        re.fullmatch(r"(?:P|C|H|S|CP|CR|D|G)[0-9].*", value) for value in scalar_strings
    )
    assert not any("canonical" in value for value in scalar_strings)
    assert not any("chosen_formula" in value for value in scalar_strings)
    for evidence in [
        evidence
        for materialization in _materializations(serialized)
        for evidence in materialization["hypothesis"]["pattern_evidence"]
    ]:
        assert evidence["family"] in STEP_1_FAMILIES | COMPOSITION_FAMILIES
        assert evidence["evidence_id"].startswith("PE_")
        assert evidence["support_level"] in {
            "direct",
            "partial",
            "diagnostic",
            "fallback",
        }


def _materializations(serialized: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        materialization
        for step in serialized["steps"]
        for materialization in step["materializations"]
    ]


def _row_slice(observation: dict[str, Any], row_id: str) -> dict[str, Any]:
    return next(
        evidence
        for evidence in observation["public_evidence_slices"]
        if evidence["row_id"] == row_id
    )


def _bad_xor_column() -> ComputedColumn:
    return ComputedColumn(
        dto_kind="public",
        column_id="C_bad",
        expression="XOR(A,B)",
        operator="XOR",
        source_refs=("A", "B"),
        row_values=(
            ComputedRowValue(
                dto_kind="public",
                row_id="Row_1",
                is_query_row=False,
                source_values={"A": "00000000", "B": "11111111"},
                computed_value="00000000",
                bit_calculations=(),
            ),
        ),
        computed_query_value="00000000",
    )


def _assert_step_1_visible_observation_contract(
    observation: dict[str, Any], column_id: str
) -> None:
    forbidden_keys = {
        "expression",
        "operator",
        "pattern_target_ref",
        "candidate_value",
        "expected_value",
        "computed_value",
        "coverage",
        "branch_coverage",
        "applicable_bit_count",
        "matched_bit_count",
        "mismatched_bit_count",
        "mismatch_count",
        "exact_row_count",
        "support_level",
    }
    keys = _all_keys(observation)
    scalar_strings = set(_scalar_strings(observation))

    assert observation["dto_kind"] == "public"
    assert observation["step_id"] == "Step_1"
    assert observation["visible_sources"] == ["IN"]
    assert observation["visible_target"] != column_id
    assert observation["visible_target"].startswith("Target_Explaining_Bundle_")
    assert column_id not in scalar_strings
    assert not (keys & forbidden_keys)
    assert observation["public_evidence_bits"]
    assert observation["public_evidence_slices"]
    for bit in observation["public_evidence_bits"]:
        assert bit["visible_source_refs"] == ["IN"]
        assert bit["visible_target_ref"] == observation["visible_target"]
        assert set(bit["source_bits_by_ref"]) == {"IN"}
        assert bit["source_bits_by_ref"]["IN"] in {"0", "1"}
        assert bit["target_bit"] in {"0", "1"}
    for evidence_slice in observation["public_evidence_slices"]:
        assert evidence_slice["visible_source_refs"] == ["IN"]
        assert evidence_slice["visible_target_ref"] == observation["visible_target"]
        assert set(evidence_slice["source_bits_by_ref"]) == {"IN"}
        assert len(evidence_slice["source_bits_by_ref"]["IN"]) == len(
            evidence_slice["target_bits"]
        )


def _assert_step_2_3_visible_observation_contract(
    *,
    observation: dict[str, Any],
    materialized_column_id: str,
    visible_columns_before: list[str],
    same_wave_candidates: set[str],
    future_columns: set[str],
) -> None:
    forbidden_keys = {
        "expression",
        "operator",
        "pattern_target_ref",
        "candidate_value",
        "expected_value",
        "computed_value",
        "coverage",
        "branch_coverage",
        "applicable_bit_count",
        "matched_bit_count",
        "mismatched_bit_count",
        "mismatch_count",
        "exact_row_count",
        "support_level",
    }
    allowed_visible_refs = {"IN", "OUT", *visible_columns_before}
    scalar_strings = set(_scalar_strings(observation))

    assert observation["dto_kind"] == "public"
    assert observation["step_id"] in {"Step_2", "Step_3"}
    assert set(observation["visible_sources"]) <= allowed_visible_refs
    assert observation["visible_target"] == "OUT"
    assert materialized_column_id not in scalar_strings
    assert not (same_wave_candidates & scalar_strings)
    assert not (future_columns & scalar_strings)
    assert not (_all_keys(observation) & forbidden_keys)
    assert observation["public_evidence_bits"]
    assert observation["public_evidence_slices"]
    for bit in observation["public_evidence_bits"]:
        assert set(bit["visible_source_refs"]) <= allowed_visible_refs
        assert bit["visible_target_ref"] == observation["visible_target"]
        assert bit["target_bit"] in {"0", "1"}
        assert materialized_column_id not in _scalar_strings(bit)
    for evidence_slice in observation["public_evidence_slices"]:
        assert set(evidence_slice["visible_source_refs"]) <= allowed_visible_refs
        assert evidence_slice["visible_target_ref"] == observation["visible_target"]
        assert len(evidence_slice["bit_labels"]) == len(evidence_slice["target_bits"])
        assert materialized_column_id not in _scalar_strings(evidence_slice)


def _semantic_expected_value(materialization: dict[str, Any], row_id: str) -> str:
    row = next(
        value
        for value in materialization["computed_column"]["row_values"]
        if value["row_id"] == row_id
    )
    expression = materialization["expression"]
    source = row["source_values"]["IN"]
    match = re.fullmatch(r"(NOT_)?(NOT|SHL|SHR|ROTL)(?:_(\d+))?\(IN\)", expression)
    if match is None:
        return evaluate_formula(parse_formula(expression), source)
    not_prefix, operator, amount_text = match.groups()
    amount = int(amount_text or 0)
    if operator == "NOT":
        value = source
    elif operator == "SHL":
        value = source[amount:] + ("0" * amount)
    elif operator == "SHR":
        value = ("0" * amount) + source[: 8 - amount]
    else:
        value = source[amount:] + source[:amount]
    if not_prefix or operator == "NOT":
        return "".join("1" if bit == "0" else "0" for bit in value)
    return value


def _scalar_strings(value: Any) -> tuple[str, ...]:
    if isinstance(value, dict):
        return tuple(
            scalar for child in value.values() for scalar in _scalar_strings(child)
        )
    if isinstance(value, list):
        return tuple(scalar for child in value for scalar in _scalar_strings(child))
    if isinstance(value, str):
        return (value,)
    return ()


def _all_keys(value: Any) -> set[str]:
    if isinstance(value, dict):
        keys = set(value)
        for child in value.values():
            keys.update(_all_keys(child))
        return keys
    if isinstance(value, list):
        keys: set[str] = set()
        for child in value:
            keys.update(_all_keys(child))
        return keys
    return set()


def _all_evidence_ids(value: Any) -> tuple[str, ...]:
    if isinstance(value, dict):
        ids = (
            (value["evidence_id"],) if isinstance(value.get("evidence_id"), str) else ()
        )
        if isinstance(value.get("comparison_id"), str) and "row_comparisons" in value:
            comparison_ids = (value["comparison_id"],)
        else:
            comparison_ids = ()
        return (
            ids
            + comparison_ids
            + tuple(
                evidence_id
                for child in value.values()
                for evidence_id in _all_evidence_ids(child)
            )
        )
    if isinstance(value, list):
        return tuple(
            evidence_id for child in value for evidence_id in _all_evidence_ids(child)
        )
    return ()


def _evidence_id_counts(serialized: dict[str, Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for evidence_id in _all_evidence_ids(serialized):
        family = evidence_id.split("_", maxsplit=1)[0]
        counts[family] = counts.get(family, 0) + 1
    for materialization in _materializations(serialized):
        for bundle in materialization["hypothesis"]["pattern_bundles"]:
            family = bundle["bundle_id"].split("_", maxsplit=1)[0]
            counts[family] = counts.get(family, 0) + 1
    return counts


def _support_level_counts(serialized: dict[str, Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for materialization in _materializations(serialized):
        hypothesis = materialization["hypothesis"]
        for bundle in hypothesis["pattern_bundles"]:
            level = bundle["support_level"]
            counts[level] = counts.get(level, 0) + 1
        for evidence in hypothesis["pattern_evidence"]:
            level = evidence["support_level"]
            counts[level] = counts.get(level, 0) + 1
        for evidence in materialization["validation"]["local_structural_evidence"]:
            level = evidence["support_level"]
            counts[level] = counts.get(level, 0) + 1
        for comparison in materialization["validation"]["comparisons"]:
            for summary in comparison["slice_summary"]:
                level = summary["support_level"]
                counts[level] = counts.get(level, 0) + 1
    for step in serialized["steps"]:
        frontier = step["candidate_frontier_validation"]
        if frontier is None:
            continue
        for evidence in frontier["composition_evidence"]:
            level = evidence["support_level"]
            counts[level] = counts.get(level, 0) + 1
    return counts


def _evidence_sort(evidence_id: str) -> int:
    return int(evidence_id.split("_")[1])
