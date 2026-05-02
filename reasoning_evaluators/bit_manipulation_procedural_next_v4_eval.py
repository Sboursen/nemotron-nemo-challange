"""Evaluate batched procedural next v4 against stored v3 results.

This evaluator does not rerun baseline/current/v3 solvers. It reuses a saved
v3 compare run and executes only v4.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reasoners.bit_manipulation_procedural import (
    solve_bit_manipulation_procedural_next_v4_batch,
)
from reasoners.store_types import Problem


DEFAULT_V3_RUN = (
    "logs/bit_manipulation_procedural_next_v3_compare/"
    "20260427-132323-434958-no_current_rerun"
)


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def write_json(path: Path, payload: object) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")


def write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    ensure_parent(path)
    with path.open("w") as f:
        for row in rows:
            f.write(json.dumps(row, sort_keys=True) + "\n")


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


def _load_rows(run_dir: Path) -> dict[str, dict[str, object]]:
    rows_path = run_dir / "raw" / "per_problem.jsonl"
    rows_by_id: dict[str, dict[str, object]] = {}
    with rows_path.open() as f:
        for line in f:
            row = json.loads(line)
            rows_by_id[str(row["id"])] = row
    return rows_by_id


def _infer_v4_solved_phase(*, trace: str | None, mode: str) -> int:
    if mode == "unsolved":
        return 0
    text = trace or ""
    if "Found residual template" in text:
        return 5

    skipped = text.count("Skipped: exact earlier-phase rule already found.")
    if skipped == 4:
        return 1
    if skipped == 3:
        return 2
    if skipped == 2:
        return 3
    if skipped == 1:
        return 4
    return 0


def _phase_label(phase: int) -> str:
    mapping = {
        0: "unsolved",
        1: "phase1_base",
        2: "phase2_binary",
        3: "phase3_ternary",
        4: "phase4_hybrid",
        5: "phase5_residual",
    }
    return mapping.get(phase, "unknown")


def main() -> None:
    v3_run_dir = Path(os.getenv("V3_RUN_DIR", DEFAULT_V3_RUN))
    v3_summary_path = v3_run_dir / "summary.json"
    v3_rows_by_id = _load_rows(v3_run_dir)
    v3_summary = json.loads(v3_summary_path.read_text())

    ts = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    run_dir = (
        Path("logs")
        / "bit_manipulation_procedural_next_v4_compare"
        / f"{ts}-no_v3_rerun"
    )
    changed_dir = run_dir / "traces" / "changed_v3_vs_v4"
    changed_dir.mkdir(parents=True, exist_ok=True)

    problems = [p for p in Problem.load_all() if p.category == "bit_manipulation"]
    missing = [p.id for p in problems if p.id not in v3_rows_by_id]
    if missing:
        raise RuntimeError("V3 run rows missing ids; sample=" + ",".join(missing[:5]))

    v4_results = solve_bit_manipulation_procedural_next_v4_batch(problems)
    if len(v4_results) != len(problems):
        raise RuntimeError("v4 batch result count mismatch")

    rows: list[dict[str, object]] = []
    improved_rows: list[dict[str, object]] = []
    regressed_rows: list[dict[str, object]] = []

    mode_counts_v4: Counter[str] = Counter()
    weak_bucket_v4: dict[int, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "correct": 0}
    )

    solved_by_phase: Counter[str] = Counter()
    correct_by_phase: Counter[str] = Counter()
    wrong_by_phase: Counter[str] = Counter()

    v3_correct = 0
    v4_correct = 0

    for problem, v4 in zip(problems, v4_results):
        v3_row = v3_rows_by_id[problem.id]
        v3_pred = str(v3_row.get("v3_prediction", ""))
        v3_is_correct = bool(v3_row.get("v3_correct", False))
        v3_mode = str(v3_row.get("v3_mode", ""))
        v3_formula = v3_row.get("v3_chosen_formula")

        v4_pred = v4.prediction
        v4_is_correct = v4_pred == problem.answer
        v4_phase = _infer_v4_solved_phase(trace=v4.trace, mode=v4.mode)
        phase_label = _phase_label(v4_phase)

        v3_correct += int(v3_is_correct)
        v4_correct += int(v4_is_correct)

        mode_counts_v4[v4.mode] += 1
        weak_count = len(v4.local_weak_bits)
        weak_bucket_v4[weak_count]["total"] += 1
        weak_bucket_v4[weak_count]["correct"] += int(v4_is_correct)

        solved_by_phase[phase_label] += 1
        if v4_is_correct:
            correct_by_phase[phase_label] += 1
        else:
            wrong_by_phase[phase_label] += 1

        changed = v3_pred != v4_pred
        row = {
            "id": problem.id,
            "answer": problem.answer,
            "v3_prediction": v3_pred,
            "v4_prediction": v4_pred,
            "v3_correct": v3_is_correct,
            "v4_correct": v4_is_correct,
            "changed_v3_vs_v4": changed,
            "v3_mode": v3_mode,
            "v4_mode": v4.mode,
            "v4_solved_phase": v4_phase,
            "v4_phase_label": phase_label,
            "v3_chosen_formula": v3_formula,
            "v4_chosen_formula": v4.chosen_formula,
            "v4_local_weak_bits": list(v4.local_weak_bits),
            "v4_global_weak_bits": list(v4.global_weak_bits),
            "v4_survivors": list(v4.survivors),
        }
        rows.append(row)

        if (not v3_is_correct) and v4_is_correct:
            improved_rows.append(row)
        if v3_is_correct and (not v4_is_correct):
            regressed_rows.append(row)

        if changed:
            v4_trace_path = changed_dir / f"{problem.id}.v4.txt"
            v3_meta_path = changed_dir / f"{problem.id}.v3.txt"
            v4_trace_path.write_text((v4.trace or "") + "\n")
            v3_meta_path.write_text(
                "\n".join(
                    [
                        f"id: {problem.id}",
                        f"answer: {problem.answer}",
                        f"v3_prediction: {v3_pred}",
                        f"v3_mode: {v3_mode}",
                        f"v3_chosen_formula: {v3_formula}",
                        "",
                    ]
                )
            )

    total = len(problems)
    summary = {
        "run_dir": str(run_dir),
        "v3_rerun": False,
        "v3_run_source": str(v3_run_dir),
        "total": total,
        "v3_correct": v3_correct,
        "v4_correct": v4_correct,
        "v3_accuracy": v3_correct / total if total else 0.0,
        "v4_accuracy": v4_correct / total if total else 0.0,
        "delta_v4_vs_v3": v4_correct - v3_correct,
        "improved_over_v3_count": len(improved_rows),
        "regressed_from_v3_count": len(regressed_rows),
        "mode_counts_v4": dict(sorted(mode_counts_v4.items())),
        "solved_by_phase": dict(sorted(solved_by_phase.items())),
        "correct_by_phase": dict(sorted(correct_by_phase.items())),
        "wrong_by_phase": dict(sorted(wrong_by_phase.items())),
        "local_weak_summary_v4": build_weak_summary(
            weak_bucket_v4,
            key_name="local_weak_count",
        ),
        "v3_summary_snapshot": {
            "v3_correct": v3_summary.get("v3_correct"),
            "v3_accuracy": v3_summary.get("v3_accuracy"),
            "mode_counts_v3": v3_summary.get("mode_counts_v3"),
        },
    }

    write_json(run_dir / "summary.json", summary)
    write_jsonl(run_dir / "raw" / "per_problem.jsonl", rows)
    write_jsonl(run_dir / "raw" / "improved_over_v3.jsonl", improved_rows)
    write_jsonl(run_dir / "raw" / "regressed_from_v3.jsonl", regressed_rows)

    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
