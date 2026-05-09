from __future__ import annotations

import importlib

import pytest

import ollama_procedural.prompts as prompts
from ollama_procedural.prompts import (
    REASONER_SYSTEM_PROMPT,
    STEP_PROMPT_TEMPLATE,
    build_prompt,
    get_operator_definition,
)


def test_get_operator_definition_returns_wrapped_blocks() -> None:
    shl = get_operator_definition("SHL_1(IN)")
    choice = get_operator_definition("CHOICE(Step A,Step B,Step C)")
    rotr = get_operator_definition("ROTR_3(IN)")

    assert shl.startswith(
        "<definition>\n**SHL_1**: SHL_1(x): 8-bit logical left shift by 1."
    )
    assert "**CHOICE**: CHOICE(s,a,b): bitwise selection." in choice
    assert "**ROTR_3**: ROTR_3(x): 8-bit rotate right by 3." in rotr
    assert shl.endswith("</definition>")


def test_unknown_operator_definition_is_empty() -> None:
    assert get_operator_definition("UNKNOWN(IN)") == ""


def test_reasoner_system_prompt_is_loaded_from_docs() -> None:
    assert REASONER_SYSTEM_PROMPT == prompts._load_text("reasoner_system_prompt.md")
    assert "exactly one valid JSON object" in REASONER_SYSTEM_PROMPT
    assert '"observations"' in REASONER_SYSTEM_PROMPT
    assert '"candidates"' in REASONER_SYSTEM_PROMPT
    assert "top-ranked visible-evidence candidate" in REASONER_SYSTEM_PROMPT
    assert "maximal partial-support block summaries" in REASONER_SYSTEM_PROMPT


def test_step_prompt_template_contains_required_placeholders() -> None:
    assert "{truth_table}" in STEP_PROMPT_TEMPLATE
    assert "{target_step_label}" in STEP_PROMPT_TEMPLATE
    assert "{target_expr}" in STEP_PROMPT_TEMPLATE
    assert "{definition_section}" in STEP_PROMPT_TEMPLATE


def test_build_prompt_includes_selected_step_and_definition() -> None:
    truth_table = "| Example | IN | OUT |"
    prompt = build_prompt(truth_table, "Step A", "SHL_1(IN)")

    assert truth_table in prompt
    assert "preferred candidate label: `Step A`" in prompt
    assert "preferred candidate expression: `SHL_1(IN)`" in prompt
    assert "**SHL_1**: SHL_1(x): 8-bit logical left shift by 1." in prompt
    assert "Respond with exactly one valid JSON object" in prompt
    assert "keep that phase candidate-blind" in prompt
    assert "top-ranked visible-evidence candidate" in prompt
    assert "observations.current_trace_patterns" in prompt
    assert "candidates[].support` with one of `strong`, `medium`, `weak`" in prompt
    assert "maximal partial-support block summaries" in prompt
    assert "exact/near row summaries" in prompt
    assert "chosen` must be the exact label of one presented candidate" in prompt


def test_build_prompt_renders_empty_definition_safely() -> None:
    prompt = build_prompt("| Example | IN | OUT |", "Step A", "UNKNOWN(IN)")

    assert "preferred candidate label: `Step A`" in prompt
    assert "preferred candidate expression: `UNKNOWN(IN)`" in prompt
    assert "<definition>" not in prompt


def test_build_prompt_does_not_mention_teacher_deduction() -> None:
    prompt = build_prompt("| Example | IN | OUT |", "Step A", "SHL_1(IN)")

    assert "Teacher Deduction" not in prompt
    assert "The next correct operation is" not in prompt
    assert "XML-style blocks" not in prompt


def test_missing_step_prompt_doc_raises_file_not_found(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_docs_dir = prompts.DOCS_DIR
    monkeypatch.setattr(prompts, "DOCS_DIR", original_docs_dir / "missing")
    prompts._load_text.cache_clear()

    try:
        with pytest.raises(FileNotFoundError):
            prompts._load_text("step_prompt.md")
    finally:
        monkeypatch.setattr(prompts, "DOCS_DIR", original_docs_dir)
        prompts._load_text.cache_clear()
        importlib.reload(prompts)
