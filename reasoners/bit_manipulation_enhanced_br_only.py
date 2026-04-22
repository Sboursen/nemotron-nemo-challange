"""BR-only enhanced solver for 8-bit bit-manipulation tasks.

This variant uses Tong's stage-1 solver, then applies only per-bit default
replacements over a prior-guided transformed-view pool.

It intentionally does NOT run global whole-byte formula search.
"""

from __future__ import annotations

from typing import Optional

from reasoners.bit_manipulation import reasoning_bit_manipulation
from reasoners.bit_manipulation_enhanced import (
    EnhancementResult,
    N_BITS,
    ViewCandidate,
    _apply_transform,
    _build_trace,
    _eval_base_expr,
    _extract_answer,
    _fill_default_bits,
    _invert,
    _parse_selected_vector,
)
from reasoners.store_types import Problem


def _replacement_expr(rep_op: str, rep_kind: str, rep_views: tuple[str, ...]) -> str:
    if rep_kind == "unary":
        return rep_views[0] if rep_op == "ID" else f"NOT({rep_views[0]})"
    if rep_kind == "binary":
        return f"{rep_op}({rep_views[0]}, {rep_views[1]})"
    return f"{rep_op}({rep_views[0]}, {rep_views[1]}, {rep_views[2]})"


def _build_view_pool_all_offsets(
    problem: Problem, selected: list[str]
) -> list[ViewCandidate]:
    """Build BR view pool with all offsets 0..7 included by default.

    Offset 0 is represented by `ID`, and offsets 1..7 include all four transform
    families (`ROTL`, `ROTR`, `SHL`, `SHR`).
    """
    inputs = [ex.input_value for ex in problem.examples]
    outputs = [ex.output_value for ex in problem.examples]
    output_columns = ["".join(o[i] for o in outputs) for i in range(N_BITS)]
    solved_bits = [
        i for i, expr in enumerate(selected) if not expr.startswith("default")
    ]

    names: list[str] = ["ID"]
    for k in range(1, N_BITS):
        names.extend([f"ROTL{k}", f"ROTR{k}", f"SHL{k}", f"SHR{k}"])

    views: list[ViewCandidate] = []
    for name in names:
        values = [_apply_transform(bits, name) for bits in inputs]
        question = _apply_transform(problem.question, name)
        score = 0
        for bit in solved_bits:
            target = output_columns[bit]
            col = "".join(v[bit] for v in values)
            if col == target:
                score += 2
            elif _invert(col) == target:
                score += 1
        views.append(
            ViewCandidate(name=name, values=values, question=question, score=score)
        )

    views.sort(key=lambda v: (-v.score, v.name))
    return views


def solve_bit_manipulation_enhanced_br_only(problem: Problem) -> EnhancementResult:
    base_trace = reasoning_bit_manipulation(problem)
    if base_trace is None:
        return EnhancementResult(
            trace=None,
            prediction="",
            base_prediction="",
            base_defaults=0,
            mode="base_none",
            formula=None,
            replaced_bits={},
            view_pool=[],
        )

    base_prediction = _extract_answer(base_trace)
    selected = _parse_selected_vector(base_trace)
    if selected is None:
        return EnhancementResult(
            trace=base_trace,
            prediction=base_prediction,
            base_prediction=base_prediction,
            base_defaults=0,
            mode="base_unparsed",
            formula=None,
            replaced_bits={},
            view_pool=[],
        )

    base_defaults = sum(1 for expr in selected if expr.startswith("default"))
    if base_defaults == 0:
        return EnhancementResult(
            trace=base_trace,
            prediction=base_prediction,
            base_prediction=base_prediction,
            base_defaults=0,
            mode="base_no_default",
            formula=None,
            replaced_bits={},
            view_pool=[],
        )

    views = _build_view_pool_all_offsets(problem, selected)
    replacements = _fill_default_bits(problem, selected, views)
    if not replacements:
        return EnhancementResult(
            trace=base_trace,
            prediction=base_prediction,
            base_prediction=base_prediction,
            base_defaults=base_defaults,
            mode="base_with_defaults",
            formula=None,
            replaced_bits={},
            view_pool=[(v.name, v.score) for v in views],
        )

    bits_out: list[str] = []
    for bit in range(8):
        if bit in replacements:
            bits_out.append(replacements[bit].question_bit)
        else:
            bits_out.append(_eval_base_expr(selected[bit], problem.question))
    prediction = "".join(bits_out)

    trace = _build_trace(
        problem=problem,
        selected=selected,
        base_defaults=base_defaults,
        view_pool=views,
        formula=None,
        replacements=replacements,
        prediction=prediction,
    )

    return EnhancementResult(
        trace=trace,
        prediction=prediction,
        base_prediction=base_prediction,
        base_defaults=base_defaults,
        mode="bit_replacements",
        formula=None,
        replaced_bits={
            bit: _replacement_expr(rep.op, rep.kind, rep.views)
            for bit, rep in replacements.items()
        },
        view_pool=[(v.name, v.score) for v in views],
    )


def reasoning_bit_manipulation_enhanced_br_only(problem: Problem) -> Optional[str]:
    return solve_bit_manipulation_enhanced_br_only(problem).trace
