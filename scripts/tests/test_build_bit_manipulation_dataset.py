from __future__ import annotations

import json
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "build_bit_manipulation_dataset.py"
SPEC = spec_from_file_location(
    "tonghuikang_build_bit_manipulation_dataset", SCRIPT_PATH
)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Unable to load module from {SCRIPT_PATH}")
builder = module_from_spec(SPEC)
sys.modules[SPEC.name] = builder
SPEC.loader.exec_module(builder)


def test_normalize_formula_handles_plan_examples() -> None:
    cases = [
        ("ROTL6(IN)", "ROTL_6(IN)"),
        ("XOR(SHL4(IN),ROTL1(IN))", "XOR(SHL_4(IN),ROTL_1(IN))"),
        (
            "CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))",
            "CHOICE(SHL_1(IN),SHR_1(IN),ROTL_2(IN))",
        ),
        (
            "OR(SHR3(IN),XOR(ROTL1(IN),NOT(SHL3(IN))))",
            "OR(SHR_3(IN),XOR(ROTL_1(IN),NOT(SHL_3(IN))))",
        ),
        (
            "AND(OR(SHL4(IN),SHR2(IN)),XOR(SHL4(IN),SHR3(IN))) XOR NOT(ROTL6(IN))",
            "XOR(AND(OR(SHL_4(IN),SHR_2(IN)),XOR(SHL_4(IN),SHR_3(IN))),NOT(ROTL_6(IN)))",
        ),
        ("AND(SHR6(IN),REV(IN))", "AND(SHR_6(IN),REV(IN))"),
        ("NOT(ZERO)(IN)", "NOT(ZERO)"),
    ]

    for raw_formula, normalized_formula in cases:
        assert builder.normalize_formula(raw_formula) == normalized_formula


def test_extract_vocabulary_orders_and_deduplicates() -> None:
    formula = builder.parse_formula("XOR(SHL_4(IN),OR(SHR_3(IN),NOT(ROTL_2(IN))))")
    assert builder.extract_vocabulary(formula) == [
        "SHL_4",
        "SHR_3",
        "ROTL_2",
        "NOT",
        "OR",
        "XOR",
    ]

    rev_formula = builder.parse_formula("AND(SHR_6(IN),REV(IN))")
    assert builder.extract_vocabulary(rev_formula) == ["REV", "SHR_6", "AND"]

    constant_formula = builder.parse_formula("NOT(ZERO)")
    assert builder.extract_vocabulary(constant_formula) == ["NOT"]


def test_build_execution_steps_uses_postorder_labels() -> None:
    formula = builder.parse_formula("XOR(SHL_4(IN),OR(SHR_3(IN),NOT(ROTL_2(IN))))")

    assert [
        {"label": step.label, "expression": step.expression}
        for step in builder.build_execution_steps(formula)
    ] == [
        {"label": "Step A", "expression": "SHL_4(IN)"},
        {"label": "Step B", "expression": "SHR_3(IN)"},
        {"label": "Step C", "expression": "ROTL_2(IN)"},
        {"label": "Step D", "expression": "NOT(Step C)"},
        {"label": "Step E", "expression": "OR(Step B,Step D)"},
        {"label": "Step F", "expression": "XOR(Step A,Step E)"},
    ]


def test_build_dataset_writes_expected_row_shape(tmp_path: Path) -> None:
    problems_dir = tmp_path / "problems"
    problems_dir.mkdir()
    (problems_dir / "b.jsonl").write_text(
        json.dumps(
            {
                "id": "b",
                "category": "bit_manipulation",
                "prompt": "unused",
                "answer": "00000000",
                "examples": [{"input_value": "11111111", "output_value": "00000000"}],
                "question": "10101010",
            }
        )
    )
    (problems_dir / "a.jsonl").write_text(
        json.dumps(
            {
                "id": "a",
                "category": "bit_manipulation",
                "prompt": "unused",
                "answer": "01000011",
                "examples": [{"input_value": "10001110", "output_value": "00100110"}],
                "question": "11100000",
            }
        )
    )

    solver_log_jsonl = tmp_path / "per_problem.jsonl"
    solver_log_jsonl.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "id": "b",
                        "v7_chosen_formula": "AND(SHR6(IN),REV(IN))",
                        "v7_correct": True,
                    }
                ),
                json.dumps(
                    {
                        "id": "a",
                        "v7_chosen_formula": "CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))",
                        "v7_correct": False,
                    }
                ),
            ]
        )
        + "\n"
    )

    output_jsonl = tmp_path / "reasoning" / "bit_manipulation" / "problems.jsonl"
    rows = builder.build_dataset(
        problems_dir=problems_dir,
        solver_log_jsonl=solver_log_jsonl,
        output_jsonl=output_jsonl,
        expected_row_count=2,
    )

    assert [row["id"] for row in rows] == ["a", "b"]
    emitted_rows = [json.loads(line) for line in output_jsonl.read_text().splitlines()]
    assert emitted_rows[0] == {
        "id": "a",
        "examples": [{"input_value": "10001110", "output_value": "00100110"}],
        "question": "11100000",
        "gold_answer": "01000011",
        "v7_formula": "CHOICE(SHL_1(IN),SHR_1(IN),ROTL_2(IN))",
        "v7_steps": [
            {"label": "Step A", "expression": "SHL_1(IN)"},
            {"label": "Step B", "expression": "SHR_1(IN)"},
            {"label": "Step C", "expression": "ROTL_2(IN)"},
            {"label": "Step D", "expression": "CHOICE(Step A,Step B,Step C)"},
        ],
        "v7_correct": False,
    }
    assert set(emitted_rows[0]) == {
        "id",
        "examples",
        "question",
        "gold_answer",
        "v7_formula",
        "v7_steps",
        "v7_correct",
    }
    assert emitted_rows[1]["v7_formula"] == "AND(SHR_6(IN),REV(IN))"
    assert emitted_rows[1]["v7_steps"] == [
        {"label": "Step A", "expression": "SHR_6(IN)"},
        {"label": "Step B", "expression": "REV(IN)"},
        {"label": "Step C", "expression": "AND(Step A,Step B)"},
    ]
