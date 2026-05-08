from __future__ import annotations

from investigators.bit_manipulation import solve_bit_manipulation
from reasoners.store_types import Example, Problem

from .schema import HardnessReport, SyntheticProblem


def _ambiguity_level(ambiguous_bits_count: int) -> str:
    if ambiguous_bits_count == 0:
        return "none"
    if ambiguous_bits_count <= 2:
        return "low"
    if ambiguous_bits_count <= 5:
        return "medium"
    return "high"


def gauge_problem_hardness(problem: SyntheticProblem, max_cost: int) -> HardnessReport:
    payload = Problem(
        id=problem.id,
        category="bit_manipulation",
        examples=[Example(x.input_value, x.output_value) for x in problem.examples],
        question=problem.question,
        answer=problem.answer,
        prompt=problem.prompt,
    )
    result = solve_bit_manipulation(payload)
    is_correct = result.prediction == payload.answer
    ambiguous = 8 if (not is_correct and result.chosen_formula is None) else 0
    report = {
        "first_correct_problem_cost": int(result.solved_phase) if is_correct else None,
        "max_built_cost": max(int(result.solved_phase), max_cost),
        "bit_status_counts": {
            "solved_ambiguous": ambiguous,
            "solved_unique": 8 - ambiguous,
        },
    }
    return HardnessReport(
        problem_id=problem.id,
        first_correct_problem_cost=report["first_correct_problem_cost"],
        max_built_cost=int(report["max_built_cost"]),
        ambiguous_bits_count=ambiguous,
        same_stage_bits_count=ambiguous,
        earlier_stage_bits_count=0,
        ambiguity_density=ambiguous / 8.0,
        ambiguity_level=_ambiguity_level(ambiguous),
        bit_status_counts={
            str(k): int(v) for k, v in dict(report["bit_status_counts"]).items()
        },
    )


def gauge_many(
    problems: list[SyntheticProblem], max_cost: int
) -> tuple[list[HardnessReport], dict[str, dict[str, object]]]:
    hardness: list[HardnessReport] = []
    raw: dict[str, dict[str, object]] = {}
    for problem in problems:
        payload = Problem(
            id=problem.id,
            category="bit_manipulation",
            examples=[Example(x.input_value, x.output_value) for x in problem.examples],
            question=problem.question,
            answer=problem.answer,
            prompt=problem.prompt,
        )
        result = solve_bit_manipulation(payload)
        is_correct = result.prediction == payload.answer
        ambiguous = 8 if (not is_correct and result.chosen_formula is None) else 0
        report = {
            "first_correct_problem_cost": int(result.solved_phase)
            if is_correct
            else None,
            "max_built_cost": max(int(result.solved_phase), max_cost),
            "bit_status_counts": {
                "solved_ambiguous": ambiguous,
                "solved_unique": 8 - ambiguous,
            },
        }
        raw[problem.id] = report
        hardness.append(
            HardnessReport(
                problem_id=problem.id,
                first_correct_problem_cost=report["first_correct_problem_cost"],
                max_built_cost=int(report["max_built_cost"]),
                ambiguous_bits_count=ambiguous,
                same_stage_bits_count=ambiguous,
                earlier_stage_bits_count=0,
                ambiguity_density=ambiguous / 8.0,
                ambiguity_level=_ambiguity_level(ambiguous),
                bit_status_counts={
                    str(k): int(v) for k, v in dict(report["bit_status_counts"]).items()
                },
            )
        )
    return hardness, raw
