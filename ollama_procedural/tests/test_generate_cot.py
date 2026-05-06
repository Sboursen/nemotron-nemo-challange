from __future__ import annotations

import pytest

import ollama_procedural.generator as generator


class FakeEvaluator:
    def __init__(self, in_arr: list[str]):
        self.state = {"IN": in_arr}
        self.results = {
            "SHL_1(IN)": ["00000010", "11100001", "01010101"],
            "XOR(Step A,OUT)": ["00000000", "11101110", "?"],
            "XOR(Step A,IN)": ["00000011", "00010001", "11111111"],
            "XOR(Step B,OUT)": ["00000000", "00000000", "?"],
        }

    def evaluate(self, expr: str, step_label: str | None = None) -> list[str]:
        result = self.results[expr]
        if step_label:
            self.state[step_label] = result
        return result


class FakeClient:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        if kwargs["messages"][0]["content"] == generator.CONCLUSION_SYSTEM_PROMPT:
            return {
                "message": {
                    "content": "**Final Trace Conclusion**\n<conclusion>done</conclusion>\n\n**Derived Formula**\n<formula>done</formula>"
                }
            }
        return {
            "message": {
                "content": "**Phase 1: Observations from Current Trace**\n<observations>obs</observations>\n\n**Phase 2: Candidate Next Operations**\n<candidates>cand</candidates>\n\n**Phase 3: Deduction for Next Step**\n<deduction>ded</deduction>"
            }
        }


def test_generate_cot_uses_current_trace_and_builds_final_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_client = FakeClient()
    monkeypatch.setattr(generator, "Evaluator", FakeEvaluator)
    monkeypatch.setattr(generator.ollama, "Client", lambda: fake_client)

    problem = {
        "examples": [
            {"input_value": "00000001", "output_value": "00000010"},
            {"input_value": "11110000", "output_value": "00010001"},
        ],
        "question": "10101010",
        "gold_answer": "11111111",
        "v7_steps": [
            {"label": "Step A", "expression": "SHL_1(IN)"},
            {"label": "Step B", "expression": "XOR(Step A,IN)"},
        ],
    }

    cot = generator.generate_cot(problem, model="test-model")

    assert "### Target Problem" in cot
    assert "### 1. Initial State" in cot
    assert "### 2. Iterative Observations, Comparisons and Deductions" in cot
    assert "### Final Analytical Summary" in cot
    assert "### 3. Target Calculation" in cot
    assert "Diff_A_OUT" in cot
    assert "Diff_B_OUT" in cot
    assert (
        "- Step A: `SHL_1(IN)` applied to target input -> `SHL_1(10101010)` = `01010101`"
        in cot
    )
    assert (
        "- Step B: `XOR(Step A,IN)` applied to target input -> `XOR(01010101, 10101010)` = `11111111`"
        in cot
    )
    assert "out = XOR(SHL_1(IN),IN)" in cot
    assert "\\boxed{11111111}" in cot

    assert (
        fake_client.calls[0]["messages"][1]["content"].count("| Example | IN | OUT |")
        == 1
    )
    assert "Step A (SHL_1(IN))" in fake_client.calls[1]["messages"][1]["content"]
    assert "Diff_A_OUT" in fake_client.calls[1]["messages"][1]["content"]
    assert (
        fake_client.calls[2]["messages"][0]["content"]
        == generator.CONCLUSION_SYSTEM_PROMPT
    )
    assert "Diff_B_OUT" in fake_client.calls[2]["messages"][1]["content"]


def test_generate_cot_smoke_uses_public_package_flow(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_client = FakeClient()
    monkeypatch.setattr(generator, "Evaluator", FakeEvaluator)
    monkeypatch.setattr(generator.ollama, "Client", lambda: fake_client)

    problem = {
        "examples": [{"input_value": "00000001", "output_value": "00000010"}],
        "question": "10101010",
        "gold_answer": "11111111",
        "v7_steps": [
            {"label": "Step A", "expression": "SHL_1(IN)"},
            {"label": "Step B", "expression": "XOR(Step A,IN)"},
        ],
    }

    output = generator.generate_cot(problem, model="test-model")

    assert "### Target Problem" in output
    assert "### Final Analytical Summary" in output
    assert "### 3. Target Calculation" in output
    assert "out = XOR(SHL_1(IN),IN)" in output
    assert "Step B: `XOR(Step A,IN)` applied to target input" in output
    assert "\\boxed{11111111}" in output
