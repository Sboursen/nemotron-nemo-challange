"""Run the standalone v7 bit-manipulation solver and persist investigation rows."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from investigators.bit_manipulation.solver import PhaseProgress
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


def build_weak_summary(
    bucket: dict[int, dict[str, int]], *, key_name: str
) -> list[dict[str, object]]:
    summary: list[dict[str, object]] = []
    for weak_count in sorted(bucket):
        item = bucket[weak_count]
        total = item["total"]
        correct = item["correct"]
        summary.append(
            {
                key_name: weak_count,
                "total": total,
                "correct": correct,
                "accuracy": correct / total if total else 0.0,
            }
        )
    return summary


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
    mode_counts: Counter[str] = Counter()
    weak_bucket: dict[int, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "correct": 0}
    )
    solved_by_phase: Counter[str] = Counter()
    correct_by_phase: Counter[str] = Counter()
    wrong_by_phase: Counter[str] = Counter()
    correct = 0

    for problem, result in zip(problems, results, strict=False):
        is_correct = result.prediction == problem.answer
        phase = int(result.solved_phase)
        phase_label = _phase_label(phase)
        correct += int(is_correct)
        mode_counts[result.mode] += 1

        weak_count = len(result.local_weak_bits)
        weak_bucket[weak_count]["total"] += 1
        weak_bucket[weak_count]["correct"] += int(is_correct)

        solved_by_phase[phase_label] += 1
        if is_correct:
            correct_by_phase[phase_label] += 1
        else:
            wrong_by_phase[phase_label] += 1

        row = {
            "id": problem.id,
            "answer": problem.answer,
            "prediction": result.prediction,
            "correct": is_correct,
            "mode": result.mode,
            "solved_phase": phase,
            "phase_label": phase_label,
            "chosen_formula": result.chosen_formula,
            "local_weak_bits": list(result.local_weak_bits),
            "global_weak_bits": list(result.global_weak_bits),
            "survivors": list(result.survivors),
        }
        rows.append(row)

    total = len(problems)
    summary = {
        "run_dir": str(run_dir),
        "total": total,
        "correct": correct,
        "accuracy": correct / total if total else 0.0,
        "mode_counts": dict(sorted(mode_counts.items())),
        "solved_by_phase": dict(sorted(solved_by_phase.items())),
        "correct_by_phase": dict(sorted(correct_by_phase.items())),
        "wrong_by_phase": dict(sorted(wrong_by_phase.items())),
        "phase_progress": phase_progress_rows,
        "local_weak_summary": build_weak_summary(
            weak_bucket, key_name="local_weak_count"
        ),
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
