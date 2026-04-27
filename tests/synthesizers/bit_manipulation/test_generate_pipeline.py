from __future__ import annotations

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from synthesizers.bit_manipulation.config import GenerationConfig
from synthesizers.bit_manipulation.dedupe import problem_hash
from synthesizers.bit_manipulation.export import export_run
from synthesizers.bit_manipulation.hardness import gauge_many
from synthesizers.bit_manipulation.problem_sampler import sample_problems
from synthesizers.bit_manipulation.rule_bank import build_rule_bank


def _read_jsonl(path: Path) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    with path.open() as f:
        for line in f:
            rows.append(json.loads(line))
    return rows


def _run_pipeline(
    run_dir: Path,
    config: GenerationConfig,
) -> dict[str, object]:
    bundles = build_rule_bank(config)
    problems, sampling_stats = sample_problems(bundles, config)
    if config.include_hardness:
        hardness, raw_hardness = gauge_many(problems, config.max_cost)
    else:
        hardness, raw_hardness = [], {}
    return export_run(
        run_dir=run_dir,
        bundles=bundles,
        problems=problems,
        hardness=hardness,
        raw_hardness=raw_hardness,
        sampling_stats=sampling_stats,
        seed=config.seed,
        val_ratio=config.val_ratio,
        test_ratio=config.test_ratio,
    )


def test_depth4_pipeline_smoke_without_hardness(tmp_path: Path) -> None:
    run_dir = tmp_path / "depth4"
    config = GenerationConfig(
        seed=101,
        num_rules=20,
        problems_per_rule=2,
        min_depth=1,
        max_depth=4,
        include_hardness=False,
    )
    summary = _run_pipeline(run_dir, config)

    assert summary["total_rules"] == 20
    assert summary["total_problems"] == 40
    assert (
        summary["split_counts"]["train"]
        + summary["split_counts"]["val"]
        + summary["split_counts"]["test"]
        == 40
    )

    depth_keys = {int(k) for k in summary["depth_counts"].keys()}
    assert min(depth_keys) >= 1
    assert max(depth_keys) <= 4
    assert "sampling_stats" in summary


def test_rule_split_has_no_leakage(tmp_path: Path) -> None:
    run_dir = tmp_path / "splits"
    config = GenerationConfig(
        seed=202,
        num_rules=16,
        problems_per_rule=2,
        min_depth=1,
        max_depth=2,
        include_hardness=False,
        val_ratio=0.2,
        test_ratio=0.2,
    )
    _run_pipeline(run_dir, config)

    meta = _read_jsonl(run_dir / "datasets" / "metadata.jsonl")
    by_split: dict[str, set[str]] = {"train": set(), "val": set(), "test": set()}
    for row in meta:
        split = str(row["split"])
        rule_id = str(row["rule_id"])
        by_split[split].add(rule_id)

    assert by_split["train"].isdisjoint(by_split["val"])
    assert by_split["train"].isdisjoint(by_split["test"])
    assert by_split["val"].isdisjoint(by_split["test"])


def test_reproducible_outputs_for_same_seed(tmp_path: Path) -> None:
    config = GenerationConfig(
        seed=303,
        num_rules=10,
        problems_per_rule=2,
        min_depth=1,
        max_depth=2,
        include_hardness=False,
    )
    run_a = tmp_path / "a"
    run_b = tmp_path / "b"

    _run_pipeline(run_a, config)
    _run_pipeline(run_b, config)

    rules_a = _read_jsonl(run_a / "rules" / "rule_bundles.jsonl")
    rules_b = _read_jsonl(run_b / "rules" / "rule_bundles.jsonl")
    problems_a = _read_jsonl(run_a / "problems" / "problems.jsonl")
    problems_b = _read_jsonl(run_b / "problems" / "problems.jsonl")

    assert rules_a == rules_b
    assert problems_a == problems_b


def test_hardness_schema_smoke(tmp_path: Path) -> None:
    run_dir = tmp_path / "hardness"
    config = GenerationConfig(
        seed=404,
        num_rules=3,
        problems_per_rule=2,
        min_depth=1,
        max_depth=2,
        include_hardness=True,
    )
    _run_pipeline(run_dir, config)

    rows = _read_jsonl(run_dir / "gauges" / "hardness.jsonl")
    assert rows

    required = {
        "problem_id",
        "first_correct_problem_cost",
        "max_built_cost",
        "ambiguous_bits_count",
        "same_stage_bits_count",
        "earlier_stage_bits_count",
        "ambiguity_density",
        "ambiguity_level",
        "bit_status_counts",
    }
    for row in rows:
        assert required.issubset(row)
        ambiguous = int(row["ambiguous_bits_count"])
        same_stage = int(row["same_stage_bits_count"])
        earlier_stage = int(row["earlier_stage_bits_count"])
        density = float(row["ambiguity_density"])
        assert 0 <= ambiguous <= 8
        assert 0 <= same_stage <= ambiguous
        assert 0 <= earlier_stage <= ambiguous
        assert abs(density - (ambiguous / 8.0)) < 1e-9


def test_rule_bank_exposes_effective_and_sampled_formula_fields() -> None:
    config = GenerationConfig(
        seed=505,
        num_rules=8,
        problems_per_rule=1,
        min_depth=2,
        max_depth=2,
        include_hardness=False,
    )
    bundles = build_rule_bank(config)
    for bundle in bundles:
        assert bundle.byte_formula
        assert bundle.sampled_byte_formula
        assert bundle.sampled_depth >= bundle.depth


def test_problem_hashes_are_unique_in_sampled_set(tmp_path: Path) -> None:
    config = GenerationConfig(
        seed=606,
        num_rules=10,
        problems_per_rule=3,
        min_depth=1,
        max_depth=2,
        include_hardness=False,
    )
    bundles = build_rule_bank(config)
    problems, sampling_stats = sample_problems(bundles, config)

    hashes = [problem.problem_hash for problem in problems]
    assert len(hashes) == len(set(hashes))
    recomputed = [
        problem_hash(problem.examples, problem.question, problem.answer)
        for problem in problems
    ]
    assert hashes == recomputed
    assert sampling_stats["problem_sampling_attempts"] >= len(problems)
