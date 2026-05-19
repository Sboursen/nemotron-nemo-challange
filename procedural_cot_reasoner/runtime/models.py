"""Runtime-private DTOs for investigation execution."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ..pipeline import StepInput


@dataclass(frozen=True)
class InvestigationExample:
    input_value: str
    output_value: str


@dataclass(frozen=True)
class InvestigationProblem:
    id: str
    examples: list[InvestigationExample]
    target: str
    gold_answer: str
    phase_label: str
    chosen_formula: str
    original_prompt: str | None = None


@dataclass(frozen=True)
class RuntimeProblemRequest:
    problem_id: str
    target_input: str
    steps: list[StepInput]
    final_formula: str
    target_value: str
    final_answer: str
    original_prompt: str | None = None


@dataclass(frozen=True)
class BatchRunSummary:
    batch_id: str
    batch_dir: Path
    attempted: int
    succeeded: int
    failed: int
    run_summary_path: Path
    problems_with_cot_path: Path
