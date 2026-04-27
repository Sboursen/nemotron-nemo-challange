"""Next-track procedural solver for 8-bit bit-manipulation tasks.

This module intentionally leaves ``solver.py`` unchanged and provides a separate
solver implementation with:

- explicit phase split for base, binary, and ternary operator search
- exact then affine checks in each search phase
- phase-4 residual search over prior phase output pools
- no bit-slicing fallback
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from functools import lru_cache
from typing import Optional

from reasoners.bit_manipulation_procedural.solver import ProceduralResult
from reasoners.store_types import Problem

N_BITS = 8
MASK8 = (1 << N_BITS) - 1

PHASE_HEADERS = (
    "[PHASE 1: BASE OPS SEARCH]",
    "[PHASE 2: BINARY OPS SEARCH]",
    "[PHASE 3: TERNARY OPS SEARCH]",
    "[PHASE 4: CONDITIONAL RESIDUAL ANALYSIS]",
    "[PHASE 5: RULE SYNTHESIS]",
    "[PHASE 6: TARGET EXECUTION]",
)

Transform = tuple[str, Callable[[str], str], int]
IntTransform = tuple[str, Callable[[int], int], int]
EvaluatedCandidate = tuple[str, int, tuple[int, ...], int, int, int]
TemplateChoice = tuple[str, int, int]
TemplateIndex = dict[tuple[int, ...], list[TemplateChoice]]


def _is_bits8(value: str) -> bool:
    return len(value) == N_BITS and all(ch in {"0", "1"} for ch in value)


def _bits_to_int(bits: str) -> int:
    return int(bits, 2)


def _int_to_bits(value: int) -> str:
    return format(value & MASK8, "08b")


def _not_int(value: int) -> int:
    return (~value) & MASK8


def _shl_int(value: int, k: int) -> int:
    if k == 0:
        return value & MASK8
    return (value << k) & MASK8


def _shr_int(value: int, k: int) -> int:
    if k == 0:
        return value & MASK8
    return (value >> k) & MASK8


def _rotl_int(value: int, k: int) -> int:
    if k == 0:
        return value & MASK8
    s = k % N_BITS
    return ((value << s) | (value >> (N_BITS - s))) & MASK8


def _rev_int(value: int) -> int:
    value &= MASK8
    value = ((value & 0xF0) >> 4) | ((value & 0x0F) << 4)
    value = ((value & 0xCC) >> 2) | ((value & 0x33) << 2)
    value = ((value & 0xAA) >> 1) | ((value & 0x55) << 1)
    return value


def _majority_int(a: int, b: int, c: int) -> int:
    return ((a & b) | (c & (a ^ b))) & MASK8


def _choice_int(selector: int, if_true: int, if_false: int) -> int:
    return ((selector & if_true) | (_not_int(selector) & if_false)) & MASK8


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


def _candidate_rank(candidate: EvaluatedCandidate) -> tuple[int, int, int, str]:
    name, complexity, _, _, phase_index, operator_index = candidate
    return (phase_index, operator_index, complexity, name)


def _upsert_best_by_output(
    by_values: dict[tuple[int, ...], EvaluatedCandidate],
    candidate: EvaluatedCandidate,
) -> None:
    key = candidate[2]
    existing = by_values.get(key)
    if existing is None or _candidate_rank(candidate) < _candidate_rank(existing):
        by_values[key] = candidate


def _split_exact_and_affine_winners(
    evaluated: list[EvaluatedCandidate],
    outputs: tuple[int, ...],
) -> tuple[
    list[tuple[str, str, int, int]],
    list[tuple[str, int, str, int, int]],
]:
    exact_winners: list[tuple[str, str, int, int]] = []
    affine_winners: list[tuple[str, int, str, int, int]] = []

    for name, complexity, produced, target_out, _, _ in evaluated:
        if produced == outputs:
            exact_winners.append((name, name, complexity, target_out))
            continue

        mask = produced[0] ^ outputs[0]
        if any((prod ^ out) != mask for prod, out in zip(produced, outputs)):
            continue
        formula = f"{_expr_for_input(name)} XOR {_int_to_bits(mask)}"
        affine_winners.append((name, mask, formula, complexity + 1, target_out))

    return exact_winners, affine_winners


def _evaluate_phase1_candidates(
    inputs: tuple[int, ...], target: int
) -> list[EvaluatedCandidate]:
    evaluated: list[EvaluatedCandidate] = []
    for operator_index, (name, op, complexity) in enumerate(_phase1_base_ops_int()):
        produced = tuple(op(inp) for inp in inputs)
        target_out = op(target)
        evaluated.append((name, complexity, produced, target_out, 1, operator_index))
    return evaluated


def _evaluate_phase2_from_phase1(
    phase1_evaluated: list[EvaluatedCandidate],
) -> list[EvaluatedCandidate]:
    evaluated: list[EvaluatedCandidate] = []
    operator_index = 0
    for idx, (left_name, left_c, left_vals, left_target, _, _) in enumerate(
        phase1_evaluated
    ):
        for right_name, right_c, right_vals, right_target, _, _ in phase1_evaluated[
            idx + 1 :
        ]:
            left_expr = _expr_for_input(left_name)
            right_expr = _expr_for_input(right_name)
            for op_name, op_c in (("XOR", 2), ("AND", 3), ("OR", 3)):
                name = f"{op_name}({left_expr},{right_expr})"
                if op_name == "XOR":
                    produced = tuple(a ^ b for a, b in zip(left_vals, right_vals))
                    target_out = left_target ^ right_target
                elif op_name == "AND":
                    produced = tuple(
                        (a & b) & MASK8 for a, b in zip(left_vals, right_vals)
                    )
                    target_out = (left_target & right_target) & MASK8
                else:
                    produced = tuple(
                        (a | b) & MASK8 for a, b in zip(left_vals, right_vals)
                    )
                    target_out = (left_target | right_target) & MASK8
                evaluated.append(
                    (
                        name,
                        left_c + right_c + op_c,
                        produced,
                        target_out,
                        2,
                        operator_index,
                    )
                )
                operator_index += 1
    return evaluated


def _iter_phase3_from_phase1(
    phase1_evaluated: list[EvaluatedCandidate],
) -> Iterator[EvaluatedCandidate]:
    operands = sorted(phase1_evaluated, key=lambda item: (item[1], item[0]))
    operand_count = len(operands)
    exprs = [_expr_for_input(item[0]) for item in operands]
    complexities = [item[1] for item in operands]
    values = [item[2] for item in operands]
    targets = [item[3] for item in operands]
    n_examples = len(values[0]) if values else 0

    pair_and_values: list[list[tuple[int, ...]]] = [
        [tuple() for _ in range(operand_count)] for _ in range(operand_count)
    ]
    pair_xor_values: list[list[tuple[int, ...]]] = [
        [tuple() for _ in range(operand_count)] for _ in range(operand_count)
    ]
    pair_and_targets: list[list[int]] = [
        [0 for _ in range(operand_count)] for _ in range(operand_count)
    ]
    pair_xor_targets: list[list[int]] = [
        [0 for _ in range(operand_count)] for _ in range(operand_count)
    ]

    for i in range(operand_count):
        left_vals = values[i]
        left_target = targets[i]
        for j in range(i, operand_count):
            right_vals = values[j]
            right_target = targets[j]
            and_vals = tuple((a & b) & MASK8 for a, b in zip(left_vals, right_vals))
            xor_vals = tuple((a ^ b) & MASK8 for a, b in zip(left_vals, right_vals))
            pair_and_values[i][j] = and_vals
            pair_xor_values[i][j] = xor_vals
            pair_and_targets[i][j] = (left_target & right_target) & MASK8
            pair_xor_targets[i][j] = (left_target ^ right_target) & MASK8

    sel_and_true_values: list[list[tuple[int, ...]]] = [
        [tuple() for _ in range(operand_count)] for _ in range(operand_count)
    ]
    nsel_and_false_values: list[list[tuple[int, ...]]] = [
        [tuple() for _ in range(operand_count)] for _ in range(operand_count)
    ]
    sel_and_true_targets: list[list[int]] = [
        [0 for _ in range(operand_count)] for _ in range(operand_count)
    ]
    nsel_and_false_targets: list[list[int]] = [
        [0 for _ in range(operand_count)] for _ in range(operand_count)
    ]

    for s in range(operand_count):
        sel_vals = values[s]
        nsel_vals = tuple(_not_int(v) for v in sel_vals)
        sel_target = targets[s]
        nsel_target = _not_int(sel_target)
        for t in range(operand_count):
            true_vals = values[t]
            false_vals = values[t]
            sel_and_true_values[s][t] = tuple(
                (a & b) & MASK8 for a, b in zip(sel_vals, true_vals)
            )
            nsel_and_false_values[s][t] = tuple(
                (a & b) & MASK8 for a, b in zip(nsel_vals, false_vals)
            )
            sel_and_true_targets[s][t] = (sel_target & targets[t]) & MASK8
            nsel_and_false_targets[s][t] = (nsel_target & targets[t]) & MASK8

    operator_index = 0
    for i in range(operand_count):
        left_expr = exprs[i]
        left_c = complexities[i]
        for j in range(i, operand_count):
            mid_expr = exprs[j]
            mid_c = complexities[j]
            pair_and_vals = pair_and_values[i][j]
            pair_xor_vals = pair_xor_values[i][j]
            pair_and_target = pair_and_targets[i][j]
            pair_xor_target = pair_xor_targets[i][j]
            for k in range(j, operand_count):
                right_expr = exprs[k]
                right_c = complexities[k]
                right_vals = values[k]
                right_target = targets[k]
                name = f"MAJ({left_expr},{mid_expr},{right_expr})"
                if n_examples == 0:
                    produced = tuple()
                else:
                    produced = tuple(
                        (ab | (cv & axb)) & MASK8
                        for ab, axb, cv in zip(pair_and_vals, pair_xor_vals, right_vals)
                    )
                target_out = (
                    pair_and_target | (right_target & pair_xor_target)
                ) & MASK8
                yield (
                    name,
                    left_c + mid_c + right_c + 5,
                    produced,
                    target_out,
                    3,
                    operator_index,
                )
                operator_index += 1

    for s in range(operand_count):
        sel_expr = exprs[s]
        sel_c = complexities[s]
        for t in range(operand_count):
            true_expr = exprs[t]
            true_c = complexities[t]
            sel_true_vals = sel_and_true_values[s][t]
            sel_true_target = sel_and_true_targets[s][t]
            for f in range(operand_count):
                false_expr = exprs[f]
                false_c = complexities[f]
                nsel_false_vals = nsel_and_false_values[s][f]
                nsel_false_target = nsel_and_false_targets[s][f]
                name = f"CHOICE({sel_expr},{true_expr},{false_expr})"
                if n_examples == 0:
                    produced = tuple()
                else:
                    produced = tuple(
                        (left | right) & MASK8
                        for left, right in zip(sel_true_vals, nsel_false_vals)
                    )
                target_out = (sel_true_target | nsel_false_target) & MASK8
                yield (
                    name,
                    sel_c + true_c + false_c + 5,
                    produced,
                    target_out,
                    3,
                    operator_index,
                )
                operator_index += 1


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
def _unary_seed_ops_int() -> list[IntTransform]:
    unary: list[IntTransform] = [
        ("IN", lambda value: value & MASK8, 0),
        ("ZERO", lambda _: 0, 1),
        ("ONES", lambda _: MASK8, 1),
    ]

    for k in range(1, N_BITS):
        unary.append((f"SHL{k}", lambda value, kk=k: _shl_int(value, kk), 1 + k))
    for k in range(1, N_BITS):
        unary.append((f"SHR{k}", lambda value, kk=k: _shr_int(value, kk), 1 + k))
    for k in range(1, N_BITS):
        unary.append((f"ROTL{k}", lambda value, kk=k: _rotl_int(value, kk), 1 + k))

    unary.append(("REV", _rev_int, 3))
    return unary


@lru_cache(maxsize=1)
def _phase1_base_ops_int() -> list[IntTransform]:
    unary = _unary_seed_ops_int()
    ops = list(unary)
    for name, fn, complexity in unary:
        ops.append(
            (
                f"NOT({_expr_for_input(name)})",
                lambda value, inner_fn=fn: _not_int(inner_fn(value)),
                complexity + 1,
            )
        )
    return ops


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
        for right_name, right_fn, right_c in operands[idx + 1 :]:
            left_expr = _expr_for_input(left_name)
            right_expr = _expr_for_input(right_name)
            for op_name, op_fn, op_c in (
                ("XOR", _xor_bits, 2),
                ("AND", _and_bits, 3),
                ("OR", _or_bits, 3),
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
    evaluated: list[EvaluatedCandidate],
) -> list[EvaluatedCandidate]:
    by_values: dict[tuple[int, ...], EvaluatedCandidate] = {}
    for candidate in evaluated:
        _upsert_best_by_output(by_values, candidate)
    return sorted(by_values.values(), key=_candidate_rank)


def _build_template_index(
    templates: list[EvaluatedCandidate],
) -> TemplateIndex:
    index: TemplateIndex = {}
    for name, complexity, values, target_out, _, _ in templates:
        index.setdefault(tuple(values), []).append((name, complexity, target_out))
    for candidates in index.values():
        candidates.sort(key=lambda item: (item[1], item[0]))
    return index


def _collect_phase4_winners(
    *,
    base_with_values: list[EvaluatedCandidate],
    outputs: tuple[int, ...],
    template_index: TemplateIndex,
) -> list[tuple[str, str, str, int, int, int]]:
    winners: list[tuple[str, str, str, int, int, int]] = []
    for base_name, base_c, produced, base_target, _, _ in base_with_values:
        residual_key = tuple(
            (prod ^ out) & MASK8 for prod, out in zip(produced, outputs)
        )
        for template_name, tmpl_c, tmpl_target in template_index.get(residual_key, []):
            formula = f"{_expr_for_input(base_name)} XOR {template_name}"
            winners.append(
                (
                    base_name,
                    template_name,
                    formula,
                    base_c + tmpl_c + 2,
                    base_target,
                    tmpl_target,
                )
            )
    return winners


def solve_bit_manipulation_procedural_next(
    problem: Problem,
    *,
    debug: bool = False,
) -> ProceduralResult:
    examples = problem.examples
    if not examples:
        return ProceduralResult(trace=None, prediction="", mode="invalid")

    inputs_bits = [str(ex.input_value).strip() for ex in examples]
    outputs_bits = [str(ex.output_value).strip() for ex in examples]
    target_bits = str(problem.question).strip()
    if any(not _is_bits8(bits) for bits in inputs_bits + outputs_bits) or not _is_bits8(
        target_bits
    ):
        return ProceduralResult(trace=None, prediction="", mode="invalid")

    inputs = tuple(_bits_to_int(bits) for bits in inputs_bits)
    outputs = tuple(_bits_to_int(bits) for bits in outputs_bits)
    target = _bits_to_int(target_bits)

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
    chosen_base_target = 0
    chosen_mask = 0
    chosen_template_name = ""
    chosen_template_target = 0

    all_base_by_output: dict[tuple[int, ...], EvaluatedCandidate] = {}
    phase12_template_by_output: dict[tuple[int, ...], EvaluatedCandidate] = {}

    lines.append(PHASE_HEADERS[0])
    phase1_evaluated = _evaluate_phase1_candidates(inputs, target)
    _append_debug(lines, debug, f"phase1_candidate_count={len(phase1_evaluated)}")
    for candidate in phase1_evaluated:
        _upsert_best_by_output(all_base_by_output, candidate)
        _upsert_best_by_output(phase12_template_by_output, candidate)
    phase1_exact, phase1_affine = _split_exact_and_affine_winners(
        phase1_evaluated, outputs
    )

    if phase1_exact:
        phase1_exact.sort(key=lambda item: (item[2], item[1]))
        chosen_base_name, chosen_formula, _, chosen_base_target = phase1_exact[0]
        prediction = _int_to_bits(chosen_base_target)
        mode = "global_base_op"
        survivors = _unique_keep_order([formula for _, formula, _, _ in phase1_exact])
        solved_phase = 1
        lines.append(
            f"Result: Global Operation {chosen_base_name} matches all examples."
        )
        _append_debug(lines, debug, f"phase1_survivors={_debug_preview(survivors)}")
    elif phase1_affine:
        phase1_affine.sort(key=lambda item: (item[3], item[2]))
        (
            chosen_base_name,
            chosen_mask,
            chosen_formula,
            _,
            chosen_base_target,
        ) = phase1_affine[0]
        prediction = _int_to_bits(chosen_base_target ^ chosen_mask)
        mode = "constant_xor_mask" if chosen_base_name == "IN" else "base_plus_mask"
        if chosen_base_name == "IN":
            chosen_formula = f"XOR_MASK({_int_to_bits(chosen_mask)})"
        survivors = _unique_keep_order(
            [formula for _, _, formula, _, _ in phase1_affine]
        )
        solved_phase = 1
        if chosen_base_name == "IN":
            lines.append(
                f"Result: Constant XOR mask {_int_to_bits(chosen_mask)} detected."
            )
        else:
            lines.append(
                "Result: Found operation "
                f"{chosen_base_name} with constant mask {_int_to_bits(chosen_mask)}."
            )
        _append_debug(lines, debug, f"phase1_survivors={_debug_preview(survivors)}")
    else:
        lines.append("Result: No exact or affine base-op match found.")
    lines.append("")

    lines.append(PHASE_HEADERS[1])
    if solved_phase > 0:
        lines.append("Skipped: exact earlier-phase rule already found.")
    else:
        phase2_evaluated = _evaluate_phase2_from_phase1(phase1_evaluated)
        _append_debug(lines, debug, f"phase2_candidate_count={len(phase2_evaluated)}")
        for candidate in phase2_evaluated:
            _upsert_best_by_output(all_base_by_output, candidate)
            _upsert_best_by_output(phase12_template_by_output, candidate)
        phase2_exact, phase2_affine = _split_exact_and_affine_winners(
            phase2_evaluated, outputs
        )

        if phase2_exact:
            phase2_exact.sort(key=lambda item: (item[2], item[1]))
            chosen_base_name, chosen_formula, _, chosen_base_target = phase2_exact[0]
            prediction = _int_to_bits(chosen_base_target)
            mode = "global_base_op"
            survivors = _unique_keep_order(
                [formula for _, formula, _, _ in phase2_exact]
            )
            solved_phase = 2
            lines.append(
                f"Result: Global Operation {chosen_base_name} matches all examples."
            )
            _append_debug(lines, debug, f"phase2_survivors={_debug_preview(survivors)}")
        elif phase2_affine:
            phase2_affine.sort(key=lambda item: (item[3], item[2]))
            (
                chosen_base_name,
                chosen_mask,
                chosen_formula,
                _,
                chosen_base_target,
            ) = phase2_affine[0]
            prediction = _int_to_bits(chosen_base_target ^ chosen_mask)
            mode = "constant_xor_mask" if chosen_base_name == "IN" else "base_plus_mask"
            if chosen_base_name == "IN":
                chosen_formula = f"XOR_MASK({_int_to_bits(chosen_mask)})"
            survivors = _unique_keep_order(
                [formula for _, _, formula, _, _ in phase2_affine]
            )
            solved_phase = 2
            if chosen_base_name == "IN":
                lines.append(
                    f"Result: Constant XOR mask {_int_to_bits(chosen_mask)} detected."
                )
            else:
                lines.append(
                    "Result: Found operation "
                    f"{chosen_base_name} with constant mask {_int_to_bits(chosen_mask)}."
                )
            _append_debug(lines, debug, f"phase2_survivors={_debug_preview(survivors)}")
        else:
            lines.append("Result: No exact or affine binary-op match found.")
    lines.append("")

    lines.append(PHASE_HEADERS[2])
    if solved_phase > 0:
        lines.append("Skipped: exact earlier-phase rule already found.")
    else:
        phase3_exact: list[tuple[str, str, int, int]] = []
        phase3_affine: list[tuple[str, int, str, int, int]] = []
        phase3_count = 0

        for candidate in _iter_phase3_from_phase1(phase1_evaluated):
            phase3_count += 1
            _upsert_best_by_output(all_base_by_output, candidate)

            name, complexity, produced, target_out, _, _ = candidate
            if produced == outputs:
                phase3_exact.append((name, name, complexity, target_out))
                continue

            mask = produced[0] ^ outputs[0]
            if any((prod ^ out) != mask for prod, out in zip(produced, outputs)):
                continue

            formula = f"{_expr_for_input(name)} XOR {_int_to_bits(mask)}"
            phase3_affine.append((name, mask, formula, complexity + 1, target_out))

        _append_debug(lines, debug, f"phase3_candidate_count={phase3_count}")

        if phase3_exact:
            phase3_exact.sort(key=lambda item: (item[2], item[1]))
            chosen_base_name, chosen_formula, _, chosen_base_target = phase3_exact[0]
            prediction = _int_to_bits(chosen_base_target)
            mode = "global_base_op"
            survivors = _unique_keep_order(
                [formula for _, formula, _, _ in phase3_exact]
            )
            solved_phase = 3
            lines.append(
                f"Result: Global Operation {chosen_base_name} matches all examples."
            )
            _append_debug(lines, debug, f"phase3_survivors={_debug_preview(survivors)}")
        elif phase3_affine:
            phase3_affine.sort(key=lambda item: (item[3], item[2]))
            (
                chosen_base_name,
                chosen_mask,
                chosen_formula,
                _,
                chosen_base_target,
            ) = phase3_affine[0]
            prediction = _int_to_bits(chosen_base_target ^ chosen_mask)
            mode = "constant_xor_mask" if chosen_base_name == "IN" else "base_plus_mask"
            if chosen_base_name == "IN":
                chosen_formula = f"XOR_MASK({_int_to_bits(chosen_mask)})"
            survivors = _unique_keep_order(
                [formula for _, _, formula, _, _ in phase3_affine]
            )
            solved_phase = 3
            if chosen_base_name == "IN":
                lines.append(
                    f"Result: Constant XOR mask {_int_to_bits(chosen_mask)} detected."
                )
            else:
                lines.append(
                    "Result: Found operation "
                    f"{chosen_base_name} with constant mask {_int_to_bits(chosen_mask)}."
                )
            _append_debug(lines, debug, f"phase3_survivors={_debug_preview(survivors)}")
        else:
            lines.append("Result: No exact or affine ternary-op match found.")
    lines.append("")

    lines.append(PHASE_HEADERS[3])
    if solved_phase > 0:
        lines.append("Skipped: exact earlier-phase rule already found.")
    else:
        base_candidates = sorted(all_base_by_output.values(), key=_candidate_rank)
        template_candidates = sorted(
            phase12_template_by_output.values(), key=_candidate_rank
        )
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
            phase4_winners.sort(key=lambda item: (item[3], item[2]))
            (
                chosen_base_name,
                chosen_template_name,
                chosen_formula,
                _,
                chosen_base_target,
                chosen_template_target,
            ) = phase4_winners[0]
            prediction = _int_to_bits(chosen_base_target ^ chosen_template_target)
            mode = "conditional_residual"
            survivors = _unique_keep_order(
                [formula for _, _, formula, _, _, _ in phase4_winners]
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
        lines.append(f"Rule: OUT = IN XOR {_int_to_bits(chosen_mask)}.")
    elif mode == "global_base_op":
        lines.append(f"Rule: OUT = {_expr_for_input(chosen_base_name)}.")
    elif mode == "base_plus_mask":
        lines.append(
            "Rule: OUT = "
            f"{_expr_for_input(chosen_base_name)} XOR {_int_to_bits(chosen_mask)}."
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
        lines.append(f"TARGET: {target_bits}")
        lines.append(f"MASK: {_int_to_bits(chosen_mask)}")
        lines.append(f"OUT: {_int_to_bits(target ^ chosen_mask)}")
        lines.append(f"\\boxed{{{prediction}}}")
    elif mode == "global_base_op":
        lines.append(f"TARGET: {target_bits}")
        lines.append(
            "BASE = "
            f"{_expr_for_target(chosen_base_name)}: {_int_to_bits(chosen_base_target)}"
        )
        lines.append(f"OUT: {prediction}")
        lines.append(f"\\boxed{{{prediction}}}")
    elif mode == "base_plus_mask":
        base_t = chosen_base_target
        lines.append(f"TARGET: {target_bits}")
        lines.append(
            f"BASE = {_expr_for_target(chosen_base_name)}: {_int_to_bits(base_t)}"
        )
        lines.append(f"MASK: {_int_to_bits(chosen_mask)}")
        lines.append(f"OUT: {_int_to_bits(base_t ^ chosen_mask)}")
        lines.append(f"\\boxed{{{prediction}}}")
    elif mode == "conditional_residual":
        base_t = chosen_base_target
        tmpl_t = chosen_template_target
        lines.append(f"TARGET: {target_bits}")
        lines.append(
            f"BASE = {_expr_for_target(chosen_base_name)}: {_int_to_bits(base_t)}"
        )
        lines.append(f"RESIDUAL = {chosen_template_name}: {_int_to_bits(tmpl_t)}")
        lines.append(f"OUT: {_int_to_bits(base_t ^ tmpl_t)}")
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


def solve_bit_manipulation_procedural_next_v2(
    problem: Problem,
    *,
    debug: bool = False,
) -> ProceduralResult:
    return solve_bit_manipulation_procedural_next(problem, debug=debug)


def reasoning_bit_manipulation_procedural_next_v2(problem: Problem) -> Optional[str]:
    return solve_bit_manipulation_procedural_next_v2(problem).trace
