"""Evaluate batched procedural next v3 against stored current results.

This evaluator does not rerun baseline/current solvers. It reuses the saved
current procedural run artifacts and only executes v3.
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
    solve_bit_manipulation_procedural_next_v3_batch,
)
from reasoners.store_types import Problem


DEFAULT_CURRENT_RUN = (
    "logs/bit_manipulation_procedural/20260426-130611-533013-no_bitslice"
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


def _load_current_rows(run_dir: Path) -> dict[str, dict[str, object]]:
    rows_path = run_dir / "raw" / "per_problem.jsonl"
    rows_by_id: dict[str, dict[str, object]] = {}
    with rows_path.open() as f:
        for line in f:
            row = json.loads(line)
            rows_by_id[str(row["id"])] = row
    return rows_by_id


def main() -> None:
    current_run_dir = Path(os.getenv("CURRENT_PROCEDURAL_RUN_DIR", DEFAULT_CURRENT_RUN))
    current_summary_path = current_run_dir / "summary.json"
    current_rows_by_id = _load_current_rows(current_run_dir)
    current_summary = json.loads(current_summary_path.read_text())

    ts = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    run_dir = (
        Path("logs")
        / "bit_manipulation_procedural_next_v3_compare"
        / f"{ts}-no_current_rerun"
    )
    changed_dir = run_dir / "traces" / "changed_current_vs_v3"
    changed_dir.mkdir(parents=True, exist_ok=True)

    problems = [p for p in Problem.load_all() if p.category == "bit_manipulation"]
    missing = [p.id for p in problems if p.id not in current_rows_by_id]
    if missing:
        raise RuntimeError(
            "Current run rows missing problem ids; sample=" + ",".join(missing[:5])
        )

    v3_results = solve_bit_manipulation_procedural_next_v3_batch(problems)
    if len(v3_results) != len(problems):
        raise RuntimeError("v3 batch result count mismatch")

    rows: list[dict[str, object]] = []
    improved_rows: list[dict[str, object]] = []
    regressed_rows: list[dict[str, object]] = []

    mode_counts_v3: Counter[str] = Counter()
    weak_bucket_v3: dict[int, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "correct": 0}
    )

    current_correct = 0
    v3_correct = 0

    for problem, v3 in zip(problems, v3_results):
        current_row = current_rows_by_id[problem.id]
        current_pred = str(current_row.get("procedural_prediction", ""))
        current_is_correct = bool(current_row.get("procedural_correct", False))
        current_mode = str(current_row.get("mode", ""))

        v3_pred = v3.prediction
        v3_is_correct = v3_pred == problem.answer

        current_correct += int(current_is_correct)
        v3_correct += int(v3_is_correct)

        mode_counts_v3[v3.mode] += 1
        weak_count = len(v3.local_weak_bits)
        weak_bucket_v3[weak_count]["total"] += 1
        weak_bucket_v3[weak_count]["correct"] += int(v3_is_correct)

        changed = current_pred != v3_pred

        row = {
            "id": problem.id,
            "answer": problem.answer,
            "current_prediction": current_pred,
            "v3_prediction": v3_pred,
            "current_correct": current_is_correct,
            "v3_correct": v3_is_correct,
            "changed_current_vs_v3": changed,
            "current_mode": current_mode,
            "v3_mode": v3.mode,
            "current_chosen_formula": current_row.get("chosen_formula"),
            "v3_chosen_formula": v3.chosen_formula,
            "v3_local_weak_bits": list(v3.local_weak_bits),
            "v3_global_weak_bits": list(v3.global_weak_bits),
            "v3_survivors": list(v3.survivors),
        }
        rows.append(row)

        if (not current_is_correct) and v3_is_correct:
            improved_rows.append(row)
        if current_is_correct and (not v3_is_correct):
            regressed_rows.append(row)

        if changed:
            v3_trace_path = changed_dir / f"{problem.id}.v3.txt"
            current_trace_path = changed_dir / f"{problem.id}.current.txt"
            v3_trace_path.write_text((v3.trace or "") + "\n")
            current_trace_path.write_text(
                "\n".join(
                    [
                        f"id: {problem.id}",
                        f"answer: {problem.answer}",
                        f"current_prediction: {current_pred}",
                        f"current_mode: {current_mode}",
                        f"current_chosen_formula: {current_row.get('chosen_formula')}",
                        "",
                    ]
                )
            )

    total = len(problems)
    summary = {
        "run_dir": str(run_dir),
        "canonical_rerun": False,
        "current_run_source": str(current_run_dir),
        "total": total,
        "current_correct": current_correct,
        "v3_correct": v3_correct,
        "current_accuracy": current_correct / total if total else 0.0,
        "v3_accuracy": v3_correct / total if total else 0.0,
        "delta_v3_vs_current": v3_correct - current_correct,
        "improved_over_current_count": len(improved_rows),
        "regressed_from_current_count": len(regressed_rows),
        "mode_counts_v3": dict(sorted(mode_counts_v3.items())),
        "local_weak_summary_v3": build_weak_summary(
            weak_bucket_v3,
            key_name="local_weak_count",
        ),
        "current_summary_snapshot": {
            "procedural_correct": current_summary.get("procedural_correct"),
            "procedural_accuracy": current_summary.get("procedural_accuracy"),
            "mode_counts": current_summary.get("mode_counts"),
        },
    }

    write_json(run_dir / "summary.json", summary)
    write_jsonl(run_dir / "raw" / "per_problem.jsonl", rows)
    write_jsonl(run_dir / "raw" / "improved_over_current.jsonl", improved_rows)
    write_jsonl(run_dir / "raw" / "regressed_from_current.jsonl", regressed_rows)

    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
