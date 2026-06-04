from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from reasoners.bit_manipulation import reasoning_bit_manipulation
from reasoners.bit_manipulation.disclosure import (
    validate_public_disclosure,
    validate_public_visible_pattern_observation,
)
from reasoners.bit_manipulation.dto import (
    BitProofDTO,
    VisibleObservationRoleBinding,
    VisiblePatternObservation,
    VisiblePatternSliceEvidence,
    build_bit_manipulation_proof_dto,
    serialize_bit_proof_dto,
)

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

FORBIDDEN_PUBLIC_KEYS = {
    "chosen_formula",
    "formula_provenance",
    "formula_dag",
    "formula_node_id",
    "node_id",
    "canonical_key",
    "gold_answer",
    "prediction",
    "correct",
    "validated_correct",
    "formula_replay_error",
    "artifact_metadata",
    "artifact_path",
    "source_path",
    "line_number",
    "path",
    "parser_id",
    "raw_jsonl",
    "source_metadata",
    "pattern_claims",
    "deduction",
    "search",
    "transformation_note",
    "search_hint",
    "claim_summary",
    "relationship_text",
    "mechanism_hint",
    "explanatory_note",
    "why_it_matches",
}


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_required_fixtures_build_serializable_disclosure_valid_public_dtos(
    fixture_id: str,
) -> None:
    payload = load_required_fixture_payloads()[fixture_id]

    dto = build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    serialized = serialize_bit_proof_dto(dto)

    assert isinstance(dto, BitProofDTO)
    assert serialized == json.loads(json.dumps(serialized))
    assert validate_public_disclosure(dto) is None
    assert validate_public_disclosure(serialized) is None
    assert serialized["dto_kind"] == "public"
    assert serialized["final_answer"] == EXPECTED_TARGET_ANSWERS[fixture_id]
    assert serialized["final_answer_path"]["boxed_final_answer"] == (
        f"\\boxed{{{EXPECTED_TARGET_ANSWERS[fixture_id]}}}"
    )
    assert serialized["query_row"] == {
        "dto_kind": "public",
        "row_id": "Query_Row",
        "row_role": "query",
        "input_value": payload["target"],
        "output_value": None,
    }
    assert tuple(row["row_id"] for row in serialized["support_rows"]) == tuple(
        f"Row_{index}" for index in range(1, len(payload["examples"]) + 1)
    )
    assert _all_dto_kinds_are_public(serialized)


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_materializations_include_public_computation_and_validation_evidence(
    fixture_id: str,
) -> None:
    payload = load_required_fixture_payloads()[fixture_id]

    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )

    for materialization in _materializations(serialized):
        validation = materialization["validation"]
        assert validation["dto_kind"] == "public"
        assert validation["candidate_id"] == materialization["candidate_id"]
        assert validation["column_id"] == materialization["column_id"]
        assert validation["expression"] == materialization["expression"]
        assert materialization["hypothesis"]["validation_ref"] in {
            evidence["evidence_id"]
            for evidence in validation["local_structural_evidence"]
        }

        computation = validation["computation"]
        assert computation["dto_kind"] == "public"
        assert (
            computation["source_visibility"]
            == materialization["hypothesis"]["source_visibility"]
        )
        assert (
            computation["computed_rows"]
            == materialization["computed_column"]["row_values"]
        )
        assert computation["all_support_rows_computed"] is True
        assert computation["query_row_computed"] is True
        assert validation["local_structural_evidence"]
        assert all(
            evidence["evidence_id"].startswith("VE_")
            for evidence in validation["local_structural_evidence"]
        )
        assert all(
            comparison["comparison_id"].startswith("CMP_")
            for comparison in validation["comparisons"]
        )
        if validation["is_root_column"]:
            assert validation["root_outcome"] is not None
            assert validation["root_outcome"]["all_support_rows_match"] is True
        else:
            assert validation["root_outcome"] is None


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_public_dto_contains_no_private_or_legacy_disclosure_terms(
    fixture_id: str,
) -> None:
    payload = load_required_fixture_payloads()[fixture_id]

    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )
    keys = _all_keys(serialized)
    values = tuple(_all_scalar_strings(serialized))

    assert not (keys & FORBIDDEN_PUBLIC_KEYS)
    assert "OUT" not in serialized["query_row"]
    assert serialized["query_row"]["output_value"] is None
    assert not any(value == "private" for value in values)
    assert not any("gold_answer" in value for value in values)
    assert not any("validated_correct" in value for value in values)
    assert not any("canonical_key" in value for value in values)
    assert not any("chosen_formula" in value for value in values)
    assert not any("Query_Row" in key and "OUT" in key for key in keys)


def test_disclosure_validator_rejects_private_nested_dto_and_forbidden_fields() -> None:
    payload = load_required_fixture_payloads()[REQUIRED_FIXTURE_IDS[0]]
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )

    leaked = copy.deepcopy(serialized)
    leaked["steps"][0]["materializations"][0]["private_debug"] = {
        "dto_kind": "private",
        "chosen_formula": "ROTL6(IN)",
    }

    with pytest.raises(ValueError, match="private"):
        validate_public_disclosure(leaked)


def test_disclosure_validator_rejects_missing_nested_public_dto_kind() -> None:
    payload = load_required_fixture_payloads()[REQUIRED_FIXTURE_IDS[0]]
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )
    broken = copy.deepcopy(serialized)
    del broken["steps"][0]["materializations"][0]["validation"]["dto_kind"]

    with pytest.raises(ValueError, match="dto_kind='public'"):
        validate_public_disclosure(broken)


@pytest.mark.parametrize(
    "duplicate_kind",
    ["evidence", "comparison"],
)
def test_disclosure_validator_rejects_duplicate_public_evidence_and_comparison_ids(
    duplicate_kind: str,
) -> None:
    payload = load_required_fixture_payloads()[REQUIRED_FIXTURE_IDS[0]]
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )
    broken = copy.deepcopy(serialized)
    materialization = broken["steps"][0]["materializations"][0]

    if duplicate_kind == "evidence":
        evidence = materialization["validation"]["local_structural_evidence"]
        evidence[1]["evidence_id"] = evidence[0]["evidence_id"]
    else:
        comparisons = materialization["validation"]["comparisons"]
        comparisons.append(copy.deepcopy(comparisons[0]))

    with pytest.raises(ValueError, match="Duplicate public evidence/comparison id"):
        validate_public_disclosure(broken)


@pytest.mark.parametrize(
    "leakage_key",
    [
        "parser_id",
        "artifact_path",
        "raw_jsonl",
        "source_metadata",
        "path",
        "PrivateTrace",
        "leakage_marker",
    ],
)
def test_disclosure_validator_rejects_metadata_leakage_keys(
    leakage_key: str,
) -> None:
    payload = load_required_fixture_payloads()[REQUIRED_FIXTURE_IDS[0]]
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )
    leaked = copy.deepcopy(serialized)
    leaked["steps"][0]["materializations"][0][leakage_key] = "not-public"

    with pytest.raises(ValueError, match="forbidden fields"):
        validate_public_disclosure(leaked)


@pytest.mark.parametrize(
    "leaked_value",
    [
        "chosen_formula=ROTL6(IN)",
        "artifact_metadata lives in .tmp/debug.json",
        "validated_correct gold_answer canonical_key",
    ],
)
def test_disclosure_validator_rejects_private_scalar_leakage(
    leaked_value: str,
) -> None:
    payload = load_required_fixture_payloads()[REQUIRED_FIXTURE_IDS[0]]
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )
    leaked = copy.deepcopy(serialized)
    leaked["validation_summary"]["validation_warnings"] = [leaked_value]

    with pytest.raises(ValueError, match="forbidden scalar"):
        validate_public_disclosure(leaked)


@pytest.mark.parametrize(
    "legacy_id",
    ["P1", "C1", "H1", "S1", "CP1", "CR1", "D1", "G1", "Step_1_Cand_1"],
)
def test_disclosure_validator_rejects_legacy_id_prefixes(legacy_id: str) -> None:
    payload = load_required_fixture_payloads()[REQUIRED_FIXTURE_IDS[0]]
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )
    broken = copy.deepcopy(serialized)
    broken["column_plan"][0]["column_id"] = legacy_id

    with pytest.raises(ValueError, match="id"):
        validate_public_disclosure(broken)


def test_disclosure_validator_rejects_query_row_out() -> None:
    payload = load_required_fixture_payloads()[REQUIRED_FIXTURE_IDS[0]]
    serialized = serialize_bit_proof_dto(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )
    broken = copy.deepcopy(serialized)
    broken["query_row"]["output_value"] = "00000000"

    with pytest.raises(ValueError, match="query"):
        validate_public_disclosure(broken)


def test_visible_pattern_observation_accepts_minimal_public_shape() -> None:
    observation = VisiblePatternObservation(
        dto_kind="public",
        observation_id="OBS_1",
        step_id="Step_1",
        visible_columns_before=(),
        family="bit_follow",
        visible_sources=("IN",),
        visible_target="OUT",
        role_binding=VisibleObservationRoleBinding(
            dto_kind="public",
            source_roles={"source": "IN"},
            target_role="OUT",
        ),
        public_evidence_slices=(
            VisiblePatternSliceEvidence(
                dto_kind="public",
                evidence_ref="OBS_1_SLICE_1",
                observation_id="OBS_1",
                row_id="Row_1",
                visible_source_refs=("IN",),
                visible_target_ref="OUT",
                bit_labels=("b0",),
                source_bits_by_ref={"IN": ("1",)},
                target_bits=("1",),
                relation="matches",
            ),
        ),
        public_evidence_bits=(),
    )

    assert validate_public_visible_pattern_observation(observation) is None


@pytest.mark.parametrize(
    "forbidden_key",
    [
        "operation",
        "operator",
        "expression",
        "candidate_id",
        "result_value",
        "coverage_ratio",
        "mismatch_count",
        "score",
        "threshold",
        "ranking",
        "rejected_alternatives",
    ],
)
def test_visible_pattern_observation_rejects_forbidden_public_fields(
    forbidden_key: str,
) -> None:
    observation = {
        "dto_kind": "public",
        "observation_id": "OBS_1",
        "step_id": "Step_1",
        "visible_columns_before": [],
        "family": "bit_follow",
        "visible_sources": ["IN"],
        "visible_target": "OUT",
        "role_binding": {
            "dto_kind": "public",
            "source_roles": {"source": "IN"},
            "target_role": "OUT",
        },
        "public_evidence_slices": [],
        "public_evidence_bits": [],
        forbidden_key: "leak",
    }

    with pytest.raises(ValueError, match="forbidden fields"):
        validate_public_visible_pattern_observation(observation)


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_public_api_still_solves_exactly_and_writes_no_artifacts(
    fixture_id: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    payload = load_required_fixture_payloads()[fixture_id]

    assert_exactly_one_boxed_answer(
        reasoning_bit_manipulation(problem_from_fixture_payload(payload)),
        EXPECTED_TARGET_ANSWERS[fixture_id],
    )
    assert not list(tmp_path.iterdir())


def _all_dto_kinds_are_public(value: Any) -> bool:
    if isinstance(value, dict):
        if value.get("dto_kind") not in (None, "public"):
            return False
        return all(_all_dto_kinds_are_public(child) for child in value.values())
    if isinstance(value, list):
        return all(_all_dto_kinds_are_public(child) for child in value)
    return True


def _all_keys(value: Any) -> set[str]:
    if isinstance(value, dict):
        return set(value) | set().union(*(_all_keys(child) for child in value.values()))
    if isinstance(value, list):
        return set().union(*(_all_keys(child) for child in value), set())
    return set()


def _all_scalar_strings(value: Any) -> tuple[str, ...]:
    if isinstance(value, dict):
        return tuple(
            scalar for child in value.values() for scalar in _all_scalar_strings(child)
        )
    if isinstance(value, list):
        return tuple(scalar for child in value for scalar in _all_scalar_strings(child))
    if isinstance(value, str):
        return (value,)
    return ()


def _materializations(serialized: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        materialization
        for step in serialized["steps"]
        for materialization in step["materializations"]
    ]
