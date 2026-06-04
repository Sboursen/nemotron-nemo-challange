from __future__ import annotations

import pytest

from reasoners.bit_manipulation import reasoning_bit_manipulation
from reasoners.bit_manipulation.dto import (
    build_bit_manipulation_proof_dto,
    serialize_bit_proof_dto,
)
from reasoners.bit_manipulation.errors import BitReasonerHardFail
from reasoners.bit_manipulation.formula import parse_formula
from reasoners.bit_manipulation.input import load_investigation_problems
from reasoners.bit_manipulation.trace import (
    build_column_trace,
    validate_column_plan_sources,
)

from .fixtures import (
    REQUIRED_FIXTURE_IDS,
    assert_exactly_one_boxed_answer,
    load_required_fixture_payloads,
    problem_from_fixture_payload,
)


EXPECTED_FIXTURE_PLANS = {
    "0031df9c": (("Col_1", "Step_1", "ROTL_6(IN)", ("IN",), True),),
    "00066667": (
        ("Col_1", "Step_1", "SHL_1(IN)", ("IN",), False),
        ("Col_2", "Step_1", "NOT_SHL_7(IN)", ("IN",), False),
        ("Col_3", "Step_2", "XOR(Col_1,Col_2)", ("Col_1", "Col_2"), True),
    ),
    "000b53cf": (
        ("Col_1", "Step_1", "SHL_1(IN)", ("IN",), False),
        ("Col_2", "Step_1", "SHR_1(IN)", ("IN",), False),
        ("Col_3", "Step_1", "ROTL_2(IN)", ("IN",), False),
        (
            "Col_4",
            "Step_2",
            "CHOICE(Col_1,Col_2,Col_3)",
            ("Col_1", "Col_2", "Col_3"),
            True,
        ),
    ),
    "01d894fb": (
        ("Col_1", "Step_1", "SHL_2(IN)", ("IN",), False),
        ("Col_2", "Step_1", "ROTL_3(IN)", ("IN",), False),
        ("Col_3", "Step_2", "AND(Col_1,Col_2)", ("Col_1", "Col_2"), True),
    ),
    "004ef7c7": (
        ("Col_1", "Step_1", "SHR_3(IN)", ("IN",), False),
        ("Col_2", "Step_1", "ROTL_1(IN)", ("IN",), False),
        ("Col_3", "Step_1", "NOT_SHL_3(IN)", ("IN",), False),
        ("Col_4", "Step_2", "XOR(Col_2,Col_3)", ("Col_2", "Col_3"), False),
        ("Col_5", "Step_3", "OR(Col_1,Col_4)", ("Col_1", "Col_4"), True),
    ),
    "01e395d0": (
        ("Col_1", "Step_1", "SHR_4(IN)", ("IN",), False),
        ("Col_2", "Step_1", "ROTL_3(IN)", ("IN",), False),
        ("Col_3", "Step_1", "NOT_SHL_7(IN)", ("IN",), False),
        ("Col_4", "Step_2", "XOR(Col_2,Col_3)", ("Col_2", "Col_3"), False),
        ("Col_5", "Step_3", "OR(Col_1,Col_4)", ("Col_1", "Col_4"), True),
    ),
    "0ec17d2e": (
        ("Col_1", "Step_1", "NOT_SHL_4(IN)", ("IN",), False),
        ("Col_2", "Step_1", "ROTL_2(IN)", ("IN",), False),
        ("Col_3", "Step_1", "NOT_SHR_1(IN)", ("IN",), False),
        ("Col_4", "Step_1", "SHR_1(IN)", ("IN",), False),
        ("Col_5", "Step_2", "OR(Col_2,Col_3)", ("Col_2", "Col_3"), False),
        ("Col_6", "Step_2", "XOR(Col_2,Col_4)", ("Col_2", "Col_4"), False),
        ("Col_7", "Step_3", "AND(Col_1,Col_5)", ("Col_1", "Col_5"), False),
        ("Col_8", "Step_4", "XOR(Col_6,Col_7)", ("Col_6", "Col_7"), True),
    ),
}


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
def test_required_fixtures_lower_to_source_legal_column_traces(
    fixture_id: str,
) -> None:
    problem = load_investigation_problems(ids=(fixture_id,))[0]

    trace = build_column_trace(problem)

    assert _plan_shape(trace.column_plan) == EXPECTED_FIXTURE_PLANS[fixture_id]
    assert (
        trace.root_column_id
        == [
            column_id
            for column_id, _, _, _, is_root in EXPECTED_FIXTURE_PLANS[fixture_id]
            if is_root
        ][0]
    )
    assert trace.steps == tuple(
        f"Step_{index}" for index in range(1, len(trace.steps) + 1)
    )

    for node in trace.column_plan:
        if node.step_id == "Step_1":
            assert node.source_refs == ("IN",)
            assert node.expression.endswith("(IN)")
        else:
            assert "IN" not in node.expression or "IN" in node.source_refs
            assert all(
                ref == "IN" or ref.startswith("Col_") for ref in node.source_refs
            )
            assert "SHL_" not in node.expression
            assert "SHR_" not in node.expression
            assert "ROTL_" not in node.expression
            assert "NOT_" not in node.expression

    for delta in trace.visible_trace_deltas:
        assert delta.dto_kind == "public"
        assert delta.added_column_id not in delta.visible_columns_before
        assert delta.added_column_id in delta.visible_columns_after
        assert tuple(delta.values_by_row) == tuple(
            example.row_id for example in problem.examples
        )

    root_delta = trace.visible_trace_deltas[-1]
    assert root_delta.added_column_id == trace.root_column_id
    assert root_delta.computed_query_value == EXPECTED_TARGET_ANSWERS[fixture_id]


def test_step_2_plus_can_compose_visible_in_source() -> None:
    trace = build_column_trace(parse_formula("XOR(SHL1(IN),IN)"))

    assert _plan_shape(trace.column_plan) == (
        ("Col_1", "Step_1", "SHL_1(IN)", ("IN",), False),
        ("Col_2", "Step_2", "XOR(IN,Col_1)", ("IN", "Col_1"), True),
    )


def test_equivalent_subexpressions_dedupe_but_repeated_operands_stay_explicit() -> None:
    trace = build_column_trace(parse_formula("XOR(SHL1(IN),SHL1(IN))"))

    assert _plan_shape(trace.column_plan) == (
        ("Col_1", "Step_1", "SHL_1(IN)", ("IN",), False),
        ("Col_2", "Step_2", "XOR(Col_1,Col_1)", ("Col_1", "Col_1"), True),
    )


def test_maj_and_choice_remain_single_ternary_materializations() -> None:
    maj = build_column_trace(parse_formula("MAJ(SHL1(IN),SHR1(IN),ROTL2(IN))"))
    choice = build_column_trace(parse_formula("CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))"))

    assert _plan_shape(maj.column_plan)[-1] == (
        "Col_4",
        "Step_2",
        "MAJ(Col_1,Col_2,Col_3)",
        ("Col_1", "Col_2", "Col_3"),
        True,
    )
    assert _plan_shape(choice.column_plan)[-1] == (
        "Col_4",
        "Step_2",
        "CHOICE(Col_1,Col_2,Col_3)",
        ("Col_1", "Col_2", "Col_3"),
        True,
    )


@pytest.mark.parametrize(
    "expression,source_refs",
    [
        ("XOR(OUT,Col_1)", ("OUT", "Col_1")),
        ("XOR(diff_1,Col_1)", ("diff_1", "Col_1")),
        ("XOR(node_1,Col_1)", ("node_1", "Col_1")),
        ("XOR(SHL_1(IN),Col_1)", ("SHL_1(IN)", "Col_1")),
        ("XOR(Col_9,Col_1)", ("Col_9", "Col_1")),
    ],
)
def test_source_policy_rejects_non_visible_or_private_sources(
    expression: str, source_refs: tuple[str, ...]
) -> None:
    with pytest.raises(BitReasonerHardFail) as hard_fail:
        validate_column_plan_sources(
            step_id="Step_2",
            expression=expression,
            source_refs=source_refs,
            visible_columns_before=("Col_1",),
            current_wave_columns=("Col_2",),
        )

    assert hard_fail.value.failure.code == "source_policy_violation"
    assert hard_fail.value.failure.stage == "column_plan"


def test_source_policy_rejects_same_wave_candidate_sources() -> None:
    with pytest.raises(BitReasonerHardFail):
        validate_column_plan_sources(
            step_id="Step_2",
            expression="XOR(Col_1,Col_2)",
            source_refs=("Col_1", "Col_2"),
            visible_columns_before=("Col_1",),
            current_wave_columns=("Col_2",),
        )


def test_public_api_solves_and_writes_no_artifacts_after_column_trace_phase(
    tmp_path: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    payloads = load_required_fixture_payloads()

    for fixture_id in REQUIRED_FIXTURE_IDS:
        problem = problem_from_fixture_payload(payloads[fixture_id])

        assert_exactly_one_boxed_answer(
            reasoning_bit_manipulation(problem), EXPECTED_TARGET_ANSWERS[fixture_id]
        )

    assert not list(tmp_path.iterdir())


def test_0ec17d2e_step_4_visible_delta_carries_column_justification_card() -> None:
    problem = load_investigation_problems(ids=("0ec17d2e",))[0]

    proof = serialize_bit_proof_dto(build_bit_manipulation_proof_dto(problem))

    step_4 = next(step for step in proof["steps"] if step["step_id"] == "Step_4")
    materialization = step_4["materializations"][0]
    delta = materialization["visible_trace_delta"]
    card = delta["column_justification_card"]

    assert materialization["column_id"] == "Col_8"
    assert delta["added_column_id"] == "Col_8"
    assert card["dto_kind"] == "public"
    assert card["column_id"] == "Col_8"
    assert card["expression"] == "XOR(Col_6,Col_7)"
    assert card["operator"] == "XOR"
    assert card["source_refs"] == ["Col_6", "Col_7"]
    assert card["computed_support_values"] == delta["values_by_row"]
    assert card["computed_query_value"] == "00111111"
    assert card["linked_visible_observation_ids"] == ["VPO_1", "VPO_2"]
    assert card["operation_introduction_ref"] == "OI_8"
    assert card["operation_pattern_validation_refs"]["target_id"] == "OPVT_8"
    assert card["operation_pattern_validation_refs"]["result_id"] == "OPVR_8"
    assert card["root_output_validation_refs"]["target_id"] == "ROVT_8"
    assert card["root_output_validation_refs"]["result_id"] == "ROVR_8"
    assert card["root_output_validation_refs"]["comparison_ref"] is not None
    assert set(card["pattern_family_names"]) >= {
        "conditional_follow_pattern",
        "conditional_invert_pattern",
    }
    assert any(ref.startswith("VPO_1:") for ref in card["public_evidence_refs"])
    assert all(" " not in value for value in _scalar_strings(card))


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_required_fixture_dto_deltas_have_column_justification_cards(
    fixture_id: str,
) -> None:
    problem = load_investigation_problems(ids=(fixture_id,))[0]

    proof = serialize_bit_proof_dto(build_bit_manipulation_proof_dto(problem))

    for step in proof["steps"]:
        for materialization in step["materializations"]:
            card = materialization["visible_trace_delta"]["column_justification_card"]
            assert card["column_id"] == materialization["column_id"]
            assert card["expression"] == materialization["expression"]
            assert card["operator"] == materialization["operator"]
            assert card["source_refs"] == materialization["source_refs"]
            assert card["computed_query_value"] == materialization[
                "computed_column"
            ]["computed_query_value"]
            if materialization["column_id"] == proof["root_column_id"]:
                assert card["root_output_validation_refs"] is not None
            else:
                assert card["root_output_validation_refs"] is None


def _plan_shape(
    column_plan: object,
) -> tuple[tuple[str, str, str, tuple[str, ...], bool], ...]:
    return tuple(
        (
            node.column_id,
            node.step_id,
            node.expression,
            node.source_refs,
            node.is_root,
        )
        for node in column_plan
    )


def _scalar_strings(value: object) -> tuple[str, ...]:
    if isinstance(value, dict):
        return tuple(child for item in value.values() for child in _scalar_strings(item))
    if isinstance(value, list):
        return tuple(child for item in value for child in _scalar_strings(item))
    if isinstance(value, str):
        return (value,)
    return ()
