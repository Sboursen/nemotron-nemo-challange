from __future__ import annotations

import json
from pathlib import Path

from prompt import compose_full_prompt, load_prompt_bundle, load_system_prompt


def test_load_system_prompt_extracts_runtime_text() -> None:
    prompt = load_system_prompt()

    assert prompt.startswith("You are Proof Teacher")
    assert "You already know the correct final formula." in prompt
    assert "Execution Tree Breakdown" in prompt
    assert "\\boxed{XXXXXXXX}" in prompt
    assert "takes plain 8-bit binary strings like `00101000`" in prompt
    assert "batch calls are the default way to compute truth-table columns" in prompt
    assert (
        "Before `\\boxed{}`, you must call `bit_ops` for every provided target step."
        in prompt
    )
    assert (
        "You must not print a target-step result unless it came from the immediately preceding `bit_ops` output."
        in prompt
    )


def test_load_prompt_bundle_reads_dataset_row(tmp_path: Path) -> None:
    dataset_jsonl = tmp_path / "problems.jsonl"
    dataset_jsonl.write_text(
        json.dumps(
            {
                "id": "0245b9bb",
                "examples": [{"input_value": "10011111", "output_value": "01100011"}],
                "question": "10001101",
                "gold_answer": "00001001",
                "v7_formula": "XOR(SHL_4(IN),OR(SHR_3(IN),NOT(ROTL_2(IN))))",
                "v7_steps": [
                    {"label": "Step A", "expression": "SHL_4(IN)"},
                    {"label": "Step B", "expression": "SHR_3(IN)"},
                    {"label": "Step C", "expression": "ROTL_2(IN)"},
                    {"label": "Step D", "expression": "NOT(Step C)"},
                    {"label": "Step E", "expression": "OR(Step B,Step D)"},
                    {"label": "Step F", "expression": "XOR(Step A,Step E)"},
                ],
                "v7_correct": True,
            }
        )
        + "\n"
    )

    bundle = load_prompt_bundle("0245b9bb", dataset_jsonl=dataset_jsonl)

    assert bundle.problem_id == "0245b9bb"
    assert len(bundle.examples) == 1
    assert bundle.question == "10001101"
    assert bundle.gold_answer == "00001001"
    assert bundle.v7_formula == "XOR(SHL_4(IN),OR(SHR_3(IN),NOT(ROTL_2(IN))))"
    assert [step.label for step in bundle.v7_steps] == [
        "Step A",
        "Step B",
        "Step C",
        "Step D",
        "Step E",
        "Step F",
    ]


def test_compose_full_prompt_uses_runtime_template_fields(tmp_path: Path) -> None:
    dataset_jsonl = tmp_path / "problems.jsonl"
    dataset_jsonl.write_text(
        json.dumps(
            {
                "id": "0245b9bb",
                "examples": [
                    {"input_value": "10011111", "output_value": "01100011"},
                    {"input_value": "11011010", "output_value": "00111111"},
                ],
                "question": "10001101",
                "gold_answer": "00001001",
                "v7_formula": "XOR(SHL_4(IN),OR(SHR_3(IN),NOT(ROTL_2(IN))))",
                "v7_steps": [
                    {"label": "Step A", "expression": "SHL_4(IN)"},
                    {"label": "Step B", "expression": "SHR_3(IN)"},
                    {"label": "Step C", "expression": "ROTL_2(IN)"},
                    {"label": "Step D", "expression": "NOT(Step C)"},
                    {"label": "Step E", "expression": "OR(Step B,Step D)"},
                    {"label": "Step F", "expression": "XOR(Step A,Step E)"},
                ],
                "v7_correct": True,
            }
        )
        + "\n"
    )
    bundle = load_prompt_bundle("0245b9bb", dataset_jsonl=dataset_jsonl)
    full_prompt = compose_full_prompt(
        system_prompt="SYSTEM",
        template="{{SYSTEM_PROMPT}}\nCount={{EXAMPLE_COUNT}}\n{{EXAMPLES_BLOCK}}\nTarget={{TARGET_INPUT}}\nFormula={{V7_FORMULA}}\nSteps:\n{{V7_STEPS}}",
        bundle=bundle,
    )

    assert full_prompt.startswith("SYSTEM")
    assert "Count=2" in full_prompt
    assert "IN_0 = 10011111, OUT_0 = 01100011" in full_prompt
    assert "IN_1 = 11011010, OUT_1 = 00111111" in full_prompt
    assert "Target=10001101" in full_prompt
    assert "Formula=XOR(SHL_4(IN),OR(SHR_3(IN),NOT(ROTL_2(IN))))" in full_prompt
    assert "Step A = SHL_4(IN)" in full_prompt
    assert "Step F = XOR(Step A,Step E)" in full_prompt
