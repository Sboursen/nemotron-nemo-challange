from __future__ import annotations

import json
import re

import pytest

from reasoners.bit_manipulation import reasoning_bit_manipulation
from reasoners.bit_manipulation.dto import build_bit_manipulation_proof_dto
from reasoners.bit_manipulation.rewrite_input import (
    build_bit_rewrite_input,
    render_deterministic_fallback,
    validate_rendered_rewrite,
)

from .fixtures import (
    CANONICAL_PROBLEMS_JSONL,
    REQUIRED_FIXTURE_IDS,
    REPO_ROOT,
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

COVERED_COMPACT_FIXTURE_IDS = (
    *REQUIRED_FIXTURE_IDS,
    "f5d096da",
    "780bf5c8",
    "0311b798",
    "034fb629",
)

MANUAL_ANCHOR_EXPECTED_ANSWERS = {
    "f5d096da": "00011101",
    "780bf5c8": "00000000",
    "01e395d0": "01011101",
    "0311b798": "00000100",
    "034fb629": "00111001",
    "567e3da4": "10000100",
    "d6f4e854": "00101110",
    "e98106b7": "11100011",
    "fa3cd146": "00001111",
    "ffa4e736": "00110111",
    "ffce9e31": "01100110",
}

UNDER_DEDICATED_MANUAL_ANCHOR_IDS = (
    "567e3da4",
    "d6f4e854",
    "e98106b7",
    "fa3cd146",
    "ffa4e736",
    "ffce9e31",
)

MANUAL_ANCHOR_IDS = tuple(MANUAL_ANCHOR_EXPECTED_ANSWERS)

MANUAL_ANCHOR_DIR = REPO_ROOT / "reasoners" / "bit_manipulation" / "plan" / "manual_cot"

MANUAL_PARITY_PARAMS = MANUAL_ANCHOR_IDS

COMPACT_SECTION_ORDER = (
    "## Support rows",
    "## Query row",
    "## Formula Search",
    "## Found formula",
    "## Formula replay",
    "## Boxed answer",
)

FORBIDDEN_OLD_REPORT_TERMS = (
    "## Column plan",
    "## Target",
    "## Target evaluation",
    "## Steps",
    "Visible before:",
    "Visible pattern observations:",
    "Linked visible observations:",
    "Pattern bundle",
    "Evidence bundle:",
    "Validation:",
    "Root-output validation",
    "## Composition observations",
    "candidate_",
    "PE_",
    "PB_",
    "VE_",
    "CMP_",
    "IO_VPO_",
    "VPO_",
    "Target_Explaining_Bundle",
)


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_deterministic_fallback_renders_stable_public_markdown(fixture_id: str) -> None:
    payload = load_required_fixture_payloads()[fixture_id]
    rewrite_input = build_bit_rewrite_input(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )

    rendered = render_deterministic_fallback(rewrite_input)

    assert rendered.startswith("# Bit manipulation proof")
    _assert_compact_public_contract(rendered)
    assert "query_input:" in rendered
    assert "Full formula:" in rendered
    assert "Answer:" not in rendered
    assert_exactly_one_boxed_answer(rendered, EXPECTED_TARGET_ANSWERS[fixture_id])
    assert validate_rendered_rewrite(rendered, rewrite_input) == ()


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_public_api_routes_required_fixtures_through_validated_fallback(
    fixture_id: str,
) -> None:
    payload = load_required_fixture_payloads()[fixture_id]

    output = reasoning_bit_manipulation(problem_from_fixture_payload(payload))

    assert output is not None
    assert output.startswith("# Bit manipulation proof")
    _assert_compact_public_contract(output)
    assert_exactly_one_boxed_answer(output, EXPECTED_TARGET_ANSWERS[fixture_id])


@pytest.mark.parametrize("fixture_id", COVERED_COMPACT_FIXTURE_IDS)
def test_compact_fallback_outputs_have_no_old_report_or_debug_terms(
    fixture_id: str,
) -> None:
    rewrite_input = _rewrite_input_for_fixture(fixture_id)

    rendered = render_deterministic_fallback(rewrite_input)

    _assert_compact_public_contract(rendered)
    assert validate_rendered_rewrite(rendered, rewrite_input) == ()


def test_manual_anchor_harness_explicitly_covers_all_anchor_ids() -> None:
    assert set(MANUAL_ANCHOR_EXPECTED_ANSWERS) == {
        "f5d096da",
        "780bf5c8",
        "01e395d0",
        "0311b798",
        "034fb629",
        "567e3da4",
        "d6f4e854",
        "e98106b7",
        "fa3cd146",
        "ffa4e736",
        "ffce9e31",
    }
    assert set(UNDER_DEDICATED_MANUAL_ANCHOR_IDS) <= set(MANUAL_ANCHOR_IDS)


@pytest.mark.parametrize("fixture_id", MANUAL_ANCHOR_IDS)
def test_manual_anchor_public_output_contract_is_valid(fixture_id: str) -> None:
    rewrite_input = _rewrite_input_for_fixture(fixture_id)

    rendered = render_deterministic_fallback(rewrite_input)

    _assert_compact_public_contract(rendered)
    _assert_exact_final_boxed_section(
        rendered, MANUAL_ANCHOR_EXPECTED_ANSWERS[fixture_id]
    )
    assert_exactly_one_boxed_answer(
        rendered, MANUAL_ANCHOR_EXPECTED_ANSWERS[fixture_id]
    )
    assert validate_rendered_rewrite(rendered, rewrite_input) == ()


@pytest.mark.parametrize("fixture_id", MANUAL_ANCHOR_IDS)
def test_symbolic_manual_anchor_oracle_contract(fixture_id: str) -> None:
    anchor = _manual_symbolic_anchor_text(fixture_id)

    _assert_compact_public_contract(anchor)
    _assert_exact_final_boxed_section(
        anchor, MANUAL_ANCHOR_EXPECTED_ANSWERS[fixture_id]
    )
    assert_exactly_one_boxed_answer(anchor, MANUAL_ANCHOR_EXPECTED_ANSWERS[fixture_id])
    assert "OUT_not_operation_source" in anchor
    for forbidden in (
        "audit",
        "report",
        "debug",
        "renderer",
        "comparator",
        "source-cleanup",
        "normalization note",
    ):
        assert forbidden not in anchor.lower()


def test_symbolic_manual_anchor_tripwire_facts_are_present() -> None:
    anchor_567e3da4 = _manual_symbolic_anchor_text("567e3da4")
    assert (
        "evidence: inverted_movement(source=IN,source_bits=bit_0,target=OUT,target_bits=bit_7,matches=5/9)"
        in anchor_567e3da4
    )
    assert (
        "evidence: fixed_fill(operation=NOT_SHL_7(IN),fill_region=bit_6..bit_0,fill_value=1,matches=0/9)"
        in anchor_567e3da4
    )
    assert (
        "caveat_flags: [weak_support,row_mismatch,composition_masked_fixed_fill,not_standalone_output_proof]"
        in anchor_567e3da4
    )

    anchor_e98106b7 = _manual_symbolic_anchor_text("e98106b7")
    assert "policy: derived_Col_check; OUT_not_operation_source" in anchor_e98106b7
    assert "target=Col_1" in anchor_e98106b7
    assert "caveat_flags: [derived_Col_check_not_OUT_check]" in anchor_e98106b7
    assert "validate: root(Col_4,OUT)=all_match" in anchor_e98106b7

    anchor_fa3cd146 = _manual_symbolic_anchor_text("fa3cd146")
    assert "selected_positions_only" in anchor_fa3cd146
    assert "caveat_flags: [root_validation_resolves_operand_caveats]" in anchor_fa3cd146
    assert "check: XOR_full_width_root_validation" in anchor_fa3cd146
    assert "validate: root(Col_9,OUT)=all_match" in anchor_fa3cd146


@pytest.mark.parametrize("fixture_id", MANUAL_PARITY_PARAMS)
def test_manual_anchor_symbolic_semantic_parity(
    fixture_id: str,
) -> None:
    anchor = _manual_symbolic_anchor_text(fixture_id)
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture(fixture_id))

    _assert_symbolic_manual_parity(rendered, anchor, fixture_id)


def test_manual_anchor_parity_567e3da4_exposes_top_bit_and_fill_discrepancy() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("567e3da4"))

    assert "5/9" in rendered
    assert "0/9" in rendered
    assert (
        "composition_masked_fixed_fill" in rendered
        or "composition-masked fixed-fill" in rendered
    )


def test_manual_anchor_caveats_render_weak_fill_and_polarity_specific_terms() -> None:
    rendered_567e3da4 = render_deterministic_fallback(
        _rewrite_input_for_fixture("567e3da4")
    )
    rendered_01e395d0 = render_deterministic_fallback(
        _rewrite_input_for_fixture("01e395d0")
    )

    assert "weak visible support" in rendered_567e3da4
    assert "composition-masked fixed-fill" in rendered_567e3da4
    assert "not standalone proof" in rendered_567e3da4
    assert "5/9" in rendered_567e3da4
    assert "0/9" in rendered_567e3da4

    assert "alignment-only" in rendered_01e395d0
    assert "polarity-aware alignment" in rendered_01e395d0
    assert "materialized operand" in rendered_01e395d0

    forbidden_overclaims = (
        "partial Step_1 evidence proves",
        "partial visible support proves",
        "establishes the whole operation",
    )
    for rendered in (rendered_567e3da4, rendered_01e395d0):
        for forbidden in forbidden_overclaims:
            assert forbidden not in rendered


def test_manual_anchor_composition_caveats_keep_selected_intermediate_distinct() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("fa3cd146"))
    step_2_to_3 = rendered[rendered.index("### Step_2") : rendered.index("### Step_4")]
    root_step = rendered[rendered.index("### Step_4") : rendered.index("## Found formula")]

    assert "selected positions only" in step_2_to_3
    assert "intermediate column is not required to match output" in step_2_to_3
    assert "partial visible support" in step_2_to_3
    assert "Root validation resolves operand caveats" in root_step
    assert "Root check: Col_9 matches OUT on all support rows." in root_step


def test_manual_anchor_parity_e98106b7_marks_derived_column_not_out_evidence() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("e98106b7"))
    step_1 = rendered[rendered.index("### Step_1") : rendered.index("### Step_2")]

    assert "derived-column" in step_1 or "derived Col" in step_1
    assert "OUT bits" not in step_1
    assert "Col_1 = `ROTL_5(IN)` bits" in step_1


def test_manual_anchor_parity_fa3cd146_keeps_selected_slice_and_root_distinct() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("fa3cd146"))
    step_2_to_3 = rendered[rendered.index("### Step_2") : rendered.index("### Step_4")]
    step_4_to_formula = rendered[
        rendered.index("### Step_4") : rendered.index("## Found formula")
    ]

    assert "selected positions" in step_2_to_3 or "selected-slice" in step_2_to_3
    assert "intermediate column" in step_2_to_3
    assert "b7..b0" in step_4_to_formula
    assert "Root check: Col_9 matches OUT on all support rows." in step_4_to_formula


def test_manual_anchor_semantic_comparator_reports_discrepancy_classes() -> None:
    fixture_id = "567e3da4"
    anchor = _manual_symbolic_anchor_text(fixture_id)
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture(fixture_id))

    with pytest.raises(AssertionError, match="expanded_formula"):
        _assert_symbolic_manual_parity(
            rendered.replace("`AND(ROTL_4(IN),NOT_SHL_7(IN))`", "`BROKEN(IN)`"),
            anchor,
            fixture_id,
        )
    with pytest.raises(AssertionError, match="formula_replay"):
        _assert_symbolic_manual_parity(
            rendered.replace("`AND(10000100,11111111)`", "`AND(Col_1,Col_2)`"),
            anchor,
            fixture_id,
        )
    with pytest.raises(AssertionError, match="caveat_class"):
        _assert_symbolic_manual_parity(
            rendered.replace("weak visible support", "visible support"),
            anchor,
            fixture_id,
        )
    with pytest.raises(AssertionError, match="forbidden_term"):
        _assert_symbolic_manual_parity(
            f"{rendered}\nPattern bundle PB_1",
            anchor,
            fixture_id,
        )


def test_f5d096da_compact_natural_fallback_rendering() -> None:
    rewrite_input = build_bit_rewrite_input(
        build_bit_manipulation_proof_dto(_problem_for_fixture("f5d096da"))
    )

    rendered = render_deterministic_fallback(rewrite_input)

    assert rendered.startswith("# Bit manipulation proof")
    assert_exactly_one_boxed_answer(rendered, "00011101")
    assert validate_rendered_rewrite(rendered, rewrite_input) == ()
    _assert_compact_public_contract(rendered)
    for required in (
        "Trace: IN, support-row OUT, query_input.",
        "Sources: IN. OUT is check data only, not an operation source.",
        "Status: complete visible support; all checked rows match.",
        "Legend:",
        "Mapping:",
        "Root check:",
        "Col_1 = `ROTL_5(IN)`",
        "OUT full value",
        "status",
    ):
        assert required in rendered
    assert rendered.index(
        "| Row_7 | b2..b0,b7..b3 | b7..b5,b4..b0 | 111 / 01011 | 111 / 01011 | match |"
    ) < rendered.index("Col_1 = `ROTL_5(IN)`")
    for forbidden in (
        "IO_VPO_",
        "PE_",
        "PB_",
        "VE_",
        "CMP_",
        "Target_Explaining_Bundle",
    ):
        assert forbidden not in rendered


def test_0031df9c_compact_natural_complete_rotl6_rendering() -> None:
    rewrite_input = build_bit_rewrite_input(
        build_bit_manipulation_proof_dto(_problem_for_fixture("0031df9c"))
    )

    rendered = render_deterministic_fallback(rewrite_input)

    assert rendered.startswith("# Bit manipulation proof")
    assert_exactly_one_boxed_answer(rendered, "00110100")
    assert validate_rendered_rewrite(rendered, rewrite_input) == ()
    _assert_compact_public_contract(rendered)
    for required in (
        "Trace: IN, support-row OUT, query_input.",
        "Sources: IN. OUT is check data only, not an operation source.",
        "Status: complete visible support; all checked rows match.",
        "Col_1 = `ROTL_6(IN)`",
        "| Row_10 | b1..b0,b7..b2 | b7..b6,b5..b0 | 01 / 011110 | 01 / 011110 | match |",
        "Root check: Col_1 matches OUT on all support rows.",
    ):
        assert required in rendered
    assert rendered.index("| Row_10 | b1..b0,b7..b2") < rendered.index(
        "Col_1 = `ROTL_6(IN)`"
    )
    for forbidden in (
        "IO_VPO_",
        "PE_",
        "PB_",
        "VE_",
        "CMP_",
        "Target_Explaining_Bundle",
    ):
        assert forbidden not in rendered


def test_780bf5c8_compact_natural_limited_unary_evidence_rendering() -> None:
    rewrite_input = build_bit_rewrite_input(
        build_bit_manipulation_proof_dto(_problem_for_fixture("780bf5c8"))
    )

    rendered = render_deterministic_fallback(rewrite_input)

    assert rendered.startswith("# Bit manipulation proof")
    assert_exactly_one_boxed_answer(rendered, "00000000")
    assert validate_rendered_rewrite(rendered, rewrite_input) == ()
    _assert_compact_public_contract(rendered)
    for required in (
        "Trace: IN, support-row OUT, query_input.",
        "Sources: IN. OUT is check data only, not an operation source.",
        "Status: limited Step_1 unary evidence; complete fixed-fill support and partial movement support (5/8).",
        "This does not prove the whole operation; materialize for later composition evidence.",
        "Fixed-fill check for `SHR_7(IN)`",
        "Support: complete (8/8); mismatches: none.",
        "| Row_1 | SHR_7(IN) high zero-fill | b7..b1 | 0000000 | 0000000 | match |",
        "Support: partial (5/8); mismatches: Row_1, Row_3, Row_5.",
        "| Row_1 | b7 | b0 | 1 | 0 | mismatch |",
        "Col_1 = `SHR_7(IN)`",
        "Status: limited Step_1 unary evidence; partial inversion support (6/8).",
        "This is partial visible evidence for the complement operand, not proof that OUT is simply `NOT(IN)`.",
        "| row | checked bit positions | IN bits | NOT IN bits | OUT bits | status |",
        "| Row_2 | b0 | 0 | 1 | 0 | mismatch |",
        "Col_2 = `NOT(IN)`",
    ):
        assert required in rendered
    assert rendered.index("Fixed-fill check for `SHR_7(IN)`") < rendered.index(
        "Col_1 = `SHR_7(IN)`"
    )
    assert rendered.index("| Row_2 | b0 | 0 | 1 | 0 | mismatch |") < rendered.index(
        "Col_2 = `NOT(IN)`"
    )
    for forbidden in (
        "Status: complete visible support; all checked rows match.",
        "proves the whole operation",
        "establishes the whole operation",
        "IO_VPO_",
        "PE_",
        "PB_",
        "VE_",
        "CMP_",
        "Target_Explaining_Bundle",
    ):
        assert forbidden not in rendered


def test_780bf5c8_compact_natural_and_composition_rendering() -> None:
    rewrite_input = build_bit_rewrite_input(
        build_bit_manipulation_proof_dto(_problem_for_fixture("780bf5c8"))
    )

    rendered = render_deterministic_fallback(rewrite_input)

    assert_exactly_one_boxed_answer(rendered, "00000000")
    assert validate_rendered_rewrite(rendered, rewrite_input) == ()
    _assert_compact_public_contract(rendered)
    for required in (
        "Rule: AND force-zero domain; when Col_1 = `SHR_7(IN)` is 0, OUT is forced to 0.",
        "Support: complete (8/8); mismatches: none.",
        "| row | checked bit positions | Col_1 = `SHR_7(IN)` bits | Col_2 = `NOT(IN)` bits | forced OUT bits | OUT bits | status |",
        "| Row_2 | b7..b0 | 00000000 | 10111101 | 00000000 | 00000000 | match |",
        "Rule: AND follow domain; when Col_1 = `SHR_7(IN)` is 1, OUT follows Col_2 = `NOT(IN)`.",
        "| row | checked bit positions | Col_1 = `SHR_7(IN)` bits | Col_2 = `NOT(IN)` bits | expected OUT bits | OUT bits | status |",
        "| Row_7 | b0 | 1 | 1 | 1 | 1 | match |",
        "Col_3 = `AND(Col_1,Col_2)`",
        "| row | Col_3 = `AND(Col_1,Col_2)` full value | OUT full value | status |",
        "Root check: Col_3 matches OUT on all support rows.",
    ):
        assert required in rendered
    assert rendered.index("Rule: AND force-zero domain") < rendered.index(
        "Col_3 = `AND(Col_1,Col_2)`"
    )
    assert "## Composition observations" not in rendered


def test_01e395d0_compact_natural_xor_or_composition_rendering() -> None:
    rewrite_input = build_bit_rewrite_input(
        build_bit_manipulation_proof_dto(_problem_for_fixture("01e395d0"))
    )

    rendered = render_deterministic_fallback(rewrite_input)

    assert_exactly_one_boxed_answer(rendered, "01011101")
    assert validate_rendered_rewrite(rendered, rewrite_input) == ()
    _assert_compact_public_contract(rendered)
    for required in (
        "Rule: XOR follow domain; when Col_3 = `NOT_SHL_7(IN)` is 0, OUT follows Col_2 = `ROTL_3(IN)`.",
        "| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | expected OUT bits | OUT bits | status |",
        "| Row_7 | b7 | 0 | 1 | 1 | 1 | match |",
        "Rule: XOR invert domain; when Col_3 = `NOT_SHL_7(IN)` is 1, OUT follows NOT Col_2 = `ROTL_3(IN)`.",
        "| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | NOT Col_2 bits | OUT bits | status |",
        "| Row_2 | b7..b0 | 11111111 | 01100001 | 10011110 | 10011110 | match |",
        "Col_4 = `XOR(Col_2,Col_3)`",
        "| row | Col_4 = `XOR(Col_2,Col_3)` full value |",
        "Rule: OR follow domain; when Col_4 = `XOR(Col_2,Col_3)` is 0, OUT follows Col_1 = `SHR_4(IN)`.",
        "Rule: OR force-one domain; when Col_4 = `XOR(Col_2,Col_3)` is 1, OUT is forced to 1.",
        "| row | Col_5 = `OR(Col_1,Col_4)` full value | OUT full value | status |",
        "Root check: Col_5 matches OUT on all support rows.",
    ):
        assert required in rendered
    step_2 = rendered[rendered.index("### Step_2") : rendered.index("### Step_3")]
    assert "OUT full value" not in step_2
    assert "## Composition observations" not in rendered


def test_01e395d0_found_formula_expands_public_column_expressions() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("01e395d0"))

    found_formula = rendered[
        rendered.index("## Found formula") : rendered.index("## Formula replay")
    ]

    expected_lines = (
        "Col_1 = `SHR_4(IN)`",
        "Col_2 = `ROTL_3(IN)`",
        "Col_3 = `NOT_SHL_7(IN)`",
        "Col_4 = `XOR(Col_2,Col_3)`",
        "Col_5 = `OR(Col_1,Col_4)`",
        "`OR(SHR_4(IN),XOR(ROTL_3(IN),NOT_SHL_7(IN)))`",
    )
    cursor = -1
    for expected in expected_lines:
        index = found_formula.find(expected, cursor + 1)
        assert index != -1, expected
        cursor = index


@pytest.mark.parametrize("fixture_id", MANUAL_ANCHOR_IDS)
def test_manual_anchor_found_formula_lines_match_symbolic_oracle(
    fixture_id: str,
) -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture(fixture_id))
    anchor = _manual_symbolic_anchor_text(fixture_id)

    rendered_found_formula = _section_between(
        rendered, "## Found formula", "## Formula replay"
    )

    cursor = -1
    for expected in _manual_found_formula_lines(anchor):
        index = rendered_found_formula.find(expected, cursor + 1)
        assert index != -1, expected
        cursor = index


def test_render_validation_rejects_non_root_out_full_value_table() -> None:
    rewrite_input = _rewrite_input_for_fixture("01e395d0")
    rendered = render_deterministic_fallback(rewrite_input)
    injected = rendered.replace(
        "| row | Col_4 = `XOR(Col_2,Col_3)` full value |",
        "| row | Col_4 = `XOR(Col_2,Col_3)` full value | OUT full value | status |",
    )

    errors = validate_rendered_rewrite(injected, rewrite_input)

    assert any("non-root materialization" in error for error in errors)


def test_render_validation_rejects_formula_replay_row_omission() -> None:
    rewrite_input = _rewrite_input_for_fixture("0ec17d2e")
    rendered = render_deterministic_fallback(rewrite_input)
    replay_step = rewrite_input.target_formula_replay.steps[3]
    omitted_replay_row = f"| {replay_step.column_id} | `{replay_step.expression}` |"
    rendered_without_replay_row = "\n".join(
        line for line in rendered.splitlines() if omitted_replay_row not in line
    )

    errors = validate_rendered_rewrite(rendered_without_replay_row, rewrite_input)

    assert any("formula replay omitted" in error for error in errors)


def test_formula_replay_preserves_all_columns_in_order_and_duplicate_values() -> None:
    rewrite_input = _rewrite_input_for_fixture("780bf5c8")

    rendered = render_deterministic_fallback(rewrite_input)

    replay_section = rendered[
        rendered.index("## Formula replay") : rendered.index("## Boxed answer")
    ]
    cursor = -1
    seen_values: dict[str, int] = {}
    for replay_step in rewrite_input.target_formula_replay.steps:
        calculation = _expected_replay_calculation(
            replay_step.expression,
            replay_step.source_values,
            rewrite_input.target_input,
        )
        expected_row = (
            f"| {replay_step.column_id} | `{replay_step.expression}` | "
            f"`{calculation}` | "
            f"`{replay_step.computed_value}` |"
        )
        index = replay_section.find(expected_row, cursor + 1)
        assert index != -1, expected_row
        cursor = index
        seen_values[replay_step.computed_value] = (
            seen_values.get(replay_step.computed_value, 0) + 1
        )

    assert any(count > 1 for count in seen_values.values())


def test_formula_replay_substitutes_composite_source_values() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("567e3da4"))

    replay_section = rendered[
        rendered.index("## Formula replay") : rendered.index("## Boxed answer")
    ]

    assert (
        "| Col_3 | `AND(Col_1,Col_2)` | `AND(10000100,11111111)` | `10000100` |"
        in replay_section
    )
    assert "`AND(Col_1,Col_2)` | `10000100`" not in replay_section


def test_formula_replay_substitutes_nested_composite_source_values() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("01e395d0"))

    replay_section = rendered[
        rendered.index("## Formula replay") : rendered.index("## Boxed answer")
    ]

    assert (
        "| Col_4 | `XOR(Col_2,Col_3)` | `XOR(10100110,11111111)` | `01011001` |"
        in replay_section
    )
    assert (
        "| Col_5 | `OR(Col_1,Col_4)` | `OR(00001101,01011001)` | `01011101` |"
        in replay_section
    )


def test_0311b798_compact_natural_maj_composition_rendering() -> None:
    rewrite_input = build_bit_rewrite_input(
        build_bit_manipulation_proof_dto(_problem_for_fixture("0311b798"))
    )

    rendered = render_deterministic_fallback(rewrite_input)

    assert_exactly_one_boxed_answer(rendered, "00000100")
    assert validate_rendered_rewrite(rendered, rewrite_input) == ()
    _assert_compact_public_contract(rendered)
    for required in (
        "Rule: MAJ majority domain; OUT is the bitwise majority of Col_1 = `SHL_3(IN)`, Col_2 = `SHR_4(IN)`, and Col_3 = `ROTL_5(IN)`.",
        "Support: complete (7/7); mismatches: none.",
        "| row | checked bit positions | Col_1 = `SHL_3(IN)` bits | Col_2 = `SHR_4(IN)` bits | Col_3 = `ROTL_5(IN)` bits | majority OUT bits | OUT bits | status |",
        "| Row_4 | b7..b0 | 01111000 | 00000000 | 11100001 | 01100000 | 01100000 | match |",
        "Col_4 = `MAJ(Col_1,Col_2,Col_3)`",
        "| row | Col_4 = `MAJ(Col_1,Col_2,Col_3)` full value | OUT full value | status |",
        "Root check: Col_4 matches OUT on all support rows.",
    ):
        assert required in rendered
    assert rendered.index("majority OUT bits") < rendered.index(
        "Col_4 = `MAJ(Col_1,Col_2,Col_3)`"
    )
    assert "## Composition observations" not in rendered


def test_034fb629_compact_natural_choice_composition_rendering() -> None:
    rewrite_input = build_bit_rewrite_input(
        build_bit_manipulation_proof_dto(_problem_for_fixture("034fb629"))
    )

    rendered = render_deterministic_fallback(rewrite_input)

    assert_exactly_one_boxed_answer(rendered, "00111001")
    assert validate_rendered_rewrite(rendered, rewrite_input) == ()
    _assert_compact_public_contract(rendered)
    for required in (
        "Rule: CHOICE selector domain; when Col_1 = `ROTL_2(IN)` is 1, OUT follows Col_2 = `ROTL_5(IN)`; when Col_1 = `ROTL_2(IN)` is 0, OUT follows Col_3 = `SHR_3(IN)`.",
        "Support: complete (9/9); mismatches: none.",
        "| row | checked bit positions | Col_1 = `ROTL_2(IN)` selector bits | Col_2 = `ROTL_5(IN)` true operand bits | Col_3 = `SHR_3(IN)` false operand bits | selected operand bits | OUT bits | status |",
        "| Row_4 | b7..b0 | 01110001 | 10001011 | 00001011 | 00001011 | 00001011 | match |",
        "Col_4 = `CHOICE(Col_1,Col_2,Col_3)`",
        "| row | Col_4 = `CHOICE(Col_1,Col_2,Col_3)` full value | OUT full value | status |",
        "Root check: Col_4 matches OUT on all support rows.",
    ):
        assert required in rendered
    assert rendered.index("selected operand bits") < rendered.index(
        "Col_4 = `CHOICE(Col_1,Col_2,Col_3)`"
    )
    assert rendered.index("selector bits") < rendered.index("true operand bits")
    assert rendered.index("true operand bits") < rendered.index("false operand bits")
    assert "## Composition observations" not in rendered


@pytest.mark.parametrize(
    ("rendered", "expected_error"),
    [
        ('{"answer": "00110100"}', "JSON-shaped"),
        ("# Proof\nNo final box", "boxed"),
        ("# Proof\n\\boxed{00110100}\n\\boxed{11111111}", "exactly one"),
        ("# Proof\nProblem uses problem_id.\n\\boxed{00110100}", "forbidden"),
        ("# Proof\nMentions formula_provenance.\n\\boxed{00110100}", "forbidden"),
        ("# Proof\nMentions artifact_path.\n\\boxed{00110100}", "forbidden"),
        ("# Proof\nMentions a generated artifact.\n\\boxed{00110100}", "forbidden"),
        ("# Proof\nLegacy P1 explains it.\n\\boxed{00110100}", "unknown"),
        ("# Proof\nCol_999 appears.\n\\boxed{00110100}", "unknown"),
        ("# Proof\ncandidate_999 appears.\n\\boxed{00110100}", "unknown"),
        ("# Proof\ncandidate_N appears.\n\\boxed{00110100}", "unknown"),
        ("# Proof\n\\boxed{11111111}", "match locked"),
        ("# Proof\nAnswer: 00110100\n\\boxed{00110100}", "Answer"),
    ],
)
def test_render_validation_rejects_malformed_or_private_output(
    rendered: str, expected_error: str
) -> None:
    payload = load_required_fixture_payloads()[REQUIRED_FIXTURE_IDS[0]]
    rewrite_input = build_bit_rewrite_input(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )

    errors = validate_rendered_rewrite(rendered, rewrite_input)

    assert any(expected_error in error for error in errors)


def test_render_validation_rejects_required_materialization_omission() -> None:
    rewrite_input = _rewrite_input_for_fixture(REQUIRED_FIXTURE_IDS[0])
    rendered = render_deterministic_fallback(rewrite_input)
    materialization = rewrite_input.steps[0].materializations[0]
    rendered_without_materialization_summary = "\n".join(
        line
        for line in rendered.splitlines()
        if materialization.expression not in line
        and "Support computations:" not in line
    )

    errors = validate_rendered_rewrite(
        rendered_without_materialization_summary, rewrite_input
    )

    assert any("omitted required materialization" in error for error in errors)


def test_render_validation_rejects_materializations_before_producing_steps() -> None:
    rewrite_input = _rewrite_input_for_fixture(REQUIRED_FIXTURE_IDS[0])
    pre_step_coverage = [
        *rewrite_input.rewrite_contract.required_column_ids,
        *rewrite_input.rewrite_contract.required_materialization_ids,
    ]
    rendered = "\n".join(
        [
            "# Bit manipulation proof",
            "Required ids listed too early:",
            ", ".join(pre_step_coverage),
            "## Formula Search",
            *(
                f"### {step_id}"
                for step_id in rewrite_input.rewrite_contract.required_step_ids
            ),
            "## Boxed answer",
            rewrite_input.boxed_final_answer,
        ]
    )

    errors = validate_rendered_rewrite(rendered, rewrite_input)

    assert any("from producing step" in error for error in errors)


def test_render_validation_accepts_evidence_represented_by_pattern_summary() -> None:
    rewrite_input = _rewrite_input_for_fixture(REQUIRED_FIXTURE_IDS[0])
    rendered = render_deterministic_fallback(rewrite_input)

    errors = validate_rendered_rewrite(rendered, rewrite_input)

    assert errors == ()


@pytest.mark.parametrize(
    "old_report_term",
    (
        "## Column plan",
        "## Target",
        "## Target evaluation",
        "## Steps",
        "Visible before:",
        "Visible pattern observations:",
        "Linked visible observations:",
        "Pattern bundle PB_1",
        "Evidence bundle: Target_Explaining_Bundle",
        "Validation:",
        "Root-output validation result:",
        "## Composition observations",
        "PE_1",
        "PB_1",
        "VE_1",
        "CMP_1",
        "IO_VPO_1",
        "VPO_1_1",
        "Target_Explaining_Bundle",
    ),
)
def test_render_validation_rejects_old_report_terms(old_report_term: str) -> None:
    rewrite_input = _rewrite_input_for_fixture(REQUIRED_FIXTURE_IDS[0])
    rendered = render_deterministic_fallback(rewrite_input)

    errors = validate_rendered_rewrite(f"{rendered}\n{old_report_term}", rewrite_input)

    assert any("forbidden" in error for error in errors)


def test_render_validation_rejects_required_evidence_without_id_or_summary() -> None:
    rewrite_input = _rewrite_input_for_fixture(REQUIRED_FIXTURE_IDS[1])
    rendered = render_deterministic_fallback(rewrite_input)
    rendered_without_bundle_summary = "\n".join(
        line
        for line in rendered.splitlines()
        if "Evidence bundle:" not in line and "Support:" not in line
    )

    errors = validate_rendered_rewrite(rendered_without_bundle_summary, rewrite_input)

    assert any("omitted required evidence" in error for error in errors)


def test_render_validation_rejects_answer_like_text_after_boxed_final_answer() -> None:
    rewrite_input = _rewrite_input_for_fixture(REQUIRED_FIXTURE_IDS[0])
    rendered = (
        f"{render_deterministic_fallback(rewrite_input)}\n{rewrite_input.final_answer}"
    )

    errors = validate_rendered_rewrite(rendered, rewrite_input)

    assert any("last answer-like expression" in error for error in errors)


def test_render_validation_rejects_alternative_binary_answer_after_boxed_final_answer() -> (
    None
):
    rewrite_input = _rewrite_input_for_fixture(REQUIRED_FIXTURE_IDS[0])
    rendered = f"{render_deterministic_fallback(rewrite_input)}\nFinal result: 11111111"

    errors = validate_rendered_rewrite(rendered, rewrite_input)

    assert any("last answer-like expression" in error for error in errors)


def test_deterministic_fallback_orders_0ec17d2e_step_4_phase_13_records() -> None:
    rewrite_input = _rewrite_input_for_fixture("0ec17d2e")

    rendered = render_deterministic_fallback(rewrite_input)
    _assert_compact_public_contract(rendered)
    step_4_render = rendered[
        rendered.index("### Step_4") : rendered.index("## Found formula")
    ]

    expected_order = [
        "Trace before:",
        "#### Col_8 evidence",
        "Rule: XOR follow domain",
        "Rule: XOR invert domain",
        "Col_8 = `XOR(Col_6,Col_7)`",
        "Support computations:",
        "Root check: Col_8 matches OUT on all support rows.",
        "Column check:",
    ]

    cursor = -1
    for text in expected_order:
        index = step_4_render.find(text, cursor + 1)
        assert index != -1, text
        cursor = index
    assert rendered.index("Root check: Col_8 matches OUT") < rendered.index(
        "## Found formula"
    )
    assert rendered.index("## Formula replay") < rendered.index("## Boxed answer")
    assert "OUT is check data only, not an operation source." in step_4_render
    assert "## Composition observations" not in rendered
    assert validate_rendered_rewrite(rendered, rewrite_input) == ()


def _assert_compact_public_contract(rendered: str) -> None:
    cursor = -1
    for required in COMPACT_SECTION_ORDER:
        index = rendered.find(required, cursor + 1)
        assert index != -1, required
        cursor = index
    for forbidden in FORBIDDEN_OLD_REPORT_TERMS:
        assert forbidden not in rendered


def _assert_exact_final_boxed_section(rendered: str, expected_answer: str) -> None:
    final_section = rendered[rendered.index("## Boxed answer") :].strip()

    assert re.fullmatch(
        rf"## Boxed answer\n\n?\\boxed\{{{expected_answer}\}}", final_section
    )


def _expected_replay_calculation(
    expression: str, source_values: dict[str, str], target_input: str
) -> str:
    values = dict(source_values)
    values.setdefault("IN", target_input)
    refs = sorted(values, key=len, reverse=True)
    pattern = "|".join(re.escape(ref) for ref in refs)
    return re.sub(
        rf"(?<![A-Za-z0-9_])({pattern})(?![A-Za-z0-9_])",
        lambda match: values[match.group(1)],
        expression,
    )


def _manual_symbolic_anchor_text(fixture_id: str) -> str:
    return (MANUAL_ANCHOR_DIR / f"manual-symbolic-cot-{fixture_id}.md").read_text()


def _assert_symbolic_manual_parity(
    rendered: str, anchor: str, fixture_id: str = "<unknown>"
) -> None:
    for forbidden in FORBIDDEN_OLD_REPORT_TERMS:
        assert forbidden not in rendered, _parity_error(
            fixture_id, "forbidden_term", forbidden
        )
    _assert_compact_public_contract(rendered)
    _assert_exact_final_boxed_section(rendered, _boxed_answer(anchor),)
    assert_exactly_one_boxed_answer(rendered, _boxed_answer(anchor))
    for expected in _manual_full_formula_lines(anchor):
        assert expected in rendered, _parity_error(fixture_id, "expanded_formula", expected)
    for expected in _manual_formula_replay_rows(anchor):
        assert expected in rendered, _parity_error(fixture_id, "formula_replay", expected)

    for expected in _manual_evidence_tripwire_lines(anchor):
        if "matches=" in expected:
            ratio = _support_ratio_from_symbolic_line(expected)
            if _requires_rendered_ratio(expected):
                assert ratio in rendered, _parity_error(
                    fixture_id, "support_ratio", expected
                )
        if "caveat_flags:" in expected:
            expected_terms = _canonical_caveat_terms(expected)
            rendered_terms = _rendered_caveat_terms(rendered)
            material_terms = expected_terms & _material_caveat_terms()
            assert material_terms <= rendered_terms, _parity_error(
                fixture_id,
                "caveat_class",
                f"missing={sorted(material_terms - rendered_terms)} from {expected}",
            )
        if expected.startswith("validate: root"):
            root_column = re.search(r"root\((Col_\d+),OUT\)", expected)
            assert root_column is not None, expected
            root_line = f"Root check: {root_column.group(1)} matches OUT on all support rows."
            assert root_line in rendered, _parity_error(
                fixture_id, "root_validation", expected
            )


def _manual_full_formula_lines(anchor: str) -> list[str]:
    formula_section = _section_between(anchor, "## Found formula", "## Formula replay")
    return [line for line in formula_section.splitlines() if line.startswith("`")]


def _manual_found_formula_lines(anchor: str) -> list[str]:
    formula_section = _section_between(anchor, "## Found formula", "## Formula replay")
    return [
        line
        for line in formula_section.splitlines()
        if line.startswith("Col_") or line.startswith("Full formula:") or line.startswith("`")
    ]


def _manual_formula_replay_rows(anchor: str) -> list[str]:
    replay_section = _section_between(anchor, "## Formula replay", "## Boxed answer")
    return [line for line in replay_section.splitlines() if line.startswith("| Col_")]


def _manual_evidence_tripwire_lines(anchor: str) -> list[str]:
    return [
        line
        for line in anchor.splitlines()
        if line.startswith(("evidence:", "caveat_flags:", "validate: root"))
        and any(
            token in line
            for token in (
                "matches=",
                "derived_Col_check_not_OUT_check",
                "selected_positions_only",
                "composition_masked_fixed_fill",
                "weak_support",
                "root_validation_resolves_operand_caveats",
            )
        )
    ]


def _support_ratio_from_symbolic_line(line: str) -> str:
    match = re.search(r"matches=(\d+/\d+)", line)
    assert match is not None, line
    return match.group(1)


def _canonical_caveat_terms(line: str) -> set[str]:
    flags_match = re.search(r"caveat_flags: \[([^\]]+)\]", line)
    assert flags_match is not None, line
    return {
        flag.strip().lower()
        for flag in flags_match.group(1).split(",")
        if flag.strip() != "none"
    }


def _requires_rendered_ratio(line: str) -> bool:
    return any(
        token in line
        for token in (
            "matches=0/9",
            "matches=5/9",
            "composition_masked_fixed_fill",
            "weak_support",
        )
    )


def _material_caveat_terms() -> set[str]:
    return {
        "weak_support",
        "composition_masked_fixed_fill",
        "derived_col_check_not_out_check",
        "not_standalone_output_proof",
        "root_validation_resolves_operand_caveats",
    }


def _rendered_caveat_terms(rendered: str) -> set[str]:
    normalized = rendered.lower().replace("-", "_").replace(" ", "_")
    terms = {
        term
        for term in (
            "partial_support",
            "weak_support",
            "row_mismatch",
            "visible_positions_only",
            "selected_positions_only",
            "alignment_only",
            "polarity_not_established",
            "composition_dependent",
            "composition_masked_fixed_fill",
            "derived_col_check_not_out_check",
            "not_standalone_output_proof",
            "intermediate_column_not_required_to_match_output",
            "missing_force_zero_domain",
            "missing_force_one_domain",
            "missing_follow_domain",
            "root_validation_resolves_operand_caveats",
        )
        if term.lower() in normalized
    }
    if "derived_col_check_not_out_check" in normalized:
        terms.add("derived_col_check_not_out_check")
    if "not_standalone_proof" in normalized:
        terms.add("not_standalone_output_proof")
    if "weak_visible_support" in normalized:
        terms.add("weak_support")
    return terms


def _boxed_answer(anchor: str) -> str:
    boxed = re.findall(r"\\boxed\{([^{}]+)\}", anchor)
    assert len(boxed) == 1, boxed
    return boxed[0]


def _parity_error(fixture_id: str, discrepancy_class: str, detail: str) -> str:
    return f"{fixture_id}: {discrepancy_class}: {detail}"


def _section_between(text: str, start: str, end: str) -> str:
    return text[text.index(start) : text.index(end)]


def _rewrite_input_for_fixture(fixture_id: str):
    return build_bit_rewrite_input(
        build_bit_manipulation_proof_dto(_problem_for_fixture(fixture_id))
    )


def _problem_for_fixture(fixture_id: str):
    with CANONICAL_PROBLEMS_JSONL.open() as handle:
        for line in handle:
            payload = json.loads(line)
            if payload.get("id") == fixture_id:
                return problem_from_fixture_payload(payload)
    raise AssertionError(f"Missing fixture id: {fixture_id}")
