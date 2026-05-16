"""Load and filter investigation rows from the bit manipulation dataset."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_PATH = (
    Path(__file__).resolve().parents[1]
    / "investigations"
    / "bit_manipulation"
    / "problems.jsonl"
)


@dataclass(frozen=True)
class InvestigationRow:
    """A single validated investigation row."""

    id: str
    examples: list[dict[str, str]]
    target: str
    gold_answer: str
    phase_label: str
    chosen_formula: str


def _is_valid_row(row: dict[str, Any]) -> bool:
    return bool(
        row.get("validated_correct")
        and row.get("chosen_formula")
        and row.get("formula_replay_error") is None
    )


def _normalize_row(row: dict[str, Any]) -> InvestigationRow:
    return InvestigationRow(
        id=row["id"],
        examples=row["examples"],
        target=row["target"],
        gold_answer=row["gold_answer"],
        phase_label=row["phase_label"],
        chosen_formula=row["chosen_formula"],
    )


def load_investigation_rows(
    path: Path = DEFAULT_PATH,
) -> list[InvestigationRow]:
    """Load validated investigation rows from a JSONL file.

    Filters to rows where:
    - ``validated_correct`` is truthy
    - ``chosen_formula`` is present
    - ``formula_replay_error`` is ``None``
    """
    if not path.exists():
        raise FileNotFoundError(f"Investigation data file not found: {path}")

    rows: list[InvestigationRow] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            raw = json.loads(line)
            if _is_valid_row(raw):
                rows.append(_normalize_row(raw))
    return rows
