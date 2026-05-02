"""Evaluate batched procedural next v6 against stored v5 results."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reasoners.bit_manipulation_procedural import (
    solve_bit_manipulation_procedural_next_v6_batch,
)
from reasoners.store_types import Problem


DEFAULT_V5_RUN = (
    "logs/bit_manipulation_procedural_next_v5_compare/"
    "20260427-152154-464443-no_v3_rerun"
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


def main() -> None:
    v5_run_dir = Path(os.getenv("V5_RUN_DIR", DEFAULT_V5_RUN))
    v5_summary_path = v5_run_dir / "summary.json"
    v5_rows_by_id = _load_rows(v5_run_dir)
    v5_summary = json.loads(v5_summary_path.read_text())

    ts = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    run_dir = (
        Path("logs")
        / "bit_manipulation_procedural_next_v6_compare"
        / f"{ts}-no_v5_rerun"
    )
    changed_dir = run_dir / "traces" / "changed_v5_vs_v6"
    changed_dir.mkdir(parents=True, exist_ok=True)

    problems = [p for p in Problem.load_all() if p.category == "bit_manipulation"]
    missing = [p.id for p in problems if p.id not in v5_rows_by_id]
    if missing:
        raise RuntimeError("V5 run rows missing ids; sample=" + ",".join(missing[:5]))

    v6_results = solve_bit_manipulation_procedural_next_v6_batch(problems)
    if len(v6_results) != len(problems):
        raise RuntimeError("v6 batch result count mismatch")

    rows: list[dict[str, object]] = []
    improved_rows: list[dict[str, object]] = []
    regressed_rows: list[dict[str, object]] = []
    changed_wrong_rows: list[dict[str, object]] = []

    mode_counts_v6: Counter[str] = Counter()
    weak_bucket_v6: dict[int, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "correct": 0}
    )
    solved_by_phase: Counter[str] = Counter()
    correct_by_phase: Counter[str] = Counter()
    wrong_by_phase: Counter[str] = Counter()

    v5_correct = 0
    v6_correct = 0

    for problem, v6 in zip(problems, v6_results):
        v5_row = v5_rows_by_id[problem.id]
        v5_pred = str(v5_row.get("v5_prediction", ""))
        v5_is_correct = bool(v5_row.get("v5_correct", False))
        v5_mode = str(v5_row.get("v5_mode", ""))
        v5_formula = v5_row.get("v5_chosen_formula")

        v6_pred = v6.prediction
        v6_is_correct = v6_pred == problem.answer
        v6_phase = int(v6.solved_phase)
        phase_label = _phase_label(v6_phase)

        v5_correct += int(v5_is_correct)
        v6_correct += int(v6_is_correct)

        mode_counts_v6[v6.mode] += 1
        weak_count = len(v6.local_weak_bits)
        weak_bucket_v6[weak_count]["total"] += 1
        weak_bucket_v6[weak_count]["correct"] += int(v6_is_correct)

        solved_by_phase[phase_label] += 1
        if v6_is_correct:
            correct_by_phase[phase_label] += 1
        else:
            wrong_by_phase[phase_label] += 1

        changed = v5_pred != v6_pred
        row = {
            "id": problem.id,
            "answer": problem.answer,
            "v5_prediction": v5_pred,
            "v6_prediction": v6_pred,
            "v5_correct": v5_is_correct,
            "v6_correct": v6_is_correct,
            "changed_v5_vs_v6": changed,
            "v5_mode": v5_mode,
            "v6_mode": v6.mode,
            "v6_solved_phase": v6_phase,
            "v6_phase_label": phase_label,
            "v5_chosen_formula": v5_formula,
            "v6_chosen_formula": v6.chosen_formula,
            "v6_local_weak_bits": list(v6.local_weak_bits),
            "v6_global_weak_bits": list(v6.global_weak_bits),
            "v6_survivors": list(v6.survivors),
        }
        rows.append(row)

        if (not v5_is_correct) and v6_is_correct:
            improved_rows.append(row)
        if v5_is_correct and (not v6_is_correct):
            regressed_rows.append(row)
        if changed and (not v6_is_correct):
            changed_wrong_rows.append(row)

        if changed:
            v6_trace_path = changed_dir / f"{problem.id}.v6.txt"
            v5_meta_path = changed_dir / f"{problem.id}.v5.txt"
            v6_trace_path.write_text((v6.trace or "") + "\n")
            v5_meta_path.write_text(
                "\n".join(
                    [
                        f"id: {problem.id}",
                        f"answer: {problem.answer}",
                        f"v5_prediction: {v5_pred}",
                        f"v5_mode: {v5_mode}",
                        f"v5_chosen_formula: {v5_formula}",
                        "",
                    ]
                )
            )

    total = len(problems)
    summary = {
        "run_dir": str(run_dir),
        "v5_rerun": False,
        "v5_run_source": str(v5_run_dir),
        "total": total,
        "v5_correct": v5_correct,
        "v6_correct": v6_correct,
        "v5_accuracy": v5_correct / total if total else 0.0,
        "v6_accuracy": v6_correct / total if total else 0.0,
        "delta_v6_vs_v5": v6_correct - v5_correct,
        "improved_over_v5_count": len(improved_rows),
        "regressed_from_v5_count": len(regressed_rows),
        "changed_wrong_count": len(changed_wrong_rows),
        "mode_counts_v6": dict(sorted(mode_counts_v6.items())),
        "solved_by_phase": dict(sorted(solved_by_phase.items())),
        "correct_by_phase": dict(sorted(correct_by_phase.items())),
        "wrong_by_phase": dict(sorted(wrong_by_phase.items())),
        "local_weak_summary_v6": build_weak_summary(
            weak_bucket_v6,
            key_name="local_weak_count",
        ),
        "v5_summary_snapshot": {
            "v5_correct": v5_summary.get("v5_correct"),
            "v5_accuracy": v5_summary.get("v5_accuracy"),
            "mode_counts_v5": v5_summary.get("mode_counts_v5"),
            "solved_by_phase": v5_summary.get("solved_by_phase"),
            "correct_by_phase": v5_summary.get("correct_by_phase"),
            "wrong_by_phase": v5_summary.get("wrong_by_phase"),
        },
    }

    write_json(run_dir / "summary.json", summary)
    write_jsonl(run_dir / "raw" / "per_problem.jsonl", rows)
    write_jsonl(run_dir / "raw" / "improved_over_v5.jsonl", improved_rows)
    write_jsonl(run_dir / "raw" / "regressed_from_v5.jsonl", regressed_rows)
    write_jsonl(run_dir / "raw" / "changed_wrong_v6.jsonl", changed_wrong_rows)

    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
