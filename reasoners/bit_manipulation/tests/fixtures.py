"""Behavior-test helpers for canonical bit-manipulation fixtures."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from reasoners.store_types import Example, Problem

REQUIRED_FIXTURE_IDS = (
    "0031df9c",
    "00066667",
    "000b53cf",
    "01d894fb",
    "004ef7c7",
    "01e395d0",
    "0ec17d2e",
)

REPO_ROOT = Path(__file__).resolve().parents[3]
CANONICAL_PROBLEMS_JSONL = (
    REPO_ROOT / "investigations" / "bit_manipulation" / "problems.jsonl"
)


def load_required_fixture_payloads() -> dict[str, dict[str, Any]]:
    payloads: dict[str, dict[str, Any]] = {}
    with CANONICAL_PROBLEMS_JSONL.open() as handle:
        for line in handle:
            payload = json.loads(line)
            problem_id = payload.get("id")
            if problem_id in REQUIRED_FIXTURE_IDS:
                payloads[problem_id] = payload

    missing = set(REQUIRED_FIXTURE_IDS) - set(payloads)
    if missing:
        raise AssertionError(f"Missing required fixture ids: {sorted(missing)}")
    return payloads


def problem_from_fixture_payload(payload: dict[str, Any]) -> Problem:
    examples = [
        Example(
            input_value=str(example["input_value"]),
            output_value=str(example["output_value"]),
        )
        for example in payload["examples"]
    ]
    return Problem(
        id=str(payload["id"]),
        category="bit_manipulation",
        examples=examples,
        question=str(payload["target"]),
        answer=str(payload.get("gold_answer", "")),
    )


def assert_exactly_one_boxed_answer(output: str | None, expected_answer: str) -> None:
    assert output is not None
    assert re.findall(r"\\boxed\{([^{}]+)\}", output) == [expected_answer]
