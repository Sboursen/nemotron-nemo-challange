"""Early-stop variant of the self-seeded primitive bit investigator.

This is an offline discovery tool, not a runtime solver.

It reuses the same primitive basis and exact-cost stage construction as
`bit_replacement_self_seeded.py`, but changes the execution flow:

- stages are built incrementally
- each bit stops being analyzed at the first stage where a correct candidate
  appears
- the whole problem stops once all 8 bits are finalized

The intent is to better approximate an efficient solver-pruning regime while
still capturing same-stage ambiguity and wrong-query competitors.
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bit_replacement_self_seeded import (
    N_BITS,
    Problem,
    StageCatalog,
    build_next_stage,
    build_stage_zero,
    formula_template,
    load_problem_ids,
    parse_expr,
    write_json,
    write_jsonl,
)


@dataclass
class BitTracker:
    bit: int
    target_train_column: str
    target_mask: int
    gold_query_bit: int
    first_fit_cost: int | None = None
    first_correct_cost: int | None = None
    observed_wrong_query_cost: int | None = None
    analysis_stopped_at_cost: int | None = None
    status_at_stop: str | None = None
    query_predictions_seen_until_stop: set[int] = field(default_factory=set)
    first_correct_witnesses: list[str] = field(default_factory=list)
    first_correct_canonical: list[str] = field(default_factory=list)
    observed_wrong_query_witnesses: list[str] = field(default_factory=list)
    observed_wrong_query_canonical: list[str] = field(default_factory=list)
    observed_costs: dict[str, object] = field(default_factory=dict)
    finalized: bool = False


def mask_from_bits(bits: str) -> int:
    mask = 0
    for ch in bits:
        mask = (mask << 1) | (1 if ch == "1" else 0)
    return mask


def make_bit_trackers(problem: Problem) -> list[BitTracker]:
    outputs = [ex.output_value for ex in problem.examples]
    trackers: list[BitTracker] = []
    for bit in range(N_BITS):
        target_column = "".join(output[bit] for output in outputs)
        trackers.append(
            BitTracker(
                bit=bit,
                target_train_column=target_column,
                target_mask=mask_from_bits(target_column),
                gold_query_bit=1 if problem.answer[bit] == "1" else 0,
            )
        )
    return trackers


def observe_bit_at_stage(tracker: BitTracker, catalog: StageCatalog) -> None:
    correct = catalog.states.get((tracker.target_mask, tracker.gold_query_bit))
    wrong = catalog.states.get((tracker.target_mask, 1 - tracker.gold_query_bit))
    fit_states = [state for state in (correct, wrong) if state is not None]

    if fit_states and tracker.first_fit_cost is None:
        tracker.first_fit_cost = catalog.cost
    if correct is not None and tracker.first_correct_cost is None:
        tracker.first_correct_cost = catalog.cost
        tracker.first_correct_witnesses = list(correct.sample_exprs)
        tracker.first_correct_canonical = [
            correct.witness.atom
            if correct.witness.op == "ATOM"
            else _display_expr(correct.witness)
        ]
    if wrong is not None and tracker.observed_wrong_query_cost is None:
        tracker.observed_wrong_query_cost = catalog.cost
        tracker.observed_wrong_query_witnesses = list(wrong.sample_exprs)
        tracker.observed_wrong_query_canonical = [
            wrong.witness.atom
            if wrong.witness.op == "ATOM"
            else _display_expr(wrong.witness)
        ]

    for state in fit_states:
        tracker.query_predictions_seen_until_stop.add(state.query_bit)

    fit_samples: list[str] = []
    for state in fit_states:
        for expr_str in state.sample_exprs:
            if expr_str not in fit_samples:
                fit_samples.append(expr_str)

    tracker.observed_costs[str(catalog.cost)] = {
        "generated_candidates": catalog.generated_candidates,
        "unique_signatures": catalog.unique_signatures,
        "fit_signature_count": len(fit_states),
        "fit_raw_formula_count": sum(state.raw_count for state in fit_states),
        "fit_query_predictions": [str(state.query_bit) for state in fit_states],
        "fit_witnesses_sample": fit_samples,
        "correct_signature_count": 1 if correct is not None else 0,
        "correct_raw_formula_count": correct.raw_count if correct is not None else 0,
        "correct_witnesses": list(correct.sample_exprs) if correct is not None else [],
        "correct_canonical": [_display_expr(correct.witness)]
        if correct is not None
        else [],
        "wrong_query_signature_count": 1 if wrong is not None else 0,
        "wrong_query_raw_formula_count": wrong.raw_count if wrong is not None else 0,
        "wrong_query_canonical": [_display_expr(wrong.witness)]
        if wrong is not None
        else [],
        "wrong_query_witnesses": list(wrong.sample_exprs) if wrong is not None else [],
    }


def finalize_tracker(tracker: BitTracker, stop_cost: int) -> None:
    tracker.analysis_stopped_at_cost = stop_cost
    if tracker.first_fit_cost is None:
        tracker.status_at_stop = "unsolved"
    elif tracker.first_correct_cost is None:
        tracker.status_at_stop = "fit_but_wrong_query"
    elif tracker.query_predictions_seen_until_stop == {tracker.gold_query_bit}:
        tracker.status_at_stop = "solved_unambiguous"
    else:
        tracker.status_at_stop = "solved_ambiguous"
    tracker.finalized = True


def tracker_report(tracker: BitTracker) -> dict[str, object]:
    return {
        "bit": tracker.bit,
        "target_train_column": tracker.target_train_column,
        "gold_query_bit": str(tracker.gold_query_bit),
        "first_fit_cost": tracker.first_fit_cost,
        "first_correct_cost": tracker.first_correct_cost,
        "observed_wrong_query_cost": tracker.observed_wrong_query_cost,
        "analysis_stopped_at_cost": tracker.analysis_stopped_at_cost,
        "status_at_stop": tracker.status_at_stop,
        "query_predictions_seen_until_stop": [
            str(x) for x in sorted(tracker.query_predictions_seen_until_stop)
        ],
        "first_correct_witnesses": tracker.first_correct_witnesses,
        "first_correct_canonical": tracker.first_correct_canonical,
        "observed_wrong_query_witnesses": tracker.observed_wrong_query_witnesses,
        "observed_wrong_query_canonical": tracker.observed_wrong_query_canonical,
        "observed_costs": tracker.observed_costs,
    }


def analyze_problem(problem: Problem, max_cost: int) -> dict[str, object]:
    trackers = make_bit_trackers(problem)
    active_bits = {tracker.bit for tracker in trackers}
    catalogs: list[StageCatalog] = []
    stop_counts: Counter[int] = Counter()

    stage_zero = build_stage_zero(problem)
    catalogs.append(stage_zero)
    last_built_cost = 0

    for cost in range(max_cost + 1):
        if cost > 0:
            if not active_bits:
                break
            catalogs.append(build_next_stage(catalogs, cost, len(problem.examples)))
            last_built_cost = cost

        catalog = catalogs[cost]
        solved_now: list[int] = []
        for bit in sorted(active_bits):
            tracker = trackers[bit]
            observe_bit_at_stage(tracker, catalog)
            if tracker.first_correct_cost is not None:
                finalize_tracker(tracker, cost)
                stop_counts[cost] += 1
                solved_now.append(bit)

        for bit in solved_now:
            active_bits.remove(bit)

        if not active_bits:
            break

    for bit in sorted(active_bits):
        finalize_tracker(trackers[bit], last_built_cost)
        stop_counts[last_built_cost] += 1

    reports = [tracker_report(tracker) for tracker in trackers]
    first_correct_costs = [tracker.first_correct_cost for tracker in trackers]

    fully_solved_by_cost: int | None = None
    for cost in range(max_cost + 1):
        if all(c is not None and c <= cost for c in first_correct_costs):
            fully_solved_by_cost = cost
            break

    unresolved_bits = [
        tracker.bit for tracker in trackers if tracker.first_correct_cost is None
    ]
    status_counts: Counter[str] = Counter(
        str(tracker.status_at_stop) for tracker in trackers if tracker.status_at_stop
    )
    first_correct_counts: Counter[int] = Counter(
        tracker.first_correct_cost
        for tracker in trackers
        if tracker.first_correct_cost is not None
    )

    return {
        "id": problem.id,
        "question": problem.question,
        "answer": problem.answer,
        "examples": [
            {
                "input_value": ex.input_value,
                "output_value": ex.output_value,
            }
            for ex in problem.examples
        ],
        "max_cost": max_cost,
        "max_built_cost": last_built_cost,
        "catalogs": [
            {
                "cost": catalog.cost,
                "generated_candidates": catalog.generated_candidates,
                "unique_signatures": catalog.unique_signatures,
            }
            for catalog in catalogs
        ],
        "fully_solved_by_cost": fully_solved_by_cost,
        "first_correct_problem_cost": fully_solved_by_cost,
        "unsolved_bits_after_max_cost": unresolved_bits,
        "bit_status_counts": dict(sorted(status_counts.items())),
        "num_bits_first_correct_at_cost": {
            str(cost): count for cost, count in sorted(first_correct_counts.items())
        },
        "num_bits_stopped_at_cost": {
            str(cost): count for cost, count in sorted(stop_counts.items())
        },
        "bits": reports,
    }


def build_run_summary(
    reports: list[dict[str, object]],
    run_dir: Path,
    max_cost: int,
) -> tuple[
    dict[str, object], dict[str, int], dict[str, int], dict[str, int], dict[str, int]
]:
    fully_solved_counts: Counter[str] = Counter()
    max_built_cost_counts: Counter[str] = Counter()
    bit_status_counts: Counter[str] = Counter()
    first_correct_cost_counts: Counter[str] = Counter()
    observed_wrong_query_cost_counts: Counter[str] = Counter()
    formula_counts: Counter[str] = Counter()
    template_counts: Counter[str] = Counter()
    negative_formula_counts: Counter[str] = Counter()
    negative_template_counts: Counter[str] = Counter()

    for report in reports:
        fully_solved = report["fully_solved_by_cost"]
        fully_solved_counts[
            str(fully_solved) if fully_solved is not None else "unsolved"
        ] += 1
        max_built_cost_counts[str(report["max_built_cost"])] += 1

        for bit_info in report["bits"]:
            bit_status_counts[str(bit_info["status_at_stop"])] += 1
            first_correct = bit_info["first_correct_cost"]
            first_correct_cost_counts[
                str(first_correct) if first_correct is not None else "unsolved"
            ] += 1
            observed_wrong = bit_info["observed_wrong_query_cost"]
            observed_wrong_query_cost_counts[
                str(observed_wrong) if observed_wrong is not None else "none"
            ] += 1
            for canonical in bit_info["first_correct_canonical"]:
                formula_counts[canonical] += 1
                template_counts[formula_template(parse_expr(canonical))] += 1
            for canonical in bit_info["observed_wrong_query_canonical"]:
                negative_formula_counts[canonical] += 1
                negative_template_counts[formula_template(parse_expr(canonical))] += 1

    summary = {
        "run_dir": str(run_dir),
        "max_cost": max_cost,
        "total_problems": len(reports),
        "fully_solved_by_cost_counts": dict(sorted(fully_solved_counts.items())),
        "max_built_cost_counts": dict(sorted(max_built_cost_counts.items())),
        "bit_status_counts": dict(sorted(bit_status_counts.items())),
        "first_correct_cost_counts": dict(sorted(first_correct_cost_counts.items())),
        "observed_wrong_query_cost_counts": dict(
            sorted(observed_wrong_query_cost_counts.items())
        ),
        "top_formulas": formula_counts.most_common(50),
        "top_templates": template_counts.most_common(50),
        "top_negative_formulas": negative_formula_counts.most_common(50),
        "top_negative_templates": negative_template_counts.most_common(50),
    }
    return (
        summary,
        dict(formula_counts),
        dict(template_counts),
        dict(negative_formula_counts),
        dict(negative_template_counts),
    )


def _display_expr(expr: object) -> str:
    if hasattr(expr, "op") and getattr(expr, "op") == "ATOM":
        return str(getattr(expr, "atom"))
    if hasattr(expr, "op") and getattr(expr, "op") == "NOT":
        child = getattr(expr, "args")[0]
        return f"NOT({_display_expr(child)})"
    if hasattr(expr, "op"):
        left, right = getattr(expr, "args")
        return f"{getattr(expr, 'op')}({_display_expr(left)}, {_display_expr(right)})"
    raise TypeError(f"Cannot display expression of type {type(expr)!r}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--problem-id", action="append", default=[])
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--max-cost", type=int, default=4)
    parser.add_argument("--output-dir", default=None)
    args = parser.parse_args()

    if args.max_cost < 0:
        raise ValueError("--max-cost must be non-negative")

    problem_ids = load_problem_ids(args.problem_id, args.limit)
    problems = [Problem.load_from_json(pid) for pid in problem_ids]

    if args.output_dir:
        run_dir = Path(args.output_dir)
    else:
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_dir = Path("investigations") / "bit_replacement_self_seeded_early_stop" / ts

    reports: list[dict[str, object]] = []
    rows: list[dict[str, object]] = []

    for problem in problems:
        report = analyze_problem(problem, args.max_cost)
        reports.append(report)
        rows.append(
            {
                "id": problem.id,
                "fully_solved_by_cost": report["fully_solved_by_cost"],
                "first_correct_problem_cost": report["first_correct_problem_cost"],
                "max_built_cost": report["max_built_cost"],
                "unsolved_bits_after_max_cost": report["unsolved_bits_after_max_cost"],
                "bit_status_counts": report["bit_status_counts"],
                "num_bits_first_correct_at_cost": report[
                    "num_bits_first_correct_at_cost"
                ],
                "num_bits_stopped_at_cost": report["num_bits_stopped_at_cost"],
            }
        )
        write_json(run_dir / "problems" / f"{problem.id}.json", report)

    (
        summary,
        formula_counts,
        template_counts,
        negative_formula_counts,
        negative_template_counts,
    ) = build_run_summary(reports, run_dir, args.max_cost)

    write_json(run_dir / "summary.json", summary)
    write_jsonl(run_dir / "raw" / "per_problem.jsonl", rows)
    write_json(run_dir / "formula_dictionary.json", formula_counts)
    write_json(run_dir / "template_dictionary.json", template_counts)
    write_json(run_dir / "negative_formula_dictionary.json", negative_formula_counts)
    write_json(run_dir / "negative_template_dictionary.json", negative_template_counts)

    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
