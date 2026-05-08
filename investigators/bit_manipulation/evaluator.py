"""Run the standalone v7 bit-manipulation solver and persist investigation rows."""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from investigators.bit_manipulation.solver import PhaseProgress
from investigators.bit_manipulation.solver import evaluate_formula
from investigators.bit_manipulation.solver import solve_bit_manipulation_batch
from reasoners.store_types import Problem

RUN_ROOT = Path(__file__).resolve().parents[2] / "investigations" / "bit_manipulation"


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def write_json(path: Path, payload: object) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")


def write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    ensure_parent(path)
    with path.open("w") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")


def _phase_label(phase: int) -> str:
    mapping = {
        0: "unsolved",
        1: "phase1_base",
        2: "phase2_binary",
        3: "phase3_ternary",
        4: "phase4_nested_binary",
        5: "phase5_residual",
    }
    return mapping.get(phase, "unknown")


def create_run_dir(run_name: str | None = None) -> Path:
    name = run_name or datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    run_dir = RUN_ROOT / name
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def run_investigation(run_dir: Path | None = None) -> Path:
    run_dir = run_dir or create_run_dir()
    problems = [
        problem
        for problem in Problem.load_all()
        if problem.category == "bit_manipulation"
    ]
    phase_progress_rows: list[dict[str, object]] = []

    def on_phase(progress: PhaseProgress) -> None:
        row = {
            "phase": progress.phase,
            "phase_label": progress.phase_label,
            "elapsed_seconds": progress.elapsed_seconds,
            "solved_at_phase": progress.solved_at_phase,
            "cumulative_solved": progress.cumulative_solved,
            "remaining": progress.remaining,
            "total": progress.total,
        }
        phase_progress_rows.append(row)
        print(
            " ".join(
                (
                    f"phase={progress.phase}",
                    f"label={progress.phase_label}",
                    f"solved={progress.solved_at_phase}",
                    f"cumulative={progress.cumulative_solved}/{progress.total}",
                    f"remaining={progress.remaining}",
                    f"elapsed={progress.elapsed_seconds:.2f}s",
                )
            ),
            flush=True,
        )

    print(f"run_dir={run_dir}", flush=True)
    print(f"problems={len(problems)}", flush=True)

    results = solve_bit_manipulation_batch(
        problems,
        phase_progress_callback=on_phase,
    )
    if len(results) != len(problems):
        raise RuntimeError("solver result count mismatch")

    rows: list[dict[str, object]] = []
    solved_by_phase: Counter[str] = Counter()
    correct_by_phase: Counter[str] = Counter()
    wrong_by_phase: Counter[str] = Counter()
    correct = 0
    formula_replay_matches = 0
    formula_replay_mismatches = 0
    formula_replay_errors = 0
    validated_correct = 0

    for problem, result in zip(problems, results, strict=False):
        is_correct = result.prediction == problem.answer
        replay_prediction: str | None = None
        replay_matches_prediction = False
        replay_error: str | None = None
        if result.chosen_formula is None:
            replay_error = "missing chosen_formula"
            formula_replay_errors += 1
        else:
            try:
                replay_prediction = evaluate_formula(
                    result.chosen_formula,
                    str(problem.question).strip(),
                )
                replay_matches_prediction = replay_prediction == result.prediction
                if replay_matches_prediction:
                    formula_replay_matches += 1
                else:
                    formula_replay_mismatches += 1
            except ValueError as exc:
                replay_error = str(exc)
                formula_replay_errors += 1

        is_validated_correct = is_correct and replay_matches_prediction
        phase = int(result.solved_phase)
        phase_label = _phase_label(phase)
        correct += int(is_correct)
        validated_correct += int(is_validated_correct)

        solved_by_phase[phase_label] += 1
        if is_correct:
            correct_by_phase[phase_label] += 1
        else:
            wrong_by_phase[phase_label] += 1

        row = {
            "id": problem.id,
            "examples": [example.to_payload() for example in problem.examples],
            "target": str(problem.question).strip(),
            "gold_answer": problem.answer,
            "prediction": result.prediction,
            "correct": is_correct,
            "validated_correct": is_validated_correct,
            "solved_phase": phase,
            "phase_label": phase_label,
            "chosen_formula": result.chosen_formula,
            "formula_replay_error": replay_error,
        }
        rows.append(row)

    total = len(problems)
    summary = {
        "run_dir": str(run_dir),
        "total": total,
        "correct": correct,
        "accuracy": correct / total if total else 0.0,
        "validated_correct": validated_correct,
        "validated_accuracy": validated_correct / total if total else 0.0,
        "formula_replay_matches": formula_replay_matches,
        "formula_replay_mismatches": formula_replay_mismatches,
        "formula_replay_errors": formula_replay_errors,
        "solved_by_phase": dict(sorted(solved_by_phase.items())),
        "correct_by_phase": dict(sorted(correct_by_phase.items())),
        "wrong_by_phase": dict(sorted(wrong_by_phase.items())),
        "phase_progress": phase_progress_rows,
    }

    write_json(run_dir / "summary.json", summary)
    write_jsonl(run_dir / "problems.jsonl", rows)
    return run_dir


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-name")
    args = parser.parse_args()

    run_dir = run_investigation(create_run_dir(args.run_name))
    print(run_dir)


if __name__ == "__main__":
    main()
