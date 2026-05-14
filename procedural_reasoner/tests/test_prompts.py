from __future__ import annotations

import importlib
from pathlib import Path

import pytest

import procedural_reasoner.prompts as prompts
from procedural_reasoner.prompts import (
    CANDIDATES_PROMPT_TEMPLATE,
    COMPACTING_PROMPT_TEMPLATE,
    DEDUCTION_PROMPT_TEMPLATE,
    OBSERVATIONS_PROMPT_TEMPLATE,
    REASONER_SYSTEM_PROMPT,
    build_candidates_prompt,
    build_compacting_prompt,
    build_deduction_prompt,
    build_observations_prompt,
    get_operator_definition,
)


def test_get_operator_definition_returns_wrapped_blocks() -> None:
    shl = get_operator_definition("SHL_1(IN)")
    choice = get_operator_definition("CHOICE(Step A,Step B,Step C)")
    fused = get_operator_definition("NOT_SHL_7(Step_A)")
    assert shl.startswith("<definition>\n**SHL_1**")
    assert "**CHOICE**: CHOICE(s,a,b): bitwise selection." in choice
    assert fused.startswith("<definition>\n**NOT_SHL_7**")
    assert shl.endswith("</definition>")


def test_system_prompt_describes_multi_turn_flow() -> None:
    assert "Turn 1: Observations phase." in REASONER_SYSTEM_PROMPT
    assert "Turn 2: Candidate-evaluation phase." in REASONER_SYSTEM_PROMPT
    assert "Turn 3: Deduction phase." in REASONER_SYSTEM_PROMPT
    assert "separate user-only compaction pass" in REASONER_SYSTEM_PROMPT
    assert "without the shared system prompt" in REASONER_SYSTEM_PROMPT
    assert (
        "Later final calculation-only steps are computed by the procedural solver"
        in REASONER_SYSTEM_PROMPT
    )


def test_prompt_templates_are_loaded() -> None:
    assert "merged visible-trace table" in OBSERVATIONS_PROMPT_TEMPLATE
    assert "exact shown `(label, expression)` pairs" in CANDIDATES_PROMPT_TEMPLATE
    assert "exact preferred candidate expression" in DEDUCTION_PROMPT_TEMPLATE
    assert "exact chosen expression" in COMPACTING_PROMPT_TEMPLATE
    assert "Do not return JSON." in COMPACTING_PROMPT_TEMPLATE


def test_build_observations_prompt_is_candidate_blind() -> None:
    prompt = build_observations_prompt("trace packet", "Step_A", "SHL_1(IN)")
    assert "trace packet" in prompt
    assert "`Step_A`" in prompt
    assert "strictly candidate-blind" in prompt
    assert "Do not mention candidates." in prompt
    assert "merged visible-trace table" in prompt
    assert "Operator Definition Note" not in prompt
    assert "Active Target Metadata" not in prompt
    assert "Target step expression" not in prompt
    assert '"pattern_claims"' in prompt
    assert '"operation_hypotheses"' in prompt
    assert '"hypothesis_id": ""' in prompt
    assert '"family_tags": [""]' in prompt
    assert '"evidence_refs": ["P1", "R1", "C1"]' in prompt
    assert '"current_operation_hypothesis"' not in prompt
    assert '"pattern_definitions"' not in prompt


def test_build_candidates_prompt_uses_observations_and_has_no_contrast() -> None:
    prompt = build_candidates_prompt(
        '{"observations":{}}', "candidate packet", "Step_A", "SHL_1(IN)"
    )
    assert '{"observations":{}}' in prompt
    assert "candidate packet" in prompt
    assert "Target step label: `Step_A`" not in prompt
    assert "Target step expression: `SHL_1(IN)`" not in prompt
    assert '"expression": ""' in prompt
    assert '"observation_refs": ["P1", "C1", "H1"]' in prompt
    assert '"candidate_refs": ["CP1", "CR1"]' in prompt
    assert '"why_it_matches": ""' in prompt
    assert '"limitations": ""' in prompt
    assert '"contrast"' not in prompt
    assert "exact shown `(label, expression)` pairs" in prompt
    assert "solver-choice-blind and legality-blind" in prompt
    assert "per-candidate definition block" in prompt
    assert "Preferred candidate label" not in prompt
    assert '"support"' not in prompt


def test_build_deduction_prompt_is_only_comparison_phase() -> None:
    prompt = build_deduction_prompt(
        '{"observations":{}}',
        '{"candidates":[]}',
        "candidate packet",
        "NOT_SHL_7",
        "NOT_SHL_7(IN)",
        ("NOT_SHL_7",),
    )
    assert (
        "candidate-to-candidate comparison belongs only in this phase" in prompt.lower()
    )
    assert "preferred candidate label: `NOT_SHL_7`" in prompt
    assert "preferred candidate expression: `NOT_SHL_7(IN)`" in prompt
    assert "exact preferred candidate expression" in prompt
    assert "**NOT_SHL_7**" in prompt
    assert "**NOT**" not in prompt
    assert "**SHL_7**" not in prompt


def test_legacy_deducation_import_surface_is_gone() -> None:
    assert not hasattr(prompts, "build_deducation_prompt")
    assert not hasattr(prompts, "DEDUCATION_PROMPT_TEMPLATE")

    with pytest.raises(FileNotFoundError):
        prompts._load_prompt_text("deducation_prompt_template.md")


def test_build_compacting_prompt_targets_final_schema() -> None:
    prompt = build_compacting_prompt("obs", "cand", "ded")
    assert "### Observation Phase Response" in prompt
    assert "### Candidate Phase Response" in prompt
    assert "### Deduction Phase Response" in prompt
    assert "#### Candidates" in prompt
    assert "#### Candidate Evaluations" not in prompt
    assert "Preserve the exact chosen expression" in prompt
    assert "chosen label" not in prompt
    assert "outer `### Step_X` heading" in prompt
    assert "Do not return JSON." in prompt


def test_active_prompt_module_does_not_depend_on_removed_docs_file() -> None:
    package_dir = Path(prompts.__file__).resolve().parent

    assert prompts.PROMPTS_DIR == package_dir / "prompts"
    assert not (package_dir / "docs" / "step_prompt.md").exists()
    prompt = prompts.build_prompt("trace packet", "Step_A", "NOT_SHL_7(IN)")
    assert "trace packet" in prompt


def test_reasoner_system_prompt_doc_matches_runtime_contract() -> None:
    package_dir = Path(prompts.__file__).resolve().parent
    doc = (package_dir / "docs" / "reasoner_system_prompt.md").read_text(
        encoding="utf-8"
    )

    assert "prompts/" in doc
    assert "3 system-prompted reasoning phases" in doc
    assert "separate user-only compaction pass" in doc
    assert "Later final calculation-only steps skip LLM reasoning" in doc


def test_missing_prompt_doc_raises_file_not_found(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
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
