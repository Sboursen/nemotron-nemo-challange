"""Generate synthetic bit-manipulation problems from byte-level rules.

Design notes:
- rule-first generation (many sampled problems per rule)
- primitive-only per-bit reduction labels
- semantic truth anchored by full 256-input signatures
- investigator used only as hardness/ambiguity gauge, not label source
"""

from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from synthesizers.bit_manipulation.config import GenerationConfig
from synthesizers.bit_manipulation.export import export_run, write_json
from synthesizers.bit_manipulation.hardness import gauge_many
from synthesizers.bit_manipulation.problem_sampler import sample_problems
from synthesizers.bit_manipulation.rule_bank import build_rule_bank


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--seed", type=int, default=20260422)
    parser.add_argument("--num-rules", type=int, default=200)
    parser.add_argument("--problems-per-rule", type=int, default=8)
    parser.add_argument("--min-depth", type=int, default=1)
    parser.add_argument("--max-depth", type=int, default=2)
    parser.add_argument("--max-cost", type=int, default=4)
    parser.add_argument("--val-ratio", type=float, default=0.1)
    parser.add_argument("--test-ratio", type=float, default=0.1)
    parser.add_argument("--max-problem-attempts", type=int, default=256)
    parser.add_argument("--skip-hardness", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.min_depth < 0:
        raise ValueError("--min-depth must be non-negative")
    if args.max_depth < args.min_depth:
        raise ValueError("--max-depth must be >= --min-depth")

    if args.output_dir:
        run_dir = Path(args.output_dir)
    else:
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_dir = Path("synthesizers") / "bit_manipulation" / "artifacts" / ts

    config = GenerationConfig(
        seed=args.seed,
        num_rules=args.num_rules,
        problems_per_rule=args.problems_per_rule,
        min_depth=args.min_depth,
        max_depth=args.max_depth,
        max_cost=args.max_cost,
        val_ratio=args.val_ratio,
        test_ratio=args.test_ratio,
        include_hardness=not args.skip_hardness,
        max_problem_attempts=args.max_problem_attempts,
    )
    write_json(run_dir / "config.json", _config_payload(config))

    bundles = build_rule_bank(config)
    problems, sampling_stats = sample_problems(bundles, config)

    if config.include_hardness:
        hardness, raw_hardness = gauge_many(problems, config.max_cost)
    else:
        hardness = []
        raw_hardness = {}

    summary = export_run(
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

    print(json.dumps(summary, indent=2, sort_keys=True))


def _config_payload(config: GenerationConfig) -> dict[str, object]:
    return {
        "seed": config.seed,
        "num_rules": config.num_rules,
        "problems_per_rule": config.problems_per_rule,
        "min_depth": config.min_depth,
        "max_depth": config.max_depth,
        "n_examples_weights": dict(sorted(config.n_examples_weights.items())),
        "max_cost": config.max_cost,
        "val_ratio": config.val_ratio,
        "test_ratio": config.test_ratio,
        "include_hardness": config.include_hardness,
        "max_problem_attempts": config.max_problem_attempts,
    }


if __name__ == "__main__":
    main()
