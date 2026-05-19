"""Investigation loader runtime surface tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from ..investigation_loader import (
    load_investigation_problems,
    select_investigation_problems,
)


def test_default_investigation_path_loads() -> None:
    problems = load_investigation_problems()
    assert problems
    assert problems[0].id == "00066667"
    assert problems[0].examples[0].input_value == "01010001"


def test_select_by_id_and_limit_are_deterministic() -> None:
    problems = load_investigation_problems()
    selected = select_investigation_problems(problems, problem_id="0031df9c")
    assert len(selected) == 1
    assert selected[0].chosen_formula == "ROTL6(IN)"
    assert [
        problem.id for problem in select_investigation_problems(problems, limit=2)
    ] == [
        "00066667",
        "000b53cf",
    ]


def test_missing_investigation_file_raises() -> None:
    with pytest.raises(FileNotFoundError, match="Investigation data file not found"):
        load_investigation_problems(Path("/missing/investigation.jsonl"))


def test_malformed_accepted_row_raises(tmp_path: Path) -> None:
    path = tmp_path / "problems.jsonl"
    path.write_text(
        '{"validated_correct": true, "formula_replay_error": null, "chosen_formula": "ROTL1(IN)"}\n',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="missing required fields"):
        load_investigation_problems(path)
