"""Evaluate batched procedural next v7 against stored v6 results."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reasoners.bit_manipulation_procedural import (
    solve_bit_manipulation_procedural_next_v7_batch,
)
from reasoners.store_types import Problem


DEFAULT_V6_RUN = (
    "logs/bit_manipulation_procedural_next_v6_compare/"
    "20260428-213031-221512-no_v5_rerun"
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
    v6_run_dir = Path(os.getenv("V6_RUN_DIR", DEFAULT_V6_RUN))
    v6_summary_path = v6_run_dir / "summary.json"
    v6_rows_by_id = _load_rows(v6_run_dir)
    v6_summary = json.loads(v6_summary_path.read_text())

    ts = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    run_dir = (
        Path("logs")
        / "bit_manipulation_procedural_next_v7_compare"
        / f"{ts}-no_v6_rerun"
    )
    changed_dir = run_dir / "traces" / "changed_v6_vs_v7"
    changed_dir.mkdir(parents=True, exist_ok=True)

    problems = [p for p in Problem.load_all() if p.category == "bit_manipulation"]
    missing = [p.id for p in problems if p.id not in v6_rows_by_id]
    if missing:
        raise RuntimeError("V6 run rows missing ids; sample=" + ",".join(missing[:5]))

    v7_results = solve_bit_manipulation_procedural_next_v7_batch(problems)
    if len(v7_results) != len(problems):
        raise RuntimeError("v7 batch result count mismatch")

    rows: list[dict[str, object]] = []
    improved_rows: list[dict[str, object]] = []
    regressed_rows: list[dict[str, object]] = []
    changed_wrong_rows: list[dict[str, object]] = []

    mode_counts_v7: Counter[str] = Counter()
    weak_bucket_v7: dict[int, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "correct": 0}
    )
    solved_by_phase: Counter[str] = Counter()
    correct_by_phase: Counter[str] = Counter()
    wrong_by_phase: Counter[str] = Counter()

    v6_correct = 0
    v7_correct = 0

    for problem, v7 in zip(problems, v7_results):
        v6_row = v6_rows_by_id[problem.id]
        v6_pred = str(v6_row.get("v6_prediction", ""))
        v6_is_correct = bool(v6_row.get("v6_correct", False))
        v6_mode = str(v6_row.get("v6_mode", ""))
        v6_formula = v6_row.get("v6_chosen_formula")

        v7_pred = v7.prediction
        v7_is_correct = v7_pred == problem.answer
        v7_phase = int(v7.solved_phase)
        phase_label = _phase_label(v7_phase)

        v6_correct += int(v6_is_correct)
        v7_correct += int(v7_is_correct)

        mode_counts_v7[v7.mode] += 1
        weak_count = len(v7.local_weak_bits)
        weak_bucket_v7[weak_count]["total"] += 1
        weak_bucket_v7[weak_count]["correct"] += int(v7_is_correct)

        solved_by_phase[phase_label] += 1
        if v7_is_correct:
            correct_by_phase[phase_label] += 1
        else:
            wrong_by_phase[phase_label] += 1

        changed = v6_pred != v7_pred
        row = {
            "id": problem.id,
            "answer": problem.answer,
            "v6_prediction": v6_pred,
            "v7_prediction": v7_pred,
            "v6_correct": v6_is_correct,
            "v7_correct": v7_is_correct,
            "changed_v6_vs_v7": changed,
            "v6_mode": v6_mode,
            "v7_mode": v7.mode,
            "v7_solved_phase": v7_phase,
            "v7_phase_label": phase_label,
            "v6_chosen_formula": v6_formula,
            "v7_chosen_formula": v7.chosen_formula,
            "v7_local_weak_bits": list(v7.local_weak_bits),
            "v7_global_weak_bits": list(v7.global_weak_bits),
            "v7_survivors": list(v7.survivors),
        }
        rows.append(row)

        if (not v6_is_correct) and v7_is_correct:
            improved_rows.append(row)
        if v6_is_correct and (not v7_is_correct):
            regressed_rows.append(row)
        if changed and (not v7_is_correct):
            changed_wrong_rows.append(row)

        if changed:
            v7_trace_path = changed_dir / f"{problem.id}.v7.txt"
            v6_meta_path = changed_dir / f"{problem.id}.v6.txt"
            v7_trace_path.write_text((v7.trace or "") + "\n")
            v6_meta_path.write_text(
                "\n".join(
                    [
                        f"id: {problem.id}",
                        f"answer: {problem.answer}",
                        f"v6_prediction: {v6_pred}",
                        f"v6_mode: {v6_mode}",
                        f"v6_chosen_formula: {v6_formula}",
                        "",
                    ]
                )
            )

    total = len(problems)
    summary = {
        "run_dir": str(run_dir),
        "v6_rerun": False,
        "v6_run_source": str(v6_run_dir),
        "total": total,
        "v6_correct": v6_correct,
        "v7_correct": v7_correct,
        "v6_accuracy": v6_correct / total if total else 0.0,
        "v7_accuracy": v7_correct / total if total else 0.0,
        "delta_v7_vs_v6": v7_correct - v6_correct,
        "improved_over_v6_count": len(improved_rows),
        "regressed_from_v6_count": len(regressed_rows),
        "changed_wrong_count": len(changed_wrong_rows),
        "mode_counts_v7": dict(sorted(mode_counts_v7.items())),
        "solved_by_phase": dict(sorted(solved_by_phase.items())),
        "correct_by_phase": dict(sorted(correct_by_phase.items())),
        "wrong_by_phase": dict(sorted(wrong_by_phase.items())),
        "local_weak_summary_v7": build_weak_summary(
            weak_bucket_v7,
            key_name="local_weak_count",
        ),
        "v6_summary_snapshot": {
            "v6_correct": v6_summary.get("v6_correct"),
            "v6_accuracy": v6_summary.get("v6_accuracy"),
            "mode_counts_v6": v6_summary.get("mode_counts_v6"),
            "solved_by_phase": v6_summary.get("solved_by_phase"),
            "correct_by_phase": v6_summary.get("correct_by_phase"),
            "wrong_by_phase": v6_summary.get("wrong_by_phase"),
        },
    }

    write_json(run_dir / "summary.json", summary)
    write_jsonl(run_dir / "raw" / "per_problem.jsonl", rows)
    write_jsonl(run_dir / "raw" / "improved_over_v6.jsonl", improved_rows)
    write_jsonl(run_dir / "raw" / "regressed_from_v6.jsonl", regressed_rows)
    write_jsonl(run_dir / "raw" / "changed_wrong_v7.jsonl", changed_wrong_rows)

    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
