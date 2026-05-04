from __future__ import annotations

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "render_bit_manipulation_prompt.py"
SPEC = spec_from_file_location(
    "tonghuikang_render_bit_manipulation_prompt", SCRIPT_PATH
)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Unable to load module from {SCRIPT_PATH}")
render_script = module_from_spec(SPEC)
sys.modules[SPEC.name] = render_script
SPEC.loader.exec_module(render_script)


def _write_dataset(path: Path) -> None:
    path.write_text(
        '{"id": "0245b9bb", "examples": [{"input_value": "10011111", "output_value": "01100011"}, {"input_value": "11011010", "output_value": "00111111"}], "question": "10001101", "gold_answer": "00001001", "v7_formula": "XOR(SHL_4(IN),OR(SHR_3(IN),NOT(ROTL_2(IN))))", "v7_steps": [{"label": "Step A", "expression": "SHL_4(IN)"}, {"label": "Step B", "expression": "SHR_3(IN)"}, {"label": "Step C", "expression": "ROTL_2(IN)"}, {"label": "Step D", "expression": "NOT(Step C)"}, {"label": "Step E", "expression": "OR(Step B,Step D)"}, {"label": "Step F", "expression": "XOR(Step A,Step E)"}], "v7_correct": true}\n'
    )


def test_render_prompt_uses_template_fields(tmp_path: Path) -> None:
    dataset_jsonl = tmp_path / "problems.jsonl"
    _write_dataset(dataset_jsonl)
    template_path = tmp_path / "full_prompt_template.txt"
    template_path.write_text(
        "Intro\nCount={{EXAMPLE_COUNT}}\n{{EXAMPLES_BLOCK}}\nTarget={{TARGET_INPUT}}\nFormula={{V7_FORMULA}}\nSteps:\n{{V7_STEPS}}"
    )

    prompt = render_script.render_prompt(
        problem_id="0245b9bb",
        dataset_jsonl=dataset_jsonl,
        template_path=template_path,
    )

    assert prompt.startswith("Intro")
    assert "Count=2" in prompt
    assert "IN_0 = 10011111, OUT_0 = 01100011" in prompt
    assert "IN_1 = 11011010, OUT_1 = 00111111" in prompt
    assert "Target=10001101" in prompt
    assert "Formula=XOR(SHL_4(IN),OR(SHR_3(IN),NOT(ROTL_2(IN))))" in prompt
    assert "Step A = SHL_4(IN)" in prompt
    assert "Step F = XOR(Step A,Step E)" in prompt


def test_render_prompt_defaults_to_ollama_prompt_files(tmp_path: Path) -> None:
    dataset_jsonl = tmp_path / "problems.jsonl"
    _write_dataset(dataset_jsonl)
    template_path = tmp_path / "full_prompt_template.txt"
    template_path.write_text("{{SYSTEM_PROMPT}}\nTarget={{TARGET_INPUT}}")
    system_prompt_path = tmp_path / "system_prompt.txt"
    system_prompt_path.write_text("SYSTEM")

    prompt = render_script.render_prompt(
        problem_id="0245b9bb",
        dataset_jsonl=dataset_jsonl,
        system_prompt_path=system_prompt_path,
        template_path=template_path,
    )

    assert prompt == "SYSTEM\nTarget=10001101"


def test_main_writes_output_file(tmp_path: Path) -> None:
    dataset_jsonl = tmp_path / "problems.jsonl"
    _write_dataset(dataset_jsonl)
    system_prompt_path = tmp_path / "system_prompt.txt"
    system_prompt_path.write_text("SYSTEM")
    template_path = tmp_path / "full_prompt_template.txt"
    template_path.write_text("Prompt for {{TARGET_INPUT}}")
    output_path = tmp_path / "rendered" / "prompt.txt"

    exit_code = render_script.main(
        [
            "--problem",
            "0245b9bb",
            "--dataset-jsonl",
            str(dataset_jsonl),
            "--system-prompt-path",
            str(system_prompt_path),
            "--template-path",
            str(template_path),
            "--output",
            str(output_path),
        ]
    )

    assert exit_code == 0
    assert output_path.read_text() == "Prompt for 10001101"


def test_render_prompt_uses_ollama_defaults() -> None:
    assert render_script.DEFAULT_SYSTEM_PROMPT_PATH == (
        REPO_ROOT / ".ollama" / "system_prompt.txt"
    )
    assert render_script.DEFAULT_FULL_PROMPT_TEMPLATE_PATH == (
        REPO_ROOT / ".ollama" / "full_prompt_template.txt"
    )
