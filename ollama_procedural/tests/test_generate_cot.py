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
        call_num = len(self.calls)
        return {
            "message": {
                "content": "**Phase 1: Observations from Current Trace**\n"
                f"<observations>obs-{call_num}</observations>\n\n"
                "**Phase 2: Candidate Next Operations**\n"
                f"<candidates>cand-{call_num}</candidates>\n\n"
                "**Phase 3: Deduction for Next Step**\n"
                f"<deduction>ded-{call_num}</deduction>"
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
    assert "### 2. Iterative Observations, Comparisons and Deductions" not in cot
    assert "### Final Formula" in cot
    assert "### 3. Target Calculation" in cot
    assert "Bit order: `b7 b6 b5 b4 b3 b2 b1 b0`" in cot
    assert "Diff_A_OUT" in cot
    assert "Diff_B_OUT" in cot
    assert "| Row | IN | OUT |" in cot
    assert "| Row | Step A (SHL_1(IN)) | Diff_A_OUT |" in cot
    assert "| Target | 01010101 | ? |" in cot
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
    assert "### Final Analytical Summary" not in cot
    assert "**Truth Table**" not in cot
    assert "<definition>" not in cot
    assert "<conclusion>" not in cot
    assert "<formula>" not in cot

    first_reasoning_pos = cot.index("<observations>obs-1</observations>")
    step_a_header_pos = cot.index("#### Step A (SHL_1(IN))")
    step_a_table_pos = cot.index("| Row | Step A (SHL_1(IN)) | Diff_A_OUT |")
    second_reasoning_pos = cot.index("<observations>obs-2</observations>")
    step_b_header_pos = cot.index("#### Step B (XOR(Step A,IN))")
    step_b_table_pos = cot.index("| Row | Step B (XOR(Step A,IN)) | Diff_B_OUT |")

    assert first_reasoning_pos < step_a_header_pos
    assert step_a_header_pos < step_a_table_pos
    assert step_a_table_pos < second_reasoning_pos < step_b_header_pos
    assert step_b_header_pos < step_b_table_pos

    after_step_b_table = cot[step_b_table_pos:]
    assert "<observations>" not in after_step_b_table
    assert "<candidates>" not in after_step_b_table
    assert "<deduction>" not in after_step_b_table

    assert len(fake_client.calls) == len(problem["v7_steps"])

    assert (
        fake_client.calls[0]["messages"][1]["content"].count("| Example | IN | OUT |")
        == 1
    )
    assert "Step A (SHL_1(IN))" in fake_client.calls[1]["messages"][1]["content"]
    assert "Diff_A_OUT" in fake_client.calls[1]["messages"][1]["content"]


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
    assert "### Final Formula" in output
    assert "### 3. Target Calculation" in output
    assert "out = XOR(SHL_1(IN),IN)" in output
    assert "Step B: `XOR(Step A,IN)` applied to target input" in output
    assert "\\boxed{11111111}" in output
