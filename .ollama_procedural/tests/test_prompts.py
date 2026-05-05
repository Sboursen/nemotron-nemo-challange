from __future__ import annotations

from prompts import (
    CONCLUSION_SYSTEM_PROMPT,
    SYSTEM_PROMPT,
    build_final_summary_prompt,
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


def test_system_prompt_contains_canonical_three_phases() -> None:
    assert "**Phase 1: Observations from Current Trace**" in SYSTEM_PROMPT
    assert "**Phase 2: Candidate Next Operations**" in SYSTEM_PROMPT
    assert "**Phase 3: Deduction for Next Step**" in SYSTEM_PROMPT
    assert "<observations>" in SYSTEM_PROMPT
    assert "<candidates>" in SYSTEM_PROMPT
    assert "<deduction>" in SYSTEM_PROMPT


def test_conclusion_prompt_contains_required_final_sections() -> None:
    assert "**Final Trace Conclusion**" in CONCLUSION_SYSTEM_PROMPT
    assert "<conclusion>" in CONCLUSION_SYSTEM_PROMPT
    assert "**Derived Formula**" in CONCLUSION_SYSTEM_PROMPT
    assert "<formula>" in CONCLUSION_SYSTEM_PROMPT


def test_build_prompt_includes_selected_step_and_definition() -> None:
    truth_table = "| Example | IN | OUT |"
    prompt = build_prompt(truth_table, "Step A", "SHL_1(IN)")

    assert truth_table in prompt
    assert "Selected step label: `Step A`" in prompt
    assert "Selected step expression: `SHL_1(IN)`" in prompt
    assert "**SHL_1**: SHL_1(x): 8-bit logical left shift by 1." in prompt


def test_build_final_summary_prompt_includes_truth_table() -> None:
    truth_table = "| Example | IN | OUT |"
    prompt = build_final_summary_prompt(truth_table)

    assert truth_table in prompt


def test_build_prompt_does_not_mention_teacher_deduction() -> None:
    prompt = build_prompt("| Example | IN | OUT |", "Step A", "SHL_1(IN)")

    assert "Teacher Deduction" not in prompt
    assert "The next correct operation is" not in prompt
