from __future__ import annotations

import copy
import re
from typing import Any

import pytest

from reasoners.bit_manipulation.disclosure import validate_public_disclosure
from reasoners.bit_manipulation.calculation import ComputedColumn, ComputedRowValue
from reasoners.bit_manipulation.dto import (
    build_bit_manipulation_proof_dto,
    serialize_bit_proof_dto,
)
from reasoners.bit_manipulation.validation import ValidationEvidenceBuilder
from reasoners.bit_manipulation.input import (
    BitInvestigationExample,
    BitInvestigationMetadata,
    BitInvestigationProblem,
)
from reasoners.bit_manipulation.trace import ColumnPlanNode

from .fixtures import (
    REQUIRED_FIXTURE_IDS,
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


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_required_fixtures_emit_validation_root_and_composition_evidence(
    fixture_id: str,
) -> None:
    serialized = _fixture_dto(fixture_id)

    assert serialized["final_answer"] == EXPECTED_TARGET_ANSWERS[fixture_id]
    assert validate_public_disclosure(serialized) is None
    assert _ids(serialized, "VE")
    assert _ids(serialized, "CMP")

    root_materialization = [
        materialization
        for materialization in _materializations(serialized)
        if materialization["column_id"] == serialized["root_column_id"]
    ][0]
    root_validation = root_materialization["validation"]
    assert root_validation["root_outcome"] is not None
    assert (
        root_validation["root_outcome"]["root_column_id"]
        == serialized["root_column_id"]
    )
    assert root_validation["root_outcome"]["all_support_rows_match"] is True
    assert root_validation["root_outcome"]["mismatched_rows"] == []
    assert root_validation["root_outcome"]["comparison_id"] in {
        comparison["comparison_id"] for comparison in root_validation["comparisons"]
    }
    assert (
        serialized["validation_summary"]["root_comparison_id"]
        == root_validation["root_outcome"]["comparison_id"]
    )

    composition_count = sum(
        len(step["candidate_frontier_validation"]["composition_evidence"])
        for step in serialized["steps"]
        if step["candidate_frontier_validation"] is not None
    )
    if fixture_id == "0031df9c":
        assert composition_count == 0
    else:
        assert composition_count > 0


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_required_fixtures_attach_root_output_validation_only_to_root(
    fixture_id: str,
) -> None:
    serialized = _fixture_dto(fixture_id)
    support_out_by_row = {
        row["row_id"]: row["output_value"] for row in serialized["support_rows"]
    }
    materializations = _materializations(serialized)
    root_materializations = [
        materialization
        for materialization in materializations
        if materialization["column_id"] == serialized["root_column_id"]
    ]

    assert len(root_materializations) == 1
    root_materialization = root_materializations[0]
    root_validation = root_materialization["validation"]
    root_target = root_validation["root_output_validation_target"]
    root_result = root_validation["root_output_validation"]
    operation_validation = root_validation["operation_pattern_validation"]

    assert root_target is not None
    assert root_result is not None
    assert root_target["validation_scope"] == "root_output_support_rows"
    if operation_validation is not None:
        assert root_target is not operation_validation["target"]
        assert root_result is not operation_validation["result"]
        assert operation_validation["target"]["validation_scope"] == (
            "operation_pattern_observed_bits"
        )

    for record in (root_target, root_result):
        assert record["root_column_id"] == serialized["root_column_id"]
        assert record["materialized_candidate_id"] == root_materialization["candidate_id"]
        assert record["visible_target_ref"] == "OUT"

    assert root_target["support_row_ids"] == list(support_out_by_row)
    assert root_result["comparison_id"] == root_validation["root_outcome"][
        "comparison_id"
    ]
    assert root_result["all_support_rows_match"] is True
    assert root_result["mismatched_rows"] == []
    assert {
        row_result["row_id"]: row_result["out_value"]
        for row_result in root_result["row_results"]
    } == support_out_by_row
    assert all(
        row_result["matches_out"] is True
        and row_result["materialized_value"] == support_out_by_row[row_result["row_id"]]
        for row_result in root_result["row_results"]
    )

    for materialization in materializations:
        if materialization["column_id"] == serialized["root_column_id"]:
            continue
        validation = materialization["validation"]
        assert validation["root_output_validation_target"] is None
        assert validation["root_output_validation"] is None


def test_local_structural_evidence_is_candidate_internal_not_out_comparison() -> None:
    serialized = _fixture_dto("00066667")

    for evidence in [
        evidence
        for materialization in _materializations(serialized)
        for evidence in materialization["validation"]["local_structural_evidence"]
    ]:
        assert evidence["evidence_id"].startswith("VE_")
        assert evidence["subject_ref"].startswith("candidate_")
        assert "OUT" not in evidence
        assert not any(value == "OUT" for value in _scalar_strings(evidence))
        assert evidence["family"] in {
            "constant_region",
            "stable_slice_value",
            "sparse_region",
            "dense_region",
            "one_support_region",
            "zero_support_region",
        }


def test_comparisons_cover_out_visible_column_and_same_frontier_candidates() -> None:
    serialized = _fixture_dto("0ec17d2e")
    comparisons = [
        comparison
        for materialization in _materializations(serialized)
        for comparison in materialization["validation"]["comparisons"]
    ]

    assert {"OUT", "visible_column", "candidate_frontier"} <= {
        comparison["right_kind"] for comparison in comparisons
    }
    assert all(
        comparison["comparison_id"].startswith("CMP_") for comparison in comparisons
    )
    assert not any(
        row["row_id"] == "Query_Row" and comparison["right_kind"] == "OUT"
        for comparison in comparisons
        for row in comparison["row_comparisons"]
    )


def test_candidate_frontier_composition_covers_candidate_visible_and_input_sources() -> (
    None
):
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(
            BitInvestigationProblem(
                id="phase8_input_source_contract",
                examples=(
                    BitInvestigationExample("Row_1", "00000000", "11111111"),
                    BitInvestigationExample("Row_2", "11111111", "11111111"),
                    BitInvestigationExample("Row_3", "10101010", "11111111"),
                ),
                target_input="00110011",
                chosen_formula="XOR(IN,NOT(IN))",
                phase_label="test",
                solved_phase=8,
                original_prompt=None,
                artifact_metadata=_metadata(),
            )
        )
    )
    fixture = _fixture_dto("0ec17d2e")
    records = _composition_records(serialized) + _composition_records(fixture)

    source_kinds = {
        source["ref_kind"] for record in records for source in record["source_refs"]
    }
    assert {"candidate", "visible_column", "input"} <= source_kinds
    assert any(
        source["ref_kind"] == "input" and source["ref_id"] == "IN"
        for record in records
        for source in record["source_refs"]
    )


def test_choice_and_maj_composition_records_preserve_source_roles() -> None:
    choice = _fixture_dto("000b53cf")
    maj = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(
            BitInvestigationProblem(
                id="phase8_maj_roles_contract",
                examples=(
                    BitInvestigationExample("Row_1", "00000000", "00000000"),
                    BitInvestigationExample("Row_2", "11111111", "11111111"),
                    BitInvestigationExample("Row_3", "10101010", "01010101"),
                ),
                target_input="00110011",
                chosen_formula="MAJ(IN,NOT(IN),ROTL_1(IN))",
                phase_label="test",
                solved_phase=8,
                original_prompt=None,
                artifact_metadata=_metadata(),
            )
        )
    )

    choice_record = [
        r for r in _composition_records(choice) if r["operator"] == "CHOICE"
    ][0]
    assert [source["role"] for source in choice_record["source_refs"]] == [
        "selector",
        "true_source",
        "false_source",
    ]

    maj_record = [r for r in _composition_records(maj) if r["operator"] == "MAJ"][0]
    assert [source["role"] for source in maj_record["source_refs"]] == [
        "majority_source",
        "majority_source",
        "majority_source",
    ]


def test_composition_bit_effects_are_operator_and_branch_aware() -> None:
    x_or = _dto_for_formula("XOR(IN,NOT(IN))")
    and_dto = _dto_for_formula("AND(IN,NOT(IN))")
    or_dto = _dto_for_formula("OR(IN,NOT(IN))")
    choice = _dto_for_formula("CHOICE(IN,SHL_1(IN),SHR_1(IN))")
    maj = _dto_for_formula("MAJ(IN,NOT(IN),SHR_1(IN))")

    assert "xor_flip_match" in _effect_kinds(x_or, "XOR")
    assert "xor_preserve_match" in _effect_kinds(x_or, "XOR")
    assert "and_force_zero_match" in _effect_kinds(and_dto, "AND")
    assert "or_force_one_match" in _effect_kinds(or_dto, "OR")
    assert "choice_false_branch_match" in _effect_kinds(choice, "CHOICE")
    assert "maj_minority_overridden" in _effect_kinds(maj, "MAJ")


def test_composition_frontier_uses_public_plan_not_private_formula() -> None:
    problem = BitInvestigationProblem(
        id="phase8_public_plan_contract",
        examples=(
            BitInvestigationExample("Row_1", "00000000", "00000000"),
            BitInvestigationExample("Row_2", "11111111", "00000000"),
            BitInvestigationExample("Row_3", "10101010", "00000000"),
        ),
        target_input="00110011",
        chosen_formula="this is intentionally not parsed by frontier validation",
        phase_label="test",
        solved_phase=8,
        original_prompt=None,
        artifact_metadata=_metadata(),
    )
    frontier = ValidationEvidenceBuilder(problem).step_frontier(
        step_id="Step_1",
        step_columns={
            "candidate_1": _computed_column(
                "Col_1", ("11111111", "00000000", "01010101")
            )
        },
        visible_columns_before=(),
        visible_values_by_column={
            "Col_2": {
                "Row_1": "11111111",
                "Row_2": "11111111",
                "Row_3": "11111111",
            }
        },
        column_plan=(
            ColumnPlanNode(
                "public", "Col_1", "Step_1", "NOT(IN)", "NOT", ("IN",), False
            ),
            ColumnPlanNode(
                "public",
                "Col_2",
                "Step_2",
                "XOR(IN,Col_1)",
                "XOR",
                ("IN", "Col_1"),
                True,
            ),
        ),
    )

    assert frontier is not None
    assert frontier.composition_evidence[0].comparison_ref == "Col_2"
    assert (
        frontier.composition_evidence[0].row_evidence[1].reference_value == "11111111"
    )


def test_composition_evidence_does_not_embed_support_out_fit() -> None:
    serialized = _dto_for_formula("XOR(IN,NOT(IN))")
    composition = _composition_records(serialized)[0]
    scalar_strings = tuple(_scalar_strings(composition))

    assert composition["comparison_ref"] != "OUT"
    assert not (_all_keys(composition) & {"out_value", "out_bit", "out_slice"})
    assert not any("matches_out" in value for value in scalar_strings)
    assert not any("differs_from_out" in value for value in scalar_strings)


def test_stable_slice_value_requires_documented_common_row_threshold() -> None:
    column = ComputedColumn(
        dto_kind="public",
        column_id="C_stable",
        expression="TEST(IN)",
        operator="TEST",
        source_refs=("IN",),
        row_values=(
            _computed_row("Row_1", "01010101"),
            _computed_row("Row_2", "01010101"),
            _computed_row("Row_3", "10101010"),
        ),
        computed_query_value="01010101",
    )
    evidence = ValidationEvidenceBuilder(
        _problem_for_formula("XOR(IN,IN)")
    ).local_structural_evidence("candidate_1", column)

    assert len(evidence) == 1
    assert evidence[0].family == "stable_slice_value"
    assert evidence[0].expected_value is None
    assert evidence[0].support_level == "diagnostic"


def test_composition_evidence_is_capped_deterministically_per_step() -> None:
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(
            BitInvestigationProblem(
                id="phase8_cap_contract",
                examples=(
                    BitInvestigationExample("Row_1", "00000000", "11111111"),
                    BitInvestigationExample("Row_2", "11111111", "01111110"),
                    BitInvestigationExample("Row_3", "10101010", "00000001"),
                ),
                target_input="00110011",
                chosen_formula=(
                    "XOR(XOR(NOT(IN),SHL_1(IN)),XOR(SHR_1(IN),ROTL_1(IN)))"
                ),
                phase_label="test",
                solved_phase=8,
                original_prompt=None,
                artifact_metadata=_metadata(),
            )
        )
    )

    for step in serialized["steps"]:
        frontier = step["candidate_frontier_validation"]
        if frontier is None:
            continue
        assert len(frontier["composition_evidence"]) <= 4
        if frontier["omitted_composition_evidence_count"]:
            assert frontier["omitted_reason"] == "composition_evidence_cap"


def test_composition_evidence_cap_prioritizes_public_root_path_groups() -> None:
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(
            BitInvestigationProblem(
                id="phase8_root_adjacent_cap_contract",
                examples=_examples_for_formula(
                    (
                        "XOR(XOR(XOR(XOR(NOT(IN),SHL_1(IN)),SHR_1(IN)),"
                        "ROTL_1(IN)),XOR(CHOICE(NOT(IN),SHL_1(IN),SHR_1(IN)),"
                        "XOR(CHOICE(SHL_1(IN),NOT(IN),SHR_1(IN)),"
                        "XOR(CHOICE(SHR_1(IN),NOT(IN),SHL_1(IN)),"
                        "XOR(CHOICE(ROTL_1(IN),SHL_1(IN),SHR_1(IN)),"
                        "MAJ(NOT(IN),SHR_1(IN),ROTL_1(IN)))))))"
                    )
                ),
                target_input="00110011",
                chosen_formula=(
                    "XOR(XOR(XOR(XOR(NOT(IN),SHL_1(IN)),SHR_1(IN)),"
                    "ROTL_1(IN)),XOR(CHOICE(NOT(IN),SHL_1(IN),SHR_1(IN)),"
                    "XOR(CHOICE(SHL_1(IN),NOT(IN),SHR_1(IN)),"
                    "XOR(CHOICE(SHR_1(IN),NOT(IN),SHL_1(IN)),"
                    "XOR(CHOICE(ROTL_1(IN),SHL_1(IN),SHR_1(IN)),"
                    "MAJ(NOT(IN),SHR_1(IN),ROTL_1(IN)))))))"
                ),
                phase_label="test",
                solved_phase=8,
                original_prompt=None,
                artifact_metadata=_metadata(),
            )
        )
    )

    frontier = serialized["steps"][0]["candidate_frontier_validation"]
    root_column_id = serialized["root_column_id"]
    parent_refs_by_column = {
        node["column_id"]: tuple(
            parent["column_id"]
            for parent in serialized["column_plan"]
            if node["column_id"] in parent["source_refs"]
        )
        for node in serialized["column_plan"]
    }

    assert frontier["omitted_composition_evidence_count"] > 0
    assert all(
        _public_path_to_root(
            evidence["comparison_ref"], root_column_id, parent_refs_by_column
        )
        for evidence in frontier["composition_evidence"]
    )


def test_materialization_composition_refs_are_candidate_scoped() -> None:
    serialized = _fixture_dto("0ec17d2e")

    for step in serialized["steps"]:
        frontier = step["candidate_frontier_validation"]
        evidence_by_id = (
            {
                evidence["evidence_id"]: evidence
                for evidence in frontier["composition_evidence"]
            }
            if frontier is not None
            else {}
        )
        for materialization in step["materializations"]:
            candidate_id = materialization["candidate_id"]
            for evidence_ref in materialization["validation"][
                "composition_evidence_refs"
            ]:
                evidence = evidence_by_id[evidence_ref]
                assert any(
                    source["ref_kind"] == "candidate"
                    and source["ref_id"] == candidate_id
                    for source in evidence["source_refs"]
                )


def test_0ec17d2e_step_4_root_has_operation_pattern_validation() -> None:
    serialized = _fixture_dto("0ec17d2e")
    step_4 = next(step for step in serialized["steps"] if step["step_id"] == "Step_4")
    materialization = next(
        item
        for item in step_4["materializations"]
        if item["column_id"] == serialized["root_column_id"]
    )
    introduction = materialization["operation_introduction"]
    validation = materialization["validation"]
    operation_validation = validation["operation_pattern_validation"]
    observations = materialization["hypothesis"]["visible_pattern_observations"]
    observation_ids = [observation["observation_id"] for observation in observations]

    assert materialization["column_id"] == serialized["root_column_id"] == "Col_8"
    assert materialization["operator"] == "XOR"
    assert materialization["source_refs"] == ["Col_6", "Col_7"]
    assert introduction["introduction_id"] == "OI_8"
    assert introduction["linked_observation_ids"] == observation_ids
    assert validation["root_outcome"] is not None
    assert operation_validation is not None

    target = operation_validation["target"]
    result = operation_validation["result"]
    assert target["validation_scope"] == "operation_pattern_observed_bits"
    assert target["operation_introduction_ref"] == introduction["introduction_id"]
    assert target["linked_observation_ids"] == observation_ids
    assert result["operation_introduction_ref"] == introduction["introduction_id"]
    assert result["linked_observation_ids"] == observation_ids
    assert result["all_observed_bits_realized"] is True
    assert result["mismatched_evidence_refs"] == []
    assert target["operation_introduction_ref"] != validation["root_outcome"][
        "comparison_id"
    ]

    row_1_by_observation = {
        observation["observation_id"]: {
            bit["bit_label"]: bit["target_bit"]
            for bit in observation["public_evidence_bits"]
            if bit["row_id"] == "Row_1"
        }
        for observation in observations
    }
    validation_row_1 = [
        bit for bit in result["bit_results"] if bit["row_id"] == "Row_1"
    ]
    assert validation_row_1
    assert {bit["observation_id"] for bit in validation_row_1} == set(observation_ids)
    for bit in validation_row_1:
        assert bit["materialized_bit"] == row_1_by_observation[
            bit["observation_id"]
        ][bit["bit_label"]]
        assert bit["observed_target_bit"] == row_1_by_observation[
            bit["observation_id"]
        ][bit["bit_label"]]
        assert bit["realizes_observation"] is True


def test_disclosure_rejects_unresolved_validation_and_composition_refs() -> None:
    serialized = _fixture_dto("00066667")

    broken = copy.deepcopy(serialized)
    broken["validation_summary"]["root_comparison_id"] = "CMP_999"
    with pytest.raises(ValueError, match="Unresolved"):
        validate_public_disclosure(broken)

    broken = copy.deepcopy(serialized)
    first = broken["steps"][0]["materializations"][0]
    first["hypothesis"]["validation_ref"] = "VE_999"
    with pytest.raises(ValueError, match="Unresolved"):
        validate_public_disclosure(broken)

    broken = copy.deepcopy(serialized)
    first = broken["steps"][1]["materializations"][0]
    first["validation"]["composition_evidence_refs"] = ["CE_999"]
    with pytest.raises(ValueError, match="Unresolved"):
        validate_public_disclosure(broken)


def test_disclosure_rejects_non_root_summary_comparison_ref() -> None:
    serialized = _fixture_dto("00066667")
    diagnostic = _non_root_diagnostic_comparison(serialized)

    broken = copy.deepcopy(serialized)
    broken["validation_summary"]["root_comparison_id"] = diagnostic["comparison_id"]

    with pytest.raises(ValueError, match="root comparison"):
        validate_public_disclosure(broken)


def test_disclosure_rejects_non_root_root_outcome_comparison_ref() -> None:
    serialized = _fixture_dto("00066667")
    diagnostic = _non_root_diagnostic_comparison(serialized)

    broken = copy.deepcopy(serialized)
    root_materialization = _root_materialization(broken)
    root_materialization["validation"]["root_outcome"]["comparison_id"] = diagnostic[
        "comparison_id"
    ]

    with pytest.raises(ValueError, match="root outcome comparison"):
        validate_public_disclosure(broken)


def test_disclosure_rejects_unresolved_root_comparison_left_ref() -> None:
    serialized = _fixture_dto("00066667")

    broken = copy.deepcopy(serialized)
    root_comparison = _root_required_comparison(broken)
    root_comparison["left_ref"] = "candidate_999"

    with pytest.raises(ValueError, match="comparison left_ref"):
        validate_public_disclosure(broken)


def test_disclosure_rejects_illegal_root_comparison_right_ref() -> None:
    serialized = _fixture_dto("00066667")

    broken = copy.deepcopy(serialized)
    root_comparison = _root_required_comparison(broken)
    root_comparison["right_ref"] = "candidate_999"

    with pytest.raises(ValueError, match="comparison right_ref"):
        validate_public_disclosure(broken)


def test_disclosure_rejects_root_outcome_column_mismatch() -> None:
    serialized = _fixture_dto("00066667")
    non_root_column_id = next(
        materialization["column_id"]
        for materialization in _materializations(serialized)
        if materialization["column_id"] != serialized["root_column_id"]
    )

    broken = copy.deepcopy(serialized)
    root_materialization = _root_materialization(broken)
    root_materialization["validation"]["root_outcome"]["root_column_id"] = (
        non_root_column_id
    )

    with pytest.raises(ValueError, match="root column"):
        validate_public_disclosure(broken)


def test_disclosure_accepts_current_evidence_ids_and_rejects_legacy_evidence_ids() -> (
    None
):
    serialized = _fixture_dto("00066667")
    scalar_strings = tuple(_scalar_strings(serialized))

    assert any(re.fullmatch(r"VE_[1-9][0-9]*", value) for value in scalar_strings)
    assert any(re.fullmatch(r"CE_[1-9][0-9]*", value) for value in scalar_strings)
    assert any(re.fullmatch(r"CMP_[1-9][0-9]*", value) for value in scalar_strings)
    assert validate_public_disclosure(serialized) is None

    for legacy_id in ("P1", "C1", "H1", "S1", "CP1", "CR1", "D1", "G1"):
        broken = _fixture_dto("00066667")
        broken["steps"][0]["materializations"][0]["validation"][
            "local_structural_evidence"
        ][0]["evidence_id"] = legacy_id
        with pytest.raises(ValueError, match="id"):
            validate_public_disclosure(broken)


def _fixture_dto(fixture_id: str) -> dict[str, Any]:
    payload = load_required_fixture_payloads()[fixture_id]
    return serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )


def _dto_for_formula(formula: str) -> dict[str, Any]:
    return serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(_problem_for_formula(formula))
    )


def _problem_for_formula(formula: str) -> BitInvestigationProblem:
    return BitInvestigationProblem(
        id="phase8_effect_kind_contract",
        examples=_examples_for_formula(formula),
        target_input="00110011",
        chosen_formula=formula,
        phase_label="test",
        solved_phase=8,
        original_prompt=None,
        artifact_metadata=_metadata(),
    )


def _computed_row(row_id: str, computed_value: str) -> ComputedRowValue:
    return ComputedRowValue(
        dto_kind="public",
        row_id=row_id,
        is_query_row=False,
        source_values={"IN": computed_value},
        computed_value=computed_value,
        bit_calculations=(),
    )


def _computed_column(column_id: str, values: tuple[str, ...]) -> ComputedColumn:
    return ComputedColumn(
        dto_kind="public",
        column_id=column_id,
        expression="TEST(IN)",
        operator="TEST",
        source_refs=("IN",),
        row_values=tuple(
            _computed_row(f"Row_{index}", value)
            for index, value in enumerate(values, start=1)
        ),
        computed_query_value="00000000",
    )


def _metadata() -> BitInvestigationMetadata:
    return BitInvestigationMetadata(
        source_path="",
        line_number=1,
        gold_answer=None,
        prediction=None,
        correct=True,
        validated_correct=True,
        formula_replay_error=None,
    )


def _examples_for_formula(formula: str) -> tuple[BitInvestigationExample, ...]:
    from reasoners.bit_manipulation.formula import evaluate_formula, parse_formula

    root = parse_formula(formula)
    input_values = ("00000000", "11111111", "10101010")
    return tuple(
        BitInvestigationExample(
            f"Row_{index}", input_value, evaluate_formula(root, input_value)
        )
        for index, input_value in enumerate(input_values, start=1)
    )


def _materializations(serialized: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        materialization
        for step in serialized["steps"]
        for materialization in step["materializations"]
    ]


def _root_materialization(serialized: dict[str, Any]) -> dict[str, Any]:
    return next(
        materialization
        for materialization in _materializations(serialized)
        if materialization["column_id"] == serialized["root_column_id"]
    )


def _non_root_diagnostic_comparison(
    serialized: dict[str, Any],
) -> dict[str, Any]:
    return next(
        comparison
        for materialization in _materializations(serialized)
        if materialization["column_id"] != serialized["root_column_id"]
        for comparison in materialization["validation"]["comparisons"]
        if comparison["role"] != "root_required"
    )


def _root_required_comparison(serialized: dict[str, Any]) -> dict[str, Any]:
    return next(
        comparison
        for comparison in _root_materialization(serialized)["validation"]["comparisons"]
        if comparison["role"] == "root_required"
    )


def _composition_records(serialized: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        evidence
        for step in serialized["steps"]
        if step["candidate_frontier_validation"] is not None
        for evidence in step["candidate_frontier_validation"]["composition_evidence"]
    ]


def _effect_kinds(serialized: dict[str, Any], operator: str) -> set[str]:
    return {
        effect["effect_kind"]
        for record in _composition_records(serialized)
        if record["operator"] == operator
        for row in record["row_evidence"]
        for effect in row["bit_effects"]
    }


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
    keys: set[str] = set()
    if isinstance(value, dict):
        keys.update(value)
        for child in value.values():
            keys.update(_all_keys(child))
    elif isinstance(value, list):
        for child in value:
            keys.update(_all_keys(child))
    return keys


def _public_path_to_root(
    column_id: str,
    root_column_id: str,
    parent_refs_by_column: dict[str, tuple[str, ...]],
) -> bool:
    pending = [column_id]
    seen: set[str] = set()
    while pending:
        current = pending.pop()
        if current == root_column_id:
            return True
        if current in seen:
            continue
        seen.add(current)
        pending.extend(parent_refs_by_column.get(current, ()))
    return False


def _ids(serialized: dict[str, Any], family: str) -> tuple[str, ...]:
    return tuple(
        value
        for value in _scalar_strings(serialized)
        if re.fullmatch(rf"{family}_[1-9][0-9]*", value)
    )
