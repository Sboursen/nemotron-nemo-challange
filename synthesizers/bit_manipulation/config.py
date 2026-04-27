from __future__ import annotations

from dataclasses import dataclass, field
import random


@dataclass(frozen=True)
class GenerationConfig:
    seed: int = 20260422
    num_rules: int = 200
    problems_per_rule: int = 8
    min_depth: int = 1
    max_depth: int = 2
    # Real bit-manipulation train distribution (1602 problems):
    # {7: 392, 8: 407, 9: 408, 10: 395}
    n_examples_weights: dict[int, int] = field(
        default_factory=lambda: {7: 392, 8: 407, 9: 408, 10: 395}
    )
    max_cost: int = 4
    val_ratio: float = 0.1
    test_ratio: float = 0.1
    include_hardness: bool = True
    max_problem_attempts: int = 256

    def sample_depth(self, rng: random.Random) -> int:
        return rng.randint(self.min_depth, self.max_depth)

    def sample_n_examples(self, rng: random.Random) -> int:
        values = sorted(self.n_examples_weights)
        weights = [self.n_examples_weights[v] for v in values]
        return rng.choices(values, weights=weights, k=1)[0]
