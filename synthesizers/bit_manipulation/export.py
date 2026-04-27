from __future__ import annotations

import json
from pathlib import Path
import random

from .schema import HardnessReport, RuleBundle, SyntheticProblem


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        json.dump(payload, f, indent=2, sort_keys=True)
        f.write("\n")


def write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        for row in rows:
            json.dump(row, f, sort_keys=True)
            f.write("\n")


def trust_bucket(h: HardnessReport | None) -> str:
    if h is None:
        return "unknown"
    if h.ambiguous_bits_count == 0:
        return "trusted"
    if h.ambiguous_bits_count <= 2 and h.earlier_stage_bits_count <= 1:
        return "weakly_trusted"
    return "untrusted"


def split_rule_ids(
    rule_ids: list[str], seed: int, val_ratio: float, test_ratio: float
) -> dict[str, set[str]]:
    rng = random.Random(seed + 2)
    ids = rule_ids[:]
    rng.shuffle(ids)

    n = len(ids)
    n_test = int(round(n * test_ratio))
    n_val = int(round(n * val_ratio))
    n_train = max(0, n - n_val - n_test)

    train_ids = set(ids[:n_train])
    val_ids = set(ids[n_train : n_train + n_val])
    test_ids = set(ids[n_train + n_val :])
    return {
        "train": train_ids,
        "val": val_ids,
        "test": test_ids,
    }


def export_run(
    run_dir: Path,
    bundles: list[RuleBundle],
    problems: list[SyntheticProblem],
    hardness: list[HardnessReport],
    raw_hardness: dict[str, dict[str, object]],
    sampling_stats: dict[str, int],
    seed: int,
    val_ratio: float,
    test_ratio: float,
) -> dict[str, object]:
    rule_rows = [x.to_payload() for x in bundles]
    problem_rows = [x.to_payload() for x in problems]
    hardness_rows = [x.to_payload() for x in hardness]

    write_jsonl(run_dir / "rules" / "rule_bundles.jsonl", rule_rows)
    write_jsonl(run_dir / "problems" / "problems.jsonl", problem_rows)
    write_jsonl(run_dir / "gauges" / "hardness.jsonl", hardness_rows)

    for pid, report in raw_hardness.items():
        write_json(run_dir / "gauges" / "raw" / f"{pid}.json", report)

    by_id = {x.problem_id: x for x in hardness}
    splits = split_rule_ids(
        rule_ids=[x.rule_id for x in bundles],
        seed=seed,
        val_ratio=val_ratio,
        test_ratio=test_ratio,
    )

    dataset_rows: dict[str, list[dict[str, object]]] = {
        "train": [],
        "val": [],
        "test": [],
    }
    metadata_rows: list[dict[str, object]] = []
    bucket_counts: dict[str, int] = {
        "trusted": 0,
        "weakly_trusted": 0,
        "untrusted": 0,
        "unknown": 0,
    }

    for problem in problems:
        split = "train"
        for name, ids in splits.items():
            if problem.rule_id in ids:
                split = name
                break

        h = by_id.get(problem.id)
        bucket = trust_bucket(h)
        bucket_counts[bucket] = bucket_counts.get(bucket, 0) + 1

        dataset_rows[split].append(
            {
                "id": problem.id,
                "prompt": problem.prompt,
                "answer": problem.answer,
            }
        )
        metadata_rows.append(
            {
                "id": problem.id,
                "problem_hash": problem.problem_hash,
                "split": split,
                "rule_id": problem.rule_id,
                "depth": problem.depth,
                "sampled_depth": problem.sampled_depth,
                "n_examples": problem.n_examples,
                "trust_bucket": bucket,
                "first_correct_problem_cost": None
                if h is None
                else h.first_correct_problem_cost,
                "ambiguous_bits_count": None if h is None else h.ambiguous_bits_count,
                "same_stage_bits_count": None if h is None else h.same_stage_bits_count,
                "earlier_stage_bits_count": None
                if h is None
                else h.earlier_stage_bits_count,
                "ambiguity_level": None if h is None else h.ambiguity_level,
            }
        )

    for split, rows in dataset_rows.items():
        write_jsonl(run_dir / "datasets" / f"{split}.jsonl", rows)
    write_jsonl(run_dir / "datasets" / "metadata.jsonl", metadata_rows)

    summary = {
        "run_dir": str(run_dir),
        "total_rules": len(bundles),
        "total_problems": len(problems),
        "split_counts": {k: len(v) for k, v in dataset_rows.items()},
        "trust_bucket_counts": dict(sorted(bucket_counts.items())),
        "depth_counts": _count_int(problem.depth for problem in problems),
        "sampled_depth_counts": _count_int(
            problem.sampled_depth for problem in problems
        ),
        "n_examples_counts": _count_int(problem.n_examples for problem in problems),
        "sampling_stats": dict(sorted(sampling_stats.items())),
    }
    write_json(run_dir / "summary.json", summary)
    return summary


def _count_int(values: object) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        key = str(int(value))
        counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))
