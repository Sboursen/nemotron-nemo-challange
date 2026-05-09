"""Tests for LLM response structural validation."""

from __future__ import annotations

import json

from ollama_procedural.validator import validate_response

VALID_RESPONSE = """```json
{
  "observations": {
    "current_trace_patterns": "The upper bits are already partially aligned with OUT.",
    "diff_patterns": "The high-bit diffs stabilize while lower bits still vary.",
    "cross_column_relationships": "OUT partially resembles a shifted form of IN.",
    "row_exceptions": "No single row exception dominates the visible pattern.",
    "next_operation_hypothesis": "A shifted or rotated candidate may expose the unstable low bits."
  },
  "candidates": [
    {
      "label": "C1",
      "support": "strong",
      "fit": "C1 preserves the stable high bits while improving the lower mismatches.",
      "contrast": "C1 changes the low bits without duplicating the current trace columns."
    },
    {
      "label": "C2",
      "support": "weak",
      "fit": "C2 mostly repeats the current trace and leaves the unstable region exposed.",
      "contrast": "C2 is more redundant than C1 and does not address the low-bit errors."
    }
  ],
  "deduction": "SHL_1(IN) is the best match.",
  "chosen": "C1"
}
```"""


class TestValidateResponse:
    def test_valid_response_passes(self) -> None:
        result = validate_response(VALID_RESPONSE)
        assert result.is_valid

    def test_extracts_parsed_json(self) -> None:
        result = validate_response(VALID_RESPONSE)
        assert result.parsed_json is not None
        assert result.parsed_json["chosen"] == "C1"

    def test_missing_required_field_fails(self) -> None:
        text = """```json
        {
          "candidates": [],
          "deduction": "SHL_1 best",
          "chosen": "C1"
        }
        ```"""
        result = validate_response(text)
        assert not result.is_valid
        assert "observations" in result.error.lower()

    def test_invalid_json_fails(self) -> None:
        text = "This is not json"
        result = validate_response(text)
        assert not result.is_valid
        assert "json" in result.error.lower()

    def test_not_an_object_fails(self) -> None:
        text = '["observations", "candidates"]'
        result = validate_response(text)
        assert not result.is_valid
        assert "object" in result.error.lower()

    def test_missing_nested_observation_field_fails(self) -> None:
        parsed = json.loads(
            VALID_RESPONSE.removeprefix("```json\n").removesuffix("\n```")
        )
        del parsed["observations"]["diff_patterns"]

        result = validate_response(json.dumps(parsed))

        assert not result.is_valid
        assert "diff_patterns" in result.error

    def test_invalid_support_fails(self) -> None:
        parsed = json.loads(
            VALID_RESPONSE.removeprefix("```json\n").removesuffix("\n```")
        )
        parsed["candidates"][0]["support"] = "best"

        result = validate_response(json.dumps(parsed))

        assert not result.is_valid
        assert "support" in result.error

    def test_chosen_label_must_match_candidate(self) -> None:
        parsed = json.loads(
            VALID_RESPONSE.removeprefix("```json\n").removesuffix("\n```")
        )
        parsed["chosen"] = "C3"

        result = validate_response(json.dumps(parsed))

        assert not result.is_valid
        assert "candidate labels" in result.error

    def test_empty_response_fails(self) -> None:
        result = validate_response("")
        assert not result.is_valid
