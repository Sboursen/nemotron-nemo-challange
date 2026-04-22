from __future__ import annotations

from investigators.bit_replacement_self_seeded_early_stop_synth import analyze_problem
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
    report = analyze_problem(payload, max_cost)

    same_stage = 0
    earlier_stage = 0
    for bit in report["bits"]:
        c = bit.get("first_correct_cost")
        w = bit.get("observed_wrong_query_cost")
        if c is None or w is None:
            continue
        if w == c:
            same_stage += 1
        elif isinstance(w, int) and isinstance(c, int) and w < c:
            earlier_stage += 1

    ambiguous = int(report["bit_status_counts"].get("solved_ambiguous", 0))
    return HardnessReport(
        problem_id=problem.id,
        first_correct_problem_cost=report["first_correct_problem_cost"],
        max_built_cost=int(report["max_built_cost"]),
        ambiguous_bits_count=ambiguous,
        same_stage_bits_count=same_stage,
        earlier_stage_bits_count=earlier_stage,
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
        report = analyze_problem(payload, max_cost)
        raw[problem.id] = report

        same_stage = 0
        earlier_stage = 0
        for bit in report["bits"]:
            c = bit.get("first_correct_cost")
            w = bit.get("observed_wrong_query_cost")
            if c is None or w is None:
                continue
            if w == c:
                same_stage += 1
            elif isinstance(w, int) and isinstance(c, int) and w < c:
                earlier_stage += 1

        ambiguous = int(report["bit_status_counts"].get("solved_ambiguous", 0))
        hardness.append(
            HardnessReport(
                problem_id=problem.id,
                first_correct_problem_cost=report["first_correct_problem_cost"],
                max_built_cost=int(report["max_built_cost"]),
                ambiguous_bits_count=ambiguous,
                same_stage_bits_count=same_stage,
                earlier_stage_bits_count=earlier_stage,
                ambiguity_density=ambiguous / 8.0,
                ambiguity_level=_ambiguity_level(ambiguous),
                bit_status_counts={
                    str(k): int(v) for k, v in dict(report["bit_status_counts"]).items()
                },
            )
        )
    return hardness, raw
