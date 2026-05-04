from __future__ import annotations

import json
from pathlib import Path

from build_bit_manipulation_dataset import (
    build_execution_steps,
    build_dataset,
    extract_vocabulary,
    normalize_formula,
    parse_formula,
)


def test_normalize_formula_handles_mixed_infix_and_rev() -> None:
    assert normalize_formula("AND(SHR6(IN),REV(IN))") == "AND(SHR_6(IN),REV(IN))"
    assert (
        normalize_formula(
            "AND(OR(SHL4(IN),SHR2(IN)),XOR(SHL4(IN),SHR3(IN))) XOR NOT(ROTL6(IN))"
        )
        == "XOR(AND(OR(SHL_4(IN),SHR_2(IN)),XOR(SHL_4(IN),SHR_3(IN))),NOT(ROTL_6(IN)))"
    )


def test_extract_vocabulary_uses_canonical_order() -> None:
    node = parse_formula(
        "XOR(AND(REV(IN),SHR_6(IN)),CHOICE(SHL_1(IN),ROTL_2(IN),NOT(IN)))"
    )

    assert extract_vocabulary(node) == [
        "REV",
        "SHL_1",
        "SHR_6",
        "ROTL_2",
        "NOT",
        "AND",
        "XOR",
        "CHOICE",
    ]


def test_build_execution_steps_uses_postorder_and_reuses_subexpressions() -> None:
    node = parse_formula("XOR(SHL_4(IN),OR(SHR_3(IN),NOT(ROTL_2(IN))))")

    assert [
        {"label": step.label, "expression": step.expression}
        for step in build_execution_steps(node)
    ] == [
        {"label": "Step A", "expression": "SHL_4(IN)"},
        {"label": "Step B", "expression": "SHR_3(IN)"},
        {"label": "Step C", "expression": "ROTL_2(IN)"},
        {"label": "Step D", "expression": "NOT(Step C)"},
        {"label": "Step E", "expression": "OR(Step B,Step D)"},
        {"label": "Step F", "expression": "XOR(Step A,Step E)"},
    ]


def test_build_dataset_writes_expected_rows(tmp_path: Path) -> None:
    problems_dir = tmp_path / "problems"
    problems_dir.mkdir()
    (problems_dir / "000b53cf.jsonl").write_text(
        json.dumps(
            {
                "id": "000b53cf",
                "category": "bit_manipulation",
                "prompt": "unused",
                "answer": "01000011",
                "examples": [
                    {"input_value": "00000000", "output_value": "11111111"},
                    {"input_value": "11111111", "output_value": "00000000"},
                ],
                "question": "11100000",
            }
        )
    )
    (problems_dir / "a916a770.jsonl").write_text(
        json.dumps(
            {
                "id": "a916a770",
                "category": "bit_manipulation",
                "prompt": "unused",
                "answer": "00010010",
                "examples": [{"input_value": "00010010", "output_value": "01001000"}],
                "question": "01001000",
            }
        )
    )
    (problems_dir / "not_in_scope.jsonl").write_text(
        json.dumps(
            {
                "id": "not_in_scope",
                "category": "other",
                "prompt": "unused",
                "answer": "00000000",
                "examples": [],
                "question": "00000000",
            }
        )
    )

    solver_log_jsonl = tmp_path / "per_problem.jsonl"
    solver_log_jsonl.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "id": "a916a770",
                        "v7_chosen_formula": "AND(SHR6(IN),REV(IN))",
                        "v7_correct": True,
                    }
                ),
                json.dumps(
                    {
                        "id": "000b53cf",
                        "v7_chosen_formula": "CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))",
                        "v7_correct": False,
                    }
                ),
            ]
        )
        + "\n"
    )

    output_jsonl = tmp_path / "reasoning" / "bit_manipulation" / "problems.jsonl"
    rows = build_dataset(
        problems_dir=problems_dir,
        solver_log_jsonl=solver_log_jsonl,
        output_jsonl=output_jsonl,
        expected_row_count=2,
    )

    assert [row["id"] for row in rows] == ["000b53cf", "a916a770"]
    assert rows[0] == {
        "id": "000b53cf",
        "examples": [
            {"input_value": "00000000", "output_value": "11111111"},
            {"input_value": "11111111", "output_value": "00000000"},
        ],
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
    assert rows[1]["v7_formula"] == "AND(SHR_6(IN),REV(IN))"
    assert rows[1]["v7_steps"] == [
        {"label": "Step A", "expression": "SHR_6(IN)"},
        {"label": "Step B", "expression": "REV(IN)"},
        {"label": "Step C", "expression": "AND(Step A,Step B)"},
    ]
    assert [json.loads(line) for line in output_jsonl.read_text().splitlines()] == rows
