"""NumPy-batched next-track procedural solver v4 for 8-bit tasks.

v4 extends v3 with an additional unresolved-only hybrid ternary phase:

- MAJ(P2, P1, P1)
- CHOICE(P2, P1, P1)

where P1 and P2 are the outputs of phase-1 and phase-2 candidate pools.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations_with_replacement, product
from typing import Optional

import numpy as np

from reasoners.bit_manipulation_procedural.solver import ProceduralResult
from reasoners.bit_manipulation_procedural.solver_next_v2 import (
    MASK8,
    N_BITS,
    _append_debug,
    _debug_preview,
    _expr_for_input,
    _expr_for_target,
    _int_to_bits,
    _is_bits8,
    _phase1_base_ops_int,
)
from reasoners.store_types import Problem

PHASE_HEADERS = (
    "[PHASE 1: BASE OPS SEARCH]",
    "[PHASE 2: BINARY OPS SEARCH]",
    "[PHASE 3: TERNARY OPS SEARCH]",
    "[PHASE 4: HYBRID TERNARY SEARCH]",
    "[PHASE 5: CONDITIONAL RESIDUAL ANALYSIS]",
    "[PHASE 6: RULE SYNTHESIS]",
    "[PHASE 7: TARGET EXECUTION]",
)

_INF_SCORE = np.int64(1 << 60)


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
    survivors: tuple[str, ...] = ()


@dataclass(frozen=True)
class _TemplateCandidate:
    name: str
    complexity: int
    target_out: int


@dataclass(frozen=True)
class _BaseCandidate:
    name: str
    complexity: int
    target_out: int


@dataclass(frozen=True)
class _Bucket:
    problem_indices: tuple[int, ...]
    inputs: np.ndarray
    outputs: np.ndarray
    targets: np.ndarray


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
class _Phase3Meta:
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


def _bits_to_int(bits: str) -> int:
    return int(bits, 2)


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
    for e_count in sorted(grouped):
        rows = grouped[e_count]
        p_indices = tuple(idx for idx, _ in rows)
        x = np.array(
            [
                [_bits_to_int(str(ex.input_value).strip()) for ex in problem.examples]
                for _, problem in rows
            ],
            dtype=np.uint8,
        )
        y = np.array(
            [
                [_bits_to_int(str(ex.output_value).strip()) for ex in problem.examples]
                for _, problem in rows
            ],
            dtype=np.uint8,
        )
        t = np.array(
            [_bits_to_int(str(problem.question).strip()) for _, problem in rows],
            dtype=np.uint8,
        )
        buckets.append(
            _Bucket(
                problem_indices=p_indices,
                inputs=x,
                outputs=y,
                targets=t,
            )
        )

    return buckets, states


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
        left_expr = _expr_for_input(left_name)
        left_c = int(p1.complexities[idx])
        for right_j in range(idx + 1, len(p1.names)):
            right_name = p1.names[right_j]
            right_expr = _expr_for_input(right_name)
            right_c = int(p1.complexities[right_j])
            for op_code, (op_name, op_c) in enumerate(
                (("XOR", 2), ("AND", 3), ("OR", 3))
            ):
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
def _phase3_meta() -> _Phase3Meta:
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

        not_name = f"NOT({name})"
        names.append(not_name)
        exprs.append(not_name)
        complexities.append(
            sorted_complexities[i] + sorted_complexities[j] + sorted_complexities[k] + 6
        )
        op_codes.append(2)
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

        not_name = f"NOT({name})"
        names.append(not_name)
        exprs.append(not_name)
        complexities.append(
            sorted_complexities[s] + sorted_complexities[t] + sorted_complexities[f] + 6
        )
        op_codes.append(3)
        a_idx.append(s)
        b_idx.append(t)
        c_idx.append(f)

    names_t = tuple(names)
    exprs_t = tuple(exprs)
    return _Phase3Meta(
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


def _constant_residual(
    produced: np.ndarray,
    expected: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    residual = np.bitwise_xor(produced, expected[None, :, :])
    masks = residual[:, :, 0]
    is_constant = np.all(residual == masks[:, :, None], axis=2)
    return is_constant, masks


def _phase_scores_exact(
    complexities: np.ndarray,
    name_ranks: np.ndarray,
) -> np.ndarray:
    return complexities * 1_000_000 + name_ranks


def _phase_scores_affine(
    complexities: np.ndarray,
    expr_ranks: np.ndarray,
    masks: np.ndarray,
) -> np.ndarray:
    base = (complexities + 1) * 1_000_000_000 + expr_ranks * 256
    return base[:, None] + masks.astype(np.int64)


def _select_best(
    *,
    is_constant: np.ndarray,
    masks: np.ndarray,
    targets: np.ndarray,
    complexities: np.ndarray,
    name_ranks: np.ndarray,
    expr_ranks: np.ndarray,
) -> tuple[
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
]:
    n_candidates, n_problems = is_constant.shape

    exact_mask = is_constant & (masks == 0)
    affine_mask = is_constant & (masks != 0)

    exact_scores = np.where(
        exact_mask,
        _phase_scores_exact(complexities, name_ranks)[:, None],
        _INF_SCORE,
    )
    best_exact_score = exact_scores.min(axis=0)
    best_exact_idx = exact_scores.argmin(axis=0)
    has_exact = best_exact_score < _INF_SCORE

    affine_scores = np.where(
        affine_mask,
        _phase_scores_affine(complexities, expr_ranks, masks),
        _INF_SCORE,
    )
    best_affine_score = affine_scores.min(axis=0)
    best_affine_idx = affine_scores.argmin(axis=0)
    has_affine = best_affine_score < _INF_SCORE

    exact_target = np.zeros(n_problems, dtype=np.uint8)
    affine_target = np.zeros(n_problems, dtype=np.uint8)
    affine_mask_out = np.zeros(n_problems, dtype=np.uint8)

    exact_cols = np.where(has_exact)[0]
    if exact_cols.size:
        exact_target[exact_cols] = targets[best_exact_idx[exact_cols], exact_cols]

    affine_cols = np.where(has_affine)[0]
    if affine_cols.size:
        affine_target[affine_cols] = targets[best_affine_idx[affine_cols], affine_cols]
        affine_mask_out[affine_cols] = masks[best_affine_idx[affine_cols], affine_cols]

    return (
        has_exact,
        best_exact_idx,
        exact_target,
        has_affine,
        best_affine_idx,
        affine_target ^ affine_mask_out,
    )


def _apply_phase_winners(
    *,
    states: list[_State],
    bucket_problem_indices: tuple[int, ...],
    active_local_indices: np.ndarray,
    phase: int,
    names: tuple[str, ...],
    exprs: tuple[str, ...],
    masks: np.ndarray,
    targets: np.ndarray,
    has_exact: np.ndarray,
    exact_idx: np.ndarray,
    exact_target: np.ndarray,
    has_affine: np.ndarray,
    affine_idx: np.ndarray,
) -> np.ndarray:
    keep_active = np.ones(len(active_local_indices), dtype=bool)

    for local_col, bucket_col in enumerate(active_local_indices):
        problem_idx = bucket_problem_indices[int(bucket_col)]
        state = states[problem_idx]

        if has_exact[local_col]:
            cand_idx = int(exact_idx[local_col])
            name = names[cand_idx]
            state.solved_phase = phase
            state.mode = "global_base_op"
            state.chosen_base_name = name
            state.chosen_base_target = int(exact_target[local_col])
            state.prediction = _int_to_bits(state.chosen_base_target)
            state.chosen_formula = name
            state.survivors = (name,)
            keep_active[local_col] = False
            continue

        if has_affine[local_col]:
            cand_idx = int(affine_idx[local_col])
            name = names[cand_idx]
            mask = int(masks[cand_idx, local_col])
            target_out = int(targets[cand_idx, local_col])
            pred = target_out ^ mask

            state.solved_phase = phase
            state.chosen_base_name = name
            state.chosen_base_target = target_out
            state.chosen_mask = mask
            state.prediction = _int_to_bits(pred)
            if name == "IN":
                state.mode = "constant_xor_mask"
                state.chosen_formula = f"XOR_MASK({_int_to_bits(mask)})"
            else:
                state.mode = "base_plus_mask"
                state.chosen_formula = f"{exprs[cand_idx]} XOR {_int_to_bits(mask)}"
            state.survivors = (state.chosen_formula,)
            keep_active[local_col] = False

    return active_local_indices[keep_active]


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
        sel = np.where(meta.op_codes == op_code)[0]
        if sel.size == 0:
            continue
        left = phase1_outputs[meta.left_idx[sel]]
        right = phase1_outputs[meta.right_idx[sel]]
        left_t = phase1_targets[meta.left_idx[sel]]
        right_t = phase1_targets[meta.right_idx[sel]]

        if op_code == 0:
            out[sel] = np.bitwise_xor(left, right)
            tgt[sel] = np.bitwise_xor(left_t, right_t)
        elif op_code == 1:
            out[sel] = np.bitwise_and(left, right)
            tgt[sel] = np.bitwise_and(left_t, right_t)
        else:
            out[sel] = np.bitwise_or(left, right)
            tgt[sel] = np.bitwise_or(left_t, right_t)

    return out, tgt


def _evaluate_phase3_chunk(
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

    not_maj_sel = np.where(op_codes == 2)[0]
    if not_maj_sel.size:
        a = phase1_sorted_outputs[a_idx[not_maj_sel]]
        b = phase1_sorted_outputs[b_idx[not_maj_sel]]
        c = phase1_sorted_outputs[c_idx[not_maj_sel]]
        maj = np.bitwise_or(
            np.bitwise_and(a, b), np.bitwise_and(c, np.bitwise_xor(a, b))
        )
        out[not_maj_sel] = np.bitwise_not(maj)

        at = phase1_sorted_targets[a_idx[not_maj_sel]]
        bt = phase1_sorted_targets[b_idx[not_maj_sel]]
        ct = phase1_sorted_targets[c_idx[not_maj_sel]]
        maj_t = np.bitwise_or(
            np.bitwise_and(at, bt), np.bitwise_and(ct, np.bitwise_xor(at, bt))
        )
        tgt[not_maj_sel] = np.bitwise_not(maj_t)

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

    not_choice_sel = np.where(op_codes == 3)[0]
    if not_choice_sel.size:
        s = phase1_sorted_outputs[a_idx[not_choice_sel]]
        t = phase1_sorted_outputs[b_idx[not_choice_sel]]
        f = phase1_sorted_outputs[c_idx[not_choice_sel]]
        choice = np.bitwise_or(
            np.bitwise_and(s, t), np.bitwise_and(np.bitwise_not(s), f)
        )
        out[not_choice_sel] = np.bitwise_not(choice)

        st = phase1_sorted_targets[a_idx[not_choice_sel]]
        tt = phase1_sorted_targets[b_idx[not_choice_sel]]
        ft = phase1_sorted_targets[c_idx[not_choice_sel]]
        choice_t = np.bitwise_or(
            np.bitwise_and(st, tt), np.bitwise_and(np.bitwise_not(st), ft)
        )
        tgt[not_choice_sel] = np.bitwise_not(choice_t)

    return out, tgt


@lru_cache(maxsize=1)
def _phase4_hybrid_maj_pairs() -> tuple[np.ndarray, np.ndarray]:
    p1 = _phase1_meta()
    pairs = list(combinations_with_replacement(range(len(p1.names)), 2))
    b_idx = np.array([a for a, _ in pairs], dtype=np.int32)
    c_idx = np.array([b for _, b in pairs], dtype=np.int32)
    return b_idx, c_idx


@lru_cache(maxsize=1)
def _phase4_hybrid_choice_pairs() -> tuple[np.ndarray, np.ndarray]:
    p1 = _phase1_meta()
    pairs = list(product(range(len(p1.names)), repeat=2))
    t_idx = np.array([a for a, _ in pairs], dtype=np.int32)
    f_idx = np.array([b for _, b in pairs], dtype=np.int32)
    return t_idx, f_idx


def _evaluate_phase4_hybrid_chunk_maj(
    *,
    phase2_chunk_outputs: np.ndarray,
    phase2_chunk_targets: np.ndarray,
    phase1_outputs: np.ndarray,
    phase1_targets: np.ndarray,
    b_idx: np.ndarray,
    c_idx: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    # A from phase-2; B,C from phase-1.
    # Output shape: (len(A) * len(pairs), U, E)
    a = phase2_chunk_outputs
    at = phase2_chunk_targets
    b = phase1_outputs[b_idx]
    c = phase1_outputs[c_idx]
    bt = phase1_targets[b_idx]
    ct = phase1_targets[c_idx]

    bc_and = np.bitwise_and(b, c)
    bc_xor = np.bitwise_xor(b, c)
    maj = np.bitwise_or(
        bc_and[None, :, :, :],
        np.bitwise_and(a[:, None, :, :], bc_xor[None, :, :, :]),
    )

    bc_and_t = np.bitwise_and(bt, ct)
    bc_xor_t = np.bitwise_xor(bt, ct)
    maj_t = np.bitwise_or(
        bc_and_t[None, :, :],
        np.bitwise_and(at[:, None, :], bc_xor_t[None, :, :]),
    )

    cands = maj.shape[0] * maj.shape[1]
    return maj.reshape(cands, maj.shape[2], maj.shape[3]), maj_t.reshape(
        cands, maj_t.shape[2]
    )


def _evaluate_phase4_hybrid_chunk_choice(
    *,
    phase2_chunk_outputs: np.ndarray,
    phase2_chunk_targets: np.ndarray,
    phase1_outputs: np.ndarray,
    phase1_targets: np.ndarray,
    t_idx: np.ndarray,
    f_idx: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    # S from phase-2; T,F from phase-1.
    s = phase2_chunk_outputs
    st = phase2_chunk_targets
    t = phase1_outputs[t_idx]
    f = phase1_outputs[f_idx]
    tt = phase1_targets[t_idx]
    ft = phase1_targets[f_idx]

    choice = np.bitwise_or(
        np.bitwise_and(s[:, None, :, :], t[None, :, :, :]),
        np.bitwise_and(np.bitwise_not(s[:, None, :, :]), f[None, :, :, :]),
    )
    choice_t = np.bitwise_or(
        np.bitwise_and(st[:, None, :], tt[None, :, :]),
        np.bitwise_and(np.bitwise_not(st[:, None, :]), ft[None, :, :]),
    )

    cands = choice.shape[0] * choice.shape[1]
    return choice.reshape(cands, choice.shape[2], choice.shape[3]), choice_t.reshape(
        cands, choice_t.shape[2]
    )


def _candidate_rank_tuple(
    phase: int, operator_index: int, complexity: int, name: str
) -> tuple[int, int, int, str]:
    return (phase, operator_index, complexity, name)


def _hybrid_name(
    *,
    op_kind: int,
    p2_idx: int,
    p1_left_idx: int,
    p1_right_idx: int,
) -> str:
    p1 = _phase1_meta()
    p2 = _phase2_meta()
    p2_expr = _expr_for_input(p2.names[p2_idx])
    p1_left_expr = _expr_for_input(p1.names[p1_left_idx])
    p1_right_expr = _expr_for_input(p1.names[p1_right_idx])
    if op_kind == 0:
        return f"MAJ({p2_expr},{p1_left_expr},{p1_right_expr})"
    return f"CHOICE({p2_expr},{p1_left_expr},{p1_right_expr})"


def _solve_phase4_hybrid_for_bucket(
    *,
    states: list[_State],
    bucket: _Bucket,
    unresolved_local_indices: np.ndarray,
    phase1_outputs: np.ndarray,
    phase1_targets: np.ndarray,
    phase2_outputs: np.ndarray,
    phase2_targets: np.ndarray,
    phase2_problem_indices: np.ndarray,
) -> np.ndarray:
    if unresolved_local_indices.size == 0:
        return unresolved_local_indices

    p1 = _phase1_meta()
    p2 = _phase2_meta()
    maj_b_idx, maj_c_idx = _phase4_hybrid_maj_pairs()
    choice_t_idx, choice_f_idx = _phase4_hybrid_choice_pairs()

    p2_lookup = {
        int(local_idx): pos
        for pos, local_idx in enumerate(phase2_problem_indices.tolist())
    }
    unresolved_p2_positions = np.array(
        [p2_lookup[int(local_idx)] for local_idx in unresolved_local_indices.tolist()],
        dtype=np.int32,
    )

    expected = bucket.outputs[unresolved_local_indices]
    phase1_u_outputs = phase1_outputs[:, unresolved_local_indices, :]
    phase1_u_targets = phase1_targets[:, unresolved_local_indices]
    phase2_u_outputs = phase2_outputs[:, unresolved_p2_positions, :]
    phase2_u_targets = phase2_targets[:, unresolved_p2_positions]

    unresolved_count = len(unresolved_local_indices)
    best_exact_score = np.full(unresolved_count, _INF_SCORE, dtype=np.int64)
    best_exact_kind = np.full(unresolved_count, -1, dtype=np.int8)
    best_exact_p2 = np.full(unresolved_count, -1, dtype=np.int32)
    best_exact_left = np.full(unresolved_count, -1, dtype=np.int32)
    best_exact_right = np.full(unresolved_count, -1, dtype=np.int32)
    best_exact_target = np.zeros(unresolved_count, dtype=np.uint8)

    best_affine_score = np.full(unresolved_count, _INF_SCORE, dtype=np.int64)
    best_affine_kind = np.full(unresolved_count, -1, dtype=np.int8)
    best_affine_p2 = np.full(unresolved_count, -1, dtype=np.int32)
    best_affine_left = np.full(unresolved_count, -1, dtype=np.int32)
    best_affine_right = np.full(unresolved_count, -1, dtype=np.int32)
    best_affine_target = np.zeros(unresolved_count, dtype=np.uint8)
    best_affine_mask = np.zeros(unresolved_count, dtype=np.uint8)

    complexity_scale = np.int64(20_000_000)
    p2_chunk = 64
    pair_chunk = 128
    maj_pair_count = len(maj_b_idx)
    choice_pair_count = len(choice_t_idx)
    choice_base_order = len(p2.names) * maj_pair_count

    def _update_scores(
        *,
        produced: np.ndarray,
        targets: np.ndarray,
        complexities: np.ndarray,
        op_order: np.ndarray,
        p2_flat: np.ndarray,
        left_flat: np.ndarray,
        right_flat: np.ndarray,
        op_kind: int,
    ) -> None:
        is_constant, masks = _constant_residual(produced, expected)

        exact_scores = np.where(
            is_constant & (masks == 0),
            complexities[:, None] * complexity_scale + op_order[:, None],
            _INF_SCORE,
        )
        chunk_exact = exact_scores.min(axis=0)
        chunk_exact_idx = exact_scores.argmin(axis=0)
        better_exact = chunk_exact < best_exact_score
        if np.any(better_exact):
            cols = np.where(better_exact)[0]
            local = chunk_exact_idx[cols]
            best_exact_score[cols] = chunk_exact[cols]
            best_exact_kind[cols] = op_kind
            best_exact_p2[cols] = p2_flat[local]
            best_exact_left[cols] = left_flat[local]
            best_exact_right[cols] = right_flat[local]
            best_exact_target[cols] = targets[local, cols]

        affine_scores = np.where(
            is_constant & (masks != 0),
            ((complexities + 1)[:, None] * complexity_scale + op_order[:, None]) * 256
            + masks.astype(np.int64),
            _INF_SCORE,
        )
        chunk_affine = affine_scores.min(axis=0)
        chunk_affine_idx = affine_scores.argmin(axis=0)
        better_affine = chunk_affine < best_affine_score
        if np.any(better_affine):
            cols = np.where(better_affine)[0]
            local = chunk_affine_idx[cols]
            best_affine_score[cols] = chunk_affine[cols]
            best_affine_kind[cols] = op_kind
            best_affine_p2[cols] = p2_flat[local]
            best_affine_left[cols] = left_flat[local]
            best_affine_right[cols] = right_flat[local]
            best_affine_target[cols] = targets[local, cols]
            best_affine_mask[cols] = masks[local, cols]

    for p2_start in range(0, len(p2.names), p2_chunk):
        p2_end = min(p2_start + p2_chunk, len(p2.names))
        p2_range = np.arange(p2_start, p2_end, dtype=np.int32)
        p2_complexities = p2.complexities[p2_start:p2_end].astype(np.int64)

        a_chunk = phase2_u_outputs[p2_start:p2_end]
        at_chunk = phase2_u_targets[p2_start:p2_end]

        for pair_start in range(0, maj_pair_count, pair_chunk):
            pair_end = min(pair_start + pair_chunk, maj_pair_count)
            b_sel = maj_b_idx[pair_start:pair_end]
            c_sel = maj_c_idx[pair_start:pair_end]

            produced, targets = _evaluate_phase4_hybrid_chunk_maj(
                phase2_chunk_outputs=a_chunk,
                phase2_chunk_targets=at_chunk,
                phase1_outputs=phase1_u_outputs,
                phase1_targets=phase1_u_targets,
                b_idx=b_sel,
                c_idx=c_sel,
            )

            d = len(p2_range) * len(b_sel)
            complexities = (
                (
                    p2_complexities[:, None]
                    + p1.complexities[b_sel][None, :]
                    + p1.complexities[c_sel][None, :]
                    + 5
                )
                .astype(np.int64)
                .reshape(d)
            )
            pair_global = np.arange(pair_start, pair_end, dtype=np.int64)
            op_order = np.repeat(
                p2_range.astype(np.int64), len(b_sel)
            ) * maj_pair_count + np.tile(pair_global, len(p2_range))
            p2_flat = np.repeat(p2_range, len(b_sel))
            left_flat = np.tile(b_sel, len(p2_range))
            right_flat = np.tile(c_sel, len(p2_range))
            _update_scores(
                produced=produced,
                targets=targets,
                complexities=complexities,
                op_order=op_order,
                p2_flat=p2_flat,
                left_flat=left_flat,
                right_flat=right_flat,
                op_kind=0,
            )

        for pair_start in range(0, choice_pair_count, pair_chunk):
            pair_end = min(pair_start + pair_chunk, choice_pair_count)
            t_sel = choice_t_idx[pair_start:pair_end]
            f_sel = choice_f_idx[pair_start:pair_end]

            produced, targets = _evaluate_phase4_hybrid_chunk_choice(
                phase2_chunk_outputs=a_chunk,
                phase2_chunk_targets=at_chunk,
                phase1_outputs=phase1_u_outputs,
                phase1_targets=phase1_u_targets,
                t_idx=t_sel,
                f_idx=f_sel,
            )

            d = len(p2_range) * len(t_sel)
            complexities = (
                (
                    p2_complexities[:, None]
                    + p1.complexities[t_sel][None, :]
                    + p1.complexities[f_sel][None, :]
                    + 5
                )
                .astype(np.int64)
                .reshape(d)
            )
            pair_global = np.arange(pair_start, pair_end, dtype=np.int64)
            op_order = (
                choice_base_order
                + np.repeat(p2_range.astype(np.int64), len(t_sel)) * choice_pair_count
                + np.tile(pair_global, len(p2_range))
            )
            p2_flat = np.repeat(p2_range, len(t_sel))
            left_flat = np.tile(t_sel, len(p2_range))
            right_flat = np.tile(f_sel, len(p2_range))
            _update_scores(
                produced=produced,
                targets=targets,
                complexities=complexities,
                op_order=op_order,
                p2_flat=p2_flat,
                left_flat=left_flat,
                right_flat=right_flat,
                op_kind=1,
            )

    still_unresolved: list[int] = []
    for unresolved_pos, local_idx in enumerate(unresolved_local_indices.tolist()):
        problem_idx = bucket.problem_indices[local_idx]
        state = states[problem_idx]

        if best_exact_kind[unresolved_pos] >= 0:
            kind = int(best_exact_kind[unresolved_pos])
            p2_idx = int(best_exact_p2[unresolved_pos])
            left_idx = int(best_exact_left[unresolved_pos])
            right_idx = int(best_exact_right[unresolved_pos])
            name = _hybrid_name(
                op_kind=kind,
                p2_idx=p2_idx,
                p1_left_idx=left_idx,
                p1_right_idx=right_idx,
            )
            target_out = int(best_exact_target[unresolved_pos])
            state.solved_phase = 4
            state.mode = "global_base_op"
            state.chosen_base_name = name
            state.chosen_base_target = target_out
            state.prediction = _int_to_bits(target_out)
            state.chosen_formula = name
            state.survivors = (name,)
            continue

        if best_affine_kind[unresolved_pos] >= 0:
            kind = int(best_affine_kind[unresolved_pos])
            p2_idx = int(best_affine_p2[unresolved_pos])
            left_idx = int(best_affine_left[unresolved_pos])
            right_idx = int(best_affine_right[unresolved_pos])
            name = _hybrid_name(
                op_kind=kind,
                p2_idx=p2_idx,
                p1_left_idx=left_idx,
                p1_right_idx=right_idx,
            )
            mask = int(best_affine_mask[unresolved_pos])
            target_out = int(best_affine_target[unresolved_pos])
            state.solved_phase = 4
            state.chosen_base_name = name
            state.chosen_base_target = target_out
            state.chosen_mask = mask
            state.prediction = _int_to_bits((target_out ^ mask) & MASK8)
            if name == "IN":
                state.mode = "constant_xor_mask"
                state.chosen_formula = f"XOR_MASK({_int_to_bits(mask)})"
            else:
                state.mode = "base_plus_mask"
                state.chosen_formula = (
                    f"{_expr_for_input(name)} XOR {_int_to_bits(mask)}"
                )
            state.survivors = (state.chosen_formula,)
            continue

        still_unresolved.append(local_idx)

    return np.array(still_unresolved, dtype=np.int32)


def _solve_phase4_for_bucket(
    *,
    states: list[_State],
    bucket: _Bucket,
    unresolved_local_indices: np.ndarray,
    phase1_outputs: np.ndarray,
    phase1_targets: np.ndarray,
    phase2_outputs: np.ndarray,
    phase2_targets: np.ndarray,
    phase2_problem_indices: np.ndarray,
) -> None:
    if unresolved_local_indices.size == 0:
        return

    p1 = _phase1_meta()
    p2 = _phase2_meta()
    p3 = _phase3_meta()

    unresolved_problem_indices = np.array(
        [bucket.problem_indices[int(idx)] for idx in unresolved_local_indices],
        dtype=np.int32,
    )

    p2_index_lookup = {
        int(local_idx): pos
        for pos, local_idx in enumerate(phase2_problem_indices.tolist())
    }

    expected_rows = bucket.outputs[unresolved_local_indices]
    expected_row_tuples = [tuple(int(v) for v in row.tolist()) for row in expected_rows]

    best_score: list[tuple[int, str] | None] = [None for _ in unresolved_local_indices]
    best_choice: list[tuple[str, str, int, int] | None] = [
        None for _ in unresolved_local_indices
    ]

    template_maps: list[dict[tuple[int, ...], list[_TemplateCandidate]]] = []
    template_key_arrays: list[np.ndarray] = []
    template_key_lookup: list[dict[bytes, tuple[int, ...]]] = []
    seen_base_signatures: list[set[tuple[int, ...]]] = []

    for unresolved_pos, local_idx in enumerate(unresolved_local_indices.tolist()):
        p2_pos = p2_index_lookup[int(local_idx)]
        y_tuple = expected_row_tuples[unresolved_pos]

        base_by_signature: dict[
            tuple[int, ...], tuple[tuple[int, int, int, str], _BaseCandidate]
        ] = {}
        tmpl_by_signature: dict[
            tuple[int, ...],
            tuple[tuple[int, int, int, str], _TemplateCandidate],
        ] = {}

        for cand_idx, name in enumerate(p1.names):
            signature = tuple(
                int(v) for v in phase1_outputs[cand_idx, local_idx, :].tolist()
            )
            target_out = int(phase1_targets[cand_idx, local_idx])
            rank = _candidate_rank_tuple(
                1, cand_idx, int(p1.complexities[cand_idx]), name
            )
            base_cand = _BaseCandidate(
                name=name,
                complexity=int(p1.complexities[cand_idx]),
                target_out=target_out,
            )
            tmpl_cand = _TemplateCandidate(
                name=name,
                complexity=int(p1.complexities[cand_idx]),
                target_out=target_out,
            )

            prev_base = base_by_signature.get(signature)
            if prev_base is None or rank < prev_base[0]:
                base_by_signature[signature] = (rank, base_cand)

            prev_tmpl = tmpl_by_signature.get(signature)
            if prev_tmpl is None or rank < prev_tmpl[0]:
                tmpl_by_signature[signature] = (rank, tmpl_cand)

        for cand_idx, name in enumerate(p2.names):
            signature = tuple(
                int(v) for v in phase2_outputs[cand_idx, p2_pos, :].tolist()
            )
            target_out = int(phase2_targets[cand_idx, p2_pos])
            rank = _candidate_rank_tuple(
                2, cand_idx, int(p2.complexities[cand_idx]), name
            )
            base_cand = _BaseCandidate(
                name=name,
                complexity=int(p2.complexities[cand_idx]),
                target_out=target_out,
            )
            tmpl_cand = _TemplateCandidate(
                name=name,
                complexity=int(p2.complexities[cand_idx]),
                target_out=target_out,
            )

            prev_base = base_by_signature.get(signature)
            if prev_base is None or rank < prev_base[0]:
                base_by_signature[signature] = (rank, base_cand)

            prev_tmpl = tmpl_by_signature.get(signature)
            if prev_tmpl is None or rank < prev_tmpl[0]:
                tmpl_by_signature[signature] = (rank, tmpl_cand)

        template_map: dict[tuple[int, ...], list[_TemplateCandidate]] = {}
        for signature, (_, cand) in tmpl_by_signature.items():
            template_map.setdefault(signature, []).append(cand)
        for values in template_map.values():
            values.sort(key=lambda item: (item.complexity, item.name))

        template_maps.append(template_map)
        seen_signatures = set(base_by_signature.keys())
        seen_base_signatures.append(seen_signatures)

        keys = list(template_map.keys())
        if keys:
            key_bytes = [bytes(key) for key in keys]
            key_arr = np.frombuffer(b"".join(key_bytes), dtype=f"V{len(y_tuple)}")
            template_key_arrays.append(key_arr)
            template_key_lookup.append({bytes(key): tuple(key) for key in keys})
        else:
            template_key_arrays.append(np.array([], dtype=f"V{len(y_tuple)}"))
            template_key_lookup.append({})

        for signature, (_, base_cand) in sorted(
            base_by_signature.items(), key=lambda item: item[1][0]
        ):
            residual = tuple(
                (int(a) ^ int(b)) & MASK8 for a, b in zip(signature, y_tuple)
            )
            candidates = template_map.get(residual)
            if not candidates:
                continue
            for tmpl in candidates:
                formula = f"{_expr_for_input(base_cand.name)} XOR {tmpl.name}"
                score = (base_cand.complexity + tmpl.complexity + 2, formula)
                prev = best_score[unresolved_pos]
                if prev is None or score < prev:
                    best_score[unresolved_pos] = score
                    best_choice[unresolved_pos] = (
                        base_cand.name,
                        tmpl.name,
                        base_cand.target_out,
                        tmpl.target_out,
                    )

    p1_unresolved = phase1_outputs[:, unresolved_local_indices, :]
    p1_targets_unresolved = phase1_targets[:, unresolved_local_indices]
    sorted_outputs = p1_unresolved[p3.operand_order]
    sorted_targets = p1_targets_unresolved[p3.operand_order]

    chunk = 512
    for start in range(0, len(p3.names), chunk):
        end = min(start + chunk, len(p3.names))
        out_chunk, target_chunk = _evaluate_phase3_chunk(
            phase1_sorted_outputs=sorted_outputs,
            phase1_sorted_targets=sorted_targets,
            op_codes=p3.op_codes[start:end],
            a_idx=p3.a_idx[start:end],
            b_idx=p3.b_idx[start:end],
            c_idx=p3.c_idx[start:end],
        )

        residual_chunk = np.bitwise_xor(out_chunk, expected_rows[None, :, :])

        for unresolved_pos in range(len(unresolved_local_indices)):
            template_arr = template_key_arrays[unresolved_pos]
            if template_arr.size == 0:
                continue

            local_out = np.ascontiguousarray(out_chunk[:, unresolved_pos, :])
            local_residual = np.ascontiguousarray(residual_chunk[:, unresolved_pos, :])
            residual_keys = local_residual.view(
                dtype=f"V{local_residual.shape[1]}"
            ).reshape(-1)

            matched = np.isin(residual_keys, template_arr)
            if not np.any(matched):
                continue

            matched_idx = np.where(matched)[0]
            key_lookup = template_key_lookup[unresolved_pos]
            y_tuple = expected_row_tuples[unresolved_pos]
            seen = seen_base_signatures[unresolved_pos]
            template_map = template_maps[unresolved_pos]

            for local_idx in matched_idx.tolist():
                base_signature = tuple(int(v) for v in local_out[local_idx].tolist())
                if base_signature in seen:
                    continue
                seen.add(base_signature)

                residual_bytes = bytes(residual_keys[local_idx])
                residual_tuple = key_lookup.get(residual_bytes)
                if residual_tuple is None:
                    residual_tuple = tuple(
                        (int(a) ^ int(b)) & MASK8
                        for a, b in zip(base_signature, y_tuple)
                    )

                templates = template_map.get(residual_tuple)
                if not templates:
                    continue

                cand_idx = start + local_idx
                base_name = p3.names[cand_idx]
                base_comp = int(p3.complexities[cand_idx])
                base_target = int(target_chunk[local_idx, unresolved_pos])

                for tmpl in templates:
                    formula = f"{_expr_for_input(base_name)} XOR {tmpl.name}"
                    score = (base_comp + tmpl.complexity + 2, formula)
                    prev = best_score[unresolved_pos]
                    if prev is None or score < prev:
                        best_score[unresolved_pos] = score
                        best_choice[unresolved_pos] = (
                            base_name,
                            tmpl.name,
                            base_target,
                            tmpl.target_out,
                        )

    for unresolved_pos, global_problem_idx in enumerate(
        unresolved_problem_indices.tolist()
    ):
        state = states[int(global_problem_idx)]
        choice = best_choice[unresolved_pos]
        if choice is None:
            state.mode = "unsolved"
            state.chosen_formula = None
            state.survivors = ()
            continue

        base_name, tmpl_name, base_target, tmpl_target = choice
        state.solved_phase = 5
        state.mode = "conditional_residual"
        state.chosen_base_name = base_name
        state.chosen_template_name = tmpl_name
        state.chosen_base_target = int(base_target)
        state.chosen_template_target = int(tmpl_target)
        state.chosen_formula = f"{_expr_for_input(base_name)} XOR {tmpl_name}"
        state.prediction = _int_to_bits((int(base_target) ^ int(tmpl_target)) & MASK8)
        state.survivors = (state.chosen_formula,)


def _build_trace(
    state: _State,
    *,
    debug: bool,
    phase_counts: tuple[int, int, int, int],
) -> str:
    lines: list[str] = [
        "[SYSTEM INIT]",
        "Define bit indices: b7 b6 b5 b4 b3 b2 b1 b0 (MSB to LSB).",
        "",
    ]

    lines.append(PHASE_HEADERS[0])
    if state.solved_phase == 1:
        if state.mode == "global_base_op":
            lines.append(
                f"Result: Global Operation {state.chosen_base_name} matches all examples."
            )
        elif state.mode == "constant_xor_mask":
            lines.append(
                f"Result: Constant XOR mask {_int_to_bits(state.chosen_mask)} detected."
            )
        else:
            lines.append(
                "Result: Found operation "
                f"{state.chosen_base_name} with constant mask {_int_to_bits(state.chosen_mask)}."
            )
        _append_debug(lines, debug, f"phase1_candidate_count={phase_counts[0]}")
        _append_debug(
            lines, debug, f"phase1_survivors={_debug_preview(state.survivors)}"
        )
    else:
        lines.append("Result: No exact or affine base-op match found.")
        _append_debug(lines, debug, f"phase1_candidate_count={phase_counts[0]}")
    lines.append("")

    lines.append(PHASE_HEADERS[1])
    if state.solved_phase == 1:
        lines.append("Skipped: exact earlier-phase rule already found.")
    elif state.solved_phase == 2:
        if state.mode == "global_base_op":
            lines.append(
                f"Result: Global Operation {state.chosen_base_name} matches all examples."
            )
        elif state.mode == "constant_xor_mask":
            lines.append(
                f"Result: Constant XOR mask {_int_to_bits(state.chosen_mask)} detected."
            )
        else:
            lines.append(
                "Result: Found operation "
                f"{state.chosen_base_name} with constant mask {_int_to_bits(state.chosen_mask)}."
            )
        _append_debug(lines, debug, f"phase2_candidate_count={phase_counts[1]}")
        _append_debug(
            lines, debug, f"phase2_survivors={_debug_preview(state.survivors)}"
        )
    else:
        lines.append("Result: No exact or affine binary-op match found.")
        _append_debug(lines, debug, f"phase2_candidate_count={phase_counts[1]}")
    lines.append("")

    lines.append(PHASE_HEADERS[2])
    if state.solved_phase in {1, 2}:
        lines.append("Skipped: exact earlier-phase rule already found.")
    elif state.solved_phase == 3:
        if state.mode == "global_base_op":
            lines.append(
                f"Result: Global Operation {state.chosen_base_name} matches all examples."
            )
        elif state.mode == "constant_xor_mask":
            lines.append(
                f"Result: Constant XOR mask {_int_to_bits(state.chosen_mask)} detected."
            )
        else:
            lines.append(
                "Result: Found operation "
                f"{state.chosen_base_name} with constant mask {_int_to_bits(state.chosen_mask)}."
            )
        _append_debug(lines, debug, f"phase3_candidate_count={phase_counts[2]}")
        _append_debug(
            lines, debug, f"phase3_survivors={_debug_preview(state.survivors)}"
        )
    else:
        lines.append("Result: No exact or affine ternary-op match found.")
        _append_debug(lines, debug, f"phase3_candidate_count={phase_counts[2]}")
    lines.append("")

    lines.append(PHASE_HEADERS[3])
    if state.solved_phase in {1, 2, 3}:
        lines.append("Skipped: exact earlier-phase rule already found.")
    elif state.solved_phase == 4:
        if state.mode == "global_base_op":
            lines.append(
                f"Result: Global Operation {state.chosen_base_name} matches all examples."
            )
        elif state.mode == "constant_xor_mask":
            lines.append(
                f"Result: Constant XOR mask {_int_to_bits(state.chosen_mask)} detected."
            )
        else:
            lines.append(
                "Result: Found operation "
                f"{state.chosen_base_name} with constant mask {_int_to_bits(state.chosen_mask)}."
            )
        _append_debug(
            lines,
            debug,
            f"phase4_candidate_count={phase_counts[3]}",
        )
        _append_debug(
            lines,
            debug,
            f"phase4_survivors={_debug_preview(state.survivors)}",
        )
    else:
        lines.append("Result: No exact or affine hybrid-ternary-op match found.")
        _append_debug(lines, debug, f"phase4_candidate_count={phase_counts[3]}")

    lines.append("")
    lines.append(PHASE_HEADERS[4])
    if state.solved_phase in {1, 2, 3, 4}:
        lines.append("Skipped: exact earlier-phase rule already found.")
    elif state.solved_phase == 5:
        lines.append(f"Result: Found residual template {state.chosen_template_name}.")
        lines.append(
            f"Rule: OUT = {_expr_for_input(state.chosen_base_name)} XOR {state.chosen_template_name}"
        )
        _append_debug(
            lines, debug, f"phase5_survivors={_debug_preview(state.survivors)}"
        )
    else:
        lines.append("Result: No exact residual template match found.")

    lines.append("")
    lines.append(PHASE_HEADERS[5])
    if state.mode == "constant_xor_mask":
        lines.append(f"Rule: OUT = IN XOR {_int_to_bits(state.chosen_mask)}.")
    elif state.mode == "global_base_op":
        lines.append(f"Rule: OUT = {_expr_for_input(state.chosen_base_name)}.")
    elif state.mode == "base_plus_mask":
        lines.append(
            "Rule: OUT = "
            f"{_expr_for_input(state.chosen_base_name)} XOR {_int_to_bits(state.chosen_mask)}."
        )
    elif state.mode == "conditional_residual":
        lines.append(
            f"Rule: OUT = {_expr_for_input(state.chosen_base_name)} XOR {state.chosen_template_name}."
        )
    else:
        lines.append("Rule: unresolved by procedural phases.")
    _append_debug(lines, debug, f"chosen_formula={state.chosen_formula}")
    _append_debug(lines, debug, f"mode={state.mode}")

    lines.append("")
    lines.append(PHASE_HEADERS[6])
    if state.mode == "constant_xor_mask":
        lines.append(f"TARGET: {state.target_bits}")
        lines.append(f"MASK: {_int_to_bits(state.chosen_mask)}")
        lines.append(
            f"OUT: {_int_to_bits((_bits_to_int(state.target_bits) ^ state.chosen_mask) & MASK8)}"
        )
        lines.append(f"\\boxed{{{state.prediction}}}")
    elif state.mode == "global_base_op":
        lines.append(f"TARGET: {state.target_bits}")
        lines.append(
            "BASE = "
            f"{_expr_for_target(state.chosen_base_name)}: {_int_to_bits(state.chosen_base_target)}"
        )
        lines.append(f"OUT: {state.prediction}")
        lines.append(f"\\boxed{{{state.prediction}}}")
    elif state.mode == "base_plus_mask":
        lines.append(f"TARGET: {state.target_bits}")
        lines.append(
            "BASE = "
            f"{_expr_for_target(state.chosen_base_name)}: {_int_to_bits(state.chosen_base_target)}"
        )
        lines.append(f"MASK: {_int_to_bits(state.chosen_mask)}")
        lines.append(
            f"OUT: {_int_to_bits((state.chosen_base_target ^ state.chosen_mask) & MASK8)}"
        )
        lines.append(f"\\boxed{{{state.prediction}}}")
    elif state.mode == "conditional_residual":
        lines.append(f"TARGET: {state.target_bits}")
        lines.append(
            "BASE = "
            f"{_expr_for_target(state.chosen_base_name)}: {_int_to_bits(state.chosen_base_target)}"
        )
        lines.append(
            f"RESIDUAL = {state.chosen_template_name}: {_int_to_bits(state.chosen_template_target)}"
        )
        lines.append(
            f"OUT: {_int_to_bits((state.chosen_base_target ^ state.chosen_template_target) & MASK8)}"
        )
        lines.append(f"\\boxed{{{state.prediction}}}")
    else:
        lines.append("No exact rule discovered.")

    return "\n".join(lines)


def solve_bit_manipulation_procedural_next_v4_batch(
    problems: list[Problem],
    *,
    debug: bool = False,
) -> list[ProceduralResult]:
    if not problems:
        return []

    buckets, states = _build_buckets(problems)
    p1 = _phase1_meta()
    p2 = _phase2_meta()
    p3 = _phase3_meta()

    for bucket in buckets:
        y = bucket.outputs
        x = bucket.inputs
        t = bucket.targets

        # Phase 1
        phase1_outputs = p1.lut[:, x]
        phase1_targets = p1.lut[:, t]
        is_constant, masks = _constant_residual(phase1_outputs, y)
        (
            has_exact,
            exact_idx,
            exact_target,
            has_affine,
            affine_idx,
            _,
        ) = _select_best(
            is_constant=is_constant,
            masks=masks,
            targets=phase1_targets,
            complexities=p1.complexities,
            name_ranks=p1.name_ranks,
            expr_ranks=p1.expr_ranks,
        )

        active = np.arange(len(bucket.problem_indices), dtype=np.int32)
        active = _apply_phase_winners(
            states=states,
            bucket_problem_indices=bucket.problem_indices,
            active_local_indices=active,
            phase=1,
            names=p1.names,
            exprs=p1.exprs,
            masks=masks[:, active],
            targets=phase1_targets[:, active],
            has_exact=has_exact[active],
            exact_idx=exact_idx[active],
            exact_target=exact_target[active],
            has_affine=has_affine[active],
            affine_idx=affine_idx[active],
        )

        if active.size == 0:
            continue

        # Phase 2
        phase1_active_outputs = phase1_outputs[:, active, :]
        phase1_active_targets = phase1_targets[:, active]
        phase2_outputs, phase2_targets = _evaluate_phase2(
            phase1_outputs=phase1_active_outputs,
            phase1_targets=phase1_active_targets,
            meta=p2,
        )
        is_constant2, masks2 = _constant_residual(phase2_outputs, y[active])
        (
            has_exact2,
            exact_idx2,
            exact_target2,
            has_affine2,
            affine_idx2,
            _,
        ) = _select_best(
            is_constant=is_constant2,
            masks=masks2,
            targets=phase2_targets,
            complexities=p2.complexities,
            name_ranks=p2.name_ranks,
            expr_ranks=p2.expr_ranks,
        )

        active_after_phase2 = _apply_phase_winners(
            states=states,
            bucket_problem_indices=bucket.problem_indices,
            active_local_indices=active,
            phase=2,
            names=p2.names,
            exprs=p2.exprs,
            masks=masks2,
            targets=phase2_targets,
            has_exact=has_exact2,
            exact_idx=exact_idx2,
            exact_target=exact_target2,
            has_affine=has_affine2,
            affine_idx=affine_idx2,
        )

        if active_after_phase2.size == 0:
            continue

        # Phase 3
        phase1_phase3_outputs = phase1_outputs[:, active_after_phase2, :]
        phase1_phase3_targets = phase1_targets[:, active_after_phase2]
        sorted_outputs = phase1_phase3_outputs[p3.operand_order]
        sorted_targets = phase1_phase3_targets[p3.operand_order]

        n_active = len(active_after_phase2)
        best_exact_score = np.full(n_active, _INF_SCORE, dtype=np.int64)
        best_exact_idx = np.full(n_active, -1, dtype=np.int32)
        best_exact_target = np.zeros(n_active, dtype=np.uint8)

        best_affine_score = np.full(n_active, _INF_SCORE, dtype=np.int64)
        best_affine_idx = np.full(n_active, -1, dtype=np.int32)
        best_affine_mask = np.zeros(n_active, dtype=np.uint8)
        best_affine_target = np.zeros(n_active, dtype=np.uint8)

        chunk = 512
        for start in range(0, len(p3.names), chunk):
            end = min(start + chunk, len(p3.names))
            out_chunk, target_chunk = _evaluate_phase3_chunk(
                phase1_sorted_outputs=sorted_outputs,
                phase1_sorted_targets=sorted_targets,
                op_codes=p3.op_codes[start:end],
                a_idx=p3.a_idx[start:end],
                b_idx=p3.b_idx[start:end],
                c_idx=p3.c_idx[start:end],
            )

            is_constant3, masks3 = _constant_residual(out_chunk, y[active_after_phase2])

            exact_scores = np.where(
                is_constant3 & (masks3 == 0),
                _phase_scores_exact(
                    p3.complexities[start:end],
                    p3.name_ranks[start:end],
                )[:, None],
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

            affine_scores = np.where(
                is_constant3 & (masks3 != 0),
                _phase_scores_affine(
                    p3.complexities[start:end],
                    p3.expr_ranks[start:end],
                    masks3,
                ),
                _INF_SCORE,
            )
            chunk_affine_score = affine_scores.min(axis=0)
            chunk_affine_idx_local = affine_scores.argmin(axis=0)
            better_affine = chunk_affine_score < best_affine_score
            if np.any(better_affine):
                cols = np.where(better_affine)[0]
                best_affine_score[cols] = chunk_affine_score[cols]
                best_affine_idx[cols] = start + chunk_affine_idx_local[cols]
                best_affine_mask[cols] = masks3[chunk_affine_idx_local[cols], cols]
                best_affine_target[cols] = target_chunk[
                    chunk_affine_idx_local[cols], cols
                ]

        unresolved_local: list[int] = []
        for local_col, bucket_local_idx in enumerate(active_after_phase2.tolist()):
            global_problem_idx = bucket.problem_indices[bucket_local_idx]
            state = states[global_problem_idx]
            if best_exact_idx[local_col] >= 0:
                cand_idx = int(best_exact_idx[local_col])
                state.solved_phase = 3
                state.mode = "global_base_op"
                state.chosen_base_name = p3.names[cand_idx]
                state.chosen_base_target = int(best_exact_target[local_col])
                state.prediction = _int_to_bits(state.chosen_base_target)
                state.chosen_formula = p3.names[cand_idx]
                state.survivors = (state.chosen_formula,)
                continue

            if best_affine_idx[local_col] >= 0:
                cand_idx = int(best_affine_idx[local_col])
                mask = int(best_affine_mask[local_col])
                target_out = int(best_affine_target[local_col])
                base_name = p3.names[cand_idx]
                state.solved_phase = 3
                state.chosen_base_name = base_name
                state.chosen_base_target = target_out
                state.chosen_mask = mask
                state.prediction = _int_to_bits(target_out ^ mask)
                if base_name == "IN":
                    state.mode = "constant_xor_mask"
                    state.chosen_formula = f"XOR_MASK({_int_to_bits(mask)})"
                else:
                    state.mode = "base_plus_mask"
                    state.chosen_formula = (
                        f"{p3.exprs[cand_idx]} XOR {_int_to_bits(mask)}"
                    )
                state.survivors = (state.chosen_formula,)
                continue

            unresolved_local.append(bucket_local_idx)

        unresolved_arr = np.array(unresolved_local, dtype=np.int32)
        if unresolved_arr.size == 0:
            continue

        unresolved_after_hybrid = _solve_phase4_hybrid_for_bucket(
            states=states,
            bucket=bucket,
            unresolved_local_indices=unresolved_arr,
            phase1_outputs=phase1_outputs,
            phase1_targets=phase1_targets,
            phase2_outputs=phase2_outputs,
            phase2_targets=phase2_targets,
            phase2_problem_indices=active,
        )
        if unresolved_after_hybrid.size == 0:
            continue

        _solve_phase4_for_bucket(
            states=states,
            bucket=bucket,
            unresolved_local_indices=unresolved_after_hybrid,
            phase1_outputs=phase1_outputs,
            phase1_targets=phase1_targets,
            phase2_outputs=phase2_outputs,
            phase2_targets=phase2_targets,
            phase2_problem_indices=active,
        )

    results: list[ProceduralResult] = []
    maj_pairs, choice_pairs = (
        _phase4_hybrid_maj_pairs()[0],
        _phase4_hybrid_choice_pairs()[0],
    )
    phase4_count = len(p2.names) * (len(maj_pairs) + len(choice_pairs))
    phase_counts = (len(p1.names), len(p2.names), len(p3.names), phase4_count)
    for state in states:
        if state.mode == "invalid":
            results.append(ProceduralResult(trace=None, prediction="", mode="invalid"))
            continue

        trace = _build_trace(state, debug=debug, phase_counts=phase_counts)
        global_weak_bits = tuple(range(N_BITS)) if state.mode == "unsolved" else ()
        results.append(
            ProceduralResult(
                trace=trace,
                prediction=state.prediction,
                mode=state.mode,
                local_weak_bits=(),
                global_weak_bits=global_weak_bits,
                survivors=state.survivors,
                chosen_formula=state.chosen_formula,
            )
        )

    return results


def solve_bit_manipulation_procedural_next_v4(
    problem: Problem,
    *,
    debug: bool = False,
) -> ProceduralResult:
    return solve_bit_manipulation_procedural_next_v4_batch([problem], debug=debug)[0]


def reasoning_bit_manipulation_procedural_next_v4(problem: Problem) -> Optional[str]:
    return solve_bit_manipulation_procedural_next_v4(problem).trace
