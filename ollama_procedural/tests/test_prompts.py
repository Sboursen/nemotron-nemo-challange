from __future__ import annotations

import importlib

import pytest

import ollama_procedural.prompts as prompts
from ollama_procedural.prompts import (
    CANDIDATES_PROMPT_TEMPLATE,
    COMPACTING_PROMPT_TEMPLATE,
    DEDUCATION_PROMPT_TEMPLATE,
    OBSERVATIONS_PROMPT_TEMPLATE,
    REASONER_SYSTEM_PROMPT,
    build_candidates_prompt,
    build_compacting_prompt,
    build_deducation_prompt,
    build_observations_prompt,
    get_operator_definition,
)


def test_get_operator_definition_returns_wrapped_blocks() -> None:
    shl = get_operator_definition("SHL_1(IN)")
    choice = get_operator_definition("CHOICE(Step A,Step B,Step C)")
    assert shl.startswith("<definition>\n**SHL_1**")
    assert "**CHOICE**: CHOICE(s,a,b): bitwise selection." in choice
    assert shl.endswith("</definition>")


def test_system_prompt_describes_multi_turn_flow() -> None:
    assert "Turn 1: Observations phase." in REASONER_SYSTEM_PROMPT
    assert "Turn 2: Candidate-evaluation phase." in REASONER_SYSTEM_PROMPT
    assert "Turn 3: Deduction phase." in REASONER_SYSTEM_PROMPT
    assert "explicit pattern summaries" in REASONER_SYSTEM_PROMPT


def test_prompt_templates_are_loaded() -> None:
    assert "candidate-blind" in OBSERVATIONS_PROMPT_TEMPLATE
    assert "Do not compare candidates to each other." in CANDIDATES_PROMPT_TEMPLATE
    assert "candidate-to-candidate comparison is allowed" in DEDUCATION_PROMPT_TEMPLATE
    assert "Do not return JSON." in COMPACTING_PROMPT_TEMPLATE


def test_build_observations_prompt_is_candidate_blind() -> None:
    prompt = build_observations_prompt("trace packet", "Step A", "SHL_1(IN)")
    assert "trace packet" in prompt
    assert "strictly candidate-blind" in prompt
    assert "Do not mention candidates." in prompt
    assert "### Current Trace Packet" in prompt
    assert '"pattern": ""' in prompt


def test_build_candidates_prompt_uses_observations_and_has_no_contrast() -> None:
    prompt = build_candidates_prompt('{"observations":{}}', "candidate packet", "Step A", "SHL_1(IN)")
    assert '{"observations":{}}' in prompt
    assert "candidate packet" in prompt
    assert '"contrast"' not in prompt
    assert "Do not compare candidates to each other." in prompt


def test_build_deducation_prompt_is_only_comparison_phase() -> None:
    prompt = build_deducation_prompt(
        '{"observations":{}}',
        '{"candidates":[]}',
        "candidate packet",
        "Step A",
        "SHL_1(IN)",
    )
    assert "candidate-to-candidate comparison belongs only in this phase" in prompt.lower()
    assert "preferred candidate label: `Step A`" in prompt
    assert "preferred candidate expression: `SHL_1(IN)`" in prompt


def test_build_compacting_prompt_targets_final_schema() -> None:
    prompt = build_compacting_prompt("obs", "cand", "ded")
    assert "### Observation Phase Response" in prompt
    assert "### Candidate Phase Response" in prompt
    assert "### Deduction Phase Response" in prompt
    assert "#### Candidate Evaluations" in prompt
    assert "Do not return JSON." in prompt


def test_missing_prompt_doc_raises_file_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    original_prompts_dir = prompts.PROMPTS_DIR
    monkeypatch.setattr(prompts, "PROMPTS_DIR", original_prompts_dir / "missing")
    prompts._load_prompt_text.cache_clear()

    try:
        with pytest.raises(FileNotFoundError):
            prompts._load_prompt_text("system_prompt.md")
    finally:
        monkeypatch.setattr(prompts, "PROMPTS_DIR", original_prompts_dir)
        prompts._load_prompt_text.cache_clear()
        importlib.reload(prompts)
