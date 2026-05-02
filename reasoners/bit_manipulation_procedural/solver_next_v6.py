"""NumPy-batched next-track procedural solver v6 for 8-bit tasks.

v6 keeps v5's batched phases 1-3 and inserts a new nested-binary phase before
conditional residual analysis:

- Phase 4 composes deduped Phase-1/Phase-2 outputs with XOR/AND/OR.
- Phase 5 runs residual search over deduped candidates from phases 1-4.
"""

from __future__ import annotations

from dataclasses import dataclass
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
)
from reasoners.bit_manipulation_procedural.solver_next_v5 import (
    _INF_SCORE,
    _State,
    _apply_phase_winners,
    _build_buckets,
    _constant_residual,
    _evaluate_phase2,
    _evaluate_phase3_chunk,
    _phase1_meta,
    _phase2_meta,
    _phase3_meta,
    _select_best,
)
from reasoners.store_types import Problem

PHASE_HEADERS = (
    "[PHASE 1: BASE OPS SEARCH]",
    "[PHASE 2: BINARY OPS SEARCH]",
    "[PHASE 3: TERNARY OPS SEARCH]",
    "[PHASE 4: NESTED BINARY OPS SEARCH]",
    "[PHASE 5: CONDITIONAL RESIDUAL ANALYSIS]",
    "[PHASE 6: RULE SYNTHESIS]",
    "[PHASE 7: TARGET EXECUTION]",
)

_PHASE4_OPS: tuple[tuple[str, int], ...] = (("XOR", 2), ("AND", 3), ("OR", 3))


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


def _candidate_rank_tuple(candidate: _Candidate) -> tuple[int, int, int, str]:
    return (
        candidate.phase,
        candidate.operator_index,
        candidate.complexity,
        candidate.label,
    )


def _winner_score_tuple(candidate: _Candidate) -> tuple[int, str]:
    return (candidate.complexity, candidate.expr)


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


def _consider_phase4_winner(
    *,
    candidate: _Candidate,
    mask: int,
    best_exact: tuple[tuple[int, str], _Candidate] | None,
    best_affine: tuple[tuple[int, str, int], _Candidate, int] | None,
) -> tuple[
    tuple[tuple[int, str], _Candidate] | None,
    tuple[tuple[int, str, int], _Candidate, int] | None,
]:
    if mask == 0:
        score = _winner_score_tuple(candidate)
        if best_exact is None or score < best_exact[0]:
            best_exact = (score, candidate)
        return best_exact, best_affine

    score = (candidate.complexity + 1, candidate.expr, mask)
    if best_affine is None or score < best_affine[0]:
        best_affine = (score, candidate, mask)
    return best_exact, best_affine


def _process_phase4_pair_chunk(
    *,
    expected: np.ndarray,
    left_candidates: list[_Candidate],
    right_candidates: list[_Candidate],
    pair_indices: list[int],
    phase4_by_key: dict[tuple[bytes, int], _Candidate],
    best_exact: tuple[tuple[int, str], _Candidate] | None,
    best_affine: tuple[tuple[int, str, int], _Candidate, int] | None,
) -> tuple[
    tuple[tuple[int, str], _Candidate] | None,
    tuple[tuple[int, str, int], _Candidate, int] | None,
]:
    if not left_candidates:
        return best_exact, best_affine

    left_values = np.stack([cand.values for cand in left_candidates], axis=0)
    right_values = np.stack([cand.values for cand in right_candidates], axis=0)
    left_targets = np.array(
        [cand.target_out for cand in left_candidates], dtype=np.uint8
    )
    right_targets = np.array(
        [cand.target_out for cand in right_candidates], dtype=np.uint8
    )
    left_complexities = np.array(
        [cand.complexity for cand in left_candidates],
        dtype=np.int64,
    )
    right_complexities = np.array(
        [cand.complexity for cand in right_candidates],
        dtype=np.int64,
    )

    for op_code, (op_name, op_complexity) in enumerate(_PHASE4_OPS):
        if op_code == 0:
            produced = np.bitwise_xor(left_values, right_values)
            target_out = np.bitwise_xor(left_targets, right_targets)
        elif op_code == 1:
            produced = np.bitwise_and(left_values, right_values)
            target_out = np.bitwise_and(left_targets, right_targets)
        else:
            produced = np.bitwise_or(left_values, right_values)
            target_out = np.bitwise_or(left_targets, right_targets)

        residual = np.bitwise_xor(produced, expected[None, :])
        masks = residual[:, 0]
        is_constant = np.all(residual == masks[:, None], axis=1)
        complexities = left_complexities + right_complexities + op_complexity

        for local_idx in np.where(is_constant)[0].tolist():
            left = left_candidates[local_idx]
            right = right_candidates[local_idx]
            expr = f"{op_name}({left.expr},{right.expr})"
            candidate = _make_candidate(
                label=expr,
                expr=expr,
                complexity=int(complexities[local_idx]),
                target_out=int(target_out[local_idx]),
                values=produced[local_idx],
                phase=4,
                operator_index=pair_indices[local_idx] * len(_PHASE4_OPS) + op_code,
            )
            _upsert_best_candidate(phase4_by_key, candidate)
            best_exact, best_affine = _consider_phase4_winner(
                candidate=candidate,
                mask=int(masks[local_idx]),
                best_exact=best_exact,
                best_affine=best_affine,
            )

    return best_exact, best_affine


def _search_phase4_for_problem(
    *,
    expected: np.ndarray,
    p1_candidates: list[_Candidate],
    p2_candidates: list[_Candidate],
    pair_chunk_size: int = 256,
) -> tuple[
    _Candidate | None,
    tuple[_Candidate, int] | None,
    list[_Candidate],
    int,
]:
    best_exact: tuple[tuple[int, str], _Candidate] | None = None
    best_affine: tuple[tuple[int, str, int], _Candidate, int] | None = None
    phase4_by_key: dict[tuple[bytes, int], _Candidate] = {}

    left_chunk: list[_Candidate] = []
    right_chunk: list[_Candidate] = []
    pair_index_chunk: list[int] = []
    pair_index = 0

    def flush() -> None:
        nonlocal best_exact, best_affine
        best_exact, best_affine = _process_phase4_pair_chunk(
            expected=expected,
            left_candidates=left_chunk,
            right_candidates=right_chunk,
            pair_indices=pair_index_chunk,
            phase4_by_key=phase4_by_key,
            best_exact=best_exact,
            best_affine=best_affine,
        )
        left_chunk.clear()
        right_chunk.clear()
        pair_index_chunk.clear()

    for left in p1_candidates:
        for right in p2_candidates:
            left_chunk.append(left)
            right_chunk.append(right)
            pair_index_chunk.append(pair_index)
            pair_index += 1
            if len(left_chunk) >= pair_chunk_size:
                flush()

    for left_idx, left in enumerate(p2_candidates):
        for right in p2_candidates[left_idx + 1 :]:
            left_chunk.append(left)
            right_chunk.append(right)
            pair_index_chunk.append(pair_index)
            pair_index += 1
            if len(left_chunk) >= pair_chunk_size:
                flush()

    if left_chunk:
        flush()

    phase4_candidates = sorted(phase4_by_key.values(), key=_candidate_rank_tuple)
    exact_winner = best_exact[1] if best_exact is not None else None
    affine_winner = (
        (best_affine[1], best_affine[2]) if best_affine is not None else None
    )
    return exact_winner, affine_winner, phase4_candidates, pair_index * len(_PHASE4_OPS)


def _collect_phase4_candidates_for_problem(
    *,
    p1_candidates: list[_Candidate],
    p2_candidates: list[_Candidate],
    pair_chunk_size: int = 256,
) -> list[_Candidate]:
    phase4_by_key: dict[tuple[bytes, int], _Candidate] = {}
    left_chunk: list[_Candidate] = []
    right_chunk: list[_Candidate] = []
    pair_index_chunk: list[int] = []
    pair_index = 0

    def flush() -> None:
        if not left_chunk:
            return

        left_values = np.stack([cand.values for cand in left_chunk], axis=0)
        right_values = np.stack([cand.values for cand in right_chunk], axis=0)
        left_targets = np.array(
            [cand.target_out for cand in left_chunk], dtype=np.uint8
        )
        right_targets = np.array(
            [cand.target_out for cand in right_chunk],
            dtype=np.uint8,
        )
        left_complexities = np.array(
            [cand.complexity for cand in left_chunk],
            dtype=np.int64,
        )
        right_complexities = np.array(
            [cand.complexity for cand in right_chunk],
            dtype=np.int64,
        )

        for op_code, (op_name, op_complexity) in enumerate(_PHASE4_OPS):
            if op_code == 0:
                produced = np.bitwise_xor(left_values, right_values)
                target_out = np.bitwise_xor(left_targets, right_targets)
            elif op_code == 1:
                produced = np.bitwise_and(left_values, right_values)
                target_out = np.bitwise_and(left_targets, right_targets)
            else:
                produced = np.bitwise_or(left_values, right_values)
                target_out = np.bitwise_or(left_targets, right_targets)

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
                    phase=4,
                    operator_index=pair_index_chunk[local_idx] * len(_PHASE4_OPS)
                    + op_code,
                )
                _upsert_best_candidate(phase4_by_key, candidate)

        left_chunk.clear()
        right_chunk.clear()
        pair_index_chunk.clear()

    for left in p1_candidates:
        for right in p2_candidates:
            left_chunk.append(left)
            right_chunk.append(right)
            pair_index_chunk.append(pair_index)
            pair_index += 1
            if len(left_chunk) >= pair_chunk_size:
                flush()

    for left_idx, left in enumerate(p2_candidates):
        for right in p2_candidates[left_idx + 1 :]:
            left_chunk.append(left)
            right_chunk.append(right)
            pair_index_chunk.append(pair_index)
            pair_index += 1
            if len(left_chunk) >= pair_chunk_size:
                flush()

    flush()
    return sorted(phase4_by_key.values(), key=_candidate_rank_tuple)


def _collect_phase3_candidates_for_problem(
    *,
    bucket_local_idx: int,
    phase1_outputs: np.ndarray,
    phase1_targets: np.ndarray,
    chunk_size: int = 512,
) -> list[_Candidate]:
    p3 = _phase3_meta()
    phase3_by_key: dict[tuple[bytes, int], _Candidate] = {}

    p1_outputs = phase1_outputs[:, bucket_local_idx : bucket_local_idx + 1, :]
    p1_targets = phase1_targets[:, bucket_local_idx : bucket_local_idx + 1]
    sorted_outputs = p1_outputs[p3.operand_order]
    sorted_targets = p1_targets[p3.operand_order]

    for start in range(0, len(p3.names), chunk_size):
        end = min(start + chunk_size, len(p3.names))
        out_chunk, target_chunk = _evaluate_phase3_chunk(
            phase1_sorted_outputs=sorted_outputs,
            phase1_sorted_targets=sorted_targets,
            op_codes=p3.op_codes[start:end],
            a_idx=p3.a_idx[start:end],
            b_idx=p3.b_idx[start:end],
            c_idx=p3.c_idx[start:end],
        )

        local_out = out_chunk[:, 0, :]
        local_target = target_chunk[:, 0]
        for local_idx in range(local_out.shape[0]):
            cand_idx = start + local_idx
            candidate = _make_candidate(
                label=p3.names[cand_idx],
                expr=p3.exprs[cand_idx],
                complexity=int(p3.complexities[cand_idx]),
                target_out=int(local_target[local_idx]),
                values=local_out[local_idx],
                phase=3,
                operator_index=cand_idx,
            )
            _upsert_best_candidate(phase3_by_key, candidate)

    return sorted(phase3_by_key.values(), key=_candidate_rank_tuple)


def _solve_phase5_for_problem(
    *,
    state: _State,
    expected: np.ndarray,
    phase1_candidates: list[_Candidate],
    phase2_candidates: list[_Candidate],
    phase3_candidates: list[_Candidate],
    phase4_candidates: list[_Candidate],
) -> None:
    all_candidates = sorted(
        [
            *phase1_candidates,
            *phase2_candidates,
            *phase3_candidates,
            *phase4_candidates,
        ],
        key=_candidate_rank_tuple,
    )

    template_map: dict[bytes, list[_Candidate]] = {}
    for candidate in all_candidates:
        template_map.setdefault(candidate.signature, []).append(candidate)
    for candidates in template_map.values():
        candidates.sort(key=lambda item: (item.complexity, item.expr))

    best_score: tuple[int, str] | None = None
    best_choice: tuple[_Candidate, _Candidate] | None = None

    for base in all_candidates:
        residual_signature = (
            np.bitwise_xor(base.values, expected).astype(np.uint8).tobytes()
        )
        templates = template_map.get(residual_signature)
        if not templates:
            continue
        for template in templates:
            formula = f"{base.expr} XOR {template.expr}"
            score = (base.complexity + template.complexity + 2, formula)
            if best_score is None or score < best_score:
                best_score = score
                best_choice = (base, template)

    if best_choice is None:
        state.mode = "unsolved"
        state.chosen_formula = None
        state.survivors = ()
        return

    base, template = best_choice
    state.solved_phase = 5
    state.mode = "conditional_residual"
    state.chosen_base_name = base.label
    state.chosen_template_name = template.expr
    state.chosen_base_target = int(base.target_out)
    state.chosen_template_target = int(template.target_out)
    state.chosen_formula = f"{base.expr} XOR {template.expr}"
    state.prediction = _int_to_bits((base.target_out ^ template.target_out) & MASK8)
    state.survivors = (state.chosen_formula,)


def _build_trace(
    state: _State,
    *,
    debug: bool,
    phase_counts: tuple[int, int, int],
    phase4_candidate_count: int,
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
        else:
            lines.append(
                "Result: Found operation "
                f"{state.chosen_base_name} with constant mask {_int_to_bits(state.chosen_mask)}."
            )
        _append_debug(lines, debug, f"phase4_candidate_count={phase4_candidate_count}")
        _append_debug(
            lines, debug, f"phase4_survivors={_debug_preview(state.survivors)}"
        )
    else:
        lines.append("Result: No exact or affine nested-binary match found.")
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
            f"OUT: {_int_to_bits((int(state.target_bits, 2) ^ state.chosen_mask) & MASK8)}"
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
            f"RESIDUAL = {state.chosen_template_name.replace('IN', 'TARGET')}: {_int_to_bits(state.chosen_template_target)}"
        )
        lines.append(
            f"OUT: {_int_to_bits((state.chosen_base_target ^ state.chosen_template_target) & MASK8)}"
        )
        lines.append(f"\\boxed{{{state.prediction}}}")
    else:
        lines.append("No exact rule discovered.")

    return "\n".join(lines)


def solve_bit_manipulation_procedural_next_v6_batch(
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
    phase4_counts: dict[int, int] = {}

    for bucket in buckets:
        y = bucket.outputs
        x = bucket.inputs
        t = bucket.targets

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

        for start in range(0, len(p3.names), 512):
            end = min(start + 512, len(p3.names))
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

            affine_scores = np.where(
                is_constant3 & (masks3 != 0),
                (
                    (p3.complexities[start:end] + 1) * 1_000_000_000
                    + p3.expr_ranks[start:end] * 256
                )[:, None]
                + masks3.astype(np.int64),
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

        unresolved_after_phase3: list[int] = []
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
                state.mode = "base_plus_mask"
                state.chosen_base_name = base_name
                state.chosen_base_target = target_out
                state.chosen_mask = mask
                state.prediction = _int_to_bits(target_out ^ mask)
                state.chosen_formula = f"{p3.exprs[cand_idx]} XOR {_int_to_bits(mask)}"
                state.survivors = (state.chosen_formula,)
                continue
            unresolved_after_phase3.append(bucket_local_idx)

        if not unresolved_after_phase3:
            continue

        phase2_problem_lookup = {
            int(bucket_local_idx): pos
            for pos, bucket_local_idx in enumerate(active.tolist())
        }
        residual_inputs: list[tuple[int, list[_Candidate], list[_Candidate]]] = []

        for bucket_local_idx in unresolved_after_phase3:
            global_problem_idx = bucket.problem_indices[bucket_local_idx]
            p2_pos = phase2_problem_lookup[bucket_local_idx]
            p1_candidates, p2_candidates = _collect_phase12_candidates_for_problem(
                bucket_local_idx=bucket_local_idx,
                phase2_problem_pos=p2_pos,
                phase1_outputs=phase1_outputs,
                phase1_targets=phase1_targets,
                phase2_outputs=phase2_outputs,
                phase2_targets=phase2_targets,
            )
            exact4, affine4, _, phase4_count = _search_phase4_for_problem(
                expected=y[bucket_local_idx],
                p1_candidates=p1_candidates,
                p2_candidates=p2_candidates,
            )
            phase4_counts[global_problem_idx] = phase4_count
            state = states[global_problem_idx]
            if exact4 is not None:
                state.solved_phase = 4
                state.mode = "global_base_op"
                state.chosen_base_name = exact4.label
                state.chosen_base_target = int(exact4.target_out)
                state.prediction = _int_to_bits(exact4.target_out)
                state.chosen_formula = exact4.expr
                state.survivors = (state.chosen_formula,)
                continue
            if affine4 is not None:
                candidate, mask = affine4
                state.solved_phase = 4
                state.mode = "base_plus_mask"
                state.chosen_base_name = candidate.label
                state.chosen_base_target = int(candidate.target_out)
                state.chosen_mask = int(mask)
                state.prediction = _int_to_bits(candidate.target_out ^ mask)
                state.chosen_formula = f"{candidate.expr} XOR {_int_to_bits(mask)}"
                state.survivors = (state.chosen_formula,)
                continue

            residual_inputs.append((bucket_local_idx, p1_candidates, p2_candidates))

        for bucket_local_idx, p1_candidates, p2_candidates in residual_inputs:
            global_problem_idx = bucket.problem_indices[bucket_local_idx]
            phase3_candidates = _collect_phase3_candidates_for_problem(
                bucket_local_idx=bucket_local_idx,
                phase1_outputs=phase1_outputs,
                phase1_targets=phase1_targets,
            )
            phase4_candidates = _collect_phase4_candidates_for_problem(
                p1_candidates=p1_candidates,
                p2_candidates=p2_candidates,
            )
            _solve_phase5_for_problem(
                state=states[global_problem_idx],
                expected=y[bucket_local_idx],
                phase1_candidates=p1_candidates,
                phase2_candidates=p2_candidates,
                phase3_candidates=phase3_candidates,
                phase4_candidates=phase4_candidates,
            )

    results: list[ProceduralResult] = []
    phase_counts = (len(p1.names), len(p2.names), len(p3.names))
    for problem_idx, state in enumerate(states):
        if state.mode == "invalid":
            results.append(
                ProceduralResult(
                    trace=None,
                    prediction="",
                    mode="invalid",
                    solved_phase=0,
                )
            )
            continue

        trace = _build_trace(
            state,
            debug=debug,
            phase_counts=phase_counts,
            phase4_candidate_count=phase4_counts.get(problem_idx, 0),
        )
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
                solved_phase=state.solved_phase,
            )
        )

    return results


def solve_bit_manipulation_procedural_next_v6(
    problem: Problem,
    *,
    debug: bool = False,
) -> ProceduralResult:
    return solve_bit_manipulation_procedural_next_v6_batch([problem], debug=debug)[0]


def reasoning_bit_manipulation_procedural_next_v6(problem: Problem) -> Optional[str]:
    return solve_bit_manipulation_procedural_next_v6(problem).trace
