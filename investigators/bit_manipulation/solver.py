"""Self-contained v7 brute-force solver for 8-bit bit-manipulation tasks.

This is the only retained bit-manipulation solver lineage. It keeps the v7
search order and exact-match behavior, but no longer depends on the deleted
procedural solver stack.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations_with_replacement, product
import time
from typing import Optional

import numpy as np

from reasoners.store_types import Problem

N_BITS = 8
MASK8 = (1 << N_BITS) - 1
_INF_SCORE = np.int64(1 << 60)

IntTransform = tuple[str, Callable[[int], int], int]
PhaseProgressCallback = Callable[["PhaseProgress"], None]


@dataclass(frozen=True)
class BitManipulationResult:
    trace: Optional[str]
    prediction: str
    chosen_formula: Optional[str] = None
    solved_phase: int = 0


@dataclass
class _State:
    target_bits: str
    solved_phase: int = 0
    mode: str = "unsolved"
    prediction: str = ""
    chosen_formula: Optional[str] = None
    chosen_base_name: str = ""
    chosen_base_target: int = 0
    chosen_mask: int = 0
    chosen_template_name: str = ""
    chosen_template_target: int = 0


@dataclass(frozen=True)
class _Bucket:
    problem_indices: tuple[int, ...]
    inputs: np.ndarray
    outputs: np.ndarray
    targets: np.ndarray


@dataclass(frozen=True)
class PhaseProgress:
    phase: int
    phase_label: str
    elapsed_seconds: float
    solved_at_phase: int
    cumulative_solved: int
    remaining: int
    total: int


@dataclass
class _BucketWork:
    bucket: _Bucket
    phase1_outputs: np.ndarray | None = None
    phase1_targets: np.ndarray | None = None
    active_after_phase1: np.ndarray | None = None
    phase2_outputs: np.ndarray | None = None
    phase2_targets: np.ndarray | None = None
    active_after_phase2: np.ndarray | None = None
    unresolved_after_phase3: np.ndarray | None = None
    expected_rows: np.ndarray | None = None
    unresolved_phase2_pos: np.ndarray | None = None
    p1_candidates_by_problem: list[list[_Candidate]] | None = None
    p2_candidates_by_problem: list[list[_Candidate]] | None = None
    p1_template_maps: list[dict[bytes, list[_Candidate]]] | None = None
    p2_template_maps: list[dict[bytes, list[_Candidate]]] | None = None
    p1_template_arrays: list[np.ndarray] | None = None
    p2_template_arrays: list[np.ndarray] | None = None
    unresolved_after_phase4: list[int] | None = None
    unresolved_positions_after_phase4: list[int] | None = None
    best_phase5_scores: list[tuple[int, int, str] | None] | None = None
    best_phase5_choices: list[tuple[str, int, _Candidate] | None] | None = None


def _is_bits8(value: str) -> bool:
    return len(value) == N_BITS and all(ch in {"0", "1"} for ch in value)


def _append_debug(lines: list[str], debug: bool, message: str) -> None:
    if debug:
        lines.append(f"DEBUG: {message}")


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


@lru_cache(maxsize=1)
def _unary_seed_ops_int() -> list[IntTransform]:
    unary: list[IntTransform] = [
        ("IN", lambda value: value & MASK8, 0),
    ]

    for k in range(1, N_BITS):
        unary.append((f"SHL{k}", lambda value, kk=k: _shl_int(value, kk), 1 + k))
    for k in range(1, N_BITS):
        unary.append((f"SHR{k}", lambda value, kk=k: _shr_int(value, kk), 1 + k))
    for k in range(1, N_BITS):
        unary.append((f"ROTL{k}", lambda value, kk=k: _rotl_int(value, kk), 1 + k))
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


def _build_buckets(problems: list[Problem]) -> tuple[list[_Bucket], list[_State]]:
    states: list[_State] = [_State(target_bits="") for _ in problems]
    grouped: dict[int, list[tuple[int, Problem]]] = {}

    for idx, problem in enumerate(problems):
        examples = problem.examples
        if not examples:
            states[idx] = _State(target_bits="", mode="invalid")
            continue

        inputs = [str(ex.input_value).strip() for ex in examples]
        outputs = [str(ex.output_value).strip() for ex in examples]
        target = str(problem.question).strip()
        if any(not _is_bits8(bits) for bits in inputs + outputs) or not _is_bits8(
            target
        ):
            states[idx] = _State(target_bits=target, mode="invalid")
            continue

        states[idx] = _State(target_bits=target)
        grouped.setdefault(len(examples), []).append((idx, problem))

    buckets: list[_Bucket] = []
    for example_count in sorted(grouped):
        rows = grouped[example_count]
        problem_indices = tuple(idx for idx, _ in rows)
        inputs = np.array(
            [
                [_bits_to_int(str(ex.input_value).strip()) for ex in problem.examples]
                for _, problem in rows
            ],
            dtype=np.uint8,
        )
        outputs = np.array(
            [
                [_bits_to_int(str(ex.output_value).strip()) for ex in problem.examples]
                for _, problem in rows
            ],
            dtype=np.uint8,
        )
        targets = np.array(
            [_bits_to_int(str(problem.question).strip()) for _, problem in rows],
            dtype=np.uint8,
        )
        buckets.append(
            _Bucket(
                problem_indices=problem_indices,
                inputs=inputs,
                outputs=outputs,
                targets=targets,
            )
        )

    return buckets, states


def _evaluate_phase2(
    phase1_outputs: np.ndarray,
    phase1_targets: np.ndarray,
    meta: _Phase2Meta,
) -> tuple[np.ndarray, np.ndarray]:
    n_candidates = len(meta.names)
    n_problems = phase1_outputs.shape[1]
    n_examples = phase1_outputs.shape[2]

    out = np.empty((n_candidates, n_problems, n_examples), dtype=np.uint8)
    tgt = np.empty((n_candidates, n_problems), dtype=np.uint8)

    for op_code in (0, 1, 2):
        selected = np.where(meta.op_codes == op_code)[0]
        if selected.size == 0:
            continue
        left = phase1_outputs[meta.left_idx[selected]]
        right = phase1_outputs[meta.right_idx[selected]]
        left_targets = phase1_targets[meta.left_idx[selected]]
        right_targets = phase1_targets[meta.right_idx[selected]]

        if op_code == 0:
            out[selected] = np.bitwise_xor(left, right)
            tgt[selected] = np.bitwise_xor(left_targets, right_targets)
        elif op_code == 1:
            out[selected] = np.bitwise_and(left, right)
            tgt[selected] = np.bitwise_and(left_targets, right_targets)
        else:
            out[selected] = np.bitwise_or(left, right)
            tgt[selected] = np.bitwise_or(left_targets, right_targets)

    return out, tgt


PHASE_HEADERS = (
    "[PHASE 1: BASE OPS SEARCH]",
    "[PHASE 2: BINARY OPS SEARCH]",
    "[PHASE 3: TERNARY OPS SEARCH]",
    "[PHASE 4: NESTED BINARY OPS SEARCH]",
    "[PHASE 5: CONDITIONAL RESIDUAL ANALYSIS]",
    "[PHASE 6: RULE SYNTHESIS]",
    "[PHASE 7: TARGET EXECUTION]",
)

_NESTED_BINARY_OPS: tuple[tuple[str, int], ...] = (
    ("OR", 3),
    ("XOR", 2),
    ("AND", 3),
)

_BINARY_OPS: tuple[tuple[str, int], ...] = (("XOR", 2), ("AND", 3), ("OR", 3))


@dataclass(frozen=True)
class _PhaseMeta:
    names: tuple[str, ...]
    exprs: tuple[str, ...]
    complexities: np.ndarray
    name_ranks: np.ndarray
    expr_ranks: np.ndarray
    lut: np.ndarray


@dataclass(frozen=True)
class _Phase2Meta:
    names: tuple[str, ...]
    exprs: tuple[str, ...]
    complexities: np.ndarray
    name_ranks: np.ndarray
    expr_ranks: np.ndarray
    left_idx: np.ndarray
    right_idx: np.ndarray
    op_codes: np.ndarray


@dataclass(frozen=True)
class _TernaryMeta:
    names: tuple[str, ...]
    exprs: tuple[str, ...]
    complexities: np.ndarray
    name_ranks: np.ndarray
    expr_ranks: np.ndarray
    op_codes: np.ndarray
    a_idx: np.ndarray
    b_idx: np.ndarray
    c_idx: np.ndarray
    operand_order: np.ndarray


@dataclass(frozen=True)
class _Candidate:
    label: str
    expr: str
    complexity: int
    target_out: int
    values: np.ndarray
    signature: bytes
    phase: int
    operator_index: int


def _bits_to_int(bits: str) -> int:
    return int(bits, 2)


def _split_top_level_args(body: str) -> list[str]:
    args: list[str] = []
    start = 0
    depth = 0
    for idx, ch in enumerate(body):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            args.append(body[start:idx].strip())
            start = idx + 1

    tail = body[start:].strip()
    if tail:
        args.append(tail)
    return args


def _split_top_level_infix(expr: str, op: str) -> tuple[str, str] | None:
    depth = 0
    limit = len(expr) - len(op)
    idx = 0
    while idx <= limit:
        ch = expr[idx]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif depth == 0 and expr.startswith(op, idx):
            return expr[:idx].strip(), expr[idx + len(op) :].strip()
        idx += 1
    return None


def _evaluate_formula_int(formula: str, input_value: int) -> int:
    expr = formula.strip()
    if not expr:
        raise ValueError("empty formula")

    infix_xor = _split_top_level_infix(expr, " XOR ")
    if infix_xor is not None:
        left_expr, right_expr = infix_xor
        return _evaluate_formula_int(left_expr, input_value) ^ _evaluate_formula_int(
            right_expr, input_value
        )

    if expr == "IN":
        return input_value & MASK8
    if expr == "ZERO":
        return 0
    if expr == "ONES":
        return MASK8

    open_idx = expr.find("(")
    if open_idx == -1 or not expr.endswith(")"):
        raise ValueError(f"unsupported formula: {formula}")

    name = expr[:open_idx]
    args = _split_top_level_args(expr[open_idx + 1 : -1])

    if name == "NOT":
        if len(args) != 1:
            raise ValueError(f"NOT expects 1 arg: {formula}")
        return _not_int(_evaluate_formula_int(args[0], input_value))
    if name == "REV":
        if len(args) != 1:
            raise ValueError(f"REV expects 1 arg: {formula}")
        return _rev_int(_evaluate_formula_int(args[0], input_value))
    if name.startswith("SHL") and name[3:].isdigit():
        if len(args) != 1:
            raise ValueError(f"{name} expects 1 arg: {formula}")
        return _shl_int(_evaluate_formula_int(args[0], input_value), int(name[3:]))
    if name.startswith("SHR") and name[3:].isdigit():
        if len(args) != 1:
            raise ValueError(f"{name} expects 1 arg: {formula}")
        return _shr_int(_evaluate_formula_int(args[0], input_value), int(name[3:]))
    if name.startswith("ROTL") and name[4:].isdigit():
        if len(args) != 1:
            raise ValueError(f"{name} expects 1 arg: {formula}")
        return _rotl_int(_evaluate_formula_int(args[0], input_value), int(name[4:]))
    if name in {"XOR", "OR", "AND"}:
        if len(args) != 2:
            raise ValueError(f"{name} expects 2 args: {formula}")
        left = _evaluate_formula_int(args[0], input_value)
        right = _evaluate_formula_int(args[1], input_value)
        if name == "XOR":
            return left ^ right
        if name == "OR":
            return left | right
        return left & right
    if name == "MAJ":
        if len(args) != 3:
            raise ValueError(f"MAJ expects 3 args: {formula}")
        a = _evaluate_formula_int(args[0], input_value)
        b = _evaluate_formula_int(args[1], input_value)
        c = _evaluate_formula_int(args[2], input_value)
        return (a & b) | (a & c) | (b & c)
    if name == "CHOICE":
        if len(args) != 3:
            raise ValueError(f"CHOICE expects 3 args: {formula}")
        s = _evaluate_formula_int(args[0], input_value)
        t = _evaluate_formula_int(args[1], input_value)
        f = _evaluate_formula_int(args[2], input_value)
        return (s & t) | (_not_int(s) & f)

    raise ValueError(f"unsupported formula: {formula}")


def evaluate_formula(formula: str, input_bits: str) -> str:
    if not _is_bits8(input_bits):
        raise ValueError(f"expected 8-bit input, got {input_bits!r}")
    return _int_to_bits(_evaluate_formula_int(formula, _bits_to_int(input_bits)))


def _rank_array(values: tuple[str, ...]) -> np.ndarray:
    ranks = {value: rank for rank, value in enumerate(sorted(set(values)))}
    return np.array([ranks[value] for value in values], dtype=np.int64)


@lru_cache(maxsize=1)
def _phase1_meta() -> _PhaseMeta:
    ops = _phase1_base_ops_int()
    names = tuple(name for name, _, _ in ops)
    exprs = tuple(_expr_for_input(name) for name in names)
    complexities = np.array([complexity for _, _, complexity in ops], dtype=np.int64)

    lut = np.empty((len(ops), 256), dtype=np.uint8)
    for op_idx, (_, fn, _) in enumerate(ops):
        lut[op_idx] = np.array(
            [fn(value) & MASK8 for value in range(256)], dtype=np.uint8
        )

    return _PhaseMeta(
        names=names,
        exprs=exprs,
        complexities=complexities,
        name_ranks=_rank_array(names),
        expr_ranks=_rank_array(exprs),
        lut=lut,
    )


@lru_cache(maxsize=1)
def _phase2_meta() -> _Phase2Meta:
    p1 = _phase1_meta()
    names: list[str] = []
    exprs: list[str] = []
    complexities: list[int] = []
    left_idx: list[int] = []
    right_idx: list[int] = []
    op_codes: list[int] = []

    for idx, left_name in enumerate(p1.names):
        left_expr = p1.exprs[idx]
        left_c = int(p1.complexities[idx])
        for right_j in range(idx + 1, len(p1.names)):
            right_expr = p1.exprs[right_j]
            right_c = int(p1.complexities[right_j])
            for op_code, (op_name, op_c) in enumerate(_BINARY_OPS):
                name = f"{op_name}({left_expr},{right_expr})"
                names.append(name)
                exprs.append(name)
                complexities.append(left_c + right_c + op_c)
                left_idx.append(idx)
                right_idx.append(right_j)
                op_codes.append(op_code)

    names_t = tuple(names)
    exprs_t = tuple(exprs)
    return _Phase2Meta(
        names=names_t,
        exprs=exprs_t,
        complexities=np.array(complexities, dtype=np.int64),
        name_ranks=_rank_array(names_t),
        expr_ranks=_rank_array(exprs_t),
        left_idx=np.array(left_idx, dtype=np.int32),
        right_idx=np.array(right_idx, dtype=np.int32),
        op_codes=np.array(op_codes, dtype=np.uint8),
    )


@lru_cache(maxsize=1)
def _ternary_meta() -> _TernaryMeta:
    p1 = _phase1_meta()
    operand_order = np.array(
        sorted(
            range(len(p1.names)),
            key=lambda idx: (int(p1.complexities[idx]), p1.names[idx]),
        ),
        dtype=np.int32,
    )

    sorted_names = [p1.names[int(idx)] for idx in operand_order]
    sorted_exprs = [_expr_for_input(name) for name in sorted_names]
    sorted_complexities = [int(p1.complexities[int(idx)]) for idx in operand_order]

    names: list[str] = []
    exprs: list[str] = []
    complexities: list[int] = []
    op_codes: list[int] = []
    a_idx: list[int] = []
    b_idx: list[int] = []
    c_idx: list[int] = []

    n = len(sorted_names)
    for i, j, k in combinations_with_replacement(range(n), 3):
        name = f"MAJ({sorted_exprs[i]},{sorted_exprs[j]},{sorted_exprs[k]})"
        names.append(name)
        exprs.append(name)
        complexities.append(
            sorted_complexities[i] + sorted_complexities[j] + sorted_complexities[k] + 5
        )
        op_codes.append(0)
        a_idx.append(i)
        b_idx.append(j)
        c_idx.append(k)

    for s, t, f in product(range(n), repeat=3):
        name = f"CHOICE({sorted_exprs[s]},{sorted_exprs[t]},{sorted_exprs[f]})"
        names.append(name)
        exprs.append(name)
        complexities.append(
            sorted_complexities[s] + sorted_complexities[t] + sorted_complexities[f] + 5
        )
        op_codes.append(1)
        a_idx.append(s)
        b_idx.append(t)
        c_idx.append(f)

    names_t = tuple(names)
    exprs_t = tuple(exprs)
    return _TernaryMeta(
        names=names_t,
        exprs=exprs_t,
        complexities=np.array(complexities, dtype=np.int64),
        name_ranks=_rank_array(names_t),
        expr_ranks=_rank_array(exprs_t),
        op_codes=np.array(op_codes, dtype=np.uint8),
        a_idx=np.array(a_idx, dtype=np.int32),
        b_idx=np.array(b_idx, dtype=np.int32),
        c_idx=np.array(c_idx, dtype=np.int32),
        operand_order=operand_order,
    )


def _make_candidate(
    *,
    label: str,
    expr: str,
    complexity: int,
    target_out: int,
    values: np.ndarray,
    phase: int,
    operator_index: int,
) -> _Candidate:
    arr = np.ascontiguousarray(values, dtype=np.uint8)
    return _Candidate(
        label=label,
        expr=expr,
        complexity=complexity,
        target_out=target_out,
        values=arr,
        signature=arr.tobytes(),
        phase=phase,
        operator_index=operator_index,
    )


def _candidate_rank_tuple(candidate: _Candidate) -> tuple[int, int, int, str]:
    return (
        candidate.phase,
        candidate.operator_index,
        candidate.complexity,
        candidate.label,
    )


def _winner_score_tuple(candidate: _Candidate) -> tuple[int, str]:
    return (candidate.complexity, candidate.expr)


def _upsert_best_candidate(
    by_key: dict[tuple[bytes, int], _Candidate],
    candidate: _Candidate,
) -> None:
    key = (candidate.signature, candidate.target_out)
    previous = by_key.get(key)
    if previous is None or _candidate_rank_tuple(candidate) < _candidate_rank_tuple(
        previous
    ):
        by_key[key] = candidate


def _select_exact(
    exact_mask: np.ndarray,
    targets: np.ndarray,
    complexities: np.ndarray,
    ranks: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    exact_scores = np.where(
        exact_mask,
        complexities[:, None] * 1_000_000 + ranks[:, None],
        _INF_SCORE,
    )
    best_score = exact_scores.min(axis=0)
    best_idx = exact_scores.argmin(axis=0)
    has_exact = best_score < _INF_SCORE

    exact_target = np.zeros(exact_mask.shape[1], dtype=np.uint8)
    cols = np.where(has_exact)[0]
    if cols.size:
        exact_target[cols] = targets[best_idx[cols], cols]

    return has_exact, best_idx, exact_target


def _apply_exact_winners(
    *,
    states: list[_State],
    bucket_problem_indices: tuple[int, ...],
    active_local_indices: np.ndarray,
    phase: int,
    names: tuple[str, ...],
    exprs: tuple[str, ...],
    has_exact: np.ndarray,
    exact_idx: np.ndarray,
    exact_target: np.ndarray,
) -> np.ndarray:
    keep_active = np.ones(len(active_local_indices), dtype=bool)

    for local_col, bucket_col in enumerate(active_local_indices):
        if not has_exact[local_col]:
            continue

        problem_idx = bucket_problem_indices[int(bucket_col)]
        state = states[problem_idx]
        cand_idx = int(exact_idx[local_col])
        state.solved_phase = phase
        state.mode = "global_base_op"
        state.chosen_base_name = names[cand_idx]
        state.chosen_base_target = int(exact_target[local_col])
        state.prediction = _int_to_bits(state.chosen_base_target)
        state.chosen_formula = exprs[cand_idx]
        keep_active[local_col] = False

    return active_local_indices[keep_active]


def _collect_phase12_candidates_for_problem(
    *,
    bucket_local_idx: int,
    phase2_problem_pos: int,
    phase1_outputs: np.ndarray,
    phase1_targets: np.ndarray,
    phase2_outputs: np.ndarray,
    phase2_targets: np.ndarray,
) -> tuple[list[_Candidate], list[_Candidate]]:
    p1 = _phase1_meta()
    p2 = _phase2_meta()

    p1_by_key: dict[tuple[bytes, int], _Candidate] = {}
    for cand_idx, label in enumerate(p1.names):
        candidate = _make_candidate(
            label=label,
            expr=p1.exprs[cand_idx],
            complexity=int(p1.complexities[cand_idx]),
            target_out=int(phase1_targets[cand_idx, bucket_local_idx]),
            values=phase1_outputs[cand_idx, bucket_local_idx, :],
            phase=1,
            operator_index=cand_idx,
        )
        _upsert_best_candidate(p1_by_key, candidate)

    p2_by_key: dict[tuple[bytes, int], _Candidate] = {}
    for cand_idx, label in enumerate(p2.names):
        candidate = _make_candidate(
            label=label,
            expr=p2.exprs[cand_idx],
            complexity=int(p2.complexities[cand_idx]),
            target_out=int(phase2_targets[cand_idx, phase2_problem_pos]),
            values=phase2_outputs[cand_idx, phase2_problem_pos, :],
            phase=2,
            operator_index=cand_idx,
        )
        _upsert_best_candidate(p2_by_key, candidate)

    p1_candidates = sorted(p1_by_key.values(), key=_candidate_rank_tuple)
    p2_candidates = sorted(p2_by_key.values(), key=_candidate_rank_tuple)
    return p1_candidates, p2_candidates


@lru_cache(maxsize=1)
def _phase4_pair_indices() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    p1_count = len(_phase1_meta().names)
    p2_count = len(_phase2_meta().names)

    p1p2_left = np.repeat(np.arange(p1_count, dtype=np.int32), p2_count)
    p1p2_right = np.tile(np.arange(p2_count, dtype=np.int32), p1_count)

    p2p2_count = (p2_count * (p2_count - 1)) // 2
    p2p2_left = np.empty(p2p2_count, dtype=np.int32)
    p2p2_right = np.empty(p2p2_count, dtype=np.int32)

    offset = 0
    for left_idx in range(p2_count - 1):
        width = p2_count - left_idx - 1
        p2p2_left[offset : offset + width] = left_idx
        p2p2_right[offset : offset + width] = np.arange(
            left_idx + 1, p2_count, dtype=np.int32
        )
        offset += width

    return p1p2_left, p1p2_right, p2p2_left, p2p2_right


def _build_signature_index(
    candidates: list[_Candidate],
    *,
    n_examples: int,
) -> tuple[dict[bytes, list[_Candidate]], np.ndarray]:
    signature_map: dict[bytes, list[_Candidate]] = {}
    for candidate in candidates:
        signature_map.setdefault(candidate.signature, []).append(candidate)
    for values in signature_map.values():
        values.sort(key=lambda item: (item.complexity, item.expr))

    keys = list(signature_map.keys())
    if not keys:
        return signature_map, np.array([], dtype=f"V{n_examples}")

    return signature_map, np.frombuffer(b"".join(keys), dtype=f"V{n_examples}")


def _update_best_residual(
    *,
    best_scores: list[tuple[int, int, str] | None],
    best_choices: list[tuple[str, int, _Candidate] | None],
    unresolved_pos: int,
    family_order: int,
    base_expr: str,
    base_target: int,
    base_complexity: int,
    templates: list[_Candidate],
) -> None:
    for template in templates:
        formula = f"{base_expr} XOR {template.expr}"
        score = (family_order, base_complexity + template.complexity + 2, formula)
        previous = best_scores[unresolved_pos]
        if previous is None or score < previous:
            best_scores[unresolved_pos] = score
            best_choices[unresolved_pos] = (base_expr, base_target, template)


def _collect_nested_candidates_for_problem(
    *,
    expected: np.ndarray,
    p1_candidates: list[_Candidate],
    p2_candidates: list[_Candidate],
    pair_chunk_size: int = 256,
) -> tuple[_Candidate | None, list[_Candidate], int]:
    nested_by_key: dict[tuple[bytes, int], _Candidate] = {}
    best_exact: tuple[tuple[int, str], _Candidate] | None = None

    left_chunk: list[_Candidate] = []
    right_chunk: list[_Candidate] = []

    def consider_candidate(
        *,
        candidate: _Candidate,
        produced: np.ndarray,
    ) -> None:
        nonlocal best_exact
        _upsert_best_candidate(nested_by_key, candidate)
        if np.array_equal(produced, expected):
            score = _winner_score_tuple(candidate)
            if best_exact is None or score < best_exact[0]:
                best_exact = (score, candidate)

    def flush(*, family_order: int) -> None:
        if not left_chunk:
            return

        left_values = np.stack([cand.values for cand in left_chunk], axis=0)
        right_values = np.stack([cand.values for cand in right_chunk], axis=0)
        left_targets = np.array(
            [cand.target_out for cand in left_chunk], dtype=np.uint8
        )
        right_targets = np.array(
            [cand.target_out for cand in right_chunk], dtype=np.uint8
        )
        left_complexities = np.array(
            [cand.complexity for cand in left_chunk], dtype=np.int64
        )
        right_complexities = np.array(
            [cand.complexity for cand in right_chunk], dtype=np.int64
        )

        for op_code, (op_name, op_complexity) in enumerate(_NESTED_BINARY_OPS):
            if op_code == 0:
                produced = np.bitwise_or(left_values, right_values)
                target_out = np.bitwise_or(left_targets, right_targets)
            elif op_code == 1:
                produced = np.bitwise_xor(left_values, right_values)
                target_out = np.bitwise_xor(left_targets, right_targets)
            else:
                produced = np.bitwise_and(left_values, right_values)
                target_out = np.bitwise_and(left_targets, right_targets)

            complexities = left_complexities + right_complexities + op_complexity
            for local_idx in range(produced.shape[0]):
                left = left_chunk[local_idx]
                right = right_chunk[local_idx]
                expr = f"{op_name}({left.expr},{right.expr})"
                candidate = _make_candidate(
                    label=expr,
                    expr=expr,
                    complexity=int(complexities[local_idx]),
                    target_out=int(target_out[local_idx]),
                    values=produced[local_idx],
                    phase=3,
                    operator_index=family_order * 3 + op_code,
                )
                consider_candidate(candidate=candidate, produced=produced[local_idx])

        left_chunk.clear()
        right_chunk.clear()

    # Family 1: P1 op P2.
    for left in p1_candidates:
        for right in p2_candidates:
            left_chunk.append(left)
            right_chunk.append(right)
            if len(left_chunk) >= pair_chunk_size:
                flush(family_order=0)

    flush(family_order=0)

    # Family 2: P2 op P2.
    for left_idx, left in enumerate(p2_candidates):
        for right in p2_candidates[left_idx + 1 :]:
            left_chunk.append(left)
            right_chunk.append(right)
            if len(left_chunk) >= pair_chunk_size:
                flush(family_order=1)

    flush(family_order=1)

    exact_winner = best_exact[1] if best_exact is not None else None
    nested_candidates = sorted(nested_by_key.values(), key=_candidate_rank_tuple)
    return exact_winner, nested_candidates, len(nested_candidates)


def _solve_residual_for_problem(
    *,
    expected: np.ndarray,
    phase1_candidates: list[_Candidate],
    phase2_candidates: list[_Candidate],
    nested_candidates: list[_Candidate],
) -> tuple[tuple[_Candidate, _Candidate] | None, int]:
    # Conceptually: nested-binary result XOR phase-1, nested-binary result XOR phase-2,
    # and phase-2 XOR phase-2.
    families = (
        (0, nested_candidates, phase1_candidates),
        (1, nested_candidates, phase2_candidates),
        (2, phase2_candidates, phase2_candidates),
    )

    best_score: tuple[int, int, str] | None = None
    best_choice: tuple[_Candidate, _Candidate] | None = None

    for family_order, bases, templates in families:
        template_map: dict[bytes, list[_Candidate]] = {}
        for candidate in templates:
            template_map.setdefault(candidate.signature, []).append(candidate)
        for values in template_map.values():
            values.sort(key=lambda item: (item.complexity, item.expr))

        for base in bases:
            residual_signature = (
                np.bitwise_xor(base.values, expected).astype(np.uint8).tobytes()
            )
            candidates = template_map.get(residual_signature)
            if not candidates:
                continue
            for template in candidates:
                formula = f"{base.expr} XOR {template.expr}"
                score = (
                    family_order,
                    base.complexity + template.complexity + 2,
                    formula,
                )
                if best_score is None or score < best_score:
                    best_score = score
                    best_choice = (base, template)

    if best_choice is None:
        return None, 0
    return best_choice, len(nested_candidates) + len(phase1_candidates) + len(
        phase2_candidates
    )


def _evaluate_ternary_chunk(
    *,
    phase1_sorted_outputs: np.ndarray,
    phase1_sorted_targets: np.ndarray,
    op_codes: np.ndarray,
    a_idx: np.ndarray,
    b_idx: np.ndarray,
    c_idx: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    n_candidates = len(op_codes)
    n_problems = phase1_sorted_outputs.shape[1]
    n_examples = phase1_sorted_outputs.shape[2]

    out = np.empty((n_candidates, n_problems, n_examples), dtype=np.uint8)
    tgt = np.empty((n_candidates, n_problems), dtype=np.uint8)

    maj_sel = np.where(op_codes == 0)[0]
    if maj_sel.size:
        a = phase1_sorted_outputs[a_idx[maj_sel]]
        b = phase1_sorted_outputs[b_idx[maj_sel]]
        c = phase1_sorted_outputs[c_idx[maj_sel]]
        out[maj_sel] = np.bitwise_or(
            np.bitwise_and(a, b), np.bitwise_and(c, np.bitwise_xor(a, b))
        )

        at = phase1_sorted_targets[a_idx[maj_sel]]
        bt = phase1_sorted_targets[b_idx[maj_sel]]
        ct = phase1_sorted_targets[c_idx[maj_sel]]
        tgt[maj_sel] = np.bitwise_or(
            np.bitwise_and(at, bt), np.bitwise_and(ct, np.bitwise_xor(at, bt))
        )

    choice_sel = np.where(op_codes == 1)[0]
    if choice_sel.size:
        s = phase1_sorted_outputs[a_idx[choice_sel]]
        t = phase1_sorted_outputs[b_idx[choice_sel]]
        f = phase1_sorted_outputs[c_idx[choice_sel]]
        out[choice_sel] = np.bitwise_or(
            np.bitwise_and(s, t), np.bitwise_and(np.bitwise_not(s), f)
        )

        st = phase1_sorted_targets[a_idx[choice_sel]]
        tt = phase1_sorted_targets[b_idx[choice_sel]]
        ft = phase1_sorted_targets[c_idx[choice_sel]]
        tgt[choice_sel] = np.bitwise_or(
            np.bitwise_and(st, tt), np.bitwise_and(np.bitwise_not(st), ft)
        )

    return out, tgt


def _phase_progress_label(phase: int) -> str:
    return (
        "phase1_base"
        if phase == 1
        else "phase2_binary"
        if phase == 2
        else "phase3_ternary"
        if phase == 3
        else "phase4_nested_binary"
        if phase == 4
        else "phase5_residual"
    )


def _build_phase_progress(
    states: list[_State],
    *,
    phase: int,
    elapsed_seconds: float,
) -> PhaseProgress:
    solved_at_phase = sum(1 for state in states if state.solved_phase == phase)
    cumulative_solved = sum(1 for state in states if 1 <= state.solved_phase <= phase)
    remaining = sum(
        1
        for state in states
        if state.mode not in {"invalid"} and state.solved_phase == 0
    )
    total = sum(1 for state in states if state.mode != "invalid")
    return PhaseProgress(
        phase=phase,
        phase_label=_phase_progress_label(phase),
        elapsed_seconds=elapsed_seconds,
        solved_at_phase=solved_at_phase,
        cumulative_solved=cumulative_solved,
        remaining=remaining,
        total=total,
    )


def _build_trace(
    state: _State,
    *,
    debug: bool,
    phase_counts: tuple[int, int, int],
    phase4_candidate_count: int,
    phase5_candidate_count: int,
) -> str:
    lines: list[str] = [
        "[SYSTEM INIT]",
        "Define bit indices: b7 b6 b5 b4 b3 b2 b1 b0 (MSB to LSB).",
        "",
    ]

    lines.append(PHASE_HEADERS[0])
    if state.solved_phase == 1:
        lines.append(
            f"Result: Operation {state.chosen_base_name} matches all examples."
        )
        _append_debug(lines, debug, f"phase1_candidate_count={phase_counts[0]}")
    else:
        lines.append("Result: No exact base-op match found.")
        _append_debug(lines, debug, f"phase1_candidate_count={phase_counts[0]}")
    lines.append("")

    lines.append(PHASE_HEADERS[1])
    if state.solved_phase == 1:
        lines.append("Skipped: exact earlier-phase rule already found.")
    elif state.solved_phase == 2:
        lines.append(
            f"Result: Operation {state.chosen_base_name} matches all examples."
        )
        _append_debug(lines, debug, f"phase2_candidate_count={phase_counts[1]}")
    else:
        lines.append("Result: No exact binary-op match found.")
        _append_debug(lines, debug, f"phase2_candidate_count={phase_counts[1]}")
    lines.append("")

    lines.append(PHASE_HEADERS[2])
    if state.solved_phase in {1, 2}:
        lines.append("Skipped: exact earlier-phase rule already found.")
    elif state.solved_phase == 3:
        lines.append(
            f"Result: Operation {state.chosen_base_name} matches all examples."
        )
        _append_debug(lines, debug, f"phase3_candidate_count={phase_counts[2]}")
    else:
        lines.append("Result: No exact ternary-op match found.")
        _append_debug(lines, debug, f"phase3_candidate_count={phase_counts[2]}")
    lines.append("")

    lines.append(PHASE_HEADERS[3])
    if state.solved_phase in {1, 2, 3}:
        lines.append("Skipped: exact earlier-phase rule already found.")
    elif state.solved_phase == 4:
        lines.append(
            f"Result: Operation {state.chosen_base_name} matches all examples."
        )
        _append_debug(lines, debug, f"phase4_candidate_count={phase4_candidate_count}")
    else:
        lines.append("Result: No exact nested-binary match found.")
        _append_debug(lines, debug, f"phase4_candidate_count={phase4_candidate_count}")
    lines.append("")

    lines.append(PHASE_HEADERS[4])
    if state.solved_phase in {1, 2, 3, 4}:
        lines.append("Skipped: exact earlier-phase rule already found.")
    elif state.solved_phase == 5:
        lines.append(f"Result: Found residual template {state.chosen_template_name}.")
        lines.append(
            f"Rule: OUT = {_expr_for_input(state.chosen_base_name)} XOR {state.chosen_template_name}"
        )
        _append_debug(lines, debug, f"phase5_candidate_count={phase5_candidate_count}")
    else:
        lines.append("Result: No exact residual template match found.")
        _append_debug(lines, debug, f"phase5_candidate_count={phase5_candidate_count}")
    lines.append("")

    lines.append(PHASE_HEADERS[5])
    if state.mode == "global_base_op":
        lines.append(f"Rule: OUT = {_expr_for_input(state.chosen_base_name)}.")
    elif state.mode == "conditional_residual":
        lines.append(
            f"Rule: OUT = {_expr_for_input(state.chosen_base_name)} XOR {state.chosen_template_name}."
        )
    else:
        lines.append("Rule: unresolved by procedural phases.")
    _append_debug(lines, debug, f"chosen_formula={state.chosen_formula}")
    lines.append("")

    lines.append(PHASE_HEADERS[6])
    if state.mode == "global_base_op":
        lines.append(f"TARGET: {state.target_bits}")
        lines.append(
            "BASE = "
            f"{_expr_for_target(state.chosen_base_name)}: {_int_to_bits(state.chosen_base_target)}"
        )
        lines.append(f"OUT: {state.prediction}")
        lines.append(f"\\boxed{{{state.prediction}}}")
    elif state.mode == "conditional_residual":
        lines.append(f"TARGET: {state.target_bits}")
        lines.append(
            "BASE = "
            f"{_expr_for_target(state.chosen_base_name)}: {_int_to_bits(state.chosen_base_target)}"
        )
        lines.append(
            f"RESIDUAL = {state.chosen_template_name.replace('IN', 'TARGET')}: {_int_to_bits(state.chosen_template_target)}"
        )
        lines.append(
            f"OUT: {_int_to_bits((state.chosen_base_target ^ state.chosen_template_target) & MASK8)}"
        )
        lines.append(f"\\boxed{{{state.prediction}}}")
    else:
        lines.append("No exact rule discovered.")

    return "\n".join(lines)


def solve_bit_manipulation_batch(
    problems: list[Problem],
    *,
    with_trace: bool = False,
    debug: bool = False,
    phase_progress_callback: PhaseProgressCallback | None = None,
) -> list[BitManipulationResult]:
    if not problems:
        return []

    buckets, states = _build_buckets(problems)
    bucket_work = [_BucketWork(bucket=bucket) for bucket in buckets]
    p1 = _phase1_meta()
    p2 = _phase2_meta()
    p3 = _ternary_meta()

    phase4_candidate_counts: dict[int, int] = {}
    phase5_candidate_counts: dict[int, int] = {}
    phase_start = time.perf_counter()
    for work in bucket_work:
        bucket = work.bucket
        y = bucket.outputs
        x = bucket.inputs
        t = bucket.targets

        work.phase1_outputs = p1.lut[:, x]
        work.phase1_targets = p1.lut[:, t]
        exact1, exact_idx1, exact_target1 = _select_exact(
            exact_mask=np.all(work.phase1_outputs == y[None, :, :], axis=2),
            targets=work.phase1_targets,
            complexities=p1.complexities,
            ranks=p1.name_ranks,
        )
        active = np.arange(len(bucket.problem_indices), dtype=np.int32)
        work.active_after_phase1 = _apply_exact_winners(
            states=states,
            bucket_problem_indices=bucket.problem_indices,
            active_local_indices=active,
            phase=1,
            names=p1.names,
            exprs=p1.exprs,
            has_exact=exact1[active],
            exact_idx=exact_idx1[active],
            exact_target=exact_target1[active],
        )
    if phase_progress_callback is not None:
        phase_progress_callback(
            _build_phase_progress(
                states,
                phase=1,
                elapsed_seconds=time.perf_counter() - phase_start,
            )
        )

    phase_start = time.perf_counter()
    for work in bucket_work:
        active = work.active_after_phase1
        if active is None or active.size == 0:
            work.active_after_phase2 = np.array([], dtype=np.int32)
            continue

        assert work.phase1_outputs is not None
        assert work.phase1_targets is not None
        phase1_active_outputs = work.phase1_outputs[:, active, :]
        phase1_active_targets = work.phase1_targets[:, active]
        work.phase2_outputs, work.phase2_targets = _evaluate_phase2(
            phase1_outputs=phase1_active_outputs,
            phase1_targets=phase1_active_targets,
            meta=p2,
        )
        exact2, exact_idx2, exact_target2 = _select_exact(
            exact_mask=np.all(
                work.phase2_outputs == work.bucket.outputs[active][None, :, :], axis=2
            ),
            targets=work.phase2_targets,
            complexities=p2.complexities,
            ranks=p2.name_ranks,
        )
        work.active_after_phase2 = _apply_exact_winners(
            states=states,
            bucket_problem_indices=work.bucket.problem_indices,
            active_local_indices=active,
            phase=2,
            names=p2.names,
            exprs=p2.exprs,
            has_exact=exact2,
            exact_idx=exact_idx2,
            exact_target=exact_target2,
        )
    if phase_progress_callback is not None:
        phase_progress_callback(
            _build_phase_progress(
                states,
                phase=2,
                elapsed_seconds=time.perf_counter() - phase_start,
            )
        )

    phase_start = time.perf_counter()
    for work in bucket_work:
        active_after_phase2 = work.active_after_phase2
        if active_after_phase2 is None or active_after_phase2.size == 0:
            work.unresolved_after_phase3 = np.array([], dtype=np.int32)
            continue

        assert work.phase1_outputs is not None
        assert work.phase1_targets is not None
        phase1_phase3_outputs = work.phase1_outputs[:, active_after_phase2, :]
        phase1_phase3_targets = work.phase1_targets[:, active_after_phase2]
        sorted_outputs = phase1_phase3_outputs[p3.operand_order]
        sorted_targets = phase1_phase3_targets[p3.operand_order]

        n_active = len(active_after_phase2)
        best_exact_score = np.full(n_active, _INF_SCORE, dtype=np.int64)
        best_exact_idx = np.full(n_active, -1, dtype=np.int32)
        best_exact_target = np.zeros(n_active, dtype=np.uint8)

        for start in range(0, len(p3.names), 512):
            end = min(start + 512, len(p3.names))
            out_chunk, target_chunk = _evaluate_ternary_chunk(
                phase1_sorted_outputs=sorted_outputs,
                phase1_sorted_targets=sorted_targets,
                op_codes=p3.op_codes[start:end],
                a_idx=p3.a_idx[start:end],
                b_idx=p3.b_idx[start:end],
                c_idx=p3.c_idx[start:end],
            )

            exact3 = np.all(
                out_chunk == work.bucket.outputs[active_after_phase2][None, :, :],
                axis=2,
            )
            exact_scores = np.where(
                exact3,
                (p3.complexities[start:end] * 1_000_000 + p3.name_ranks[start:end])[
                    :, None
                ],
                _INF_SCORE,
            )
            chunk_exact_score = exact_scores.min(axis=0)
            chunk_exact_idx_local = exact_scores.argmin(axis=0)
            better_exact = chunk_exact_score < best_exact_score
            if np.any(better_exact):
                cols = np.where(better_exact)[0]
                best_exact_score[cols] = chunk_exact_score[cols]
                best_exact_idx[cols] = start + chunk_exact_idx_local[cols]
                best_exact_target[cols] = target_chunk[
                    chunk_exact_idx_local[cols], cols
                ]

        unresolved_after_phase3: list[int] = []
        for local_col, bucket_local_idx in enumerate(active_after_phase2.tolist()):
            global_problem_idx = work.bucket.problem_indices[bucket_local_idx]
            state = states[global_problem_idx]
            if best_exact_idx[local_col] >= 0:
                cand_idx = int(best_exact_idx[local_col])
                state.solved_phase = 3
                state.mode = "global_base_op"
                state.chosen_base_name = p3.names[cand_idx]
                state.chosen_base_target = int(best_exact_target[local_col])
                state.prediction = _int_to_bits(state.chosen_base_target)
                state.chosen_formula = p3.names[cand_idx]
                continue
            unresolved_after_phase3.append(bucket_local_idx)

        work.unresolved_after_phase3 = np.array(unresolved_after_phase3, dtype=np.int32)
    if phase_progress_callback is not None:
        phase_progress_callback(
            _build_phase_progress(
                states,
                phase=3,
                elapsed_seconds=time.perf_counter() - phase_start,
            )
        )

    p1p2_left, p1p2_right, _p2p2_left, _p2p2_right = _phase4_pair_indices()
    phase4_total_count = len(p1p2_left) * len(_NESTED_BINARY_OPS)
    p1_complexities = p1.complexities
    p2_complexities = p2.complexities
    pair_chunk_size = 4096

    phase_start = time.perf_counter()
    for work in bucket_work:
        unresolved_arr = work.unresolved_after_phase3
        if unresolved_arr is None or unresolved_arr.size == 0:
            work.unresolved_after_phase4 = []
            work.unresolved_positions_after_phase4 = []
            continue

        assert work.active_after_phase1 is not None
        assert work.phase1_outputs is not None
        assert work.phase1_targets is not None
        assert work.phase2_outputs is not None
        assert work.phase2_targets is not None

        phase2_problem_lookup = {
            int(bucket_local_idx): pos
            for pos, bucket_local_idx in enumerate(work.active_after_phase1.tolist())
        }
        work.unresolved_phase2_pos = np.array(
            [phase2_problem_lookup[int(idx)] for idx in unresolved_arr],
            dtype=np.int32,
        )
        work.expected_rows = work.bucket.outputs[unresolved_arr]
        phase1_unresolved_outputs = work.phase1_outputs[:, unresolved_arr, :]
        phase1_unresolved_targets = work.phase1_targets[:, unresolved_arr]
        phase2_unresolved_outputs = work.phase2_outputs[
            :, work.unresolved_phase2_pos, :
        ]
        phase2_unresolved_targets = work.phase2_targets[:, work.unresolved_phase2_pos]

        work.p1_candidates_by_problem = []
        work.p2_candidates_by_problem = []
        work.p1_template_maps = []
        work.p2_template_maps = []
        work.p1_template_arrays = []
        work.p2_template_arrays = []

        n_examples = int(work.expected_rows.shape[1])
        for unresolved_pos, bucket_local_idx in enumerate(unresolved_arr.tolist()):
            p1_candidates, p2_candidates = _collect_phase12_candidates_for_problem(
                bucket_local_idx=bucket_local_idx,
                phase2_problem_pos=int(work.unresolved_phase2_pos[unresolved_pos]),
                phase1_outputs=work.phase1_outputs,
                phase1_targets=work.phase1_targets,
                phase2_outputs=work.phase2_outputs,
                phase2_targets=work.phase2_targets,
            )
            work.p1_candidates_by_problem.append(p1_candidates)
            work.p2_candidates_by_problem.append(p2_candidates)

            p1_map, p1_arr = _build_signature_index(
                p1_candidates,
                n_examples=n_examples,
            )
            p2_map, p2_arr = _build_signature_index(
                p2_candidates,
                n_examples=n_examples,
            )
            work.p1_template_maps.append(p1_map)
            work.p2_template_maps.append(p2_map)
            work.p1_template_arrays.append(p1_arr)
            work.p2_template_arrays.append(p2_arr)

        best_phase4_scores: list[tuple[int, str] | None] = [None] * len(unresolved_arr)
        best_phase4_choices: list[tuple[str, int] | None] = [None] * len(unresolved_arr)
        work.best_phase5_scores = [None] * len(unresolved_arr)
        work.best_phase5_choices = [None] * len(unresolved_arr)

        for bucket_local_idx in unresolved_arr.tolist():
            phase4_candidate_counts[work.bucket.problem_indices[bucket_local_idx]] = (
                phase4_total_count
            )

        def process_nested_family(
            *,
            left_idx_all: np.ndarray,
            right_idx_all: np.ndarray,
            left_outputs_all: np.ndarray,
            right_outputs_all: np.ndarray,
            left_targets_all: np.ndarray,
            right_targets_all: np.ndarray,
            left_exprs: tuple[str, ...],
            right_exprs: tuple[str, ...],
            left_complexities_all: np.ndarray,
            right_complexities_all: np.ndarray,
        ) -> None:
            for start in range(0, len(left_idx_all), pair_chunk_size):
                end = min(start + pair_chunk_size, len(left_idx_all))
                left_idx_chunk = left_idx_all[start:end]
                right_idx_chunk = right_idx_all[start:end]
                left_outputs = left_outputs_all[left_idx_chunk]
                right_outputs = right_outputs_all[right_idx_chunk]
                left_targets = left_targets_all[left_idx_chunk]
                right_targets = right_targets_all[right_idx_chunk]
                left_complexities = left_complexities_all[left_idx_chunk]
                right_complexities = right_complexities_all[right_idx_chunk]

                for op_name, op_complexity in _NESTED_BINARY_OPS:
                    if op_name == "OR":
                        produced = np.bitwise_or(left_outputs, right_outputs)
                        target_out = np.bitwise_or(left_targets, right_targets)
                    elif op_name == "XOR":
                        produced = np.bitwise_xor(left_outputs, right_outputs)
                        target_out = np.bitwise_xor(left_targets, right_targets)
                    else:
                        produced = np.bitwise_and(left_outputs, right_outputs)
                        target_out = np.bitwise_and(left_targets, right_targets)

                    complexities = (
                        left_complexities + right_complexities + op_complexity
                    )
                    exact_mask = np.all(
                        produced == work.expected_rows[None, :, :], axis=2
                    )
                    residual = np.bitwise_xor(produced, work.expected_rows[None, :, :])

                    for unresolved_pos in range(len(unresolved_arr)):
                        exact_rows = np.where(exact_mask[:, unresolved_pos])[0]
                        for row_idx in exact_rows.tolist():
                            expr = (
                                f"{op_name}({left_exprs[int(left_idx_chunk[row_idx])]},"
                                f"{right_exprs[int(right_idx_chunk[row_idx])]})"
                            )
                            score = (int(complexities[row_idx]), expr)
                            previous = best_phase4_scores[unresolved_pos]
                            if previous is None or score < previous:
                                best_phase4_scores[unresolved_pos] = score
                                best_phase4_choices[unresolved_pos] = (
                                    expr,
                                    int(target_out[row_idx, unresolved_pos]),
                                )

                        local_residual = np.ascontiguousarray(
                            residual[:, unresolved_pos, :]
                        )
                        residual_keys = local_residual.view(
                            dtype=f"V{n_examples}"
                        ).reshape(-1)
                        for family_order, template_map, template_arr in (
                            (
                                0,
                                work.p1_template_maps[unresolved_pos],
                                work.p1_template_arrays[unresolved_pos],
                            ),
                            (
                                1,
                                work.p2_template_maps[unresolved_pos],
                                work.p2_template_arrays[unresolved_pos],
                            ),
                        ):
                            if template_arr.size == 0:
                                continue
                            matched = np.isin(residual_keys, template_arr)
                            if not np.any(matched):
                                continue
                            for row_idx in np.where(matched)[0].tolist():
                                expr = (
                                    f"{op_name}({left_exprs[int(left_idx_chunk[row_idx])]},"
                                    f"{right_exprs[int(right_idx_chunk[row_idx])]})"
                                )
                                templates = template_map.get(
                                    bytes(residual_keys[row_idx])
                                )
                                if not templates:
                                    continue
                                _update_best_residual(
                                    best_scores=work.best_phase5_scores,
                                    best_choices=work.best_phase5_choices,
                                    unresolved_pos=unresolved_pos,
                                    family_order=family_order,
                                    base_expr=expr,
                                    base_target=int(
                                        target_out[row_idx, unresolved_pos]
                                    ),
                                    base_complexity=int(complexities[row_idx]),
                                    templates=templates,
                                )

        process_nested_family(
            left_idx_all=p1p2_left,
            right_idx_all=p1p2_right,
            left_outputs_all=phase1_unresolved_outputs,
            right_outputs_all=phase2_unresolved_outputs,
            left_targets_all=phase1_unresolved_targets,
            right_targets_all=phase2_unresolved_targets,
            left_exprs=p1.exprs,
            right_exprs=p2.exprs,
            left_complexities_all=p1_complexities,
            right_complexities_all=p2_complexities,
        )

        work.unresolved_after_phase4 = []
        work.unresolved_positions_after_phase4 = []
        for unresolved_pos, bucket_local_idx in enumerate(unresolved_arr.tolist()):
            global_problem_idx = work.bucket.problem_indices[bucket_local_idx]
            state = states[global_problem_idx]
            exact4 = best_phase4_choices[unresolved_pos]
            if exact4 is not None:
                expr, target_out = exact4
                state.solved_phase = 4
                state.mode = "global_base_op"
                state.chosen_base_name = expr
                state.chosen_base_target = target_out
                state.prediction = _int_to_bits(target_out)
                state.chosen_formula = expr
                continue

            work.unresolved_after_phase4.append(bucket_local_idx)
            work.unresolved_positions_after_phase4.append(unresolved_pos)
    if phase_progress_callback is not None:
        phase_progress_callback(
            _build_phase_progress(
                states,
                phase=4,
                elapsed_seconds=time.perf_counter() - phase_start,
            )
        )

    phase_start = time.perf_counter()
    for work in bucket_work:
        if not work.unresolved_after_phase4:
            continue

        assert work.unresolved_positions_after_phase4 is not None
        assert work.p1_candidates_by_problem is not None
        assert work.p2_candidates_by_problem is not None
        assert work.p2_template_maps is not None
        assert work.expected_rows is not None
        assert work.best_phase5_scores is not None
        assert work.best_phase5_choices is not None

        for unresolved_pos in work.unresolved_positions_after_phase4:
            p2_candidates = work.p2_candidates_by_problem[unresolved_pos]
            p2_template_map = work.p2_template_maps[unresolved_pos]
            expected = work.expected_rows[unresolved_pos]
            for base in p2_candidates:
                templates = p2_template_map.get(
                    np.bitwise_xor(base.values, expected).astype(np.uint8).tobytes()
                )
                if not templates:
                    continue
                _update_best_residual(
                    best_scores=work.best_phase5_scores,
                    best_choices=work.best_phase5_choices,
                    unresolved_pos=unresolved_pos,
                    family_order=2,
                    base_expr=base.expr,
                    base_target=int(base.target_out),
                    base_complexity=base.complexity,
                    templates=templates,
                )

        for unresolved_pos, bucket_local_idx in zip(
            work.unresolved_positions_after_phase4,
            work.unresolved_after_phase4,
            strict=False,
        ):
            global_problem_idx = work.bucket.problem_indices[bucket_local_idx]
            p1_candidates = work.p1_candidates_by_problem[unresolved_pos]
            p2_candidates = work.p2_candidates_by_problem[unresolved_pos]
            phase5_candidate_counts[global_problem_idx] = len(p1_candidates) + (
                2 * len(p2_candidates)
            )

            state = states[global_problem_idx]
            exact5 = work.best_phase5_choices[unresolved_pos]
            if exact5 is not None:
                base_expr, base_target, template = exact5
                state.solved_phase = 5
                state.mode = "conditional_residual"
                state.chosen_base_name = base_expr
                state.chosen_template_name = template.expr
                state.chosen_base_target = int(base_target)
                state.chosen_template_target = int(template.target_out)
                state.prediction = _int_to_bits(
                    (int(base_target) ^ int(template.target_out)) & MASK8
                )
                state.chosen_formula = f"{base_expr} XOR {template.expr}"
                continue

            state.mode = "unsolved"
            state.chosen_formula = None
    if phase_progress_callback is not None:
        phase_progress_callback(
            _build_phase_progress(
                states,
                phase=5,
                elapsed_seconds=time.perf_counter() - phase_start,
            )
        )

    results: list[BitManipulationResult] = []
    phase_counts = (len(p1.names), len(p2.names), len(p3.names))
    for problem_idx, state in enumerate(states):
        if state.mode == "invalid":
            results.append(
                BitManipulationResult(
                    trace=None,
                    prediction="",
                    chosen_formula=None,
                    solved_phase=0,
                )
            )
            continue

        trace = None
        if with_trace:
            trace = _build_trace(
                state,
                debug=debug,
                phase_counts=phase_counts,
                phase4_candidate_count=phase4_candidate_counts.get(problem_idx, 0),
                phase5_candidate_count=phase5_candidate_counts.get(problem_idx, 0),
            )
        results.append(
            BitManipulationResult(
                trace=trace,
                prediction=state.prediction,
                chosen_formula=state.chosen_formula,
                solved_phase=state.solved_phase,
            )
        )

    return results


def solve_bit_manipulation(
    problem: Problem,
    *,
    with_trace: bool = False,
    debug: bool = False,
) -> BitManipulationResult:
    return solve_bit_manipulation_batch([problem], with_trace=with_trace, debug=debug)[
        0
    ]


def solve_bit_manipulation_with_trace(
    problem: Problem,
    *,
    debug: bool = False,
) -> Optional[str]:
    return solve_bit_manipulation(problem, with_trace=True, debug=debug).trace


__all__ = [
    "BitManipulationResult",
    "evaluate_formula",
    "PHASE_HEADERS",
    "PhaseProgress",
    "solve_bit_manipulation",
    "solve_bit_manipulation_batch",
    "solve_bit_manipulation_with_trace",
]
