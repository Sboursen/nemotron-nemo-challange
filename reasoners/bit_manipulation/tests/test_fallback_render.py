from __future__ import annotations

from dataclasses import dataclass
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

LEGACY_PUBLIC_CAVEAT_FLAGS = (
    "weak_support",
    "partial_support",
    "row_mismatch",
    "alignment_only",
    "polarity_not_established",
    "visible_positions_only",
    "selected_positions_only",
    "derived_Col_check_not_OUT_check",
    "intermediate_column_not_required_to_match_output",
    "composition_dependent",
    "not_standalone_output_proof",
    "composition_masked_fixed_fill",
    "root_validation_resolves_operand_caveats",
)

LAYERED_PUBLIC_CAVEAT_FLAGS = (
    "support_weak",
    "support_partial",
    "support_row_mismatch",
    "support_alignment_only",
    "support_polarity_unestablished",
    "extent_visible_positions_only",
    "extent_selected_positions_only",
    "target_derived_column_check",
    "target_intermediate_not_output",
    "depends_on_later_composition",
    "requires_later_output_validation",
    "fixed_fill_masked_by_composition",
    "root_validation_resolves_prior_caveats",
)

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

SYMBOLIC_PROOF_KEYS = (
    "visible",
    "sources",
    "policy",
    "evidence",
    "source",
    "target",
    "check",
    "read_rule",
    "infer",
    "caveat_flags",
    "decision",
    "materialize",
    "validate",
    "replay",
)

SYMBOLIC_SECTION_RE = re.compile(r"^#{1,4} .+$")


@dataclass(frozen=True)
class SymbolicStructuralRecord:
    normalized_content_lines: tuple[str, ...]
    section_skeleton: tuple[str, ...]
    table_headers: tuple[tuple[str, ...], ...]
    table_rows: tuple[tuple[str, ...], ...]
    proof_keys: tuple[str, ...]
    proof_lines: tuple[str, ...]
    formula_lines: tuple[str, ...]
    formula_replay_rows: tuple[tuple[str, ...], ...]
    boxed_answer: str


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
        "evidence: fixed_fill(operation=NOT_SHL_7(IN),fill_region=bit_6..bit_0,fill_value=1,matches=29/63)"
        in anchor_567e3da4
    )
    assert (
            "caveat_flags: [support_partial,support_row_mismatch,fixed_fill_masked_by_composition,requires_later_output_validation,depends_on_later_composition]"
        in anchor_567e3da4
    )

    anchor_e98106b7 = _manual_symbolic_anchor_text("e98106b7")
    assert "policy: derived_Col_check; OUT_not_operation_source" in anchor_e98106b7
    assert "target=Col_1" in anchor_e98106b7
    assert "caveat_flags: [target_derived_column_check]" in anchor_e98106b7
    assert "validate: root(Col_4,OUT)=all_match" in anchor_e98106b7

    anchor_fa3cd146 = _manual_symbolic_anchor_text("fa3cd146")
    assert "extent_selected_positions_only" in anchor_fa3cd146
    assert "caveat_flags: [root_validation_resolves_prior_caveats]" in anchor_fa3cd146
    assert "check: XOR_full_width_root_validation" in anchor_fa3cd146
    assert "validate: root(Col_9,OUT)=all_match" in anchor_fa3cd146


def test_f5d096da_generated_cot_renders_symbolic_proof_lines() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("f5d096da"))
    step_1 = rendered[rendered.index("### Step_1") : rendered.index("## Found formula")]

    expected_lines = (
        "visible: IN,OUT,query_input",
        "sources: IN",
        "policy: OUT_check_only; OUT_not_operation_source",
        "evidence: movement(source=IN,source_bits=[bit_2..bit_0,bit_7..bit_3],target=OUT,target_bits=[bit_7..bit_5,bit_4..bit_0],matches=7/7)",
        "source: IN",
        "target: OUT",
        "check: movement",
        "read_rule: source_bits_to_target_bits(offset=+5,wraparound=true,inverted=false)",
        "infer: movement(offset=+5,wraparound=true,support=7/7)",
        "caveat_flags: [none]",
        "decision: `ROTL_5(IN)`",
        "materialize: Col_1 := `ROTL_5(IN)`",
        "materialize: support_rows(Col_1)",
        "validate: root(Col_1,OUT)=all_match",
    )
    cursor = -1
    for expected in expected_lines:
        index = step_1.find(expected, cursor + 1)
        assert index != -1, expected
        cursor = index


def test_780bf5c8_generated_cot_renders_symbolic_proof_lines() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("780bf5c8"))
    step_1 = rendered[rendered.index("### Step_1") : rendered.index("### Step_2")]
    step_2 = rendered[rendered.index("### Step_2") : rendered.index("## Found formula")]

    for expected in (
        "| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |",
        "| Row_1 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |",
        "evidence: fixed_fill(operation=SHR_7(IN),fill_region=bit_7..bit_1,fill_value=0,matches=8/8)",
        "check: fixed_fill",
        "evidence: movement(source=IN,source_bits=bit_7,target=OUT,target_bits=bit_0,matches=5/8)",
        "infer: fixed_fill(fill_region=bit_7..bit_1,fill_value=0,support=8/8); movement(offset=-7,wraparound=false,support=5/8)",
        "caveat_flags: [support_partial,support_row_mismatch,depends_on_later_composition,requires_later_output_validation]",
        "materialize: support_rows(Col_1,Col_2)",
    ):
        assert expected in step_1
    for expected in (
        "visible: IN,OUT,query_input,Col_1,Col_2",
        "sources: Col_1,Col_2",
        "#### Force-zero domain",
        "evidence: domain(operation=AND,control=Col_1,condition=0,result=forced_to_0,target=OUT,matches=8/8)",
        "check: AND_force_zero",
        "read_rule: shared_checked_positions(control,source,forced_output,OUT)",
        "#### Follow domain",
        "evidence: domain(operation=AND,control=Col_1,condition=1,result=follows,source=Col_2,target=OUT,matches=5/5)",
        "check: AND_follow",
        "infer: domains(operation=AND,force_zero_domain=true,follow_domain=true)",
        "caveat_flags: [root_validation_resolves_prior_caveats]",
        "validate: root(Col_3,OUT)=all_match",
    ):
        assert expected in step_2
    assert "#### Col_3 evidence" not in step_2
    assert "materialize: support_rows(Col_3)" not in step_2[
        : step_2.index("validate: root(Col_3,OUT)=all_match")
    ]


def test_567e3da4_and_domains_orient_control_and_source_by_semantic_role() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("567e3da4"))
    step_2 = rendered[rendered.index("### Step_2") : rendered.index("## Found formula")]

    assert (
        "| row | checked bit positions | Col_2 = `NOT_SHL_7(IN)` bits | Col_1 = `ROTL_4(IN)` bits | forced OUT bits | OUT bits | status |"
        in step_2
    )
    assert (
        "evidence: domain(operation=AND,control=Col_2,condition=0,result=forced_to_0,target=OUT,matches=4/4)"
        in step_2
    )
    assert (
        "evidence: domain(operation=AND,control=Col_2,condition=1,result=follows,source=Col_1,target=OUT,matches=9/9)"
        in step_2
    )


def test_780bf5c8_unary_fixed_fill_and_zero_offset_match_symbolic_anchors() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("780bf5c8"))
    step_1 = rendered[rendered.index("### Step_1") : rendered.index("### Step_2")]

    assert "| row | fixed-effect region | checked OUT positions | expected fill bits | OUT bits | status |" not in step_1
    assert "SHR_7(IN) high zero-fill" not in step_1
    assert "| Row_1 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |" in step_1
    assert "read_rule: source_bits_to_target_bits(offset=0,wraparound=false,inverted=true)" in step_1
    assert "infer: inverted_movement(offset=0,wraparound=false,support=6/8)" in step_1


def test_567e3da4_not_shift_renders_inverted_movement_before_fixed_fill() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("567e3da4"))
    col_2 = rendered[rendered.index("#### Col_2 evidence") : rendered.index("#### Step_1 materialization")]

    assert "| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |" in col_2
    assert "| Row_1 | b0 | b7 | 1 | 0 | 0 | match |" in col_2
    assert "evidence: inverted_movement(source=IN,source_bits=bit_0,target=OUT,target_bits=bit_7,matches=5/9)" in col_2
    assert "check: inverted_movement" in col_2
    assert col_2.index("evidence: inverted_movement") < col_2.index("evidence: fixed_fill")
    assert "| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |" in col_2
    assert "| Row_2 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 0010000 | weak |" in col_2


def test_ffce9e31_selected_movement_evidence_omits_zero_support_fixed_fill() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("ffce9e31"))
    col_1 = rendered[rendered.index("#### Col_1 evidence") : rendered.index("#### Col_2 evidence")]

    assert "evidence: movement(source=IN,source_bits=bit_1..bit_0,target=OUT,target_bits=bit_7..bit_6,matches=15/16)" in col_1
    assert "evidence: fixed_fill(operation=SHL_6(IN)" not in col_1
    assert "SHL_6 low fill" not in col_1


def test_phase_07_ffce9e31_selected_movement_flags_extent_visible_positions_only() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("ffce9e31"))
    col_1 = _section_between(rendered, "#### Col_1 evidence", "#### Col_2 evidence")

    assert (
        "caveat_flags: [support_row_mismatch,extent_visible_positions_only,depends_on_later_composition,requires_later_output_validation]"
        in col_1
    )


def test_phase_07_567e3da4_wrapped_movement_and_support_validation_exactness() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("567e3da4"))
    step_1 = _section_between(rendered, "### Step_1", "### Step_2")
    step_2 = _section_between(rendered, "### Step_2", "## Found formula")

    for expected in (
        "| Row_2 | b3..b0,b7..b4 | b7..b0 | 1001 / 0000 | 0001 / 0000 | strong |",
        "evidence: movement(source=IN,source_bits=(bit_3..bit_0,bit_7..bit_4),target=OUT,target_bits=bit_7..bit_0,matches=70/72)",
        "caveat_flags: [support_row_mismatch,extent_visible_positions_only,depends_on_later_composition]",
    ):
        assert expected in step_1
    assert "validate: support_rows(Col_3,OUT)" in step_2
    assert step_2.index("validate: support_rows(Col_3,OUT)") < step_2.index(
        "| row | Col_3 = `AND(Col_1,Col_2)` full value | OUT full value | status |"
    )


def test_phase_08_567e3da4_masks_fixed_fill_row_to_visible_checked_positions() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("567e3da4"))
    anchor = _manual_symbolic_anchor_text("567e3da4")
    col_2 = _section_between(rendered, "#### Col_2 evidence", "#### Step_1 materialization")

    assert "| Row_1 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 0010011 | partial |" in col_2
    assert "| Row_1 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 0010011 | mismatch |" not in col_2
    _assert_strict_symbolic_structural_parity(rendered, anchor, "567e3da4")


def test_phase_09_e98106b7_renders_derived_column_movement_detail() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("e98106b7"))
    step_1 = _section_between(rendered, "### Step_1", "### Step_2")

    for expected in (
        "| row | source IN positions | checked bit positions | IN bits | Col_1 = `ROTL_5(IN)` bits | status |",
        "| Row_1 | b2..b0,b7..b3 | b7..b0 | 101 / 10100 | 10110100 | match |",
        "evidence: movement(source=IN,source_bits=bit_2..bit_0,bit_7..bit_3,target=Col_1,target_bits=bit_7..bit_0,matches=10/10)",
        "read_rule: source_bits_to_target_bits(offset=+5,wraparound=true,inverted=false)",
        "| row | source IN positions | checked bit positions | IN bits | Col_2 = `ROTL_2(IN)` bits | status |",
        "| Row_1 | b5..b0,b7..b6 | b7..b0 | 100101 / 10 | 10010110 | match |",
        "evidence: movement(source=IN,source_bits=bit_5..bit_0,bit_7..bit_6,target=Col_2,target_bits=bit_7..bit_0,matches=10/10)",
        "read_rule: source_bits_to_target_bits(offset=+2,wraparound=true,inverted=false)",
    ):
        assert expected in step_1


def test_phase_09_e98106b7_renders_derived_not_shift_detail_and_proof_order() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("e98106b7"))
    col_3 = _section_between(rendered, "#### Col_3 evidence", "#### Step_1 materialization")

    expected_order = (
        "| row | source IN positions | checked bit positions | IN bits | NOT IN bits | Col_3 = `NOT_SHL_2(IN)` bits | status |",
        "| Row_1 | b5..b0 | b7..b2 | 100101 | 011010 | 011010 | match |",
        "policy: derived_Col_check; OUT_not_operation_source",
        "evidence: inverted_movement(source=IN,source_bits=bit_5..bit_0,target=Col_3,target_bits=bit_7..bit_2,matches=10/10)",
        "source: IN",
        "target: Col_3",
        "check: inverted_movement",
        "read_rule: source_bits_to_target_bits(offset=+2,wraparound=false,inverted=true)",
        "| row | fixed-effect region | checked bit positions | expected fill bits | Col_3 = `NOT_SHL_2(IN)` bits | status |",
        "| Row_1 | b1..b0 | b1..b0 | 11 | 11 | match |",
        "policy: derived_Col_check; OUT_not_operation_source",
        "evidence: fixed_fill(operation=NOT_SHL_2(IN),fill_region=bit_1..bit_0,fill_value=1,matches=10/10)",
        "source: IN",
        "target: Col_3",
        "check: fixed_fill",
        "read_rule: fixed_region_to_checked_positions(fill_region=bit_1..bit_0,checked_positions=bit_1..bit_0,fill_value=1)",
        "infer: inverted_movement(offset=+2,wraparound=false,support=10/10); fixed_fill(fill_region=bit_1..bit_0,fill_value=1,support=10/10)",
        "caveat_flags: [target_derived_column_check]",
        "decision: `NOT_SHL_2(IN)`",
        "materialize: Col_3 := `NOT_SHL_2(IN)`",
    )
    cursor = -1
    for expected in expected_order:
        index = col_3.find(expected, cursor + 1)
        assert index != -1, expected
        cursor = index


def test_phase_10_d6f4e854_selects_simple_unary_movement_and_fill_evidence() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("d6f4e854"))
    anchor = _manual_symbolic_anchor_text("d6f4e854")
    col_1 = _section_between(rendered, "#### Col_1 evidence", "#### Col_2 evidence")
    col_2 = _section_between(rendered, "#### Col_2 evidence", "#### Step_1 materialization")

    expected_col_1_order = (
        "| Row_1 | b1 | b4 | 1 | 1 | match |",
        "evidence: movement(source=IN,source_bits=bit_1,target=OUT,target_bits=bit_4,matches=9/9)",
        "evidence: fixed_fill(operation=SHL_3(IN),fill_region=bit_2..bit_0,fill_value=0,matches=8/8)",
        "infer: movement(offset=+3,wraparound=false,support=9/9); fixed_fill(fill_region=bit_2..bit_0,fill_value=0,support=8/8)",
        "caveat_flags: [extent_visible_positions_only,depends_on_later_composition]",
    )
    expected_col_2_order = (
        "| Row_1 | b5 | b1 | 1 | 1 | match |",
        "evidence: movement(source=IN,source_bits=bit_5,target=OUT,target_bits=bit_1,matches=9/9)",
        "evidence: fixed_fill(operation=SHR_4(IN),fill_region=bit_7..bit_4,fill_value=0,matches=5/5)",
        "infer: movement(offset=-4,wraparound=false,support=9/9); fixed_fill(fill_region=bit_7..bit_4,fill_value=0,support=5/5)",
        "caveat_flags: [extent_visible_positions_only,depends_on_later_composition]",
    )
    for section, expected_order in ((col_1, expected_col_1_order), (col_2, expected_col_2_order)):
        cursor = -1
        for expected in expected_order:
            index = section.find(expected, cursor + 1)
            assert index != -1, expected
            cursor = index

    _assert_strict_symbolic_structural_parity(rendered, anchor, "d6f4e854")


def test_step_with_multiple_materializations_uses_grouped_materialization_section() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("780bf5c8"))
    step_1 = rendered[rendered.index("### Step_1") : rendered.index("### Step_2")]

    assert "#### Step_1 materialization" not in step_1
    assert "materialize: support_rows(Col_1,Col_2)" in step_1
    assert (
        "| row | Col_1 = `SHR_7(IN)` full value | Col_2 = `NOT(IN)` full value |"
        in step_1
    )
    assert "| row | Col_1 = `SHR_7(IN)` full value |\n" not in step_1
    assert "| row | Col_2 = `NOT(IN)` full value |\n" not in step_1
    assert step_1.index("#### Col_2 evidence") < step_1.index(
        "materialize: support_rows(Col_1,Col_2)"
    )


def test_phase_06_780bf5c8_prunes_grouped_materialization_heading_only() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("780bf5c8"))
    anchor = _manual_symbolic_anchor_text("780bf5c8")
    rendered_step_1 = _section_between(rendered, "### Step_1", "### Step_2")
    anchor_step_1 = _section_between(anchor, "### Step_1", "### Step_2")

    assert _section_headings(rendered_step_1) == _section_headings(anchor_step_1)
    assert "materialize: support_rows(Col_1,Col_2)" in rendered_step_1
    assert rendered_step_1.index("#### Col_2 evidence") < rendered_step_1.index(
        "materialize: support_rows(Col_1,Col_2)"
    )


@pytest.mark.parametrize("fixture_id", ("567e3da4", "d6f4e854", "ffce9e31"))
def test_phase_06_direct_root_compositions_prune_domain_subheadings(
    fixture_id: str,
) -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture(fixture_id))
    anchor = _manual_symbolic_anchor_text(fixture_id)
    rendered_step_2 = _section_between(rendered, "### Step_2", "## Found formula")
    anchor_step_2 = _section_between(anchor, "### Step_2", "## Found formula")

    assert _section_headings(rendered_step_2) == _section_headings(anchor_step_2)
    assert "validate: root(" in rendered_step_2
    assert rendered_step_2.index("validate: root(") < rendered.index("## Found formula")


@pytest.mark.parametrize("fixture_id", ("e98106b7", "ffa4e736"))
def test_phase_06_root_ternary_compositions_include_col_4_evidence_section(
    fixture_id: str,
) -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture(fixture_id))
    anchor = _manual_symbolic_anchor_text(fixture_id)
    rendered_step_2 = _section_between(rendered, "### Step_2", "## Found formula")
    anchor_step_2 = _section_between(anchor, "### Step_2", "## Found formula")

    assert _section_headings(rendered_step_2) == _section_headings(anchor_step_2)
    assert "#### Col_4 evidence" in rendered_step_2
    assert rendered_step_2.index("#### Col_4 evidence") < rendered_step_2.index(
        "materialize: support_rows(Col_4)"
    )


def test_derived_step_with_three_materializations_uses_combined_grouped_table() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("e98106b7"))
    step_1 = rendered[rendered.index("### Step_1") : rendered.index("### Step_2")]

    assert "#### Step_1 materialization" in step_1
    assert "materialize: support_rows(Col_1,Col_2,Col_3)" in step_1
    assert (
        "| row | Col_1 = `ROTL_5(IN)` full value | Col_2 = `ROTL_2(IN)` full value | Col_3 = `NOT_SHL_2(IN)` full value |"
        in step_1
    )
    assert "| row | Col_1 = `ROTL_5(IN)` full value |\n" not in step_1
    assert "| row | Col_2 = `ROTL_2(IN)` full value |\n" not in step_1
    assert "| row | Col_3 = `NOT_SHL_2(IN)` full value |\n" not in step_1


@pytest.mark.parametrize("fixture_id", ("0311b798", "034fb629"))
def test_root_composition_does_not_emit_extra_column_evidence_section(
    fixture_id: str,
) -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture(fixture_id))
    step_2 = rendered[rendered.index("### Step_2") : rendered.index("## Found formula")]

    assert "#### Col_4 evidence" not in step_2
    assert "validate: root(Col_4,OUT)=all_match" in step_2


@pytest.mark.parametrize("fixture_id", MANUAL_PARITY_PARAMS)
def test_manual_anchor_symbolic_semantic_parity(
    fixture_id: str,
) -> None:
    anchor = _manual_symbolic_anchor_text(fixture_id)
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture(fixture_id))

    _assert_symbolic_manual_parity(rendered, anchor, fixture_id)


@pytest.mark.parametrize("fixture_id", MANUAL_ANCHOR_IDS)
def test_phase_15_generated_anchor_cot_has_no_extra_symbolic_prose(
    fixture_id: str,
) -> None:
    anchor = _manual_symbolic_anchor_text(fixture_id)
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture(fixture_id))

    _assert_strict_symbolic_structural_parity(rendered, anchor, fixture_id)


def test_phase_18_generated_anchor_cots_use_layered_caveat_taxonomy() -> None:
    rendered_anchors = "\n".join(
        render_deterministic_fallback(_rewrite_input_for_fixture(fixture_id))
        for fixture_id in MANUAL_ANCHOR_IDS
    )

    for legacy_flag in LEGACY_PUBLIC_CAVEAT_FLAGS:
        assert re.search(rf"(?<![A-Za-z0-9_]){re.escape(legacy_flag)}(?![A-Za-z0-9_])", rendered_anchors) is None
    for layered_flag in LAYERED_PUBLIC_CAVEAT_FLAGS:
        assert layered_flag in rendered_anchors
    assert "missing_force_zero_domain" in rendered_anchors
    assert "caveat_flags: [none]" in rendered_anchors


def test_phase_18_generated_anchor_caveat_flags_do_not_trip_debug_terms() -> None:
    rendered_anchors = "\n".join(
        render_deterministic_fallback(_rewrite_input_for_fixture(fixture_id))
        for fixture_id in MANUAL_ANCHOR_IDS
    )

    for forbidden in FORBIDDEN_OLD_REPORT_TERMS:
        assert forbidden.lower() not in rendered_anchors.lower()


@pytest.mark.parametrize("fixture_id", MANUAL_ANCHOR_IDS)
def test_phase_18_step_1_never_claims_later_resolution(fixture_id: str) -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture(fixture_id))
    step_1 = _section_between(rendered, "### Step_1", "### Step_2") if "### Step_2" in rendered else _section_between(rendered, "### Step_1", "## Found formula")

    assert "root_validation_resolves_prior_caveats" not in step_1
    assert "composition_resolves_operand_caveats" not in step_1


def test_phase_18_root_validation_uses_layered_resolution_flag() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("fa3cd146"))
    root_step = _section_between(rendered, "### Step_4", "## Found formula")

    assert "caveat_flags: [root_validation_resolves_prior_caveats]" in root_step
    assert "root_validation_resolves_operand_caveats" not in root_step
    assert "validate: root(Col_9,OUT)=all_match" in root_step


def test_phase_18_symbolic_language_documents_active_layered_flags_only() -> None:
    language = (MANUAL_ANCHOR_DIR / "SYMBOLIC_COT_LANGUAGE.md").read_text()
    caveat_section = _section_between(language, "## Caveat Flags", "## Materialization And Validation")

    for layered_flag in LAYERED_PUBLIC_CAVEAT_FLAGS:
        assert f"[{layered_flag}]" in caveat_section
    for legacy_flag in LEGACY_PUBLIC_CAVEAT_FLAGS:
        assert f"[{legacy_flag}]" not in caveat_section
    for banned_label in (
        "resolution_path_",
        "weak_shift_",
        "candidate_selected_by_search_heuristic",
        "composition_masked_candidate",
        "operand_error_absorbed_by_root",
    ):
        assert banned_label in language


@pytest.mark.parametrize("extra_line", ("Trace: extra", "Status: extra", "Rule: extra"))
def test_phase_15_strict_comparator_rejects_extra_non_anchor_lines(
    extra_line: str,
) -> None:
    anchor = _manual_symbolic_anchor_text("f5d096da")

    with pytest.raises(AssertionError, match="normalized_content_lines"):
        _assert_strict_symbolic_structural_parity(
            anchor.replace("## Found formula", f"{extra_line}\n\n## Found formula"),
            anchor,
            "f5d096da",
        )


@pytest.mark.parametrize("fixture_id", MANUAL_ANCHOR_IDS)
def test_generated_cot_strictly_matches_symbolic_manual_anchor_structure(
    fixture_id: str,
) -> None:
    anchor = _manual_symbolic_anchor_text(fixture_id)
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture(fixture_id))

    _assert_strict_symbolic_structural_parity(rendered, anchor, fixture_id)


def test_manual_anchor_parity_567e3da4_exposes_top_bit_and_fill_discrepancy() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("567e3da4"))

    assert "5/9" in rendered
    assert "29/63" in rendered
    assert (
        "fixed_fill_masked_by_composition" in rendered
        or "composition-masked fixed-fill" in rendered
    )


def test_manual_anchor_caveats_render_weak_fill_and_polarity_specific_terms() -> None:
    rendered_567e3da4 = render_deterministic_fallback(
        _rewrite_input_for_fixture("567e3da4")
    )
    rendered_01e395d0 = render_deterministic_fallback(
        _rewrite_input_for_fixture("01e395d0")
    )

    assert "support_partial" in rendered_567e3da4
    assert "fixed_fill_masked_by_composition" in rendered_567e3da4
    assert "requires_later_output_validation" in rendered_567e3da4
    assert "5/9" in rendered_567e3da4
    assert "29/63" in rendered_567e3da4

    assert "support_alignment_only" in rendered_01e395d0
    assert "support_polarity_unestablished" in rendered_01e395d0
    assert "materialize:" in rendered_01e395d0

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

    assert "extent_selected_positions_only" in step_2_to_3
    assert "target_intermediate_not_output" in step_2_to_3
    assert "missing_force_zero_domain" in step_2_to_3
    assert "root_validation_resolves_prior_caveats" in root_step
    assert "validate: root(Col_9,OUT)=all_match" in root_step


def test_manual_anchor_parity_e98106b7_marks_derived_column_not_out_evidence() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("e98106b7"))
    step_1 = rendered[rendered.index("### Step_1") : rendered.index("### Step_2")]

    assert "target_derived_column_check" in step_1
    assert "OUT bits" not in step_1
    assert "Col_1 = `ROTL_5(IN)` bits" in step_1


def test_manual_anchor_parity_fa3cd146_keeps_selected_slice_and_root_distinct() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("fa3cd146"))
    step_2_to_3 = rendered[rendered.index("### Step_2") : rendered.index("### Step_4")]
    step_4_to_formula = rendered[
        rendered.index("### Step_4") : rendered.index("## Found formula")
    ]

    assert "extent_selected_positions_only" in step_2_to_3
    assert "target_intermediate_not_output" in step_2_to_3
    assert "b7..b0" in step_4_to_formula
    assert "validate: root(Col_9,OUT)=all_match" in step_4_to_formula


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
            rendered.replace("fixed_fill_masked_by_composition", "visible_support"),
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
        "decision: `ROTL_5(IN)`",
        "validate: root(Col_1,OUT)=all_match",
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
        "decision: `ROTL_6(IN)`",
        "| Row_10 | b1..b0,b7..b2 | b7..b6,b5..b0 | 01 / 011110 | 01 / 011110 | match |",
        "validate: root(Col_1,OUT)=all_match",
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
        "evidence: fixed_fill(operation=SHR_7(IN),fill_region=bit_7..bit_1,fill_value=0,matches=8/8)",
        "| Row_1 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |",
        "| Row_1 | b7 | b0 | 1 | 0 | mismatch |",
        "decision: `SHR_7(IN)`",
        "evidence: inverted_movement(source=IN,source_bits=bit_0,target=OUT,target_bits=bit_0,matches=6/8)",
        "| row | checked bit positions | IN bits | NOT IN bits | OUT bits | status |",
        "| Row_2 | b0 | 0 | 1 | 0 | mismatch |",
        "decision: `NOT(IN)`",
    ):
        assert required in rendered
    assert rendered.index("evidence: fixed_fill(operation=SHR_7(IN)") < rendered.index("decision: `SHR_7(IN)`")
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
        "evidence: domain(operation=AND,control=Col_1,condition=0,result=forced_to_0,target=OUT,matches=8/8)",
        "| row | checked bit positions | Col_1 = `SHR_7(IN)` bits | Col_2 = `NOT(IN)` bits | forced OUT bits | OUT bits | status |",
        "| Row_2 | b7..b0 | 00000000 | 10111101 | 00000000 | 00000000 | match |",
        "evidence: domain(operation=AND,control=Col_1,condition=1,result=follows,source=Col_2,target=OUT,matches=5/5)",
        "| row | checked bit positions | Col_1 = `SHR_7(IN)` bits | Col_2 = `NOT(IN)` bits | expected OUT bits | OUT bits | status |",
        "| Row_7 | b0 | 1 | 1 | 1 | 1 | match |",
        "decision: `AND(Col_1,Col_2)`",
        "| row | Col_3 = `AND(Col_1,Col_2)` full value | OUT full value | status |",
        "validate: root(Col_3,OUT)=all_match",
    ):
        assert required in rendered
    assert rendered.index("evidence: domain(operation=AND") < rendered.index(
        "decision: `AND(Col_1,Col_2)`"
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
        "evidence: domain(operation=XOR,control=Col_3,condition=0,result=follows,source=Col_2,target=OUT,matches=3/3)",
        "| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | expected OUT bits | OUT bits | status |",
        "| Row_7 | b7 | 0 | 1 | 1 | 1 | match |",
        "evidence: domain(operation=XOR,control=Col_3,condition=1,result=inverts,source=Col_2,target=OUT,matches=8/8)",
        "| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | NOT Col_2 bits | OUT bits | status |",
        "| Row_2 | b7..b0 | 11111111 | 01100001 | 10011110 | 10011110 | match |",
        "decision: `XOR(Col_2,Col_3)`",
        "| row | Col_4 = `XOR(Col_2,Col_3)` full value |",
        "evidence: domain(operation=OR,control=Col_4,condition=0,result=follows,source=Col_1,target=OUT,matches=8/8)",
        "evidence: domain(operation=OR,control=Col_4,condition=1,result=forced_to_1,target=OUT,matches=8/8)",
        "| row | Col_5 = `OR(Col_1,Col_4)` full value | OUT full value | status |",
        "validate: root(Col_5,OUT)=all_match",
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
        "evidence: majority_domain(operation=MAJ,sources=Col_1,Col_2,Col_3,target=OUT,matches=7/7)",
        "| row | checked bit positions | Col_1 = `SHL_3(IN)` bits | Col_2 = `SHR_4(IN)` bits | Col_3 = `ROTL_5(IN)` bits | MAJ OUT bits | OUT bits | status |",
        "| Row_4 | b7..b0 | 01111000 | 00000000 | 11100001 | 01100000 | 01100000 | match |",
        "decision: `MAJ(Col_1,Col_2,Col_3)`",
        "| row | Col_4 = `MAJ(Col_1,Col_2,Col_3)` full value | OUT full value | status |",
        "validate: root(Col_4,OUT)=all_match",
    ):
        assert required in rendered
    assert rendered.index("MAJ OUT bits") < rendered.index(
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
        "evidence: selector_domain(operation=CHOICE,selector=Col_1,selector_one_source=Col_2,selector_zero_source=Col_3,target=OUT,matches=9/9)",
        "| row | checked bit positions | Col_1 = `ROTL_2(IN)` selector bits | Col_2 = `ROTL_5(IN)` true operand bits | Col_3 = `SHR_3(IN)` false operand bits | selected operand bits | OUT bits | status |",
        "| Row_4 | b7..b0 | 01110001 | 10001011 | 00001011 | 00001011 | 00001011 | match |",
        "decision: `CHOICE(Col_1,Col_2,Col_3)`",
        "| row | Col_4 = `CHOICE(Col_1,Col_2,Col_3)` full value | OUT full value | status |",
        "validate: root(Col_4,OUT)=all_match",
    ):
        assert required in rendered
    assert rendered.index("selected operand bits") < rendered.index(
        "Col_4 = `CHOICE(Col_1,Col_2,Col_3)`"
    )
    assert rendered.index("selector bits") < rendered.index("true operand bits")
    assert rendered.index("true operand bits") < rendered.index("false operand bits")
    assert "## Composition observations" not in rendered


@pytest.mark.parametrize(
    ("fixture_id", "expected_lines"),
    (
        (
            "0311b798",
            (
                "evidence: movement(source=IN,source_bits=bit_2,target=OUT,target_bits=bit_5,matches=7/7)",
                "read_rule: source_bits_to_target_bits(offset=+3,wraparound=false,inverted=false)",
                "infer: movement(offset=+3,wraparound=false,support=7/7)",
                "evidence: movement(source=IN,source_bits=bit_7,target=OUT,target_bits=bit_3,matches=7/7)",
                "read_rule: source_bits_to_target_bits(offset=-4,wraparound=false,inverted=false)",
                "infer: movement(offset=-4,wraparound=false,support=7/7)",
                "evidence: movement(source=IN,source_bits=bit_0,target=OUT,target_bits=bit_5,matches=6/7)",
                "read_rule: source_bits_to_target_bits(offset=+5,wraparound=true,inverted=false)",
                "infer: movement(offset=+5,wraparound=true,support=6/7)",
            ),
        ),
        (
            "034fb629",
            (
                "evidence: movement(source=IN,source_bits=bit_4,target=OUT,target_bits=bit_6,matches=8/9)",
                "read_rule: source_bits_to_target_bits(offset=+2,wraparound=true,inverted=false)",
                "infer: movement(offset=+2,wraparound=true,support=8/9)",
                "evidence: movement(source=IN,source_bits=bit_1,target=OUT,target_bits=bit_6,matches=9/9)",
                "read_rule: source_bits_to_target_bits(offset=+5,wraparound=true,inverted=false)",
                "infer: movement(offset=+5,wraparound=true,support=9/9)",
                "evidence: movement(source=IN,source_bits=bit_7,target=OUT,target_bits=bit_4,matches=9/9)",
                "read_rule: source_bits_to_target_bits(offset=-3,wraparound=false,inverted=false)",
                "infer: movement(offset=-3,wraparound=false,support=9/9)",
            ),
        ),
    ),
)
def test_phase_11_direct_ternary_selected_unary_evidence_matches_anchor(
    fixture_id: str, expected_lines: tuple[str, ...]
) -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture(fixture_id))
    anchor = _manual_symbolic_anchor_text(fixture_id)
    step_1 = _section_between(rendered, "### Step_1", "### Step_2")

    cursor = -1
    for expected in expected_lines:
        index = step_1.find(expected, cursor + 1)
        assert index != -1, expected
        cursor = index
    assert "#### Step_1 materialization" not in step_1
    _assert_strict_symbolic_structural_parity(rendered, anchor, fixture_id)


def test_phase_12_ffa4e736_selects_weak_direct_ternary_unary_movement() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("ffa4e736"))
    step_1 = _section_between(rendered, "### Step_1", "### Step_2")

    expected_order = (
        "evidence: movement(source=IN,source_bits=bit_4,target=OUT,target_bits=bit_7,matches=7/10)",
        "infer: movement(offset=+3,wraparound=false,support=7/10)",
        "caveat_flags: [support_row_mismatch,extent_visible_positions_only,requires_later_output_validation,depends_on_later_composition]",
        "evidence: movement(source=IN,source_bits=bit_7,target=OUT,target_bits=bit_5,matches=8/10)",
        "infer: movement(offset=+6,wraparound=true,support=8/10)",
        "caveat_flags: [support_row_mismatch,extent_visible_positions_only,requires_later_output_validation,depends_on_later_composition]",
        "evidence: inverted_movement(source=IN,source_bits=bit_1,target=OUT,target_bits=bit_7,matches=6/10)",
        "read_rule: source_bits_to_target_bits(offset=+6,wraparound=false,inverted=true)",
    )
    cursor = -1
    for expected in expected_order:
        index = step_1.find(expected, cursor + 1)
        assert index != -1, expected
        cursor = index


def test_phase_12_ffa4e736_selects_composition_masked_not_shift_fill() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("ffa4e736"))
    anchor = _manual_symbolic_anchor_text("ffa4e736")
    col_3 = _section_between(rendered, "#### Col_3 evidence", "### Step_2")

    expected_order = (
        "| Row_1 | b1 | b7 | 1 | 0 | 0 | match |",
        "| Row_10 | b1 | b7 | 1 | 0 | 1 | mismatch |",
        "| Row_1 | NOT_SHL_6 low fill | b2..b0 | 111 | 111 | match |",
        "evidence: fixed_fill(operation=NOT_SHL_6(IN),fill_region=bit_5..bit_0,fill_value=1,matches=10/10)",
        "read_rule: fixed_region_to_checked_positions(fill_region=bit_5..bit_0,checked_positions=bit_2..bit_0,fill_value=1)",
        "infer: inverted_movement(offset=+6,wraparound=false,support=6/10); fixed_fill(fill_region=bit_5..bit_0,fill_value=1,support=10/10)",
        "caveat_flags: [support_row_mismatch,extent_visible_positions_only,fixed_fill_masked_by_composition,requires_later_output_validation,depends_on_later_composition]",
    )
    cursor = -1
    for expected in expected_order:
        index = col_3.find(expected, cursor + 1)
        assert index != -1, expected
        cursor = index
    _assert_strict_symbolic_structural_parity(rendered, anchor, "ffa4e736")


def test_phase_16_567e3da4_selects_stronger_visible_unary_slices() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("567e3da4"))
    col_1 = _section_between(rendered, "#### Col_1 evidence", "#### Col_2 evidence")
    col_2 = _section_between(rendered, "#### Col_2 evidence", "#### Step_1 materialization")

    assert (
        "evidence: movement(source=IN,source_bits=(bit_3..bit_0,bit_7..bit_4),target=OUT,target_bits=bit_7..bit_0,matches=70/72)"
        in col_1
    )
    assert (
        "caveat_flags: [support_row_mismatch,extent_visible_positions_only,depends_on_later_composition]" in col_1
    )
    assert "support_partial" not in col_1
    assert "support_row_mismatch" in col_1

    assert "| Row_1 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 0010011 | partial |" in col_2
    assert (
        "evidence: fixed_fill(operation=NOT_SHL_7(IN),fill_region=bit_6..bit_0,fill_value=1,matches=29/63)"
        in col_2
    )
    assert (
        "caveat_flags: [support_partial,support_row_mismatch,fixed_fill_masked_by_composition,requires_later_output_validation,depends_on_later_composition]"
        in col_2
    )


def test_phase_16_ffa4e736_selects_stronger_weak_movement_slices() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("ffa4e736"))
    col_1 = _section_between(rendered, "#### Col_1 evidence", "#### Col_2 evidence")
    col_2 = _section_between(rendered, "#### Col_2 evidence", "#### Col_3 evidence")
    col_3 = _section_between(rendered, "#### Col_3 evidence", "### Step_2")

    assert (
        "evidence: movement(source=IN,source_bits=bit_4,target=OUT,target_bits=bit_7,matches=7/10)"
        in col_1
    )
    assert (
        "caveat_flags: [support_row_mismatch,extent_visible_positions_only,requires_later_output_validation,depends_on_later_composition]"
        in col_1
    )
    assert (
        "evidence: movement(source=IN,source_bits=bit_7,target=OUT,target_bits=bit_5,matches=8/10)"
        in col_2
    )
    assert (
        "caveat_flags: [support_row_mismatch,extent_visible_positions_only,requires_later_output_validation,depends_on_later_composition]"
        in col_2
    )
    assert (
        "evidence: inverted_movement(source=IN,source_bits=bit_1,target=OUT,target_bits=bit_7,matches=6/10)"
        in col_3
    )
    assert "support_weak" not in col_3


def test_phase_16_ffce9e31_selects_complete_visible_movement_slices() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("ffce9e31"))
    col_1 = _section_between(rendered, "#### Col_1 evidence", "#### Col_2 evidence")
    col_2 = _section_between(rendered, "#### Col_2 evidence", "#### Step_1 materialization")

    assert (
        "evidence: movement(source=IN,source_bits=bit_1..bit_0,target=OUT,target_bits=bit_7..bit_6,matches=15/16)"
        in col_1
    )
    assert (
        "caveat_flags: [support_row_mismatch,extent_visible_positions_only,depends_on_later_composition,requires_later_output_validation]"
        in col_1
    )
    assert "support_partial" not in col_1
    assert "support_row_mismatch" in col_1

    assert (
        "evidence: movement(source=IN,source_bits=[bit_5..bit_0,bit_7..bit_6],target=OUT,target_bits=[bit_7..bit_2,bit_1..bit_0],matches=59/64)"
        in col_2
    )
    assert (
            "caveat_flags: [support_row_mismatch,extent_visible_positions_only,depends_on_later_composition,requires_later_output_validation]"
        in col_2
    )
    assert "support_partial" not in col_2
    assert "support_row_mismatch" in col_2


def test_phase_17_ffce9e31_prefers_broad_strong_shl6_over_tiny_perfect_slice() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("ffce9e31"))
    col_1 = _section_between(rendered, "#### Col_1 evidence", "#### Col_2 evidence")

    assert (
        "evidence: movement(source=IN,source_bits=bit_1..bit_0,target=OUT,target_bits=bit_7..bit_6,matches=15/16)"
        in col_1
    )
    assert "evidence: movement(source=IN,source_bits=bit_0,target=OUT,target_bits=bit_6,matches=8/8)" not in col_1
    assert "| Row_1 | b1..b0 | b7..b6 | 01 | 11 | partial |" in col_1
    assert (
        "caveat_flags: [support_row_mismatch,extent_visible_positions_only,depends_on_later_composition,requires_later_output_validation]"
        in col_1
    )


def test_phase_17_ffce9e31_prefers_full_strong_rotl2_geometry() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("ffce9e31"))
    col_2 = _section_between(rendered, "#### Col_2 evidence", "#### Step_1 materialization")

    assert (
        "evidence: movement(source=IN,source_bits=[bit_5..bit_0,bit_7..bit_6],target=OUT,target_bits=[bit_7..bit_2,bit_1..bit_0],matches=59/64)"
        in col_2
    )
    assert "| Row_2 | b5..b0,b7..b6 | b7..b2,b1..b0 | 001001 / 11 | 011001 / 11 | strong |" in col_2
    assert (
        "caveat_flags: [support_row_mismatch,extent_visible_positions_only,depends_on_later_composition,requires_later_output_validation]"
        in col_2
    )


def test_phase_17_567e3da4_prefers_full_strong_rotl4_geometry() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("567e3da4"))
    col_1 = _section_between(rendered, "#### Col_1 evidence", "#### Col_2 evidence")

    assert (
        "evidence: movement(source=IN,source_bits=(bit_3..bit_0,bit_7..bit_4),target=OUT,target_bits=bit_7..bit_0,matches=70/72)"
        in col_1
    )
    assert "| Row_2 | b3..b0,b7..b4 | b7..b0 | 1001 / 0000 | 0001 / 0000 | strong |" in col_1
    assert (
        "caveat_flags: [support_row_mismatch,extent_visible_positions_only,depends_on_later_composition]"
        in col_1
    )


def test_phase_17_aggregate_support_caveats_are_bit_cell_thresholded() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("ffa4e736"))
    col_1 = _section_between(rendered, "#### Col_1 evidence", "#### Col_2 evidence")
    col_3 = _section_between(rendered, "#### Col_3 evidence", "### Step_2")

    assert "evidence: movement(source=IN,source_bits=bit_4,target=OUT,target_bits=bit_7,matches=7/10)" in col_1
    assert "caveat_flags: [support_row_mismatch,extent_visible_positions_only,requires_later_output_validation,depends_on_later_composition]" in col_1
    assert "support_weak" not in col_1
    assert "support_partial" not in col_1

    assert "infer: inverted_movement(offset=+6,wraparound=false,support=6/10); fixed_fill(fill_region=bit_5..bit_0,fill_value=1,support=10/10)" in col_3
    assert "caveat_flags: [support_row_mismatch,extent_visible_positions_only,fixed_fill_masked_by_composition,requires_later_output_validation,depends_on_later_composition]" in col_3
    assert "support_weak" not in col_3


def test_phase_13_01e395d0_step_1_selected_unary_evidence_shape() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("01e395d0"))
    step_1 = _section_between(rendered, "### Step_1", "### Step_2")

    expected_order = (
        "| Row_1 | b5 | b1 | 1 | 1 | match |",
        "evidence: movement(source=IN,source_bits=bit_5,target=OUT,target_bits=bit_1,matches=7/8)",
        "caveat_flags: [support_partial,support_row_mismatch,extent_visible_positions_only,depends_on_later_composition]",
        "| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |",
        "| Row_1 | b3..b1 | b6..b4 | 110 | 001 | 001 | match |",
        "evidence: inverted_movement(source=IN,source_bits=bit_3..bit_1,target=OUT,target_bits=bit_6..bit_4,matches=8/8)",
        "caveat_flags: [support_alignment_only,support_polarity_unestablished,depends_on_later_composition]",
        "| Row_1 | b0 | b7 | 0 | 1 | 0 | mismatch |",
        "| Row_1 | b6..b0 | b4..b3,b1..b0 | 11 / 11 | 11 / 11 | match |",
        "evidence: fixed_fill(operation=NOT_SHL_7(IN),fill_region=bit_6..bit_0,fill_value=1,matches=8/8)",
        "infer: inverted_movement(offset=+7,wraparound=false,support=5/8); fixed_fill(fill_region=bit_6..bit_0,fill_value=1,support=8/8)",
    )
    cursor = -1
    for expected in expected_order:
        index = step_1.find(expected, cursor + 1)
        assert index != -1, expected
        cursor = index
    assert "#### Step_1 materialization" not in step_1


def test_phase_13_01e395d0_composition_sections_match_anchor_shape() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("01e395d0"))
    anchor = _manual_symbolic_anchor_text("01e395d0")
    step_2 = _section_between(rendered, "### Step_2", "### Step_3")
    step_3 = _section_between(rendered, "### Step_3", "## Found formula")

    for forbidden in (
        "#### Col_4 evidence",
        "#### Follow domain",
        "#### Invert domain",
        "#### Col_5 evidence",
        "#### Force-one domain",
    ):
        assert forbidden not in step_2
        assert forbidden not in step_3
    for expected in (
        "evidence: domain(operation=XOR,control=Col_3,condition=0,result=follows,source=Col_2,target=OUT,matches=3/3)",
        "evidence: domain(operation=XOR,control=Col_3,condition=1,result=inverts,source=Col_2,target=OUT,matches=8/8)",
        "materialize: support_rows(Col_4)",
        "evidence: domain(operation=OR,control=Col_4,condition=0,result=follows,source=Col_1,target=OUT,matches=8/8)",
        "evidence: domain(operation=OR,control=Col_4,condition=1,result=forced_to_1,target=OUT,matches=8/8)",
        "caveat_flags: [root_validation_resolves_prior_caveats]",
        "validate: root(Col_5,OUT)=all_match",
    ):
        assert expected in rendered
    _assert_strict_symbolic_structural_parity(rendered, anchor, "01e395d0")


def test_phase_14_fa3cd146_step_1_selected_unary_evidence_shape() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("fa3cd146"))
    step_1 = _section_between(rendered, "### Step_1", "### Step_2")

    expected_order = (
        "evidence: inverted_movement(source=IN,source_bits=bit_6,target=OUT,target_bits=bit_2,matches=6/8)",
        "read_rule: source_bits_to_target_bits(offset=-4,wraparound=true,inverted=true)",
        "caveat_flags: [support_partial,support_row_mismatch,extent_visible_positions_only,depends_on_later_composition]",
        "evidence: movement(source=IN,source_bits=bit_7,target=OUT,target_bits=bit_0,matches=6/8)",
        "evidence: fixed_fill(operation=NOT_SHR_3(IN),fill_region=bit_7..bit_5,fill_value=1,matches=5/8)",
        "evidence: inverted_movement(source=IN,source_bits=bit_3,target=OUT,target_bits=bit_0,matches=4/8)",
        "infer: fixed_fill(fill_region=bit_7..bit_5,fill_value=1,support=5/8); inverted_movement(offset=-3,wraparound=false,support=4/8)",
        "evidence: movement(source=IN,source_bits=bit_4,target=OUT,target_bits=bit_5,matches=5/8)",
        "evidence: fixed_fill(operation=SHL_1(IN),fill_region=bit_0,fill_value=0,matches=2/8)",
        "evidence: fixed_fill(operation=SHR_3(IN),fill_region=bit_7..bit_5,fill_value=0,matches=7/8)",
        "evidence: movement(source=IN,source_bits=bit_6,target=OUT,target_bits=bit_3,matches=6/8)",
    )
    cursor = -1
    for expected in expected_order:
        index = step_1.find(expected, cursor + 1)
        assert index != -1, expected
        cursor = index
    assert "#### Step_1 materialization" not in step_1


def test_phase_14_fa3cd146_nested_composition_sections_match_anchor_shape() -> None:
    rendered = render_deterministic_fallback(_rewrite_input_for_fixture("fa3cd146"))
    anchor = _manual_symbolic_anchor_text("fa3cd146")
    step_2 = _section_between(rendered, "### Step_2", "### Step_3")
    step_3 = _section_between(rendered, "### Step_3", "### Step_4")
    step_4 = _section_between(rendered, "### Step_4", "## Found formula")

    for expected in (
        "| row | checked bit positions | Col_2 = `ROTL_1(IN)` bits | Col_3 = `NOT_SHR_3(IN)` bits | expected OUT bits | OUT bits | status |",
        "evidence: domain(operation=OR,control=Col_3,condition=0,result=follows,source=Col_2,target=OUT,matches=3/3)",
        "| row | checked bit positions | Col_4 = `SHL_1(IN)` bits | Col_5 = `SHR_3(IN)` bits | NOT Col_4 bits | OUT bits | status |",
        "materialize: support_rows(Col_6,Col_7)",
    ):
        assert expected in step_2
    assert "| row | Col_6 = `OR(Col_2,Col_3)` full value |\n" not in step_2
    assert "#### Force-zero domain" not in step_3
    assert "check: AND_force_zero" not in step_3
    assert "infer: domains(operation=AND,force_zero_domain=false,follow_domain=true)" in step_3
    assert "missing_force_zero_domain" in step_3
    assert "check: XOR_full_width_root_validation" in step_4
    assert "validate: root(Col_9,OUT)=all_match" in step_4
    _assert_strict_symbolic_structural_parity(rendered, anchor, "fa3cd146")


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
        if not line.startswith("evidence:") and not line.startswith("materialize:")
    )

    errors = validate_rendered_rewrite(rendered_without_bundle_summary, rewrite_input)

    assert any("omitted required" in error for error in errors)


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
        "#### Col_8 evidence",
        "evidence: domain(operation=XOR",
        "decision: `XOR(Col_6,Col_7)`",
        "validate: root(Col_8,OUT)=all_match",
    ]

    cursor = -1
    for text in expected_order:
        index = step_4_render.find(text, cursor + 1)
        assert index != -1, text
        cursor = index
    assert rendered.index("validate: root(Col_8,OUT)=all_match") < rendered.index(
        "## Found formula"
    )
    assert rendered.index("## Formula replay") < rendered.index("## Boxed answer")
    assert "OUT_not_operation_source" in step_4_render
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


def _assert_strict_symbolic_structural_parity(
    rendered: str, anchor: str, fixture_id: str = "<unknown>"
) -> None:
    rendered_record = _symbolic_structural_record(rendered)
    anchor_record = _symbolic_structural_record(anchor)
    mismatches = _symbolic_structural_mismatches(rendered_record, anchor_record)

    assert not mismatches, _strict_parity_error(fixture_id, mismatches)


def _symbolic_structural_record(markdown: str) -> SymbolicStructuralRecord:
    normalized_lines = [_normalize_symbolic_line(line) for line in markdown.splitlines()]
    table_blocks = _symbolic_table_blocks(normalized_lines)
    replay_section = _safe_section_between(markdown, "## Formula replay", "## Boxed answer")

    return SymbolicStructuralRecord(
        normalized_content_lines=tuple(line for line in normalized_lines if line),
        section_skeleton=tuple(
            line for line in normalized_lines if SYMBOLIC_SECTION_RE.fullmatch(line)
        ),
        table_headers=tuple(block[0] for block in table_blocks),
        table_rows=tuple(row for block in table_blocks for row in block[1:]),
        proof_keys=tuple(
            _proof_key(line) for line in normalized_lines if _proof_key(line) is not None
        ),
        proof_lines=tuple(
            line for line in normalized_lines if _proof_key(line) is not None
        ),
        formula_lines=tuple(_symbolic_formula_lines(markdown)),
        formula_replay_rows=tuple(
            row for block in _symbolic_table_blocks(
                [_normalize_symbolic_line(line) for line in replay_section.splitlines()]
            )
            for row in block
        ),
        boxed_answer=_boxed_answer(markdown),
    )


def _symbolic_structural_mismatches(
    rendered: SymbolicStructuralRecord, anchor: SymbolicStructuralRecord
) -> list[str]:
    mismatches: list[str] = []
    comparisons = (
        ("normalized_content_lines", rendered.normalized_content_lines, anchor.normalized_content_lines),
        ("section_skeleton", rendered.section_skeleton, anchor.section_skeleton),
        ("table_headers", rendered.table_headers, anchor.table_headers),
        ("table_rows", rendered.table_rows, anchor.table_rows),
        ("proof_keys", rendered.proof_keys, anchor.proof_keys),
        ("proof_lines", rendered.proof_lines, anchor.proof_lines),
        ("formula_lines", rendered.formula_lines, anchor.formula_lines),
        ("formula_replay_rows", rendered.formula_replay_rows, anchor.formula_replay_rows),
        ("boxed_answer", rendered.boxed_answer, anchor.boxed_answer),
    )
    for discrepancy_class, rendered_value, anchor_value in comparisons:
        if rendered_value != anchor_value:
            mismatches.append(
                _structural_difference(discrepancy_class, rendered_value, anchor_value)
            )
    return mismatches


def _strict_parity_error(fixture_id: str, mismatches: list[str]) -> str:
    return "\n".join(
        [
            f"{fixture_id}: strict_symbolic_structural_parity failed",
            *mismatches,
        ]
    )


def _structural_difference(
    discrepancy_class: str, rendered_value: object, anchor_value: object
) -> str:
    if isinstance(rendered_value, tuple) and isinstance(anchor_value, tuple):
        return _sequence_difference(discrepancy_class, rendered_value, anchor_value)
    return (
        f"{discrepancy_class}: rendered={rendered_value!r}; "
        f"anchor={anchor_value!r}"
    )


def _sequence_difference(
    discrepancy_class: str, rendered: tuple[object, ...], anchor: tuple[object, ...]
) -> str:
    first_difference = next(
        (
            index
            for index, (rendered_item, anchor_item) in enumerate(zip(rendered, anchor))
            if rendered_item != anchor_item
        ),
        None,
    )
    if first_difference is None and len(rendered) != len(anchor):
        first_difference = min(len(rendered), len(anchor))
    if first_difference is None:
        first_difference = 0

    rendered_item = rendered[first_difference] if first_difference < len(rendered) else "<missing>"
    anchor_item = anchor[first_difference] if first_difference < len(anchor) else "<missing>"
    rendered_counter = {item: rendered.count(item) for item in rendered}
    anchor_counter = {item: anchor.count(item) for item in anchor}
    missing = [item for item in anchor_counter if rendered_counter.get(item, 0) < anchor_counter[item]]
    extra = [item for item in rendered_counter if anchor_counter.get(item, 0) < rendered_counter[item]]
    return (
        f"{discrepancy_class}: first_diff_index={first_difference}; "
        f"rendered_len={len(rendered)}; anchor_len={len(anchor)}; "
        f"rendered_item={rendered_item!r}; anchor_item={anchor_item!r}; "
        f"missing={missing[:5]!r}; extra={extra[:5]!r}"
    )


def _symbolic_formula_lines(markdown: str) -> list[str]:
    formula_section = _safe_section_between(markdown, "## Found formula", "## Formula replay")
    return [
        _normalize_symbolic_line(line)
        for line in formula_section.splitlines()
        if _normalize_symbolic_line(line).startswith(("Col_", "Full formula:", "`"))
    ]


def _symbolic_table_blocks(lines: list[str]) -> list[tuple[tuple[str, ...], ...]]:
    blocks: list[tuple[tuple[str, ...], ...]] = []
    current: list[tuple[str, ...]] = []
    for line in [*lines, ""]:
        if line.startswith("|"):
            row = _symbolic_table_row(line)
            if not _is_markdown_table_separator(row):
                current.append(row)
            continue
        if current:
            blocks.append(tuple(current))
            current = []
    return blocks


def _symbolic_table_row(line: str) -> tuple[str, ...]:
    return tuple(cell.strip() for cell in line.strip().strip("|").split("|"))


def _is_markdown_table_separator(row: tuple[str, ...]) -> bool:
    return all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in row)


def _normalize_symbolic_line(line: str) -> str:
    stripped = line.strip()
    if stripped.startswith("|"):
        return "| " + " | ".join(_symbolic_table_row(stripped)) + " |"
    if stripped.startswith("caveat_flags:"):
        return re.sub(r",\s+", ",", stripped)
    return re.sub(r"[ \t]+", " ", stripped)


def _proof_key(line: str) -> str | None:
    for key in SYMBOLIC_PROOF_KEYS:
        if line.startswith(f"{key}:"):
            return key
    return None


def _safe_section_between(text: str, start: str, end: str) -> str:
    if start not in text or end not in text:
        return ""
    return _section_between(text, start, end)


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
                "target_derived_column_check",
                "extent_selected_positions_only",
                "fixed_fill_masked_by_composition",
                "support_weak",
                "root_validation_resolves_prior_caveats",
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
            "fixed_fill_masked_by_composition",
            "support_weak",
        )
    )


def _material_caveat_terms() -> set[str]:
    return {
        "support_weak",
        "fixed_fill_masked_by_composition",
        "target_derived_column_check",
        "requires_later_output_validation",
        "root_validation_resolves_prior_caveats",
    }


def _rendered_caveat_terms(rendered: str) -> set[str]:
    normalized = rendered.lower().replace("-", "_").replace(" ", "_")
    terms = {
        term
        for term in (
            "support_partial",
            "support_weak",
            "support_row_mismatch",
            "extent_visible_positions_only",
            "extent_selected_positions_only",
            "support_alignment_only",
            "support_polarity_unestablished",
            "depends_on_later_composition",
            "fixed_fill_masked_by_composition",
            "target_derived_column_check",
            "requires_later_output_validation",
            "target_intermediate_not_output",
            "missing_force_zero_domain",
            "missing_force_one_domain",
            "missing_follow_domain",
            "root_validation_resolves_prior_caveats",
        )
        if term.lower() in normalized
    }
    if "target_derived_column_check" in normalized:
        terms.add("target_derived_column_check")
    if "not_standalone_proof" in normalized:
        terms.add("requires_later_output_validation")
    if "weak_visible_support" in normalized:
        terms.add("support_weak")
    return terms


def _boxed_answer(anchor: str) -> str:
    boxed = re.findall(r"\\boxed\{([^{}]+)\}", anchor)
    assert len(boxed) == 1, boxed
    return boxed[0]


def _parity_error(fixture_id: str, discrepancy_class: str, detail: str) -> str:
    return f"{fixture_id}: {discrepancy_class}: {detail}"


def _section_between(text: str, start: str, end: str) -> str:
    return text[text.index(start) : text.index(end)]


def _section_headings(markdown: str) -> tuple[str, ...]:
    return tuple(
        line.strip()
        for line in markdown.splitlines()
        if SYMBOLIC_SECTION_RE.fullmatch(line.strip())
    )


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
