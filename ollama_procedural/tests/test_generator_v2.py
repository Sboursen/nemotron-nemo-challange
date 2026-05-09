"""Tests for the rewritten generator."""

from __future__ import annotations

from unittest.mock import MagicMock


from ollama_procedural.generator_v2 import (
    generate_cot_v2,
    GeneratorConfig,
    GenerationResult,
)
from ollama_procedural.investigation_loader import InvestigationRow
from ollama_procedural.llm_client import LLMConfig, LLMResponse


VALID_LLM_OUTPUT = """```json
{
  "observations": {
    "current_trace_patterns": "Shift-like structure is visible in the current rows.",
    "diff_patterns": "The upper diff bits are more stable than the lower diff bits.",
    "cross_column_relationships": "OUT partially tracks a transformed version of IN.",
    "row_exceptions": "No single row exception dominates the visible evidence.",
    "next_operation_hypothesis": "The next step should expose the unstable region without disturbing the stable bits."
  },
  "candidates": [
    {
      "label": "C1",
      "support": "strong",
      "fit": "C1 aligns with the visible shift-like mismatch pattern.",
      "contrast": "C1 improves the unstable bits more directly than the alternatives."
    }
  ],
  "deduction": "SHL_1(IN) matches all rows.",
  "chosen": "C1"
}
```"""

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

CHOICE_ROW = InvestigationRow(
    id="000b53cf",
    examples=[
        {"input_value": "10001110", "output_value": "00100110"},
        {"input_value": "10011001", "output_value": "01000100"},
        {"input_value": "01100100", "output_value": "00010001"},
        {"input_value": "10000010", "output_value": "00001010"},
        {"input_value": "00011011", "output_value": "01001100"},
        {"input_value": "00111010", "output_value": "10011100"},
        {"input_value": "01101111", "output_value": "00110111"},
        {"input_value": "10010110", "output_value": "01011010"},
        {"input_value": "00001010", "output_value": "00101100"},
    ],
    target="11100000",
    gold_answer="01000011",
    phase_label="phase3_ternary",
    chosen_formula="CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))",
)


class TestGenerateCotV2:
    def test_success_path_with_mocked_llm(self) -> None:
        mock_client = MagicMock()
        mock_client.chat.return_value = LLMResponse(content=VALID_LLM_OUTPUT, raw={})

        config = GeneratorConfig(
            llm_config=LLMConfig(model="test-model"),
        )
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        assert result.success
        assert result.cot is not None
        assert "\\boxed{" in result.cot
        assert result.problem_id == "00066667"
        assert mock_client.chat.call_count == 2
        first_user_prompt = mock_client.chat.call_args_list[0].kwargs["user_prompt"]
        assert "Respond with exactly one valid JSON object" in first_user_prompt
        assert "preferred candidate label: `Step A`" in first_user_prompt
        assert "preferred candidate expression: `NOT_SHL_7(IN)`" in first_user_prompt
        assert "maximal partial-support block summaries" in first_user_prompt
        assert result.llm_turns[0]["ranking"][0]["expression"] == "NOT_SHL_7(IN)"

    def test_final_step_skips_llm_and_keeps_final_packet(self) -> None:
        mock_client = MagicMock()
        mock_client.chat.return_value = LLMResponse(content=VALID_LLM_OUTPUT, raw={})

        config = GeneratorConfig(
            llm_config=LLMConfig(model="test-model"),
        )
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        assert result.success
        assert mock_client.chat.call_count == 2
        assert len(result.llm_turns) == 2
        assert "### Step 3: Step C: XOR(SHL_1(IN),NOT(SHL_7(IN)))" in result.cot
        assert result.cot.count("### Step ") == 3

    def test_choice_formula_uses_reranker_instead_of_raw_dag_order(self) -> None:
        mock_client = MagicMock()
        mock_client.chat.return_value = LLMResponse(content=VALID_LLM_OUTPUT, raw={})

        config = GeneratorConfig(
            llm_config=LLMConfig(model="test-model"),
        )
        result = generate_cot_v2(CHOICE_ROW, config, client=mock_client)

        assert result.success
        assert mock_client.chat.call_count == 3
        assert "### Step 1: Step A: ROTL_2(IN)" in result.cot
        assert (
            "### Step 4: Step D: CHOICE(SHL_1(IN),SHR_1(IN),ROTL_2(IN))" in result.cot
        )
        first_user_prompt = mock_client.chat.call_args_list[0].kwargs["user_prompt"]
        assert "preferred candidate expression: `ROTL_2(IN)`" in first_user_prompt
        assert result.llm_turns[0]["ranking"][0]["expression"] == "ROTL_2(IN)"

    def test_materialized_visible_expression_does_not_reappear_later(self) -> None:
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=None)

        assert result.success
        assert result.cot.count("### Step 1: Step A: NOT_SHL_7(IN)") == 1
        assert result.cot.count("### Step 2: Step B: SHL_1(IN)") == 1
        assert (
            result.cot.count("### Step 3: Step C: XOR(SHL_1(IN),NOT(SHL_7(IN)))") == 1
        )

    def test_invalid_llm_response_continues_with_warning(self) -> None:
        """Soft validation: invalid responses are logged but don't abort."""
        mock_client = MagicMock()
        mock_client.chat.return_value = LLMResponse(
            content="This is not a valid response.", raw={}
        )

        config = GeneratorConfig(
            llm_config=LLMConfig(model="test-model"),
        )
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        # Soft validation means we still succeed
        assert result.success
        assert result.cot is not None

    def test_invalid_chosen_label_continues_with_warning(self) -> None:
        mock_client = MagicMock()
        mock_client.chat.return_value = LLMResponse(
            content='{"observations":{"current_trace_patterns":"a","diff_patterns":"b","cross_column_relationships":"c","row_exceptions":"d","next_operation_hypothesis":"e"},"candidates":[{"label":"C1","support":"strong","fit":"fit","contrast":"contrast"}],"deduction":"ok","chosen":"C2"}',
            raw={},
        )

        config = GeneratorConfig(
            llm_config=LLMConfig(model="test-model"),
        )
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        assert result.success
        assert result.cot is not None

    def test_output_includes_problem_metadata(self) -> None:
        mock_client = MagicMock()
        mock_client.chat.return_value = LLMResponse(content="garbage", raw={})

        config = GeneratorConfig(
            llm_config=LLMConfig(model="test-model"),
        )
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        assert result.problem_id == "00066667"
        assert result.success


class TestGenerationResult:
    def test_success_result_fields(self) -> None:
        r = GenerationResult(
            problem_id="test",
            success=True,
            cot="### CoT output",
            error=None,
        )
        assert r.success
        assert r.cot == "### CoT output"

    def test_failure_result_fields(self) -> None:
        r = GenerationResult(
            problem_id="test",
            success=False,
            cot=None,
            error="Validation failed",
        )
        assert not r.success
        assert r.error == "Validation failed"
