"""Evaluate BR-only enhanced bit-manipulation solver.

This script compares:
- baseline: reasoners.bit_manipulation.reasoning_bit_manipulation
- enhanced_br_only: reasoners.bit_manipulation_enhanced_br_only.solve_...

It writes raw logs to logs/bit_manipulation_enhanced_br_only/<run_id>/.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
import json
from pathlib import Path
import re

from reasoners.bit_manipulation import reasoning_bit_manipulation
from reasoners.bit_manipulation_enhanced_br_only import (
    solve_bit_manipulation_enhanced_br_only,
)
from reasoners.store_types import Problem


def extract_answer(trace: str | None) -> str:
    if not trace:
        return ""
    matches = re.findall(r"\\boxed\{([^}]*)\}", trace)
    if not matches:
        return ""
    non_empty = [m.strip() for m in matches if m.strip()]
    if non_empty:
        return non_empty[-1]
    return matches[-1].strip()


def parse_selected_defaults(trace: str | None) -> int:
    if not trace:
        return 0
    token = "\nSelected\n"
    if token not in trace:
        return 0
    block = trace.split(token, 1)[1].split("\n\n", 1)[0].splitlines()
    defaults = 0
    for line in block:
        if " default " in line:
            defaults += 1
    return defaults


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
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = Path("logs") / "bit_manipulation_enhanced_br_only" / ts
    traces_default_dir = run_dir / "traces" / "default_cases"
    traces_changed_dir = run_dir / "traces" / "changed_predictions"
    traces_default_dir.mkdir(parents=True, exist_ok=True)
    traces_changed_dir.mkdir(parents=True, exist_ok=True)

    problems = [p for p in Problem.load_all() if p.category == "bit_manipulation"]

    rows: list[dict[str, object]] = []
    improved_rows: list[dict[str, object]] = []
    regressed_rows: list[dict[str, object]] = []

    mode_counts: Counter[str] = Counter()
    defaults_bucket: dict[int, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "base_correct": 0, "enhanced_correct": 0}
    )

    base_correct = 0
    enhanced_correct = 0

    for problem in problems:
        base_trace = reasoning_bit_manipulation(problem)
        base_pred = extract_answer(base_trace)
        base_defaults = parse_selected_defaults(base_trace)
        base_is_correct = base_pred == problem.answer

        enhanced = solve_bit_manipulation_enhanced_br_only(problem)
        enhanced_pred = enhanced.prediction
        enhanced_trace = enhanced.trace
        enhanced_is_correct = enhanced_pred == problem.answer

        if base_is_correct:
            base_correct += 1
        if enhanced_is_correct:
            enhanced_correct += 1

        defaults_bucket[base_defaults]["total"] += 1
        defaults_bucket[base_defaults]["base_correct"] += int(base_is_correct)
        defaults_bucket[base_defaults]["enhanced_correct"] += int(enhanced_is_correct)

        mode_counts[enhanced.mode] += 1

        changed_prediction = base_pred != enhanced_pred

        row = {
            "id": problem.id,
            "answer": problem.answer,
            "base_prediction": base_pred,
            "enhanced_prediction": enhanced_pred,
            "base_correct": base_is_correct,
            "enhanced_correct": enhanced_is_correct,
            "changed_prediction": changed_prediction,
            "base_defaults": base_defaults,
            "mode": enhanced.mode,
            "global_formula": enhanced.formula,
            "replaced_bits": enhanced.replaced_bits,
            "view_pool": enhanced.view_pool,
        }
        rows.append(row)

        if (not base_is_correct) and enhanced_is_correct:
            improved_rows.append(row)
        if base_is_correct and (not enhanced_is_correct):
            regressed_rows.append(row)

        if base_defaults > 0:
            base_path = traces_default_dir / f"{problem.id}.base.txt"
            enhanced_path = traces_default_dir / f"{problem.id}.enhanced.txt"
            base_path.write_text((base_trace or "") + "\n")
            enhanced_path.write_text((enhanced_trace or "") + "\n")

        if changed_prediction:
            base_path = traces_changed_dir / f"{problem.id}.base.txt"
            enhanced_path = traces_changed_dir / f"{problem.id}.enhanced.txt"
            base_path.write_text((base_trace or "") + "\n")
            enhanced_path.write_text((enhanced_trace or "") + "\n")

    total = len(problems)
    improved_count = len(improved_rows)
    regressed_count = len(regressed_rows)

    defaults_summary: list[dict[str, object]] = []
    for defaults in sorted(defaults_bucket):
        item = defaults_bucket[defaults]
        total_bucket = item["total"]
        defaults_summary.append(
            {
                "defaults": defaults,
                "total": total_bucket,
                "base_correct": item["base_correct"],
                "enhanced_correct": item["enhanced_correct"],
                "base_accuracy": (
                    item["base_correct"] / total_bucket if total_bucket else 0.0
                ),
                "enhanced_accuracy": (
                    item["enhanced_correct"] / total_bucket if total_bucket else 0.0
                ),
            }
        )

    summary = {
        "run_dir": str(run_dir),
        "total": total,
        "base_correct": base_correct,
        "enhanced_correct": enhanced_correct,
        "base_accuracy": base_correct / total if total else 0.0,
        "enhanced_accuracy": enhanced_correct / total if total else 0.0,
        "delta_correct": enhanced_correct - base_correct,
        "improved_count": improved_count,
        "regressed_count": regressed_count,
        "mode_counts": dict(sorted(mode_counts.items())),
        "defaults_summary": defaults_summary,
    }

    write_json(run_dir / "summary.json", summary)
    write_jsonl(run_dir / "raw" / "per_problem.jsonl", rows)
    write_jsonl(run_dir / "raw" / "improved.jsonl", improved_rows)
    write_jsonl(run_dir / "raw" / "regressed.jsonl", regressed_rows)

    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
