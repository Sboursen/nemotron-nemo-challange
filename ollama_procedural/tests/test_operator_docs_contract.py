from __future__ import annotations

from ollama_procedural.expressions import SUPPORTED_BASE_OPERATORS, get_definition_key
from ollama_procedural.prompts import (
    OPERATOR_SECTION_PATTERN,
    _load_operator_definitions,
    _load_text,
    get_operator_definition,
)


def test_operator_doc_headings_are_unique() -> None:
    raw_text = _load_text("operator_definitions.md")
    headings = [
        match.group("name") for match in OPERATOR_SECTION_PATTERN.finditer(raw_text)
    ]

    assert len(headings) == len(set(headings))


def test_representative_supported_expressions_resolve_to_docs() -> None:
    expressions = [
        "NOT(IN)",
        "REV(IN)",
        "SHL_0(IN)",
        "SHR_7(IN)",
        "ROTL_0(IN)",
        "ROTR_7(IN)",
        "AND(IN,Step A)",
        "OR(IN,Step A)",
        "XOR(IN,Step A)",
        "MAJ(IN,Step A,Step B)",
        "CH(IN,Step A,Step B)",
        "CHOICE(IN,Step A,Step B)",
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


def test_definition_key_lookup_aligns_with_docs_and_aliases() -> None:
    definitions = _load_operator_definitions()

    for expr in [
        "NOT(IN)",
        "SHL_0(IN)",
        "ROTR_3(IN)",
        "CHOICE(IN,Step A,Step B)",
        "CH(IN,Step A,Step B)",
    ]:
        key = get_definition_key(expr)
        assert key is not None
        assert key in definitions

    assert get_definition_key("CH(IN,Step A,Step B)") == "CHOICE"
