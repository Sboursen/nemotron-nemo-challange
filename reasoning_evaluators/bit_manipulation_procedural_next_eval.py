"""Compare current and next procedural bit-manipulation solvers.

This script compares three predictors:

- baseline: ``reasoners.bit_manipulation.reasoning_bit_manipulation``
- procedural_current: ``reasoners.bit_manipulation_procedural.solve_bit_manipulation_procedural``
- procedural_next: ``reasoners.bit_manipulation_procedural.solve_bit_manipulation_procedural_next``

It does not modify the behavior of existing evaluator scripts.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reasoners.bit_manipulation import reasoning_bit_manipulation
from reasoners.bit_manipulation_procedural import solve_bit_manipulation_procedural
from reasoners.bit_manipulation_procedural import solve_bit_manipulation_procedural_next
from reasoners.store_types import Problem


def extract_answer(trace: str | None) -> str:
    if not trace:
        return ""
    matches = re.findall(r"\\boxed\{([^}]*)\}", trace)
    if not matches:
        return ""
    non_empty = [match.strip() for match in matches if match.strip()]
    if non_empty:
        return non_empty[-1]
    return matches[-1].strip()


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


def main() -> None:
    allow_bit_slicing_current = os.getenv(
        "PROCEDURAL_ALLOW_BIT_SLICING", "0"
    ).lower() in {
        "1",
        "true",
        "yes",
        "on",
    }

    ts = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    mode_tag = (
        "with_bitslice_current" if allow_bit_slicing_current else "no_bitslice_current"
    )
    run_dir = (
        Path("logs") / "bit_manipulation_procedural_next_compare" / f"{ts}-{mode_tag}"
    )
    changed_dir = run_dir / "traces" / "changed_current_vs_next"
    changed_dir.mkdir(parents=True, exist_ok=True)

    problems = [
        problem
        for problem in Problem.load_all()
        if problem.category == "bit_manipulation"
    ]

    rows: list[dict[str, object]] = []
    improved_over_current_rows: list[dict[str, object]] = []
    regressed_from_current_rows: list[dict[str, object]] = []

    mode_counts_current: Counter[str] = Counter()
    mode_counts_next: Counter[str] = Counter()

    weak_bucket_current: dict[int, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "correct": 0}
    )
    weak_bucket_next: dict[int, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "correct": 0}
    )

    base_correct = 0
    procedural_current_correct = 0
    procedural_next_correct = 0

    for problem in problems:
        base_trace = reasoning_bit_manipulation(problem)
        base_pred = extract_answer(base_trace)
        base_is_correct = base_pred == problem.answer

        current = solve_bit_manipulation_procedural(
            problem,
            allow_bit_slicing=allow_bit_slicing_current,
        )
        current_pred = current.prediction
        current_trace = current.trace
        current_is_correct = current_pred == problem.answer

        nxt = solve_bit_manipulation_procedural_next(problem)
        next_pred = nxt.prediction
        next_trace = nxt.trace
        next_is_correct = next_pred == problem.answer

        if base_is_correct:
            base_correct += 1
        if current_is_correct:
            procedural_current_correct += 1
        if next_is_correct:
            procedural_next_correct += 1

        mode_counts_current[current.mode] += 1
        mode_counts_next[nxt.mode] += 1

        weak_current = len(current.local_weak_bits)
        weak_next = len(nxt.local_weak_bits)
        weak_bucket_current[weak_current]["total"] += 1
        weak_bucket_current[weak_current]["correct"] += int(current_is_correct)
        weak_bucket_next[weak_next]["total"] += 1
        weak_bucket_next[weak_next]["correct"] += int(next_is_correct)

        changed_current_vs_next = current_pred != next_pred

        row = {
            "id": problem.id,
            "answer": problem.answer,
            "base_prediction": base_pred,
            "procedural_current_prediction": current_pred,
            "procedural_next_prediction": next_pred,
            "base_correct": base_is_correct,
            "procedural_current_correct": current_is_correct,
            "procedural_next_correct": next_is_correct,
            "changed_current_vs_next": changed_current_vs_next,
            "current_mode": current.mode,
            "next_mode": nxt.mode,
            "current_local_weak_bits": list(current.local_weak_bits),
            "next_local_weak_bits": list(nxt.local_weak_bits),
            "current_global_weak_bits": list(current.global_weak_bits),
            "next_global_weak_bits": list(nxt.global_weak_bits),
            "current_chosen_formula": current.chosen_formula,
            "next_chosen_formula": nxt.chosen_formula,
            "current_survivors": list(current.survivors),
            "next_survivors": list(nxt.survivors),
        }
        rows.append(row)

        if (not current_is_correct) and next_is_correct:
            improved_over_current_rows.append(row)
        if current_is_correct and (not next_is_correct):
            regressed_from_current_rows.append(row)

        if changed_current_vs_next:
            base_path = changed_dir / f"{problem.id}.base.txt"
            current_path = changed_dir / f"{problem.id}.current.txt"
            next_path = changed_dir / f"{problem.id}.next.txt"
            base_path.write_text((base_trace or "") + "\n")
            current_path.write_text((current_trace or "") + "\n")
            next_path.write_text((next_trace or "") + "\n")

    total = len(problems)
    summary = {
        "run_dir": str(run_dir),
        "allow_bit_slicing_current": allow_bit_slicing_current,
        "next_has_bit_slicing": False,
        "total": total,
        "base_correct": base_correct,
        "procedural_current_correct": procedural_current_correct,
        "procedural_next_correct": procedural_next_correct,
        "base_accuracy": base_correct / total if total else 0.0,
        "procedural_current_accuracy": procedural_current_correct / total
        if total
        else 0.0,
        "procedural_next_accuracy": procedural_next_correct / total if total else 0.0,
        "delta_current_vs_base": procedural_current_correct - base_correct,
        "delta_next_vs_base": procedural_next_correct - base_correct,
        "delta_next_vs_current": procedural_next_correct - procedural_current_correct,
        "improved_over_current_count": len(improved_over_current_rows),
        "regressed_from_current_count": len(regressed_from_current_rows),
        "mode_counts_current": dict(sorted(mode_counts_current.items())),
        "mode_counts_next": dict(sorted(mode_counts_next.items())),
        "local_weak_summary_current": build_weak_summary(
            weak_bucket_current,
            key_name="local_weak_count",
        ),
        "local_weak_summary_next": build_weak_summary(
            weak_bucket_next,
            key_name="local_weak_count",
        ),
    }

    write_json(run_dir / "summary.json", summary)
    write_jsonl(run_dir / "raw" / "per_problem.jsonl", rows)
    write_jsonl(
        run_dir / "raw" / "improved_over_current.jsonl",
        improved_over_current_rows,
    )
    write_jsonl(
        run_dir / "raw" / "regressed_from_current.jsonl",
        regressed_from_current_rows,
    )

    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
