"""Next-track procedural solver for 8-bit bit-manipulation tasks.

This module intentionally leaves ``solver.py`` unchanged and provides a separate
solver implementation with:

- explicit phase split for base, binary, and ternary operator search
- exact then affine checks in each search phase
- phase-4 residual search over prior phase output pools
- no bit-slicing fallback
"""

from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache
from typing import Optional

from reasoners.bit_manipulation_procedural.solver import ProceduralResult
from reasoners.store_types import Problem

N_BITS = 8

PHASE_HEADERS = (
    "[PHASE 1: BASE OPS SEARCH]",
    "[PHASE 2: BINARY OPS SEARCH]",
    "[PHASE 3: TERNARY OPS SEARCH]",
    "[PHASE 4: CONDITIONAL RESIDUAL ANALYSIS]",
    "[PHASE 5: RULE SYNTHESIS]",
    "[PHASE 6: TARGET EXECUTION]",
)

Transform = tuple[str, Callable[[str], str], int]
TemplateIndex = dict[tuple[str, ...], list[Transform]]


def _is_bits8(value: str) -> bool:
    return len(value) == N_BITS and all(ch in {"0", "1"} for ch in value)


def _xor_bits(a: str, b: str) -> str:
    return "".join("1" if x != y else "0" for x, y in zip(a, b))


def _and_bits(a: str, b: str) -> str:
    return "".join("1" if x == "1" and y == "1" else "0" for x, y in zip(a, b))


def _or_bits(a: str, b: str) -> str:
    return "".join("1" if x == "1" or y == "1" else "0" for x, y in zip(a, b))


def _majority_bits(a: str, b: str, c: str) -> str:
    return _or_bits(_or_bits(_and_bits(a, b), _and_bits(a, c)), _and_bits(b, c))


def _choice_bits(selector: str, if_true: str, if_false: str) -> str:
    return _or_bits(
        _and_bits(selector, if_true),
        _and_bits(_not_bits(selector), if_false),
    )


def _not_bits(bits: str) -> str:
    return "".join("1" if bit == "0" else "0" for bit in bits)


def _shl(bits: str, k: int) -> str:
    if k == 0:
        return bits
    return bits[k:] + ("0" * k)


def _shr(bits: str, k: int) -> str:
    if k == 0:
        return bits
    return ("0" * k) + bits[:-k]


def _rotl(bits: str, k: int) -> str:
    if k == 0:
        return bits
    s = k % N_BITS
    return bits[s:] + bits[:s]


def _rev(bits: str) -> str:
    return bits[::-1]


def _expr_for_input(name: str) -> str:
    if name in {"IN", "ZERO", "ONES"}:
        return name
    if "(IN)" in name:
        return name
    return f"{name}(IN)"


def _expr_for_target(name: str) -> str:
    if name == "IN":
        return "TARGET"
    if name in {"ZERO", "ONES"}:
        return name
    return name.replace("IN", "TARGET")


def _unique_keep_order(values: list[str]) -> tuple[str, ...]:
    out: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        out.append(value)
    return tuple(out)


def _append_debug(lines: list[str], debug: bool, message: str) -> None:
    if debug:
        lines.append(f"DEBUG: {message}")


def _debug_preview(values: tuple[str, ...], limit: int = 12) -> str:
    if len(values) <= limit:
        return str(list(values))
    shown = list(values[:limit])
    omitted = len(values) - limit
    return f"{shown} ... (+{omitted} more)"


@lru_cache(maxsize=1)
def _unary_seed_ops() -> list[Transform]:
    unary: list[Transform] = [
        ("IN", lambda bits: bits, 0),
        ("ZERO", lambda bits: "0" * N_BITS, 1),
        ("ONES", lambda bits: "1" * N_BITS, 1),
    ]

    for k in range(1, N_BITS):
        unary.append((f"SHL{k}", lambda bits, kk=k: _shl(bits, kk), 1 + k))
    for k in range(1, N_BITS):
        unary.append((f"SHR{k}", lambda bits, kk=k: _shr(bits, kk), 1 + k))
    for k in range(1, N_BITS):
        unary.append((f"ROTL{k}", lambda bits, kk=k: _rotl(bits, kk), 1 + k))

    unary.append(("REV", _rev, 3))
    return unary


@lru_cache(maxsize=1)
def _phase1_base_ops() -> list[Transform]:
    unary = _unary_seed_ops()
    ops = list(unary)
    for name, fn, complexity in unary:
        ops.append(
            (
                f"NOT({_expr_for_input(name)})",
                lambda bits, inner_fn=fn: _not_bits(inner_fn(bits)),
                complexity + 1,
            )
        )
    return ops


@lru_cache(maxsize=1)
def _phase2_binary_ops() -> list[Transform]:
    operands = _phase1_base_ops()
    ops: list[Transform] = []

    for idx, (left_name, left_fn, left_c) in enumerate(operands):
        for right_name, right_fn, right_c in operands[idx:]:
            left_expr = _expr_for_input(left_name)
            right_expr = _expr_for_input(right_name)
            for op_name, op_fn, op_c in (
                ("XOR", _xor_bits, 2),
                ("AND", _and_bits, 3),
                ("OR", _or_bits, 3),
                (
                    "XNOR",
                    lambda a, b: _not_bits(_xor_bits(a, b)),
                    4,
                ),
                (
                    "NAND",
                    lambda a, b: _not_bits(_and_bits(a, b)),
                    4,
                ),
                (
                    "NOR",
                    lambda a, b: _not_bits(_or_bits(a, b)),
                    4,
                ),
            ):
                ops.append(
                    (
                        f"{op_name}({left_expr},{right_expr})",
                        lambda bits, lf=left_fn, rf=right_fn, bf=op_fn: bf(
                            lf(bits),
                            rf(bits),
                        ),
                        left_c + right_c + op_c,
                    )
                )
    return ops


@lru_cache(maxsize=1)
def _phase3_ternary_ops() -> list[Transform]:
    operands = sorted(_phase1_base_ops(), key=lambda item: (item[2], item[0]))
    ops: list[Transform] = []

    for i, (left_name, left_fn, left_c) in enumerate(operands):
        for j in range(i, len(operands)):
            mid_name, mid_fn, mid_c = operands[j]
            for right_name, right_fn, right_c in operands[j:]:
                ops.append(
                    (
                        f"MAJ({_expr_for_input(left_name)},{_expr_for_input(mid_name)},{_expr_for_input(right_name)})",
                        lambda bits, lf=left_fn, mf=mid_fn, rf=right_fn: _majority_bits(
                            lf(bits),
                            mf(bits),
                            rf(bits),
                        ),
                        left_c + mid_c + right_c + 5,
                    )
                )

    for sel_name, sel_fn, sel_c in operands:
        for true_name, true_fn, true_c in operands:
            for false_name, false_fn, false_c in operands:
                ops.append(
                    (
                        f"CHOICE({_expr_for_input(sel_name)},{_expr_for_input(true_name)},{_expr_for_input(false_name)})",
                        lambda bits, sf=sel_fn, tf=true_fn, ff=false_fn: _choice_bits(
                            sf(bits),
                            tf(bits),
                            ff(bits),
                        ),
                        sel_c + true_c + false_c + 5,
                    )
                )
    return ops


def _dedupe_evaluated_by_output(
    evaluated: list[tuple[str, Callable[[str], str], int, list[str]]],
) -> list[tuple[str, Callable[[str], str], int, list[str]]]:
    by_values: dict[
        tuple[str, ...], tuple[str, Callable[[str], str], int, list[str]]
    ] = {}
    for name, fn, complexity, produced in evaluated:
        key = tuple(produced)
        existing = by_values.get(key)
        if existing is None or (complexity, name) < (existing[2], existing[0]):
            by_values[key] = (name, fn, complexity, produced)
    return sorted(by_values.values(), key=lambda item: (item[2], item[0]))


def _build_template_index(
    templates: list[tuple[str, Callable[[str], str], int, list[str]]],
) -> TemplateIndex:
    index: TemplateIndex = {}
    for name, fn, complexity, values in templates:
        index.setdefault(tuple(values), []).append((name, fn, complexity))
    for candidates in index.values():
        candidates.sort(key=lambda item: (item[2], item[0]))
    return index


def _collect_phase4_winners(
    *,
    base_with_values: list[tuple[str, Callable[[str], str], int, list[str]]],
    outputs: list[str],
    template_index: TemplateIndex,
) -> list[tuple[str, Callable[[str], str], str, Callable[[str], str], str, int]]:
    winners: list[
        tuple[str, Callable[[str], str], str, Callable[[str], str], str, int]
    ] = []
    for base_name, base_fn, base_c, produced in base_with_values:
        residual_key = tuple(
            _xor_bits(prod, out) for prod, out in zip(produced, outputs)
        )
        for template_name, template_fn, tmpl_c in template_index.get(residual_key, []):
            formula = f"{_expr_for_input(base_name)} XOR {template_name}"
            winners.append(
                (
                    base_name,
                    base_fn,
                    template_name,
                    template_fn,
                    formula,
                    base_c + tmpl_c + 2,
                )
            )
    return winners


def _evaluate_phase_ops(
    *,
    ops: list[Transform],
    inputs: list[str],
    outputs: list[str],
) -> tuple[
    list[tuple[str, Callable[[str], str], int, list[str]]],
    list[tuple[str, Callable[[str], str], str, int]],
    list[tuple[str, Callable[[str], str], str, str, int]],
]:
    evaluated: list[tuple[str, Callable[[str], str], int, list[str]]] = []
    exact_winners: list[tuple[str, Callable[[str], str], str, int]] = []
    affine_winners: list[tuple[str, Callable[[str], str], str, str, int]] = []

    for name, op, complexity in ops:
        produced = [op(inp) for inp in inputs]
        evaluated.append((name, op, complexity, produced))

        if produced == outputs:
            exact_winners.append((name, op, name, complexity))
            continue

        residuals = [_xor_bits(prod, out) for prod, out in zip(produced, outputs)]
        if len(set(residuals)) != 1:
            continue
        mask = residuals[0]
        formula = f"{_expr_for_input(name)} XOR {mask}"
        affine_winners.append((name, op, mask, formula, complexity + 1))

    return evaluated, exact_winners, affine_winners


def solve_bit_manipulation_procedural_next(
    problem: Problem,
    *,
    debug: bool = False,
) -> ProceduralResult:
    examples = problem.examples
    if not examples:
        return ProceduralResult(trace=None, prediction="", mode="invalid")

    inputs = [str(ex.input_value).strip() for ex in examples]
    outputs = [str(ex.output_value).strip() for ex in examples]
    target = str(problem.question).strip()
    if any(not _is_bits8(bits) for bits in inputs + outputs) or not _is_bits8(target):
        return ProceduralResult(trace=None, prediction="", mode="invalid")

    lines: list[str] = [
        "[SYSTEM INIT]",
        "Define bit indices: b7 b6 b5 b4 b3 b2 b1 b0 (MSB to LSB).",
        "",
    ]

    mode = "unsolved"
    prediction = ""
    chosen_formula: Optional[str] = None
    survivors: tuple[str, ...] = ()
    local_weak_bits: tuple[int, ...] = ()
    global_weak_bits: tuple[int, ...] = ()

    solved_phase = 0
    chosen_base_name = ""
    chosen_base_fn: Optional[Callable[[str], str]] = None
    chosen_mask = ""
    chosen_template_name = ""
    chosen_template_fn: Optional[Callable[[str], str]] = None

    all_base_with_values: list[tuple[str, Callable[[str], str], int, list[str]]] = []
    phase12_template_with_values: list[
        tuple[str, Callable[[str], str], int, list[str]]
    ] = []
    phase_specs: tuple[tuple[str, list[Transform], str], ...] = (
        (
            PHASE_HEADERS[0],
            _phase1_base_ops(),
            "Result: No exact or affine base-op match found.",
        ),
        (
            PHASE_HEADERS[1],
            _phase2_binary_ops(),
            "Result: No exact or affine binary-op match found.",
        ),
        (
            PHASE_HEADERS[2],
            _phase3_ternary_ops(),
            "Result: No exact or affine ternary-op match found.",
        ),
    )

    for phase_idx, (header, ops, no_match_line) in enumerate(phase_specs, start=1):
        lines.append(header)
        if solved_phase > 0:
            lines.append("Skipped: exact earlier-phase rule already found.")
            lines.append("")
            continue

        _append_debug(lines, debug, f"phase{phase_idx}_candidate_count={len(ops)}")
        evaluated, exact_winners, affine_winners = _evaluate_phase_ops(
            ops=ops,
            inputs=inputs,
            outputs=outputs,
        )
        all_base_with_values.extend(evaluated)
        if phase_idx <= 2:
            phase12_template_with_values.extend(evaluated)

        if exact_winners:
            exact_winners.sort(key=lambda item: (item[3], item[2]))
            chosen_base_name, chosen_base_fn, chosen_formula, _ = exact_winners[0]
            prediction = chosen_base_fn(target)
            mode = "global_base_op"
            survivors = _unique_keep_order(
                [formula for _, _, formula, _ in exact_winners]
            )
            solved_phase = phase_idx
            lines.append(
                f"Result: Global Operation {chosen_base_name} matches all examples."
            )
            _append_debug(
                lines,
                debug,
                f"phase{phase_idx}_survivors={_debug_preview(survivors)}",
            )
            lines.append("")
            continue

        if affine_winners:
            affine_winners.sort(key=lambda item: (item[4], item[3]))
            chosen_base_name, chosen_base_fn, chosen_mask, chosen_formula, _ = (
                affine_winners[0]
            )
            prediction = _xor_bits(chosen_base_fn(target), chosen_mask)
            mode = "constant_xor_mask" if chosen_base_name == "IN" else "base_plus_mask"
            if chosen_base_name == "IN":
                chosen_formula = f"XOR_MASK({chosen_mask})"
            survivors = _unique_keep_order(
                [formula for _, _, _, formula, _ in affine_winners]
            )
            solved_phase = phase_idx
            if chosen_base_name == "IN":
                lines.append(f"Result: Constant XOR mask {chosen_mask} detected.")
            else:
                lines.append(
                    f"Result: Found operation {chosen_base_name} with constant mask {chosen_mask}."
                )
            _append_debug(
                lines,
                debug,
                f"phase{phase_idx}_survivors={_debug_preview(survivors)}",
            )
            lines.append("")
            continue

        lines.append(no_match_line)
        lines.append("")

    lines.append(PHASE_HEADERS[3])
    if solved_phase > 0:
        lines.append("Skipped: exact earlier-phase rule already found.")
    else:
        base_candidates = _dedupe_evaluated_by_output(all_base_with_values)
        template_candidates = _dedupe_evaluated_by_output(phase12_template_with_values)
        template_index = _build_template_index(template_candidates)
        _append_debug(lines, debug, f"phase4_base_count={len(base_candidates)}")
        _append_debug(lines, debug, f"phase4_template_count={len(template_candidates)}")
        _append_debug(lines, debug, f"phase4_template_buckets={len(template_index)}")

        phase4_winners = _collect_phase4_winners(
            base_with_values=base_candidates,
            outputs=outputs,
            template_index=template_index,
        )

        if phase4_winners:
            phase4_winners.sort(key=lambda item: (item[5], item[4]))
            (
                chosen_base_name,
                chosen_base_fn,
                chosen_template_name,
                chosen_template_fn,
                chosen_formula,
                _,
            ) = phase4_winners[0]
            prediction = _xor_bits(chosen_base_fn(target), chosen_template_fn(target))
            mode = "conditional_residual"
            survivors = _unique_keep_order(
                [formula for _, _, _, _, formula, _ in phase4_winners]
            )
            solved_phase = 4
            lines.append(f"Result: Found residual template {chosen_template_name}.")
            lines.append(
                f"Rule: OUT = {_expr_for_input(chosen_base_name)} XOR {chosen_template_name}"
            )
            _append_debug(lines, debug, f"phase4_survivors={_debug_preview(survivors)}")
        else:
            mode = "unsolved"
            chosen_formula = None
            survivors = ()
            global_weak_bits = tuple(range(N_BITS))
            lines.append("Result: No exact residual template match found.")

    lines.append("")
    lines.append(PHASE_HEADERS[4])
    if mode == "constant_xor_mask":
        lines.append(f"Rule: OUT = IN XOR {chosen_mask}.")
    elif mode == "global_base_op":
        lines.append(f"Rule: OUT = {_expr_for_input(chosen_base_name)}.")
    elif mode == "base_plus_mask":
        lines.append(
            f"Rule: OUT = {_expr_for_input(chosen_base_name)} XOR {chosen_mask}."
        )
    elif mode == "conditional_residual":
        lines.append(
            f"Rule: OUT = {_expr_for_input(chosen_base_name)} XOR {chosen_template_name}."
        )
    else:
        lines.append("Rule: unresolved by procedural phases.")
    _append_debug(lines, debug, f"chosen_formula={chosen_formula}")
    _append_debug(lines, debug, f"mode={mode}")

    lines.append("")
    lines.append(PHASE_HEADERS[5])
    if mode == "constant_xor_mask":
        lines.append(f"TARGET: {target}")
        lines.append(f"MASK: {chosen_mask}")
        lines.append(f"OUT: {_xor_bits(target, chosen_mask)}")
        lines.append(f"\\boxed{{{prediction}}}")
    elif mode == "global_base_op":
        assert chosen_base_fn is not None
        lines.append(f"TARGET: {target}")
        lines.append(
            f"BASE = {_expr_for_target(chosen_base_name)}: {chosen_base_fn(target)}"
        )
        lines.append(f"OUT: {prediction}")
        lines.append(f"\\boxed{{{prediction}}}")
    elif mode == "base_plus_mask":
        assert chosen_base_fn is not None
        base_t = chosen_base_fn(target)
        lines.append(f"TARGET: {target}")
        lines.append(f"BASE = {_expr_for_target(chosen_base_name)}: {base_t}")
        lines.append(f"MASK: {chosen_mask}")
        lines.append(f"OUT: {_xor_bits(base_t, chosen_mask)}")
        lines.append(f"\\boxed{{{prediction}}}")
    elif mode == "conditional_residual":
        assert chosen_base_fn is not None
        assert chosen_template_fn is not None
        base_t = chosen_base_fn(target)
        tmpl_t = chosen_template_fn(target)
        lines.append(f"TARGET: {target}")
        lines.append(f"BASE = {_expr_for_target(chosen_base_name)}: {base_t}")
        lines.append(f"RESIDUAL = {chosen_template_name}: {tmpl_t}")
        lines.append(f"OUT: {_xor_bits(base_t, tmpl_t)}")
        lines.append(f"\\boxed{{{prediction}}}")
    else:
        lines.append("No exact rule discovered.")

    return ProceduralResult(
        trace="\n".join(lines),
        prediction=prediction,
        mode=mode,
        local_weak_bits=local_weak_bits,
        global_weak_bits=global_weak_bits,
        survivors=survivors,
        chosen_formula=chosen_formula,
    )


def reasoning_bit_manipulation_procedural_next(problem: Problem) -> Optional[str]:
    return solve_bit_manipulation_procedural_next(problem).trace
