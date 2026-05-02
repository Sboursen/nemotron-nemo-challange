"""Standalone procedural solver for 8-bit bit-manipulation tasks.

The solver follows a deterministic phase protocol and does not depend on Tong's
per-bit heuristic solver.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from typing import Optional

from reasoners.store_types import Problem

N_BITS = 8
PHASE_HEADERS = (
    "[PHASE 1: GLOBAL BASE / AFFINE SEARCH]",
    "[PHASE 2: CONDITIONAL RESIDUAL ANALYSIS]",
    "[PHASE 3: RULE SYNTHESIS]",
    "[PHASE 4: TARGET EXECUTION]",
)


@dataclass(frozen=True)
class ProceduralResult:
    trace: Optional[str]
    prediction: str
    mode: str
    local_weak_bits: tuple[int, ...] = ()
    global_weak_bits: tuple[int, ...] = ()
    survivors: tuple[str, ...] = ()
    chosen_formula: Optional[str] = None
    solved_phase: int = 0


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


def _rotr(bits: str, k: int) -> str:
    if k == 0:
        return bits
    s = k % N_BITS
    return bits[-s:] + bits[:-s]


def _rev(bits: str) -> str:
    return bits[::-1]


def _nibble_swap(bits: str) -> str:
    return bits[4:] + bits[:4]


def _bit_label(pos: int) -> str:
    return f"b{N_BITS - 1 - pos}"


def _unique_keep_order(values: list[str]) -> tuple[str, ...]:
    out: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        out.append(value)
    return tuple(out)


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
    if "(IN)" in name:
        return name.replace("(IN)", "(TARGET)")
    return f"{name}(TARGET)"


@lru_cache(maxsize=1)
def _base_ops() -> list[tuple[str, Callable[[str], str], int]]:
    ops: list[tuple[str, Callable[[str], str], int]] = []
    unary_seed: list[tuple[str, Callable[[str], str], int]] = [
        ("IN", lambda bits: bits, 0),
        ("ZERO", lambda bits: "0" * N_BITS, 1),
        ("ONES", lambda bits: "1" * N_BITS, 1),
    ]
    for k in range(1, N_BITS):
        unary_seed.append((f"SHL{k}", lambda bits, kk=k: _shl(bits, kk), 1 + k))
    for k in range(1, N_BITS):
        unary_seed.append((f"SHR{k}", lambda bits, kk=k: _shr(bits, kk), 1 + k))
    for k in range(1, N_BITS):
        unary_seed.append((f"ROTL{k}", lambda bits, kk=k: _rotl(bits, kk), 1 + k))
    for k in range(1, N_BITS):
        unary_seed.append((f"ROTR{k}", lambda bits, kk=k: _rotr(bits, kk), 1 + k))
    unary_seed.append(("NIBBLE_SWAP", _nibble_swap, 3))
    unary_seed.append(("REV", _rev, 3))

    ops.extend(unary_seed)
    for name, fn, complexity in unary_seed:
        ops.append(
            (
                f"NOT({_expr_for_input(name)})",
                lambda bits, inner_fn=fn: _not_bits(inner_fn(bits)),
                complexity + 1,
            )
        )

    unary_lookup = {name: (fn, complexity) for name, fn, complexity in unary_seed}
    binary_seed: list[tuple[str, Callable[[str], str], int]] = []
    binary_seen: set[str] = set()

    def add_binary_seed(name: str, fn: Callable[[str], str], complexity: int) -> None:
        if name in binary_seen:
            return
        binary_seen.add(name)
        binary_seed.append((name, fn, complexity))

    for name, fn, complexity in unary_seed:
        add_binary_seed(name, fn, complexity)
    for name, fn, complexity in unary_seed:
        add_binary_seed(
            f"NOT({_expr_for_input(name)})",
            lambda bits, inner_fn=fn: _not_bits(inner_fn(bits)),
            complexity + 1,
        )

    for i, (left_name, left_fn, left_c) in enumerate(binary_seed):
        for right_name, right_fn, right_c in binary_seed[i:]:
            left_expr = _expr_for_input(left_name)
            right_expr = _expr_for_input(right_name)
            ops.append(
                (
                    f"XOR({left_expr},{right_expr})",
                    lambda bits, lf=left_fn, rf=right_fn: _xor_bits(lf(bits), rf(bits)),
                    left_c + right_c + 2,
                )
            )
            ops.append(
                (
                    f"AND({left_expr},{right_expr})",
                    lambda bits, lf=left_fn, rf=right_fn: _and_bits(lf(bits), rf(bits)),
                    left_c + right_c + 3,
                )
            )
            ops.append(
                (
                    f"OR({left_expr},{right_expr})",
                    lambda bits, lf=left_fn, rf=right_fn: _or_bits(lf(bits), rf(bits)),
                    left_c + right_c + 3,
                )
            )
            ops.append(
                (
                    f"XNOR({left_expr},{right_expr})",
                    lambda bits, lf=left_fn, rf=right_fn: _not_bits(
                        _xor_bits(lf(bits), rf(bits))
                    ),
                    left_c + right_c + 4,
                )
            )
            ops.append(
                (
                    f"NAND({left_expr},{right_expr})",
                    lambda bits, lf=left_fn, rf=right_fn: _not_bits(
                        _and_bits(lf(bits), rf(bits))
                    ),
                    left_c + right_c + 4,
                )
            )
            ops.append(
                (
                    f"NOR({left_expr},{right_expr})",
                    lambda bits, lf=left_fn, rf=right_fn: _not_bits(
                        _or_bits(lf(bits), rf(bits))
                    ),
                    left_c + right_c + 4,
                )
            )

    maj_seed_names = tuple(name for name, _, _ in unary_seed)
    maj_seed = [
        (name, unary_lookup[name][0], unary_lookup[name][1])
        for name in maj_seed_names
        if name in unary_lookup
    ]
    for i, (left_name, left_fn, left_c) in enumerate(maj_seed):
        for j in range(i, len(maj_seed)):
            mid_name, mid_fn, mid_c = maj_seed[j]
            for right_name, right_fn, right_c in maj_seed[j:]:
                left_expr = _expr_for_input(left_name)
                mid_expr = _expr_for_input(mid_name)
                right_expr = _expr_for_input(right_name)
                ops.append(
                    (
                        f"MAJ({left_expr},{mid_expr},{right_expr})",
                        lambda bits, lf=left_fn, mf=mid_fn, rf=right_fn: _majority_bits(
                            lf(bits),
                            mf(bits),
                            rf(bits),
                        ),
                        left_c + mid_c + right_c + 5,
                    )
                )

    choice_seed_names = (
        "IN",
        "SHL1",
        "SHL2",
        "SHR1",
        "SHR2",
        "ROTL1",
        "ROTR1",
        "REV",
        "NIBBLE_SWAP",
    )
    choice_seed = [
        (name, unary_lookup[name][0], unary_lookup[name][1])
        for name in choice_seed_names
        if name in unary_lookup
    ]
    for sel_name, sel_fn, sel_c in choice_seed:
        for true_name, true_fn, true_c in choice_seed:
            for false_name, false_fn, false_c in choice_seed:
                sel_expr = _expr_for_input(sel_name)
                true_expr = _expr_for_input(true_name)
                false_expr = _expr_for_input(false_name)
                ops.append(
                    (
                        f"CHOICE({sel_expr},{true_expr},{false_expr})",
                        lambda bits, sf=sel_fn, tf=true_fn, ff=false_fn: _choice_bits(
                            sf(bits),
                            tf(bits),
                            ff(bits),
                        ),
                        sel_c + true_c + false_c + 5,
                    )
                )

    return ops


@lru_cache(maxsize=1)
def _residual_templates() -> list[tuple[str, Callable[[str], str], int]]:
    templates: list[tuple[str, Callable[[str], str], int]] = []
    unary_seed: list[tuple[str, Callable[[str], str], int]] = [
        ("IN", lambda bits: bits, 0)
    ]

    for k in range(1, N_BITS):
        unary_seed.append((f"SHL{k}(IN)", lambda bits, kk=k: _shl(bits, kk), 1 + k))
    for k in range(1, N_BITS):
        unary_seed.append((f"SHR{k}(IN)", lambda bits, kk=k: _shr(bits, kk), 1 + k))
    for k in range(1, N_BITS):
        unary_seed.append((f"ROTL{k}(IN)", lambda bits, kk=k: _rotl(bits, kk), 1 + k))
    for k in range(1, N_BITS):
        unary_seed.append((f"ROTR{k}(IN)", lambda bits, kk=k: _rotr(bits, kk), 1 + k))
    unary_seed.append(("NIBBLE_SWAP(IN)", _nibble_swap, 3))
    unary_seed.append(("REV(IN)", _rev, 3))

    templates.extend(unary_seed)
    for name, fn, complexity in unary_seed:
        templates.append(
            (
                f"NOT({name})",
                lambda bits, inner_fn=fn: _not_bits(inner_fn(bits)),
                complexity + 1,
            )
        )

    binary_seed: list[tuple[str, Callable[[str], str], int]] = []
    binary_seen: set[str] = set()

    def add_binary_seed(name: str, fn: Callable[[str], str], complexity: int) -> None:
        if name in binary_seen:
            return
        binary_seen.add(name)
        binary_seed.append((name, fn, complexity))

    for name, fn, complexity in unary_seed:
        add_binary_seed(name, fn, complexity)
    for name, fn, complexity in unary_seed:
        add_binary_seed(
            f"NOT({name})",
            lambda bits, inner_fn=fn: _not_bits(inner_fn(bits)),
            complexity + 1,
        )

    for i, (left_name, left_fn, left_c) in enumerate(binary_seed):
        for right_name, right_fn, right_c in binary_seed[i:]:
            templates.append(
                (
                    f"XOR({left_name},{right_name})",
                    lambda bits, lf=left_fn, rf=right_fn: _xor_bits(lf(bits), rf(bits)),
                    left_c + right_c + 2,
                )
            )
            templates.append(
                (
                    f"AND({left_name},{right_name})",
                    lambda bits, lf=left_fn, rf=right_fn: _and_bits(lf(bits), rf(bits)),
                    left_c + right_c + 3,
                )
            )
            templates.append(
                (
                    f"OR({left_name},{right_name})",
                    lambda bits, lf=left_fn, rf=right_fn: _or_bits(lf(bits), rf(bits)),
                    left_c + right_c + 3,
                )
            )

    for i, (left_name, left_fn, left_c) in enumerate(unary_seed):
        for j in range(i, len(unary_seed)):
            mid_name, mid_fn, mid_c = unary_seed[j]
            for right_name, right_fn, right_c in unary_seed[j:]:
                templates.append(
                    (
                        f"MAJ({left_name},{mid_name},{right_name})",
                        lambda bits, lf=left_fn, mf=mid_fn, rf=right_fn: _majority_bits(
                            lf(bits),
                            mf(bits),
                            rf(bits),
                        ),
                        left_c + mid_c + right_c + 5,
                    )
                )

    choice_seed = sorted(unary_seed, key=lambda item: (item[2], item[0]))[:16]
    for sel_name, sel_fn, sel_c in choice_seed:
        for true_name, true_fn, true_c in choice_seed:
            for false_name, false_fn, false_c in choice_seed:
                templates.append(
                    (
                        f"CHOICE({sel_name},{true_name},{false_name})",
                        lambda bits, sf=sel_fn, tf=true_fn, ff=false_fn: _choice_bits(
                            sf(bits),
                            tf(bits),
                            ff(bits),
                        ),
                        sel_c + true_c + false_c + 5,
                    )
                )

    return templates


def _fit_bit_slicing(
    inputs: list[str],
    outputs: list[str],
    target: str,
) -> tuple[bool, str, str, tuple[int, ...], tuple[int, ...], list[str]]:
    bit_exprs: list[str] = [""] * N_BITS
    target_bits: list[str] = [""] * N_BITS
    lines: list[str] = []
    solved_count = 0

    target_columns = [
        "".join(out[out_pos] for out in outputs) for out_pos in range(N_BITS)
    ]
    input_columns = ["".join(inp[in_pos] for inp in inputs) for in_pos in range(N_BITS)]

    used_unary_inputs: set[int] = set()
    for out_pos in range(N_BITS):
        out_col = target_columns[out_pos]
        if out_col == "0" * len(outputs):
            bit_exprs[out_pos] = "0"
            target_bits[out_pos] = "0"
            solved_count += 1
            continue
        if out_col == "1" * len(outputs):
            bit_exprs[out_pos] = "1"
            target_bits[out_pos] = "1"
            solved_count += 1

    direct_candidates: dict[int, list[int]] = {}
    not_candidates: dict[int, list[int]] = {}
    for out_pos in range(N_BITS):
        if bit_exprs[out_pos]:
            continue
        out_col = target_columns[out_pos]
        direct_candidates[out_pos] = [
            in_pos for in_pos in range(N_BITS) if input_columns[in_pos] == out_col
        ]
        not_candidates[out_pos] = [
            in_pos
            for in_pos in range(N_BITS)
            if _not_bits(input_columns[in_pos]) == out_col
        ]

    def assign_unary(
        candidate_map: dict[int, list[int]], *, negate: bool, unique_only: bool
    ) -> None:
        nonlocal solved_count
        for out_pos in range(N_BITS):
            if bit_exprs[out_pos]:
                continue
            candidates = candidate_map.get(out_pos, [])
            if not candidates:
                continue
            chosen_pos: Optional[int] = None
            for in_pos in candidates:
                if unique_only and in_pos in used_unary_inputs:
                    continue
                chosen_pos = in_pos
                break
            if chosen_pos is None:
                continue
            used_unary_inputs.add(chosen_pos)
            if negate:
                bit_exprs[out_pos] = f"NOT(IN_{_bit_label(chosen_pos)})"
                target_bits[out_pos] = _not_bits(target[chosen_pos])
            else:
                bit_exprs[out_pos] = f"IN_{_bit_label(chosen_pos)}"
                target_bits[out_pos] = target[chosen_pos]
            solved_count += 1

    assign_unary(direct_candidates, negate=False, unique_only=True)
    assign_unary(direct_candidates, negate=False, unique_only=False)
    assign_unary(not_candidates, negate=True, unique_only=True)
    assign_unary(not_candidates, negate=True, unique_only=False)

    def gate(a: str, b: str, name: str) -> str:
        if name == "AND":
            return "1" if a == "1" and b == "1" else "0"
        if name == "OR":
            return "1" if a == "1" or b == "1" else "0"
        if name == "XOR":
            return "1" if a != b else "0"
        if name == "NAND":
            return "0" if a == "1" and b == "1" else "1"
        if name == "NOR":
            return "0" if a == "1" or b == "1" else "1"
        return "1" if a == b else "0"

    gate_names = ("AND", "OR", "XOR", "NAND", "NOR", "XNOR")
    for out_pos in range(N_BITS):
        if bit_exprs[out_pos]:
            continue
        out_col = target_columns[out_pos]
        found = False
        for left_pos, right_pos in product(range(N_BITS), repeat=2):
            left_col = input_columns[left_pos]
            right_col = input_columns[right_pos]
            for gate_name in gate_names:
                candidate_col = "".join(
                    gate(a, b, gate_name) for a, b in zip(left_col, right_col)
                )
                if candidate_col != out_col:
                    continue
                qbit = gate(target[left_pos], target[right_pos], gate_name)
                bit_exprs[out_pos] = (
                    f"{gate_name}(IN_{_bit_label(left_pos)},IN_{_bit_label(right_pos)})"
                )
                target_bits[out_pos] = qbit
                found = True
                solved_count += 1
                break
            if found:
                break

    solved_all = solved_count == N_BITS
    unresolved = tuple(i for i in range(N_BITS) if not bit_exprs[i])
    if not solved_all:
        return False, "", "", (), unresolved, lines

    prediction = "".join(target_bits)
    for out_pos in range(N_BITS):
        lines.append(f"OUT_{_bit_label(out_pos)} = {bit_exprs[out_pos]}")
    formula = "; ".join(f"OUT_{_bit_label(i)}={bit_exprs[i]}" for i in range(N_BITS))
    local_weak_bits = tuple(range(N_BITS))
    global_weak_bits = tuple(range(N_BITS))
    return True, prediction, formula, local_weak_bits, global_weak_bits, lines


def _append_debug(lines: list[str], debug: bool, message: str) -> None:
    if debug:
        lines.append(f"DEBUG: {message}")


def _debug_preview(values: tuple[str, ...], limit: int = 12) -> str:
    if len(values) <= limit:
        return str(list(values))
    shown = list(values[:limit])
    omitted = len(values) - limit
    return f"{shown} ... (+{omitted} more)"


def solve_bit_manipulation_procedural(
    problem: Problem,
    *,
    debug: bool = False,
    allow_bit_slicing: bool = False,
) -> ProceduralResult:
    examples = problem.examples
    if not examples:
        return ProceduralResult(trace=None, prediction="", mode="invalid")

    inputs = [str(ex.input_value).strip() for ex in examples]
    outputs = [str(ex.output_value).strip() for ex in examples]
    target = str(problem.question).strip()
    if any(not _is_bits8(bits) for bits in inputs + outputs) or not _is_bits8(target):
        return ProceduralResult(trace=None, prediction="", mode="invalid")

    lines: list[str] = []
    lines.append("[SYSTEM INIT]")
    lines.append("Define bit indices: b7 b6 b5 b4 b3 b2 b1 b0 (MSB to LSB).")
    lines.append("")

    mode = "unsolved"
    prediction = ""
    chosen_formula: Optional[str] = None
    survivors: tuple[str, ...] = ()
    local_weak_bits: tuple[int, ...] = ()
    global_weak_bits: tuple[int, ...] = ()

    phase1_solved = False
    chosen_base_name = ""
    chosen_base_fn = None
    chosen_mask = ""
    chosen_template_name = ""
    chosen_template_fn = None

    base_ops = _base_ops()
    base_with_values = [
        (name, op, complexity, [op(inp) for inp in inputs])
        for name, op, complexity in base_ops
    ]
    residual_templates = _residual_templates()
    template_with_values = [
        (name, template, complexity, [template(inp) for inp in inputs])
        for name, template, complexity in residual_templates
    ]
    template_index: dict[
        tuple[str, ...], list[tuple[str, Callable[[str], str], int]]
    ] = {}
    for name, template, complexity, values in template_with_values:
        template_index.setdefault(tuple(values), []).append(
            (name, template, complexity)
        )
    for candidates in template_index.values():
        candidates.sort(key=lambda item: (item[2], item[0]))

    lines.append(PHASE_HEADERS[0])
    exact_winners: list[tuple[str, Callable[[str], str], str, int]] = []
    affine_winners: list[tuple[str, Callable[[str], str], str, str, int]] = []
    for name, op, complexity, produced in base_with_values:
        if produced == outputs:
            exact_winners.append((name, op, name, complexity))
            continue
        residuals = [_xor_bits(prod, out) for prod, out in zip(produced, outputs)]
        if len(set(residuals)) != 1:
            continue
        mask = residuals[0]
        formula = f"{_expr_for_input(name)} XOR {mask}"
        affine_winners.append((name, op, mask, formula, complexity + 1))

    if exact_winners:
        exact_winners.sort(key=lambda item: (item[3], item[2]))
        chosen_base_name, chosen_base_fn, chosen_formula, _ = exact_winners[0]
        prediction = chosen_base_fn(target)
        mode = "global_base_op"
        survivors = _unique_keep_order([formula for _, _, formula, _ in exact_winners])
        phase1_solved = True
        lines.append(
            f"Result: Global Operation {chosen_base_name} matches all examples."
        )
        _append_debug(lines, debug, f"phase1_survivors={_debug_preview(survivors)}")
    elif affine_winners:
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
        phase1_solved = True
        if chosen_base_name == "IN":
            lines.append(f"Result: Constant XOR mask {chosen_mask} detected.")
        else:
            lines.append(
                f"Result: Found base operation {chosen_base_name} with constant mask {chosen_mask}."
            )
        _append_debug(lines, debug, f"phase1_survivors={_debug_preview(survivors)}")
    else:
        lines.append("Result: No exact base or affine match found.")

    lines.append("")
    lines.append(PHASE_HEADERS[1])
    if phase1_solved:
        lines.append("Skipped: exact base or affine rule already found.")
    else:
        phase4_winners: list[
            tuple[str, Callable[[str], str], str, Callable[[str], str], str, int]
        ] = []
        _append_debug(
            lines, debug, f"phase4_template_count={len(template_with_values)}"
        )
        _append_debug(lines, debug, f"phase4_template_buckets={len(template_index)}")
        for base_name, base_fn, base_c, produced in base_with_values:
            residuals_key = tuple(
                _xor_bits(prod, out) for prod, out in zip(produced, outputs)
            )
            for template_name, template_fn, tmpl_c in template_index.get(
                residuals_key, []
            ):
                formula = f"{_expr_for_input(base_name)} XOR {template_name}"
                phase4_winners.append(
                    (
                        base_name,
                        base_fn,
                        template_name,
                        template_fn,
                        formula,
                        base_c + tmpl_c + 2,
                    )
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
            lines.append(f"Result: Found residual template {chosen_template_name}.")
            lines.append(
                f"Rule: OUT = {_expr_for_input(chosen_base_name)} XOR {chosen_template_name}"
            )
            _append_debug(lines, debug, f"phase4_survivors={_debug_preview(survivors)}")
        else:
            lines.append("Result: No exact residual template match found.")
            if allow_bit_slicing:
                (
                    solved,
                    fallback_prediction,
                    fallback_formula,
                    local_bits,
                    global_bits,
                    fallback_lines,
                ) = _fit_bit_slicing(inputs, outputs, target)
                if solved:
                    mode = "bit_slicing"
                    prediction = fallback_prediction
                    chosen_formula = fallback_formula
                    survivors = (fallback_formula,)
                    local_weak_bits = local_bits
                    global_weak_bits = global_bits
                    lines.append("Fallback: bit-slicing solved all output bits.")
                    lines.append("Bit Map:")
                    lines.extend(fallback_lines)
                    _append_debug(lines, debug, "phase4_fallback=bit_slicing")
                else:
                    mode = "unsolved"
                    chosen_formula = None
                    survivors = ()
                    global_weak_bits = tuple(range(N_BITS))
                    lines.append("Fallback: bit-slicing did not solve all output bits.")
            else:
                mode = "unsolved"
                chosen_formula = None
                survivors = ()
                global_weak_bits = tuple(range(N_BITS))
                lines.append("Fallback: bit-slicing disabled.")

    lines.append("")
    lines.append(PHASE_HEADERS[2])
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
    elif mode == "bit_slicing":
        lines.append("Rule: OUT bits are solved by fallback bit-slicing mappings.")
        lines.append(f"Rule Vector: {chosen_formula}")
    else:
        lines.append("Rule: unresolved by procedural phases.")
    _append_debug(lines, debug, f"chosen_formula={chosen_formula}")
    _append_debug(lines, debug, f"mode={mode}")

    lines.append("")
    lines.append(PHASE_HEADERS[3])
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
    elif mode == "bit_slicing":
        lines.append(f"TARGET: {target}")
        lines.append(f"OUT: {prediction}")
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


def reasoning_bit_manipulation_procedural(problem: Problem) -> Optional[str]:
    return solve_bit_manipulation_procedural(problem).trace
