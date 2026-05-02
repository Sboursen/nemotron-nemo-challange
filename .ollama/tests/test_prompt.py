from __future__ import annotations

import json
from pathlib import Path

from prompt import compose_full_prompt, load_prompt_bundle, load_system_prompt


def test_load_system_prompt_extracts_runtime_text() -> None:
    prompt = load_system_prompt()

    assert prompt.startswith(
        "You are a specialized 8-bit bit-manipulation reasoning agent."
    )
    assert "Your ENTIRE response must be:" in prompt
    assert "\\boxed{XXXXXXXX}" in prompt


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
                "v7_vocabulary": ["SHL_4", "SHR_3", "ROTL_2", "NOT", "OR", "XOR"],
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
    assert bundle.v7_vocabulary == ("SHL_4", "SHR_3", "ROTL_2", "NOT", "OR", "XOR")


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
                "v7_vocabulary": ["SHL_4", "SHR_3", "ROTL_2", "NOT", "OR", "XOR"],
                "v7_correct": True,
            }
        )
        + "\n"
    )
    bundle = load_prompt_bundle("0245b9bb", dataset_jsonl=dataset_jsonl)
    full_prompt = compose_full_prompt(
        system_prompt="SYSTEM",
        template="{{SYSTEM_PROMPT}}\nCount={{EXAMPLE_COUNT}}\n{{EXAMPLES_BLOCK}}\nTarget={{TARGET_INPUT}}\nOps={{V7_VOCABULARY}}",
        bundle=bundle,
    )

    assert full_prompt.startswith("SYSTEM")
    assert "Count=2" in full_prompt
    assert "IN_0 = 0b10011111, OUT_0 = 0b01100011" in full_prompt
    assert "IN_1 = 0b11011010, OUT_1 = 0b00111111" in full_prompt
    assert "Target=0b10001101" in full_prompt
    assert "Ops=SHL_4, SHR_3, ROTL_2, NOT, OR, XOR" in full_prompt
    assert bundle.v7_formula not in full_prompt
