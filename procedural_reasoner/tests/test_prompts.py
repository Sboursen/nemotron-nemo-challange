from __future__ import annotations

from copy import deepcopy
import importlib
from pathlib import Path

import pytest

import procedural_reasoner.prompts as prompts
from procedural_reasoner.prompts import (
    CANDIDATES_PROMPT_TEMPLATE,
    DEDUCTION_PROMPT_TEMPLATE,
    GROUNDED_REWRITE_PROMPT_TEMPLATE,
    OBSERVATIONS_PROMPT_TEMPLATE,
    REASONER_SYSTEM_PROMPT,
    build_candidates_prompt,
    build_deduction_prompt,
    build_grounded_rewrite_prompt,
    build_observations_prompt,
    get_operator_definition,
)


OBSERVATION_INPUT = {
    "step_id": "Step_1",
    "visible_columns": [
        {"column_id": "IN", "kind": "input"},
        {"column_id": "OUT", "kind": "output"},
    ],
    "rows": [
        {
            "row_id": "Row_0",
            "kind": "example",
            "cells": {"IN": "01010001", "OUT": "11011101"},
        },
        {
            "row_id": "Row_target",
            "kind": "target",
            "cells": {"IN": "00110100", "OUT": "?"},
        },
    ],
    "pattern_definitions": [],
    "relation_evidence": [],
}

CANDIDATE_INPUT = {
    "step_id": "Step_1",
    "observation_output": {"observations": {}},
    "candidates": [
        {
            "candidate_id": "Step_1_Cand_1",
            "label": "NOT_SHL_7",
            "expression": "NOT_SHL_7(IN)",
            "source_column_ids": ["IN"],
            "rows": [
                {
                    "row_id": "Row_0",
                    "kind": "example",
                    "cells": {
                        "IN": "01010001",
                        "OUT": "11011101",
                        "NOT_SHL_7(IN)": "10101110",
                    },
                },
                {
                    "row_id": "Row_target",
                    "kind": "target",
                    "cells": {
                        "IN": "00110100",
                        "OUT": "?",
                        "NOT_SHL_7(IN)": "10010111",
                    },
                },
            ],
            "observation_refs": ["C1", "H1"],
            "pattern_definitions": [],
            "relation_evidence": [],
        }
    ],
}

DEDUCTION_INPUT = {
    "step_id": "Step_1",
    "is_final_step": False,
    "observation_output": {"observations": {}},
    "candidate_output": {"candidates": []},
    "candidates": [
        {
            "candidate_id": "Step_1_Cand_1",
            "expression": "NOT_SHL_7(IN)",
            "role": "eligible",
        },
        {
            "candidate_id": "Step_1_Cand_2",
            "expression": "ROTL_1(IN)",
            "role": "non_eligible_contrast",
        },
    ],
    "eligible_candidate_ids": ["Step_1_Cand_1"],
    "non_eligible_contrast_candidate_id": "Step_1_Cand_2",
}


def test_get_operator_definition_returns_wrapped_blocks() -> None:
    shl = get_operator_definition("SHL_1(IN)")
    choice = get_operator_definition("CHOICE(Col_1,Col_2,IN)")
    fused = get_operator_definition("NOT_SHL_7(Col_1)")
    assert shl.startswith("<definition>\n**SHL_1**")
    assert "**CHOICE**: CHOICE(s,a,b): bitwise selection." in choice
    assert fused.startswith("<definition>\n**NOT_SHL_7**")
    assert shl.endswith("</definition>")


def test_system_prompt_describes_multi_turn_flow() -> None:
    assert "Turn 1: Observations phase." in REASONER_SYSTEM_PROMPT
    assert "Turn 2: Candidate-evaluation phase." in REASONER_SYSTEM_PROMPT
    assert "Turn 3: Deduction phase." in REASONER_SYSTEM_PROMPT
    assert "separate user-only rewrite pass" in REASONER_SYSTEM_PROMPT
    assert "without the shared system prompt" in REASONER_SYSTEM_PROMPT
    assert (
        "Later final calculation-only steps are computed by the procedural solver"
        in REASONER_SYSTEM_PROMPT
    )


def test_prompt_templates_are_loaded() -> None:
    assert "Observation Phase Input" in OBSERVATIONS_PROMPT_TEMPLATE
    assert "## Field Meanings" in OBSERVATIONS_PROMPT_TEMPLATE
    assert "## Build The Output" in CANDIDATES_PROMPT_TEMPLATE
    assert (
        "`materialized_candidate_ids` must exactly equal" in DEDUCTION_PROMPT_TEMPLATE
    )
    assert "Grounded_Problem_Summary" in GROUNDED_REWRITE_PROMPT_TEMPLATE
    assert "only source of truth" in GROUNDED_REWRITE_PROMPT_TEMPLATE
    assert "plural materialization semantics" in GROUNDED_REWRITE_PROMPT_TEMPLATE
    assert "rewrite-only editor" in GROUNDED_REWRITE_PROMPT_TEMPLATE
    assert "Return exactly one JSON object" in GROUNDED_REWRITE_PROMPT_TEMPLATE


def test_build_observations_prompt_is_candidate_blind() -> None:
    prompt = build_observations_prompt(OBSERVATION_INPUT, "trace packet")
    assert '"step_id": "Step_1"' in prompt
    assert "trace packet" in prompt
    assert "strictly candidate-blind" in prompt
    assert "Do not mention candidates." in prompt
    assert "Observation Phase Input" in prompt
    assert "`step_id`: current reasoning step, for example `Step_1`." in prompt
    assert "`visible_columns`: current visible trace frontier" in prompt
    assert "`rows`: the only row-level binary facts available" in prompt
    assert "`pattern_definitions`: solver-defined reusable pattern concepts" in prompt
    assert "`relation_evidence`: explicit solver-produced evidence" in prompt
    assert "`visible_columns` defines the current visible trace frontier." in prompt
    assert "`rows` are the only row-level facts you may use" in prompt
    assert '"pattern_claims"' in prompt
    assert '"operation_hypotheses"' in prompt
    assert "`pattern_claims`: state reusable grounded observations" in prompt
    assert "each claim may synthesize one or many related patterns" in prompt
    assert (
        "should merge patterns that share a visible transformation characteristic"
        in prompt
    )
    assert (
        "may preserve grounded ambiguity when nearby transformations are both plausible"
        in prompt
    )
    assert "should still surface singleton but high-signal clues" in prompt
    assert (
        "`operation_hypotheses`: list multiple plausible transformation families"
        in prompt
    )
    assert '"summary": ""' in prompt
    assert '"evidence_refs": ["P1", "R1", "C1"]' in prompt
    assert "shift_left" in prompt
    assert "Ground every explanation-bearing entry in concrete rows" in prompt
    assert "Do not infer hidden candidates." in prompt
    assert "Do not choose a winning operation." in prompt
    assert "`Col_1`" in prompt
    assert "`Diff_Col_1_X_OUT`" in prompt
    assert "`Row_target`" in prompt
    assert "Target step expression" not in prompt


def test_build_candidates_prompt_uses_structured_candidate_input() -> None:
    prompt = build_candidates_prompt(CANDIDATE_INPUT, "candidate packet")
    assert '"candidate_id": "Step_1_Cand_1"' in prompt
    assert '"candidate_id": "Step_1_Cand_1"' in prompt
    assert '"source_column_ids": [' in prompt
    assert '"rows": [' in prompt
    assert '"kind": "example"' in prompt
    assert '"cells": {' in prompt
    assert "candidate packet" in prompt
    assert "`observation_output`: reusable grounded observations" in prompt
    assert "`candidates`: the solver-provided candidate list" in prompt
    assert "`candidate_id`: stable candidate identity" in prompt
    assert "`label`: exact shown candidate label." in prompt
    assert "`expression`: exact shown candidate expression" in prompt
    assert "`source_column_ids`: exact visible inputs used by that candidate" in prompt
    assert "`rows`: the only row-level facts for that candidate's behavior" in prompt
    assert "`observation_refs`: links back to specific grounded observations" in prompt
    assert (
        "`pattern_definitions`: candidate-local solver-defined pattern concepts"
        in prompt
    )
    assert "`relation_evidence`: candidate-local solver-produced evidence" in prompt
    assert '"expression": ""' in prompt
    assert '"observation_refs": ["P1", "C1", "H1"]' in prompt
    assert '"candidate_refs": ["CP1", "CR1"]' in prompt
    assert "solver-choice-blind and legality-blind" in prompt
    assert "Each candidate entry is evaluated independently." in prompt
    assert "Preserve the shown candidate order exactly." in prompt
    assert (
        "Preserve the exact shown `(candidate_id, label, expression)` triples."
        in prompt
    )
    assert "`summary`: concise grounded candidate behavior" in prompt
    assert "`matched_examples`: rows where the candidate behavior matches" in prompt
    assert "`excluded_examples`: rows where the candidate behavior fails" in prompt
    assert "`exception_analysis`: explain exact grounded limits" in prompt
    assert (
        "`implication_for_search`: say how this candidate should affect later search"
        in prompt
    )
    assert "Do not compare candidates." in prompt
    assert "Do not rank candidates." in prompt
    assert "Do not select a winner." in prompt
    assert (
        "Use `Step_1_Cand_1`, `Col_1`, `Row_0`, and `Row_target` as canonical naming examples."
        in prompt
    )
    assert '"support"' not in prompt
    assert "Step_A" not in prompt


def test_prompt_builders_project_compact_phase_14_prompt_json() -> None:
    observation_input = deepcopy(OBSERVATION_INPUT)
    observation_input["pattern_definitions"] = [
        {
            "pattern_id": "P_drop",
            "pattern_type": "constant_region",
            "short_pattern_name": "constant",
            "source_column": "IN",
            "target_column": "OUT",
            "source_bits": "b7..b0",
            "target_bits": "b7..b0",
            "transform_kind": "copy",
            "relationship_text": "drop this",
            "bit_mapping": "same",
            "operation_hint": "drop",
            "supported_rows": [0],
            "excluded_rows": [],
            "matched_examples": [{"row_id": "Row_0"}],
            "excluded_examples": [],
        },
        {
            "pattern_id": "P_keep",
            "pattern_type": "same_position_slice_equality",
            "short_pattern_name": "keep",
            "source_column": "IN",
            "target_column": "OUT",
            "source_bits": "b7..b4",
            "target_bits": "b7..b4",
            "transform_kind": "copy",
            "relationship_text": "keep this",
            "bit_mapping": "same",
            "operation_hint": "keep",
            "supported_rows": [0],
            "excluded_rows": [],
            "matched_examples": [
                {"row_id": "Row_0"},
                {"row_id": "Row_1"},
                {"row_id": "Row_2"},
            ],
            "excluded_examples": [{"row_id": "Row_target"}],
        },
    ]
    observation_input["relation_evidence"] = [
        {
            "relation_id": "R1",
            "relation_key": "Diff_IN_OUT",
            "source_column": "IN",
            "target_column": "OUT",
            "comparison": "xor_zero_match",
            "exact_rows": [0],
            "near_rows_1": [],
            "near_rows_2": [],
            "max_zero_blocks": [],
            "matched_examples": [],
            "excluded_examples": [],
            "analysis": {"heavy": True},
        }
    ]
    candidate_input = deepcopy(CANDIDATE_INPUT)
    candidate_input["candidates"][0]["pattern_definitions"] = [
        {
            "pattern_id": "CP_drop",
            "pattern_type": "duplicate_column",
            "short_pattern_name": "duplicate",
            "source_column": "IN",
            "target_column": "OUT",
            "source_bits": "b7..b0",
            "target_bits": "b7..b0",
            "transform_kind": "copy",
            "relationship_text": "drop this",
            "bit_mapping": "same",
            "operation_hint": "drop",
            "supported_rows": [0],
            "excluded_rows": [],
            "matched_examples": [{"row_id": "Row_0"}],
            "excluded_examples": [],
        },
        {
            "pattern_id": "CP_keep",
            "pattern_type": "same_position_slice_equality",
            "short_pattern_name": "keep",
            "source_column": "IN",
            "target_column": "OUT",
            "source_bits": "b7..b4",
            "target_bits": "b7..b4",
            "transform_kind": "copy",
            "relationship_text": "keep this",
            "bit_mapping": "same",
            "operation_hint": "keep",
            "supported_rows": [0],
            "excluded_rows": [],
            "matched_examples": [
                {"row_id": "Row_0"},
                {"row_id": "Row_1"},
                {"row_id": "Row_2"},
            ],
            "excluded_examples": [{"row_id": "Row_target"}],
        },
    ]
    candidate_input["candidates"][0]["relation_evidence"] = [
        {
            "relation_id": "CR1",
            "relation_key": "Diff_candidate_OUT",
            "source_column": "candidate",
            "target_column": "OUT",
            "comparison": "xor_zero_match",
            "exact_rows": [0],
            "near_rows_1": [],
            "near_rows_2": [],
            "max_zero_blocks": [{"row_indices": [0], "bit_labels": ["b0"]}],
            "matched_examples": [],
            "excluded_examples": [],
            "analysis": {"heavy": True},
        }
    ]

    observation_prompt = build_observations_prompt(observation_input, "trace packet")
    candidate_prompt = build_candidates_prompt(candidate_input, "candidate packet")

    assert '"pattern_id": "P_keep"' in observation_prompt
    assert '"pattern_id": "P_drop"' in observation_prompt
    assert '"analysis": {' not in observation_prompt
    assert '"row_id": "Row_2"' not in observation_prompt
    assert '"pattern_id": "CP_keep"' in candidate_prompt
    assert '"pattern_id": "CP_drop"' not in candidate_prompt
    assert '"relation_id": "CR1"' in candidate_prompt
    assert '"analysis": {' not in candidate_prompt


def test_build_deduction_prompt_uses_structured_input() -> None:
    prompt = build_deduction_prompt(DEDUCTION_INPUT, "candidate packet")
    assert '"eligible_candidate_ids": [' in prompt
    assert '"non_eligible_contrast_candidate_id": "Step_1_Cand_2"' in prompt
    assert '"is_final_step": false' in prompt.lower()
    assert '"role": "eligible"' in prompt
    assert '"role": "non_eligible_contrast"' in prompt
    assert "candidate-to-candidate comparison is allowed" in prompt.lower()
    assert "winner-selection" in prompt
    assert "candidate packet" in prompt
    assert "role-labeled" in prompt
    assert (
        "`is_final_step`: whether this step should omit an explicit contrast candidate."
        in prompt
    )
    assert "`candidate_output`: grounded candidate-phase evaluations" in prompt
    assert "`candidates`: role-labeled candidates for this phase" in prompt
    assert "`eligible_candidate_ids`: the exact eligible ids to audit jointly" in prompt
    assert (
        "`non_eligible_contrast_candidate_id`: the visible non-eligible comparator"
        in prompt
    )
    assert (
        "Role labels are the only source of truth for eligibility in this phase."
        in prompt
    )
    assert "Final steps should have no explicit contrast candidate." in prompt
    assert (
        "`summary`: explain why the shown eligible set is grounded together." in prompt
    )
    assert "`matched_examples`: rows that support the eligible set." in prompt
    assert "`excluded_examples`: rows that reject the contrast candidate" in prompt
    assert (
        "`exception_analysis`: explain exact grounded limits without changing the eligible set."
        in prompt
    )
    assert (
        "`implication_for_search`: explain why the shown eligible set should be materialized next."
        in prompt
    )
    assert "`materialized_candidate_ids`: return the same eligible ids" in prompt
    assert '"materialized_candidate_ids": ["Step_1_Cand_1", "Step_1_Cand_2"]' in prompt
    assert (
        "`materialized_candidate_ids` must exactly equal the shown `eligible_candidate_ids` in the exact shown order."
        in prompt
    )
    assert (
        "Deduction validates the shown eligible set and returns that same materialization set."
        in prompt
    )
    assert (
        "Use `Step_1`, `Step_1_Cand_1`, `Col_1`, `Row_0`, and `Row_target` as canonical naming examples."
        in prompt
    )
    assert "preferred candidate" not in prompt.lower()


def test_phase_14_prompt_reasoning_boundaries_remain_deduction_only() -> None:
    observation_prompt = build_observations_prompt(OBSERVATION_INPUT, "trace packet")
    candidate_prompt = build_candidates_prompt(CANDIDATE_INPUT, "candidate packet")
    deduction_prompt = build_deduction_prompt(DEDUCTION_INPUT, "deduction packet")

    assert "Do not mention candidates." in observation_prompt
    assert "eligible set" not in observation_prompt
    assert "Do not compare candidates." in candidate_prompt
    assert "grounded together" not in candidate_prompt
    assert "eligible set is grounded together" in deduction_prompt
    assert "contrast candidate" in deduction_prompt


def test_legacy_deducation_import_surface_is_gone() -> None:
    assert not hasattr(prompts, "build_deducation_prompt")
    assert not hasattr(prompts, "DEDUCATION_PROMPT_TEMPLATE")

    with pytest.raises(FileNotFoundError):
        prompts._load_prompt_text("deducation_prompt_template.md")


def test_build_grounded_rewrite_prompt_targets_problem_level_schema() -> None:
    prompt = build_grounded_rewrite_prompt('{"problem_id": "abc123"}')
    assert "### Grounded Problem Summary" in prompt
    assert '"problem_id": "abc123"' in prompt
    assert '"step_id": "Step_1"' in prompt
    assert '"candidate_evaluation": ""' in prompt
    assert "solver-owned source of truth" in prompt
    assert "only source of truth" in prompt
    assert "rewrite style only" in prompt
    assert "Do not rely on any information outside of the source of truth." in prompt
    assert "must cover every grounded `step_id` exactly once" in prompt
    assert "Do not invent ids." in prompt
    assert "Do not infer unsupported row evidence." in prompt
    assert "Do not rename operators or expressions." in prompt
    assert "grounded contrast candidates and negative evidence" in prompt
    assert "plural materialization semantics" in prompt
    assert "If a fact is not explicit in the grounded payload, omit it instead of guessing." in prompt


def test_active_prompt_module_does_not_depend_on_removed_docs_file() -> None:
    package_dir = Path(prompts.__file__).resolve().parent

    assert prompts.PROMPTS_DIR == package_dir / "prompts"
    assert not (package_dir / "docs" / "step_prompt.md").exists()
    assert not (package_dir / "prompts" / "compacting_prompt.md").exists()


def test_build_prompt_delegates_to_observations() -> None:
    prompt = prompts.build_prompt(OBSERVATION_INPUT, "trace packet")
    assert '"step_id": "Step_1"' in prompt


def test_reasoner_system_prompt_doc_matches_runtime_contract() -> None:
    package_dir = Path(prompts.__file__).resolve().parent
    doc = (package_dir / "docs" / "reasoner_system_prompt.md").read_text(
        encoding="utf-8"
    )

    assert "prompts/" in doc
    assert "3 system-prompted reasoning phases" in doc
    assert "separate user-only rewrite pass" in doc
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
