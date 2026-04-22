"""Prior-guided enhanced solver for 8-bit bit manipulation tasks.

This module keeps Tong's original solver as stage 1 and adds a stage 2 fallback
for cases that contain `default 1` slots.

Fallback strategy:
1) Infer a small transform view pool from already-solved bits.
2) Search compact transformed-view compositions (unary/binary/ternary) for an
   exact full-byte fit across examples.
3) If no full-byte formula exists, backfill only default bits with compact
   transformed-view formulas.

The search can be broad in Python while emitting a compact winner-only trace.
"""

from __future__ import annotations

from dataclasses import dataclass
import itertools
import re
from typing import Optional

from reasoners.bit_manipulation import reasoning_bit_manipulation
from reasoners.store_types import Problem

N_BITS = 8
BINARY_OPS = (
    "AND",
    "OR",
    "XOR",
    "AND-NOT",
    "OR-NOT",
    "XOR-NOT",
    "NAND",
    "NOR",
)
TERNARY_OPS = ("CH", "MAJ", "XOR3", "MINORITY")


@dataclass(frozen=True)
class ViewCandidate:
    name: str
    values: list[str]
    question: str
    score: int


@dataclass(frozen=True)
class FormulaCandidate:
    kind: str
    op: str
    views: tuple[str, ...]
    question_output: str


@dataclass(frozen=True)
class BitReplacement:
    bit: int
    kind: str
    op: str
    views: tuple[str, ...]
    question_bit: str


@dataclass
class EnhancementResult:
    trace: Optional[str]
    prediction: str
    base_prediction: str
    base_defaults: int
    mode: str
    formula: Optional[str]
    replaced_bits: dict[int, str]
    view_pool: list[tuple[str, int]]


def _invert(bits: str) -> str:
    return "".join("1" if b == "0" else "0" for b in bits)


def _rotl(bits: str, shift: int) -> str:
    s = shift % N_BITS
    return bits[s:] + bits[:s]


def _rotr(bits: str, shift: int) -> str:
    s = shift % N_BITS
    if s == 0:
        return bits
    return bits[-s:] + bits[:-s]


def _shl(bits: str, shift: int) -> str:
    if shift == 0:
        return bits
    return bits[shift:] + ("0" * shift)


def _shr(bits: str, shift: int) -> str:
    if shift == 0:
        return bits
    return ("0" * shift) + bits[:-shift]


def _apply_transform(bits: str, name: str) -> str:
    if name == "ID":
        return bits
    if name.startswith("ROTL"):
        return _rotl(bits, int(name[4:]))
    if name.startswith("ROTR"):
        return _rotr(bits, int(name[4:]))
    if name.startswith("SHL"):
        return _shl(bits, int(name[3:]))
    if name.startswith("SHR"):
        return _shr(bits, int(name[3:]))
    raise ValueError(f"Unknown transform {name}")


def _eval_binary_bit(a: str, b: str, op: str) -> str:
    if op == "AND":
        return "1" if a == "1" and b == "1" else "0"
    if op == "OR":
        return "1" if a == "1" or b == "1" else "0"
    if op == "XOR":
        return "1" if a != b else "0"
    if op == "AND-NOT":
        return "1" if a == "1" and b == "0" else "0"
    if op == "OR-NOT":
        return "1" if a == "1" or b == "0" else "0"
    if op == "XOR-NOT":
        return "1" if a == b else "0"
    if op == "NAND":
        return "0" if a == "1" and b == "1" else "1"
    if op == "NOR":
        return "0" if a == "1" or b == "1" else "1"
    raise ValueError(f"Unknown binary op {op}")


def _eval_binary_byte(a: str, b: str, op: str) -> str:
    return "".join(_eval_binary_bit(x, y, op) for x, y in zip(a, b))


def _eval_ternary_bit(a: str, b: str, c: str, op: str) -> str:
    if op == "CH":
        return b if a == "1" else c
    if op == "MAJ":
        ones = (a == "1") + (b == "1") + (c == "1")
        return "1" if ones >= 2 else "0"
    if op == "XOR3":
        ones = (a == "1") + (b == "1") + (c == "1")
        return "1" if ones % 2 == 1 else "0"
    if op == "MINORITY":
        ones = (a == "1") + (b == "1") + (c == "1")
        return "1" if ones <= 1 else "0"
    raise ValueError(f"Unknown ternary op {op}")


def _eval_ternary_byte(a: str, b: str, c: str, op: str) -> str:
    return "".join(_eval_ternary_bit(x, y, z, op) for x, y, z in zip(a, b, c))


def _extract_answer(text: str) -> str:
    matches = re.findall(r"\\boxed\{([^}]*)\}", text)
    if not matches:
        return ""
    non_empty = [m.strip() for m in matches if m.strip()]
    if non_empty:
        return non_empty[-1]
    return matches[-1].strip()


def _parse_selected_vector(trace: str) -> Optional[list[str]]:
    token = "\nSelected\n"
    if token not in trace:
        return None
    block = trace.split(token, 1)[1].split("\n\n", 1)[0].splitlines()
    selected: list[str] = [""] * N_BITS
    for line in block:
        parts = line.split(" ", 1)
        if len(parts) != 2:
            return None
        idx_s, expr = parts
        if not idx_s.isdigit():
            return None
        idx = int(idx_s)
        if idx < 0 or idx >= N_BITS:
            return None
        selected[idx] = expr
    if any(not x for x in selected):
        return None
    return selected


def _parse_operands(expr: str) -> list[int]:
    if expr.startswith("default"):
        return []
    if expr.startswith("I"):
        return [int(expr[1:])] if expr[1:].isdigit() else []
    if expr.startswith("NOT"):
        tail = expr[3:]
        return [int(tail)] if tail.isdigit() else []
    if expr in ("C0", "C1"):
        return []
    for pref in ("AND-NOT", "XOR-NOT", "OR-NOT", "XOR", "OR", "AND"):
        if expr.startswith(pref):
            tail = expr[len(pref) :]
            if len(tail) == 2 and tail.isdigit():
                return [int(tail[0]), int(tail[1])]
            return []
    return []


def _eval_base_expr(expr: str, bits: str) -> str:
    if expr.startswith("default"):
        return "1"
    if expr == "C0":
        return "0"
    if expr == "C1":
        return "1"
    if expr.startswith("I") and expr[1:].isdigit():
        return bits[int(expr[1:])]
    if expr.startswith("NOT") and expr[3:].isdigit():
        return _invert(bits[int(expr[3:])])
    for pref in ("AND-NOT", "XOR-NOT", "OR-NOT", "XOR", "OR", "AND"):
        if expr.startswith(pref):
            tail = expr[len(pref) :]
            if len(tail) != 2 or not tail.isdigit():
                raise ValueError(f"Invalid expression {expr}")
            a = bits[int(tail[0])]
            b = bits[int(tail[1])]
            return _eval_binary_bit(a, b, pref)
    raise ValueError(f"Unsupported expression {expr}")


def _hint_offsets(selected: list[str]) -> set[int]:
    offsets: set[int] = set()
    for out_bit, expr in enumerate(selected):
        if expr.startswith("default"):
            continue
        for src in _parse_operands(expr):
            mod_delta = (src - out_bit) % N_BITS
            if mod_delta != 0:
                offsets.add(mod_delta)
            if src > out_bit:
                offsets.add(src - out_bit)
            if out_bit > src:
                offsets.add(out_bit - src)
    return {k for k in offsets if 0 < k < N_BITS}


def _build_view_pool(problem: Problem, selected: list[str]) -> list[ViewCandidate]:
    inputs = [ex.input_value for ex in problem.examples]
    outputs = [ex.output_value for ex in problem.examples]
    output_columns = ["".join(o[i] for o in outputs) for i in range(N_BITS)]
    solved_bits = [
        i for i, expr in enumerate(selected) if not expr.startswith("default")
    ]

    hinted = sorted(_hint_offsets(selected))

    names: list[str] = ["ID"]
    for k in hinted:
        names.extend([f"ROTL{k}", f"ROTR{k}", f"SHL{k}", f"SHR{k}"])

    # Deduplicate while preserving order.
    seen: set[str] = set()
    ordered_names: list[str] = []
    for name in names:
        if name in seen:
            continue
        seen.add(name)
        ordered_names.append(name)

    all_views: list[ViewCandidate] = []
    for name in ordered_names:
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
        all_views.append(
            ViewCandidate(name=name, values=values, question=question, score=score)
        )

    all_views.sort(key=lambda v: (-v.score, v.name))
    by_name = {v.name: v for v in all_views}

    chosen: list[ViewCandidate] = []
    id_view = next((v for v in all_views if v.name == "ID"), None)
    if id_view is not None:
        chosen.append(id_view)

    positives = [v for v in all_views if v.name != "ID" and v.score > 0]
    chosen.extend(positives[:12])

    # Force in all hinted transforms in a fixed interleaved order.
    for k in hinted:
        for name in (f"ROTL{k}", f"ROTR{k}", f"SHL{k}", f"SHR{k}"):
            v = by_name.get(name)
            if v is not None and v not in chosen:
                chosen.append(v)

    if len(chosen) < 8:
        for v in all_views:
            if v.name == "ID":
                continue
            if v in chosen:
                continue
            chosen.append(v)
            if len(chosen) >= 8:
                break

    return chosen


def _transform_cost(view_name: str) -> int:
    if view_name == "ID":
        return 0
    m = re.search(r"(\d+)$", view_name)
    if not m:
        return 1
    return int(m.group(1))


def _formula_score_key(formula: FormulaCandidate) -> tuple[int, int, int, str]:
    kind_rank = {"unary": 0, "binary": 1, "ternary": 2}.get(formula.kind, 3)
    unique_views = len(set(formula.views))
    transform_sum = sum(_transform_cost(v) for v in set(formula.views))
    return (
        kind_rank,
        unique_views + transform_sum,
        len(formula.op),
        _format_formula(formula),
    )


def _format_formula(formula: FormulaCandidate) -> str:
    if formula.kind == "unary":
        if formula.op == "ID":
            return formula.views[0]
        return f"NOT({formula.views[0]})"
    if formula.kind == "binary":
        return f"{formula.op}({formula.views[0]}, {formula.views[1]})"
    return f"{formula.op}({formula.views[0]}, {formula.views[1]}, {formula.views[2]})"


def _find_global_formula(
    problem: Problem,
    views: list[ViewCandidate],
    allow_ternary: bool,
) -> Optional[FormulaCandidate]:
    targets = [ex.output_value for ex in problem.examples]
    candidates: list[FormulaCandidate] = []

    for v in views:
        if v.values == targets:
            candidates.append(FormulaCandidate("unary", "ID", (v.name,), v.question))
        inv_values = [_invert(x) for x in v.values]
        if inv_values == targets:
            candidates.append(
                FormulaCandidate("unary", "NOT", (v.name,), _invert(v.question))
            )

    for va, vb in itertools.product(views, repeat=2):
        for op in BINARY_OPS:
            outputs = [
                _eval_binary_byte(a, b, op) for a, b in zip(va.values, vb.values)
            ]
            if outputs == targets:
                candidates.append(
                    FormulaCandidate(
                        "binary",
                        op,
                        (va.name, vb.name),
                        _eval_binary_byte(va.question, vb.question, op),
                    )
                )

    if allow_ternary:
        ternary_views = views
        for va, vb, vc in itertools.product(ternary_views, repeat=3):
            for op in TERNARY_OPS:
                outputs = [
                    _eval_ternary_byte(a, b, c, op)
                    for a, b, c in zip(va.values, vb.values, vc.values)
                ]
                if outputs == targets:
                    candidates.append(
                        FormulaCandidate(
                            "ternary",
                            op,
                            (va.name, vb.name, vc.name),
                            _eval_ternary_byte(
                                va.question, vb.question, vc.question, op
                            ),
                        )
                    )

    if not candidates:
        return None

    candidates.sort(key=_formula_score_key)
    return candidates[0]


def _bit_formula_sort_key(
    kind: str,
    op: str,
    views: tuple[ViewCandidate, ...],
) -> tuple[int, int, int, str]:
    rank = {"unary": 0, "binary": 1, "ternary": 2}[kind]
    score_bonus = -sum(v.score for v in views)
    t_cost = sum(_transform_cost(v.name) for v in views)
    display = f"{op}({', '.join(v.name for v in views)})"
    return (rank, score_bonus + t_cost, len(op), display)


def _fill_default_bits(
    problem: Problem,
    selected: list[str],
    views: list[ViewCandidate],
) -> dict[int, BitReplacement]:
    outputs = [ex.output_value for ex in problem.examples]
    output_columns = ["".join(y[i] for y in outputs) for i in range(N_BITS)]
    replacements: dict[int, BitReplacement] = {}

    for bit, expr in enumerate(selected):
        if not expr.startswith("default"):
            continue

        target = output_columns[bit]
        candidates: list[tuple[tuple[int, int, int, str], BitReplacement]] = []

        for v in views:
            col = "".join(x[bit] for x in v.values)
            if col == target:
                candidates.append(
                    (
                        _bit_formula_sort_key("unary", "ID", (v,)),
                        BitReplacement(bit, "unary", "ID", (v.name,), v.question[bit]),
                    )
                )
            inv_col = _invert(col)
            if inv_col == target:
                candidates.append(
                    (
                        _bit_formula_sort_key("unary", "NOT", (v,)),
                        BitReplacement(
                            bit,
                            "unary",
                            "NOT",
                            (v.name,),
                            _invert(v.question[bit]),
                        ),
                    )
                )

        for va, vb in itertools.product(views, repeat=2):
            col_a = "".join(x[bit] for x in va.values)
            col_b = "".join(x[bit] for x in vb.values)
            for op in BINARY_OPS:
                out_col = "".join(
                    _eval_binary_bit(a, b, op) for a, b in zip(col_a, col_b)
                )
                if out_col != target:
                    continue
                q_bit = _eval_binary_bit(va.question[bit], vb.question[bit], op)
                candidates.append(
                    (
                        _bit_formula_sort_key("binary", op, (va, vb)),
                        BitReplacement(bit, "binary", op, (va.name, vb.name), q_bit),
                    )
                )

        ternary_views = views[:6]
        for va, vb, vc in itertools.product(ternary_views, repeat=3):
            col_a = "".join(x[bit] for x in va.values)
            col_b = "".join(x[bit] for x in vb.values)
            col_c = "".join(x[bit] for x in vc.values)
            for op in TERNARY_OPS:
                out_col = "".join(
                    _eval_ternary_bit(a, b, c, op)
                    for a, b, c in zip(col_a, col_b, col_c)
                )
                if out_col != target:
                    continue
                q_bit = _eval_ternary_bit(
                    va.question[bit], vb.question[bit], vc.question[bit], op
                )
                candidates.append(
                    (
                        _bit_formula_sort_key("ternary", op, (va, vb, vc)),
                        BitReplacement(
                            bit,
                            "ternary",
                            op,
                            (va.name, vb.name, vc.name),
                            q_bit,
                        ),
                    )
                )

        if not candidates:
            continue

        candidates.sort(key=lambda x: x[0])
        replacements[bit] = candidates[0][1]

    return replacements


def _build_trace(
    problem: Problem,
    selected: list[str],
    base_defaults: int,
    view_pool: list[ViewCandidate],
    formula: Optional[FormulaCandidate],
    replacements: dict[int, BitReplacement],
    prediction: str,
) -> str:
    lines: list[str] = []
    lines.append("Enhanced bit-manipulation solver")
    lines.append("I will put my final answer inside \\boxed{}.")
    lines.append("")
    lines.append("Base selected")
    for i, expr in enumerate(selected):
        lines.append(f"{i} {expr}")
    lines.append("")
    lines.append(f"Default slots in base vector: {base_defaults}")
    lines.append("")
    lines.append("Prior-guided view pool")
    for v in view_pool:
        lines.append(f"{v.name} score={v.score}")
    lines.append("")

    if formula is not None:
        lines.append("Chosen global formula")
        lines.append(_format_formula(formula))
        lines.append("")
    elif replacements:
        lines.append("Default replacements")
        for bit in sorted(replacements):
            rep = replacements[bit]
            if rep.kind == "unary":
                if rep.op == "ID":
                    expr = rep.views[0]
                else:
                    expr = f"NOT({rep.views[0]})"
            elif rep.kind == "binary":
                expr = f"{rep.op}({rep.views[0]}, {rep.views[1]})"
            else:
                expr = f"{rep.op}({rep.views[0]}, {rep.views[1]}, {rep.views[2]})"
            lines.append(f"{bit} {expr}")
        lines.append("")

    lines.append(f"Applying to {problem.question}")
    for i, b in enumerate(prediction):
        lines.append(f"{i} {b}")
    lines.append("")
    lines.append("I will now return the answer in \\boxed{}")
    lines.append(f"The answer in \\boxed{{-}} is \\boxed{{{prediction}}}")
    return "\n".join(lines)


def solve_bit_manipulation_enhanced(problem: Problem) -> EnhancementResult:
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

    views = _build_view_pool(problem, selected)
    global_formula = _find_global_formula(
        problem,
        views,
        allow_ternary=True,
    )
    if global_formula is not None:
        prediction = global_formula.question_output
        trace = _build_trace(
            problem=problem,
            selected=selected,
            base_defaults=base_defaults,
            view_pool=views,
            formula=global_formula,
            replacements={},
            prediction=prediction,
        )
        return EnhancementResult(
            trace=trace,
            prediction=prediction,
            base_prediction=base_prediction,
            base_defaults=base_defaults,
            mode="global_formula",
            formula=_format_formula(global_formula),
            replaced_bits={},
            view_pool=[(v.name, v.score) for v in views],
        )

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


def reasoning_bit_manipulation_enhanced(problem: Problem) -> Optional[str]:
    return solve_bit_manipulation_enhanced(problem).trace
