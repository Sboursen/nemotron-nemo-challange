"""Evaluate procedural bit-manipulation solver.

This script compares:
- baseline: reasoners.bit_manipulation.reasoning_bit_manipulation
- procedural: reasoners.bit_manipulation_procedural.solve_bit_manipulation_procedural

It writes raw logs to logs/bit_manipulation_procedural/<run_id>/.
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


def main() -> None:
    allow_bit_slicing = os.getenv("PROCEDURAL_ALLOW_BIT_SLICING", "0").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }

    ts = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    mode_tag = "with_bitslice" if allow_bit_slicing else "no_bitslice"
    run_dir = Path("logs") / "bit_manipulation_procedural" / f"{ts}-{mode_tag}"
    traces_changed_dir = run_dir / "traces" / "changed_predictions"
    traces_changed_dir.mkdir(parents=True, exist_ok=True)

    problems = [
        problem
        for problem in Problem.load_all()
        if problem.category == "bit_manipulation"
    ]

    rows: list[dict[str, object]] = []
    improved_rows: list[dict[str, object]] = []
    regressed_rows: list[dict[str, object]] = []

    mode_counts: Counter[str] = Counter()
    local_weak_bucket: dict[int, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "base_correct": 0, "procedural_correct": 0}
    )

    base_correct = 0
    procedural_correct = 0

    for problem in problems:
        base_trace = reasoning_bit_manipulation(problem)
        base_pred = extract_answer(base_trace)
        base_is_correct = base_pred == problem.answer

        procedural = solve_bit_manipulation_procedural(
            problem,
            allow_bit_slicing=allow_bit_slicing,
        )
        procedural_pred = procedural.prediction
        procedural_trace = procedural.trace
        procedural_is_correct = procedural_pred == problem.answer

        if base_is_correct:
            base_correct += 1
        if procedural_is_correct:
            procedural_correct += 1

        local_weak_count = len(procedural.local_weak_bits)
        local_weak_bucket[local_weak_count]["total"] += 1
        local_weak_bucket[local_weak_count]["base_correct"] += int(base_is_correct)
        local_weak_bucket[local_weak_count]["procedural_correct"] += int(
            procedural_is_correct
        )

        mode_counts[procedural.mode] += 1
        changed_prediction = base_pred != procedural_pred

        row = {
            "id": problem.id,
            "answer": problem.answer,
            "base_prediction": base_pred,
            "procedural_prediction": procedural_pred,
            "base_correct": base_is_correct,
            "procedural_correct": procedural_is_correct,
            "changed_prediction": changed_prediction,
            "mode": procedural.mode,
            "local_weak_bits": list(procedural.local_weak_bits),
            "global_weak_bits": list(procedural.global_weak_bits),
            "survivors": list(procedural.survivors),
            "chosen_formula": procedural.chosen_formula,
        }
        rows.append(row)

        if (not base_is_correct) and procedural_is_correct:
            improved_rows.append(row)
        if base_is_correct and (not procedural_is_correct):
            regressed_rows.append(row)

        if changed_prediction:
            base_path = traces_changed_dir / f"{problem.id}.base.txt"
            procedural_path = traces_changed_dir / f"{problem.id}.procedural.txt"
            base_path.write_text((base_trace or "") + "\n")
            procedural_path.write_text((procedural_trace or "") + "\n")

    total = len(problems)
    weak_summary: list[dict[str, object]] = []
    for weak_count in sorted(local_weak_bucket):
        item = local_weak_bucket[weak_count]
        bucket_total = item["total"]
        weak_summary.append(
            {
                "local_weak_count": weak_count,
                "total": bucket_total,
                "base_correct": item["base_correct"],
                "procedural_correct": item["procedural_correct"],
                "base_accuracy": item["base_correct"] / bucket_total
                if bucket_total
                else 0.0,
                "procedural_accuracy": item["procedural_correct"] / bucket_total
                if bucket_total
                else 0.0,
            }
        )

    summary = {
        "run_dir": str(run_dir),
        "allow_bit_slicing": allow_bit_slicing,
        "total": total,
        "base_correct": base_correct,
        "procedural_correct": procedural_correct,
        "base_accuracy": base_correct / total if total else 0.0,
        "procedural_accuracy": procedural_correct / total if total else 0.0,
        "delta_correct": procedural_correct - base_correct,
        "improved_count": len(improved_rows),
        "regressed_count": len(regressed_rows),
        "mode_counts": dict(sorted(mode_counts.items())),
        "local_weak_summary": weak_summary,
    }

    write_json(run_dir / "summary.json", summary)
    write_jsonl(run_dir / "raw" / "per_problem.jsonl", rows)
    write_jsonl(run_dir / "raw" / "improved.jsonl", improved_rows)
    write_jsonl(run_dir / "raw" / "regressed.jsonl", regressed_rows)

    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
