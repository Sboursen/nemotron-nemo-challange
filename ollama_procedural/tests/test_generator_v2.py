"""Tests for the multi-phase generator."""

from __future__ import annotations

from unittest.mock import MagicMock

from ollama_procedural.generator_v2 import GenerationResult, GeneratorConfig, generate_cot_v2
from ollama_procedural.investigation_loader import InvestigationRow
from ollama_procedural.llm_client import LLMConfig, LLMResponse

VALID_OBSERVATION = '{"observations":{"pattern_definitions":[{"pattern":"left-by-2 slice","definition":"IN b5..b1 maps to OUT b7..b3"}],"current_trace_patterns":"obs","diff_patterns":"diff","cross_column_relationships":"cross","row_exceptions":"none","next_operation_hypothesis":"hyp"}}'
VALID_CANDIDATES = '{"candidates":[{"label":"NOT_SHL_7","support":"strong","fit":"fit"}]}'
VALID_DEDUCTION = '{"deduction":"best next step","chosen":"NOT_SHL_7"}'
VALID_COMPACTED = """#### Observations
Observation summary.

#### Candidate Evaluations
- `NOT_SHL_7` (`strong`): fit

#### Deduction
best next step

#### Chosen Candidate
`NOT_SHL_7`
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
        LLMResponse(content=VALID_CANDIDATES, raw={}),
        LLMResponse(content=VALID_DEDUCTION, raw={}),
        LLMResponse(content=VALID_COMPACTED, raw={}),
        LLMResponse(content=VALID_OBSERVATION, raw={}),
        LLMResponse(content=VALID_CANDIDATES, raw={}),
        LLMResponse(content=VALID_DEDUCTION, raw={}),
        LLMResponse(content=VALID_COMPACTED, raw={}),
    ]
    return mock_client


class TestGenerateCotV2:
    def test_success_path_uses_four_llm_calls_per_narrated_step(self) -> None:
        mock_client = _mock_client()
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)
        assert result.success
        assert mock_client.chat.call_count == 8
        assert result.cot is not None
        assert "### Step A" in result.cot
        assert "### Step A: NOT_SHL_7(IN)" not in result.cot
        assert "#### Current Visible Trace" in result.cot
        assert "| Row | IN | OUT |" in result.cot
        assert "#### Candidate Evaluations" in result.cot
        assert "```json" not in result.cot

    def test_final_step_skips_llm_and_compacted_response_enters_cot(self) -> None:
        mock_client = _mock_client()
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)
        assert result.success
        assert len(result.steps) == 3
        assert result.steps[0].compacted_response is not None
        assert result.steps[2].compacted_response is None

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
            LLMResponse(content=VALID_CANDIDATES, raw={}),
            LLMResponse(content=VALID_DEDUCTION, raw={}),
            LLMResponse(content=VALID_COMPACTED, raw={}),
        ]
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(final_row, config, client=mock_client)
        assert result.success
        assert mock_client.chat.call_count == 4
        assert len(result.steps) == 1

    def test_observation_prompt_is_candidate_blind_and_candidate_prompt_has_no_contrast(self) -> None:
        mock_client = _mock_client()
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        generate_cot_v2(SAMPLE_ROW, config, client=mock_client)
        observation_prompt = mock_client.chat.call_args_list[0].kwargs["user_prompt"]
        candidate_prompt = mock_client.chat.call_args_list[1].kwargs["user_prompt"]
        deduction_prompt = mock_client.chat.call_args_list[2].kwargs["user_prompt"]
        compacting_kwargs = mock_client.chat.call_args_list[3].kwargs
        assert "strictly candidate-blind" in observation_prompt
        assert "No operator definition is available in this phase" in observation_prompt
        assert '"contrast"' not in candidate_prompt
        assert "Preferred candidate label" not in candidate_prompt
        assert "Step A: NOT_SHL_7(IN)" not in candidate_prompt
        assert "candidate-to-candidate comparison belongs only in this phase" in deduction_prompt.lower()
        assert "format" not in compacting_kwargs

    def test_output_includes_problem_metadata(self) -> None:
        mock_client = _mock_client()
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)
        assert result.problem_id == "00066667"
        assert result.success
        assert "### Final Formula" in result.cot


class TestGenerationResult:
    def test_success_result_fields(self) -> None:
        result = GenerationResult(problem_id="test", success=True, cot="cot")
        assert result.success
        assert result.cot == "cot"

    def test_failure_result_fields(self) -> None:
        result = GenerationResult(problem_id="test", success=False, error="bad")
        assert not result.success
        assert result.error == "bad"
