"""Tests for the multi-phase generator."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from unittest.mock import MagicMock

import procedural_reasoner.generator_v2 as generator_module
from procedural_reasoner.candidates import VisibleCandidate
from procedural_reasoner.generator_v2 import (
    GenerationResult,
    GeneratorConfig,
    generate_cot_v2,
    write_problem_artifacts,
)
from procedural_reasoner.investigation_loader import InvestigationRow
from procedural_reasoner.llm_client import LLMConfig, LLMResponse

VALID_OBSERVATION = '{"observations":{"pattern_claims":[{"claim_id":"C1","pattern_refs":["P1"],"matched_examples":[{"row":0,"source_value":"01010001","target_value":"11011101","observed_bits":"01 -> 11"}],"excluded_examples":[{"row":1,"source_value":"00001001","target_value":"01101101","observed_bits":"00 -> 01"}],"claim":"Upper bits are remapped into altered output positions."}],"operation_hypotheses":[{"hypothesis_id":"H1","name":"shift-like movement with inversion","family_tags":["shift","left","invert"],"parameter_guess":[1],"evidence_refs":["P1","C1"],"supported_rows":[0],"excluded_rows":[1],"matched_examples":[{"row":0,"input":"01010001","output":"11011101","claim":"The top region looks moved and flipped."}],"excluded_examples":[{"row":1,"input":"00001001","output":"01101101","claim":"This row breaks a plain logical shift explanation."}],"transformation_description":"A shift-family move explains part of the trace but inversion or mixing is also visible."}]}}'


def _candidate_payload(candidates: list[dict[str, object]]) -> str:
    return json.dumps({"candidates": candidates})


STEP_1_VALID_CANDIDATES = _candidate_payload(
    [
        {
            "label": "NOT_SHL_7",
            "expression": "NOT_SHL_7(IN)",
            "fit": "fit",
            "observation_refs": [],
            "candidate_refs": ["CR1"],
            "matched_examples": [
                {
                    "row": 0,
                    "candidate_value": "10101110",
                    "target_value": "11011101",
                    "why_it_matches": "fit",
                }
            ],
            "excluded_examples": [],
            "limitations": "fit",
        },
        {
            "label": "SHL_1",
            "expression": "SHL_1(IN)",
            "fit": "fit",
            "observation_refs": [],
            "candidate_refs": ["CR1"],
            "matched_examples": [],
            "excluded_examples": [
                {
                    "row": 1,
                    "candidate_value": "00010010",
                    "target_value": "01101101",
                    "why_it_fails": "fit",
                }
            ],
            "limitations": "fit",
        },
    ]
)
STEP_1_VALID_DEDUCTION = '{"deduction":"best next step","chosen":"NOT_SHL_7(IN)"}'
STEP_1_VALID_COMPACTED = """#### Observations
Observation summary.

#### Candidates
- `NOT_SHL_7` -> `NOT_SHL_7(IN)` (`strong`): fit
- `SHL_1` -> `SHL_1(IN)` (`weak`): fit

#### Deduction
best next step

#### Chosen Candidate
`NOT_SHL_7(IN)`
"""
STEP_2_VALID_CANDIDATES = _candidate_payload(
    [
        {
            "label": "SHL_1",
            "expression": "SHL_1(IN)",
            "fit": "fit",
            "observation_refs": [],
            "candidate_refs": ["CR1"],
            "matched_examples": [
                {
                    "row": 0,
                    "candidate_value": "10100010",
                    "target_value": "11011101",
                    "why_it_matches": "fit",
                }
            ],
            "excluded_examples": [],
            "limitations": "fit",
        },
        {
            "label": "ROTL_1",
            "expression": "ROTL_1(IN)",
            "fit": "fit",
            "observation_refs": [],
            "candidate_refs": ["CR1"],
            "matched_examples": [],
            "excluded_examples": [
                {
                    "row": 1,
                    "candidate_value": "00010010",
                    "target_value": "01101101",
                    "why_it_fails": "fit",
                }
            ],
            "limitations": "fit",
        },
        {
            "label": "NOT_SHL_1",
            "expression": "NOT_SHL_1(IN)",
            "fit": "fit",
            "observation_refs": [],
            "candidate_refs": ["CR1"],
            "matched_examples": [],
            "excluded_examples": [
                {
                    "row": 1,
                    "candidate_value": "11101101",
                    "target_value": "01101101",
                    "why_it_fails": "fit",
                }
            ],
            "limitations": "fit",
        },
    ]
)
STEP_2_VALID_DEDUCTION = '{"deduction":"best next step","chosen":"SHL_1(IN)"}'
STEP_2_VALID_COMPACTED = """#### Observations
Observation summary.

#### Candidates
- `SHL_1` -> `SHL_1(IN)` (`strong`): fit
- `ROTL_1` -> `ROTL_1(IN)` (`medium`): fit
- `NOT_SHL_1` -> `NOT_SHL_1(IN)` (`weak`): fit

#### Deduction
best next step

#### Chosen Candidate
`SHL_1(IN)`
"""
STEP_1_BAD_COMPACTED = """#### Observations
Observation summary.

#### Candidates
- `NOT_SHL_7` -> `NOT_SHL_7(IN)` (`strong`): fit
- `SHL_1` -> `SHL_1(IN)` (`weak`): fit

#### Deduction
best next step

#### Chosen Candidate
`SHL_1(IN)`
"""

SAMPLE_ROW = InvestigationRow(
    id="00066667",
    examples=[
        {"input_value": "01010001", "output_value": "11011101"},
        {"input_value": "00001001", "output_value": "01101101"},
    ],
    target="00110100",
    gold_answer="10010111",
    phase_label="phase2_binary",
    chosen_formula="XOR(SHL1(IN),NOT(SHL7(IN)))",
)


def _mock_client() -> MagicMock:
    mock_client = MagicMock()
    mock_client.chat.side_effect = [
        LLMResponse(content=VALID_OBSERVATION, raw={}),
        LLMResponse(content=STEP_1_VALID_CANDIDATES, raw={}),
        LLMResponse(content=STEP_1_VALID_DEDUCTION, raw={}),
        LLMResponse(content=STEP_1_VALID_COMPACTED, raw={}),
        LLMResponse(content=VALID_OBSERVATION, raw={}),
        LLMResponse(content=STEP_2_VALID_CANDIDATES, raw={}),
        LLMResponse(content=STEP_2_VALID_DEDUCTION, raw={}),
        LLMResponse(content=STEP_2_VALID_COMPACTED, raw={}),
    ]
    return mock_client


def _visible_candidate(
    *,
    label: str,
    expression: str,
    operator: str,
    amount: int | None,
    is_on_formula: bool,
) -> VisibleCandidate:
    return VisibleCandidate(
        label=label,
        expression=expression,
        values=["00000000", "00000000", "?"],
        operator=operator,
        amount=amount,
        is_on_formula=is_on_formula,
        consumed_node_ids=(1,),
        source_node_ids=(1,),
        raw_expression=expression,
    )


class TestGenerateCotV2:
    def test_competitor_set_uses_visible_sources_not_unresolved_frontier(self) -> None:
        shown = generator_module._build_competitor_set(
            preferred=_visible_candidate(
                label="SHR_2",
                expression="SHR_2(IN)",
                operator="SHR",
                amount=2,
                is_on_formula=True,
            ),
            positive_candidates=[
                _visible_candidate(
                    label="ROTL_4",
                    expression="ROTL_4(IN)",
                    operator="ROTL",
                    amount=4,
                    is_on_formula=True,
                )
            ],
            visible_source_values={"IN": ["10110001", "11110000", "?"]},
        )

        expressions = {candidate.expression for candidate in shown}
        assert "ROTL_4(IN)" in expressions
        assert "NOT_SHR_2(IN)" in expressions
        assert "NOT_SHR_2(ROTL_4(IN))" not in expressions

    def test_success_path_uses_four_llm_calls_per_narrated_step(self) -> None:
        mock_client = _mock_client()
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)
        assert result.success
        assert mock_client.chat.call_count == 8
        assert result.cot is not None
        assert "### Target Problem" in result.cot
        assert "### Step_A" in result.cot
        assert "### Step A" not in result.cot
        assert "| Row | IN | OUT |" in result.cot
        assert "#### Candidates" in result.cot
        assert "Chosen for Step_A: `NOT_SHL_7(IN)`" in result.cot
        assert "#### Current Visible Trace" not in result.cot
        assert "#### Candidate Evaluations" not in result.cot
        assert "#### Step_A" not in result.cot
        assert "```json" not in result.cot

    def test_final_step_skips_llm_and_compacted_response_enters_cot(self) -> None:
        mock_client = _mock_client()
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)
        assert result.success
        assert len(result.steps) == 3
        assert result.steps[0].step_label == "Step_A"
        assert result.steps[0].step_display_label == "Step A"
        assert result.steps[1].trace_snapshot.diff_columns[0].key == "Diff_Step_A_OUT"
        assert result.steps[0].compacted_response is not None
        assert result.steps[0].compaction_record is not None
        assert result.steps[0].compaction_record.observations == "Observation summary."
        assert result.steps[2].compacted_response is None
        assert "### Step_C" not in result.cot
        assert "Step_C:" in result.cot
        assert "-> `10010111`" in result.cot

    def test_first_step_final_still_runs_pipeline_once(self) -> None:
        final_row = InvestigationRow(
            id="one-step",
            examples=SAMPLE_ROW.examples,
            target=SAMPLE_ROW.target,
            gold_answer=SAMPLE_ROW.gold_answer,
            phase_label=SAMPLE_ROW.phase_label,
            chosen_formula="SHL1(IN)",
        )
        mock_client = MagicMock()
        mock_client.chat.side_effect = [
            LLMResponse(content=VALID_OBSERVATION, raw={}),
            LLMResponse(content=STEP_2_VALID_CANDIDATES, raw={}),
            LLMResponse(content=STEP_2_VALID_DEDUCTION, raw={}),
            LLMResponse(content=STEP_2_VALID_COMPACTED, raw={}),
        ]
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(final_row, config, client=mock_client)
        assert result.success
        assert mock_client.chat.call_count == 4
        assert len(result.steps) == 1
        assert "### Step_A" in result.cot

    def test_candidate_response_must_match_shown_pairs(self) -> None:
        mock_client = MagicMock()
        mock_client.chat.side_effect = [
            LLMResponse(content=VALID_OBSERVATION, raw={}),
            LLMResponse(
                content=_candidate_payload(
                    [
                        {
                            "label": "WRONG_LABEL",
                            "expression": "WRONG_EXPR(IN)",
                            "fit": "fit",
                            "observation_refs": [],
                            "candidate_refs": ["CR1"],
                            "matched_examples": [
                                {
                                    "row": 0,
                                    "candidate_value": "0",
                                    "target_value": "0",
                                    "why_it_matches": "fit",
                                }
                            ],
                            "excluded_examples": [],
                            "limitations": "fit",
                        }
                    ]
                ),
                raw={},
            ),
        ]
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)
        assert not result.success
        assert result.error is not None
        assert "Candidate response validation failed" in result.error
        assert "shown (label, expression) pairs" in result.error
        assert mock_client.chat.call_count == 2

    def test_deduction_response_must_choose_preferred_expression(self) -> None:
        mock_client = MagicMock()
        mock_client.chat.side_effect = [
            LLMResponse(content=VALID_OBSERVATION, raw={}),
            LLMResponse(content=STEP_1_VALID_CANDIDATES, raw={}),
            LLMResponse(
                content='{"deduction":"best next step","chosen":"SHL_1(IN)"}',
                raw={},
            ),
        ]
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)
        assert not result.success
        assert result.error is not None
        assert "Deduction response validation failed" in result.error
        assert "preferred candidate expression" in result.error
        assert mock_client.chat.call_count == 3

    def test_observation_prompt_is_candidate_blind_and_candidate_prompt_has_no_contrast(
        self,
    ) -> None:
        mock_client = _mock_client()
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        generate_cot_v2(SAMPLE_ROW, config, client=mock_client)
        observation_prompt = mock_client.chat.call_args_list[0].kwargs["user_prompt"]
        candidate_prompt = mock_client.chat.call_args_list[1].kwargs["user_prompt"]
        deduction_prompt = mock_client.chat.call_args_list[2].kwargs["user_prompt"]
        compacting_kwargs = mock_client.chat.call_args_list[3].kwargs
        assert "strictly candidate-blind" in observation_prompt
        assert "Operator Definition Note" not in observation_prompt
        assert "Active Target Metadata" not in observation_prompt
        assert "Target step expression: `NOT_SHL_7(IN)`" not in observation_prompt
        assert '"pattern_claims"' in observation_prompt
        assert '"operation_hypotheses"' in observation_prompt
        assert '"current_operation_hypothesis"' not in observation_prompt
        assert '"contrast"' not in candidate_prompt
        assert "Target step label: `Step_A`" not in candidate_prompt
        assert "Target step expression: `NOT_SHL_7(IN)`" not in candidate_prompt
        assert '"expression"' in candidate_prompt
        assert '"observation_refs"' in candidate_prompt
        assert '"candidate_refs"' in candidate_prompt
        assert '"support"' not in candidate_prompt
        assert "Preferred candidate label" not in candidate_prompt
        assert "Step A: NOT_SHL_7(IN)" not in candidate_prompt
        assert (
            "candidate-to-candidate comparison belongs only in this phase"
            in deduction_prompt.lower()
        )
        assert "exact preferred candidate expression" in deduction_prompt
        assert "**NOT_SHL_7**" in deduction_prompt
        assert "**NOT**" not in deduction_prompt
        assert "**SHL_7**" not in deduction_prompt
        assert "format" not in compacting_kwargs
        assert "system_prompt" not in compacting_kwargs

    def test_output_includes_problem_metadata(self) -> None:
        mock_client = _mock_client()
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)
        assert result.problem_id == "00066667"
        assert result.success
        assert "### Target Problem" in result.cot
        assert "### Target Calculation" in result.cot
        assert "### Final Formula" not in result.cot
        assert result.cot is not None
        assert result.cot.strip().endswith("\\boxed{10010111}")

    def test_step_records_store_semantic_candidates_and_observation_state(self) -> None:
        mock_client = _mock_client()
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        first_step = result.steps[0]
        assert first_step.step_identity.token == "Step_A"
        assert (
            first_step.observation_record.evidence_bundle.trace_snapshot.visible_columns[
                0
            ].key
            == "IN"
        )
        assert (
            first_step.observation_record.evidence_bundle.pattern_definitions[
                0
            ].pattern_id
            == "P1"
        )
        assert first_step.observation_response == json.loads(VALID_OBSERVATION)
        assert (
            first_step.observation_response["observations"]["operation_hypotheses"][0][
                "hypothesis_id"
            ]
            == "H1"
        )
        assert first_step.ranked_candidates[0].expression == "NOT_SHL_7(IN)"
        assert all(
            candidate.evidence_bundle is not None
            for candidate in first_step.ranked_candidates
        )
        assert first_step.shown_candidates[0].definition_keys == ("NOT_SHL_7",)
        assert first_step.shown_candidates[0].evidence_bundle is not None
        assert (
            first_step.shown_candidates[0]
            .evidence_bundle.relation_evidence[0]
            .relation_id
            == "CR1"
        )
        assert first_step.shown_candidates[0].evidence_bundle.observation_refs
        assert first_step.deduction_record is not None
        assert first_step.deduction_record.chosen_expression == "NOT_SHL_7(IN)"

    def test_later_step_visible_candidates_use_step_tokens(self) -> None:
        row = InvestigationRow(
            id="step-token",
            examples=SAMPLE_ROW.examples,
            target=SAMPLE_ROW.target,
            gold_answer=SAMPLE_ROW.gold_answer,
            phase_label=SAMPLE_ROW.phase_label,
            chosen_formula="ROTL1(SHL1(IN))",
        )
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(row, config)

        assert result.success
        assert len(result.steps) == 2
        assert result.steps[1].preferred_expression == "ROTL_1(Step_A)"
        assert result.steps[1].shown_candidates[0].expression == "ROTL_1(Step_A)"

    def test_candidate_prompt_uses_normalized_heading_and_exact_label(self) -> None:
        mock_client = _mock_client()
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        assert result.success
        candidate_prompt = mock_client.chat.call_args_list[1].kwargs["user_prompt"]
        assert "#### Step_A" in candidate_prompt
        assert "Target step label: `Step_A`" not in candidate_prompt
        assert "Target step expression: `NOT_SHL_7(IN)`" not in candidate_prompt
        assert "#### Candidate Label: `NOT_SHL_7`" in candidate_prompt
        assert "Expression: `NOT_SHL_7(IN)`" in candidate_prompt
        assert "Observation refs:" in candidate_prompt
        assert "Candidate-local relation evidence:" in candidate_prompt
        assert "Basis:" not in candidate_prompt

    def test_compaction_chosen_mismatch_returns_validation_failure(self) -> None:
        mock_client = MagicMock()
        mock_client.chat.side_effect = [
            LLMResponse(content=VALID_OBSERVATION, raw={}),
            LLMResponse(content=STEP_1_VALID_CANDIDATES, raw={}),
            LLMResponse(content=STEP_1_VALID_DEDUCTION, raw={}),
            LLMResponse(content=STEP_1_BAD_COMPACTED, raw={}),
        ]
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        assert not result.success
        assert result.error is not None
        assert "Compacted response validation failed" in result.error
        assert "preferred expression" in result.error

    def test_write_problem_artifacts_persists_success_debug_surfaces(
        self, tmp_path: Path
    ) -> None:
        mock_client = _mock_client()
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        assert result.success
        problem_dir = write_problem_artifacts(tmp_path, SAMPLE_ROW, result)

        assert (problem_dir / "cot.md").read_text(encoding="utf-8") == result.cot
        result_payload = json.loads((problem_dir / "result.json").read_text())
        assert result_payload["problem_id"] == SAMPLE_ROW.id
        assert result_payload["success"] is True

        first_step_dir = problem_dir / "step_01_Step_A"
        semantic_payload = json.loads(
            (first_step_dir / "semantic_state.json").read_text()
        )
        assert semantic_payload["step_label"] == "Step_A"
        assert (
            semantic_payload["observation_response"]["observations"]["pattern_claims"][
                0
            ]["claim_id"]
            == "C1"
        )
        assert (
            semantic_payload["observation_response"]["observations"][
                "operation_hypotheses"
            ][0]["hypothesis_id"]
            == "H1"
        )
        assert semantic_payload["ranked_candidates"][0]["expression"] == "NOT_SHL_7(IN)"
        assert semantic_payload["ranked_candidates"][0]["evidence_bundle"] is not None
        assert (first_step_dir / "observation_prompt.md").exists()
        assert (first_step_dir / "observation_response.txt").exists()
        assert (first_step_dir / "candidate_prompt.md").exists()
        assert (first_step_dir / "candidate_response.txt").exists()
        assert (first_step_dir / "deduction_prompt.md").exists()
        assert (first_step_dir / "deduction_response.txt").exists()
        assert (first_step_dir / "compaction_prompt.md").exists()
        assert (first_step_dir / "compaction_response.md").exists()
        compaction_payload = json.loads(
            (first_step_dir / "compaction_record.json").read_text()
        )
        assert compaction_payload["chosen_expression"] == "NOT_SHL_7(IN)"

        final_step_dir = problem_dir / "step_03_Step_C"
        assert (final_step_dir / "semantic_state.json").exists()
        assert not (final_step_dir / "observation_prompt.md").exists()
        assert not (final_step_dir / "compaction_record.json").exists()

    def test_failed_generation_preserves_partial_step_artifacts_and_error_log(
        self, tmp_path: Path
    ) -> None:
        bad_candidate_response = _candidate_payload(
            [
                {
                    "label": "WRONG_LABEL",
                    "expression": "WRONG_EXPR(IN)",
                    "fit": "fit",
                    "observation_refs": [],
                    "candidate_refs": ["CR1"],
                    "matched_examples": [
                        {
                            "row": 0,
                            "candidate_value": "0",
                            "target_value": "0",
                            "why_it_matches": "fit",
                        }
                    ],
                    "excluded_examples": [],
                    "limitations": "fit",
                }
            ]
        )
        mock_client = MagicMock()
        mock_client.chat.side_effect = [
            LLMResponse(content=VALID_OBSERVATION, raw={}),
            LLMResponse(content=bad_candidate_response, raw={}),
        ]
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        assert not result.success
        assert result.failure_context == {
            "step_number": 1,
            "phase": "candidate",
            "error_type": "ValueError",
            "message": "Candidate response validation failed: candidates must exactly match the shown (label, expression) pairs",
        }
        assert len(result.steps) == 1

        problem_dir = write_problem_artifacts(tmp_path, SAMPLE_ROW, result)
        error_payload = json.loads((problem_dir / "error.json").read_text())
        assert error_payload == {
            "problem_id": SAMPLE_ROW.id,
            "error": result.error,
            "failure_context": result.failure_context,
        }

        step_dir = problem_dir / "step_01_Step_A"
        assert (step_dir / "observation_prompt.md").exists()
        assert (step_dir / "observation_response.txt").exists()
        assert (step_dir / "candidate_prompt.md").exists()
        assert (step_dir / "candidate_response.txt").read_text(
            encoding="utf-8"
        ) == bad_candidate_response
        assert not (step_dir / "deduction_prompt.md").exists()
        assert not (problem_dir / "cot.md").exists()

    def test_failed_observation_generation_persists_only_observation_artifacts(
        self, tmp_path: Path
    ) -> None:
        bad_observation_response = '{"observations":{}}'
        mock_client = MagicMock()
        mock_client.chat.side_effect = [
            LLMResponse(content=bad_observation_response, raw={}),
        ]
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        assert not result.success
        assert result.failure_context is not None
        assert result.failure_context["step_number"] == 1
        assert result.failure_context["phase"] == "observation"
        assert result.failure_context["error_type"] == "ValueError"
        assert "Observation response validation failed" in str(
            result.failure_context["message"]
        )

        problem_dir = write_problem_artifacts(tmp_path, SAMPLE_ROW, result)
        step_dir = problem_dir / "step_01_Step_A"
        assert (step_dir / "observation_prompt.md").exists()
        assert (step_dir / "observation_response.txt").read_text(
            encoding="utf-8"
        ) == bad_observation_response
        assert not (step_dir / "candidate_prompt.md").exists()
        assert not (step_dir / "candidate_response.txt").exists()
        assert not (step_dir / "deduction_prompt.md").exists()
        assert not (step_dir / "compaction_prompt.md").exists()
        assert not (problem_dir / "cot.md").exists()

    def test_failed_deduction_generation_preserves_prior_phase_artifacts(
        self, tmp_path: Path
    ) -> None:
        bad_deduction_response = '{"deduction":"best next step","chosen":"SHL_1(IN)"}'
        mock_client = MagicMock()
        mock_client.chat.side_effect = [
            LLMResponse(content=VALID_OBSERVATION, raw={}),
            LLMResponse(content=STEP_1_VALID_CANDIDATES, raw={}),
            LLMResponse(content=bad_deduction_response, raw={}),
        ]
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        assert not result.success
        assert result.failure_context is not None
        assert result.failure_context["step_number"] == 1
        assert result.failure_context["phase"] == "deduction"
        assert result.failure_context["error_type"] == "ValueError"
        assert "Deduction response validation failed" in str(
            result.failure_context["message"]
        )

        problem_dir = write_problem_artifacts(tmp_path, SAMPLE_ROW, result)
        step_dir = problem_dir / "step_01_Step_A"
        assert (step_dir / "observation_prompt.md").exists()
        assert (step_dir / "observation_response.txt").exists()
        assert (step_dir / "candidate_prompt.md").exists()
        assert (step_dir / "candidate_response.txt").exists()
        assert (step_dir / "deduction_prompt.md").exists()
        assert (step_dir / "deduction_response.txt").read_text(
            encoding="utf-8"
        ) == bad_deduction_response
        assert not (step_dir / "compaction_prompt.md").exists()
        assert not (step_dir / "compaction_response.md").exists()
        assert not (step_dir / "compaction_record.json").exists()
        assert not (problem_dir / "cot.md").exists()

    def test_failed_compaction_generation_preserves_all_prior_phase_artifacts(
        self, tmp_path: Path
    ) -> None:
        mock_client = MagicMock()
        mock_client.chat.side_effect = [
            LLMResponse(content=VALID_OBSERVATION, raw={}),
            LLMResponse(content=STEP_1_VALID_CANDIDATES, raw={}),
            LLMResponse(content=STEP_1_VALID_DEDUCTION, raw={}),
            LLMResponse(content=STEP_1_BAD_COMPACTED, raw={}),
        ]
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        assert not result.success
        assert result.failure_context is not None
        assert result.failure_context["step_number"] == 1
        assert result.failure_context["phase"] == "compaction"
        assert result.failure_context["error_type"] == "ValueError"
        assert "Compacted response validation failed" in str(
            result.failure_context["message"]
        )

        problem_dir = write_problem_artifacts(tmp_path, SAMPLE_ROW, result)
        step_dir = problem_dir / "step_01_Step_A"
        assert (step_dir / "observation_prompt.md").exists()
        assert (step_dir / "candidate_prompt.md").exists()
        assert (step_dir / "deduction_prompt.md").exists()
        assert (step_dir / "compaction_prompt.md").exists()
        assert (step_dir / "compaction_response.md").read_text(
            encoding="utf-8"
        ) == STEP_1_BAD_COMPACTED
        assert not (step_dir / "compaction_record.json").exists()
        assert not (problem_dir / "cot.md").exists()

    def test_main_writes_mixed_run_outputs_for_successes_and_failures(
        self, tmp_path: Path, monkeypatch
    ) -> None:
        success_row = InvestigationRow(
            id="success-1",
            examples=SAMPLE_ROW.examples,
            target=SAMPLE_ROW.target,
            gold_answer=SAMPLE_ROW.gold_answer,
            phase_label=SAMPLE_ROW.phase_label,
            chosen_formula=SAMPLE_ROW.chosen_formula,
        )
        failure_row = InvestigationRow(
            id="failure-1",
            examples=SAMPLE_ROW.examples,
            target=SAMPLE_ROW.target,
            gold_answer=SAMPLE_ROW.gold_answer,
            phase_label=SAMPLE_ROW.phase_label,
            chosen_formula=SAMPLE_ROW.chosen_formula,
        )
        results = {
            "success-1": GenerationResult(
                problem_id="success-1",
                success=True,
                cot="success cot",
            ),
            "failure-1": GenerationResult(
                problem_id="failure-1",
                success=False,
                error="boom",
                failure_context={
                    "step_number": 1,
                    "phase": "candidate",
                    "error_type": "ValueError",
                    "message": "Candidate response validation failed: boom",
                },
            ),
        }

        class _FrozenNow:
            def strftime(self, _fmt: str) -> str:
                return "20260512_010203"

        class _FrozenDateTime:
            @staticmethod
            def now() -> _FrozenNow:
                return _FrozenNow()

        class _DummyClient:
            def __init__(self, llm_config: LLMConfig) -> None:
                self.llm_config = llm_config

        monkeypatch.setattr(generator_module, "REPO_ROOT", tmp_path)
        monkeypatch.setattr(generator_module, "datetime", _FrozenDateTime)
        monkeypatch.setattr(
            generator_module,
            "load_investigation_rows",
            lambda: [success_row, failure_row],
        )
        monkeypatch.setattr(generator_module, "LLMClient", _DummyClient)
        monkeypatch.setattr(
            generator_module,
            "generate_cot_v2",
            lambda row, config, client=None: results[row.id],
        )
        monkeypatch.setattr(
            argparse.ArgumentParser,
            "parse_args",
            lambda self: argparse.Namespace(
                limit=2,
                model="test-model",
                id=None,
                base_url="http://example.test",
            ),
        )

        generator_module.main()

        out_dir = (
            tmp_path
            / "references"
            / "tonghuikang"
            / "procedural_reasoner"
            / ".tmp"
            / "procedural-reasoner-v2"
            / "20260512_010203"
        )
        summary_rows = [
            json.loads(line)
            for line in (out_dir / "run_summary.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
        ]
        assert summary_rows == [
            {
                "id": "success-1",
                "success": True,
                "artifact_dir": "success-1",
                "step_count": 0,
                "error": None,
                "failure_context": None,
            },
            {
                "id": "failure-1",
                "success": False,
                "artifact_dir": "failure-1",
                "step_count": 0,
                "error": "boom",
                "failure_context": {
                    "step_number": 1,
                    "phase": "candidate",
                    "error_type": "ValueError",
                    "message": "Candidate response validation failed: boom",
                },
            },
        ]

        problems_rows = [
            json.loads(line)
            for line in (out_dir / "problems_with_cot.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
        ]
        assert problems_rows == [
            {
                "id": "success-1",
                "procedural_cot": "success cot",
                "gold_answer": success_row.gold_answer,
            },
            {
                "id": "failure-1",
                "error": "boom",
            },
        ]
        assert (out_dir / "success-1" / "cot.md").read_text(
            encoding="utf-8"
        ) == "success cot"
        assert json.loads((out_dir / "failure-1" / "error.json").read_text()) == {
            "problem_id": "failure-1",
            "error": "boom",
            "failure_context": {
                "step_number": 1,
                "phase": "candidate",
                "error_type": "ValueError",
                "message": "Candidate response validation failed: boom",
            },
        }


def test_legacy_builder_and_manual_entry_points_are_removed() -> None:
    package_dir = Path(__file__).resolve().parents[1]

    assert not (package_dir / "cot_builder.py").exists()
    assert not (package_dir / "scratch.py").exists()
    assert not (package_dir / "e2e_test.py").exists()


class TestGenerationResult:
    def test_success_result_fields(self) -> None:
        result = GenerationResult(problem_id="test", success=True, cot="cot")
        assert result.success
        assert result.cot == "cot"

    def test_failure_result_fields(self) -> None:
        result = GenerationResult(problem_id="test", success=False, error="bad")
        assert not result.success
        assert result.error == "bad"
