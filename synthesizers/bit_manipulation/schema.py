from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ExampleRow:
    input_value: str
    output_value: str

    def to_payload(self) -> dict[str, str]:
        return {
            "input_value": self.input_value,
            "output_value": self.output_value,
        }


@dataclass(frozen=True)
class RuleBundle:
    rule_id: str
    depth: int
    sampled_depth: int
    byte_formula: str
    sampled_byte_formula: str
    byte_signature: str
    bit_formulas: tuple[str, ...]
    bit_signatures: tuple[str, ...]
    output_table: tuple[str, ...]

    def to_payload(self) -> dict[str, object]:
        return {
            "rule_id": self.rule_id,
            "depth": self.depth,
            "sampled_depth": self.sampled_depth,
            "byte_formula": self.byte_formula,
            "sampled_byte_formula": self.sampled_byte_formula,
            "byte_signature": self.byte_signature,
            "bit_formulas": list(self.bit_formulas),
            "bit_signatures": list(self.bit_signatures),
            "output_table": list(self.output_table),
        }


@dataclass(frozen=True)
class SyntheticProblem:
    id: str
    problem_hash: str
    rule_id: str
    depth: int
    sampled_depth: int
    prompt: str
    question: str
    answer: str
    examples: tuple[ExampleRow, ...]
    n_examples: int

    def to_payload(self) -> dict[str, object]:
        return {
            "id": self.id,
            "problem_hash": self.problem_hash,
            "rule_id": self.rule_id,
            "depth": self.depth,
            "sampled_depth": self.sampled_depth,
            "prompt": self.prompt,
            "question": self.question,
            "answer": self.answer,
            "n_examples": self.n_examples,
            "examples": [x.to_payload() for x in self.examples],
        }


@dataclass(frozen=True)
class HardnessReport:
    problem_id: str
    first_correct_problem_cost: int | None
    max_built_cost: int
    ambiguous_bits_count: int
    same_stage_bits_count: int
    earlier_stage_bits_count: int
    ambiguity_density: float
    ambiguity_level: str
    bit_status_counts: dict[str, int]

    def to_payload(self) -> dict[str, object]:
        return {
            "problem_id": self.problem_id,
            "first_correct_problem_cost": self.first_correct_problem_cost,
            "max_built_cost": self.max_built_cost,
            "ambiguous_bits_count": self.ambiguous_bits_count,
            "same_stage_bits_count": self.same_stage_bits_count,
            "earlier_stage_bits_count": self.earlier_stage_bits_count,
            "ambiguity_density": self.ambiguity_density,
            "ambiguity_level": self.ambiguity_level,
            "bit_status_counts": dict(sorted(self.bit_status_counts.items())),
        }
