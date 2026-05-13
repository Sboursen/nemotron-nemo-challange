from __future__ import annotations

from procedural_reasoner.expressions import SUPPORTED_BASE_OPERATORS, get_definition_key
from procedural_reasoner.prompts import (
    OPERATOR_SECTION_PATTERN,
    _load_operator_definitions,
    _load_prompt_text,
    get_operator_definition,
)


def test_operator_doc_headings_are_unique() -> None:
    raw_text = _load_prompt_text("operator_definitions.md")
    headings = [
        match.group("name") for match in OPERATOR_SECTION_PATTERN.finditer(raw_text)
    ]

    assert len(headings) == len(set(headings))


def test_representative_supported_expressions_resolve_to_docs() -> None:
    expressions = [
        "NOT(IN)",
        "NOT_SHL_7(IN)",
        "NOT_ROTR_1(Step_A)",
        "SHL_0(IN)",
        "SHR_7(IN)",
        "ROTL_0(IN)",
        "ROTR_7(IN)",
        "AND(IN,Step_A)",
        "OR(IN,Step_A)",
        "XOR(IN,Step_A)",
        "MAJ(IN,Step_A,Step_B)",
        "CH(IN,Step_A,Step_B)",
        "CHOICE(IN,Step_A,Step_B)",
    ]

    for expr in expressions:
        assert get_operator_definition(expr)


def test_all_non_aliased_base_operators_have_docs() -> None:
    definitions = _load_operator_definitions()

    for operator in sorted(
        SUPPORTED_BASE_OPERATORS - {"CH", "SHL", "SHR", "ROTL", "ROTR"}
    ):
        assert operator in definitions


def test_shift_and_rotation_zero_through_seven_docs_exist() -> None:
    definitions = _load_operator_definitions()

    for prefix in ("SHL", "SHR", "ROTL", "ROTR"):
        for amount in range(8):
            assert f"{prefix}_{amount}" in definitions


def test_removed_phase01_operators_have_no_prompt_doc_definitions() -> None:
    definitions = _load_operator_definitions()

    for operator in ("REV", "ZERO", "ONES"):
        assert operator not in definitions


def test_definition_key_lookup_aligns_with_docs_and_aliases() -> None:
    definitions = _load_operator_definitions()

    for expr in [
        "NOT(IN)",
        "SHL_0(IN)",
        "ROTR_3(IN)",
        "CHOICE(IN,Step_A,Step_B)",
        "CH(IN,Step_A,Step_B)",
    ]:
        key = get_definition_key(expr)
        assert key is not None
        assert key in definitions

    assert get_definition_key("CH(IN,Step_A,Step_B)") == "CHOICE"


def test_prompt_examples_use_normalized_step_tokens_and_active_fused_forms() -> None:
    candidates_prompt = _load_prompt_text("candidates_prompt_template.md")
    deduction_prompt = _load_prompt_text("deduction_prompt_template.md")
    compacting_prompt = _load_prompt_text("compacting_prompt.md")

    assert "NOT_SHL_7(IN)" in candidates_prompt
    assert "NOT(SHL_7(IN))" not in candidates_prompt
    assert "StepA" not in candidates_prompt
    assert "StepA" not in deduction_prompt
    assert "StepA" not in compacting_prompt
    assert "Step_A" in candidates_prompt
