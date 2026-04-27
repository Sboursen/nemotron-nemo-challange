from __future__ import annotations

from pathlib import Path
import re
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from reasoners.bit_manipulation_procedural import ProceduralResult
from reasoners.bit_manipulation_procedural import solve_bit_manipulation_procedural
from reasoners.store_types import Example, Problem

PHASE_HEADERS = (
    "[PHASE 1: GLOBAL BASE / AFFINE SEARCH]",
    "[PHASE 2: CONDITIONAL RESIDUAL ANALYSIS]",
    "[PHASE 3: RULE SYNTHESIS]",
    "[PHASE 4: TARGET EXECUTION]",
)


def _bits_xor(a: str, b: str) -> str:
    return "".join("1" if x != y else "0" for x, y in zip(a, b))


def _bits_and(a: str, b: str) -> str:
    return "".join("1" if x == "1" and y == "1" else "0" for x, y in zip(a, b))


def _bits_or(a: str, b: str) -> str:
    return "".join("1" if x == "1" or y == "1" else "0" for x, y in zip(a, b))


def _shl(bits: str, k: int) -> str:
    return bits[k:] + ("0" * k)


def _bit_not(bits: str) -> str:
    return "".join("1" if bit == "0" else "0" for bit in bits)


def _rotl(bits: str, k: int) -> str:
    return bits[k:] + bits[:k]


def _rev(bits: str) -> str:
    return bits[::-1]


def _shr(bits: str, k: int) -> str:
    return ("0" * k) + bits[:-k]


def _majority(a: str, b: str, c: str) -> str:
    return _bits_or(_bits_or(_bits_and(a, b), _bits_and(a, c)), _bits_and(b, c))


def _choice(selector: str, if_true: str, if_false: str) -> str:
    return _bits_or(
        _bits_and(selector, if_true),
        _bits_and(_bit_not(selector), if_false),
    )


def _interleave_even_then_odd(bits: str) -> str:
    return "".join(bits[i] for i in (0, 2, 4, 6, 1, 3, 5, 7))


def _build_problem(
    problem_id: str,
    rule,
    question: str,
    inputs: tuple[str, ...],
) -> Problem:
    examples = [Example(inp, rule(inp)) for inp in inputs]
    return Problem(
        id=problem_id,
        category="bit_manipulation",
        examples=examples,
        question=question,
        answer=rule(question),
    )


def _solve_or_xfail(
    problem: Problem, *, allow_bit_slicing: bool = False
) -> ProceduralResult:
    try:
        return solve_bit_manipulation_procedural(
            problem, allow_bit_slicing=allow_bit_slicing
        )
    except NotImplementedError as exc:
        pytest.xfail(str(exc))


def _assert_phase_headers_in_order(trace: str) -> None:
    offsets = [trace.index(header) for header in PHASE_HEADERS]
    assert offsets == sorted(offsets)


def _assert_trace_contract(trace: str, answer: str) -> None:
    _assert_phase_headers_in_order(trace)
    assert "0x" not in trace.lower()
    lines = [line for line in trace.splitlines() if line.strip()]
    assert lines[-1] == rf"\boxed{{{answer}}}"

    phase3 = trace.split(PHASE_HEADERS[2], 1)[1].split(PHASE_HEADERS[3], 1)[0]
    synthesis_lines = [line for line in phase3.splitlines() if line.strip()]
    assert 1 <= len(synthesis_lines) <= 2


def test_public_result_shape_is_stable() -> None:
    result = ProceduralResult(
        trace="trace",
        prediction="00000000",
        mode="constant_xor_mask",
        local_weak_bits=(1, 3),
        global_weak_bits=(2,),
        survivors=("XOR_MASK(00000000)",),
        chosen_formula="XOR_MASK(00000000)",
    )

    assert result.prediction == "00000000"
    assert result.mode == "constant_xor_mask"
    assert result.local_weak_bits == (1, 3)
    assert result.global_weak_bits == (2,)
    assert result.survivors == ("XOR_MASK(00000000)",)
    assert result.chosen_formula == "XOR_MASK(00000000)"


def test_constant_xor_mask_contract() -> None:
    mask = "00110101"
    problem = _build_problem(
        problem_id="procedural-constant-mask",
        rule=lambda bits: _bits_xor(bits, mask),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = _solve_or_xfail(problem)

    assert result.prediction == problem.answer
    assert result.mode == "constant_xor_mask"
    assert result.chosen_formula == f"XOR_MASK({mask})"
    assert result.survivors
    assert result.trace is not None
    _assert_trace_contract(result.trace, problem.answer)


def test_global_base_operation_contract() -> None:
    problem = _build_problem(
        problem_id="procedural-global-op",
        rule=lambda bits: _rev(bits),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = _solve_or_xfail(problem)

    assert result.prediction == problem.answer
    assert result.mode == "global_base_op"
    assert result.chosen_formula == "REV"
    assert result.trace is not None
    _assert_trace_contract(result.trace, problem.answer)


def test_base_plus_mask_contract() -> None:
    mask = "00001111"
    problem = _build_problem(
        problem_id="procedural-base-plus-mask",
        rule=lambda bits: _bits_xor(_rotl(bits, 1), mask),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = _solve_or_xfail(problem)

    assert result.prediction == problem.answer
    assert result.mode == "base_plus_mask"
    assert result.chosen_formula is not None
    assert "ROTL1" in result.chosen_formula
    assert mask in result.chosen_formula
    assert result.trace is not None
    _assert_trace_contract(result.trace, problem.answer)


def test_conditional_residual_template_contract() -> None:
    problem = _build_problem(
        problem_id="procedural-conditional-residual-template",
        rule=lambda bits: _bits_xor(_shl(bits, 2), _bit_not(_shl(bits, 6))),
        question="01000110",
        inputs=(
            "00101100",
            "10001111",
            "11101011",
            "01101101",
            "11111101",
            "11111001",
            "11011000",
        ),
    )

    result = _solve_or_xfail(problem)

    assert result.prediction == problem.answer
    assert result.mode in {"conditional_residual", "base_plus_mask", "global_base_op"}
    assert result.chosen_formula is not None
    assert "SHL2" in result.chosen_formula
    assert "SHL6" in result.chosen_formula
    assert (
        "NOT(" in result.chosen_formula
        or "11111111" in result.chosen_formula
        or "XNOR(" in result.chosen_formula
    )
    assert result.trace is not None
    _assert_trace_contract(result.trace, problem.answer)


def test_bit_slicing_fallback_contract() -> None:
    problem = _build_problem(
        problem_id="procedural-bit-slicing",
        rule=_interleave_even_then_odd,
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101", "11010010"),
    )

    result = _solve_or_xfail(problem, allow_bit_slicing=True)

    assert result.prediction == problem.answer
    assert result.mode == "bit_slicing"
    assert result.global_weak_bits
    assert result.local_weak_bits
    assert result.trace is not None
    assert "OUT_b" in result.trace or "Bit Map" in result.trace
    _assert_trace_contract(result.trace, problem.answer)


def test_trace_never_ends_with_extra_text() -> None:
    problem = _build_problem(
        problem_id="procedural-final-box",
        rule=lambda bits: _shl(bits, 2),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = _solve_or_xfail(problem)

    assert result.trace is not None
    assert re.fullmatch(r"\\boxed\{[01]{8}\}", result.trace.strip().splitlines()[-1])


def test_debug_flag_emits_candidate_details() -> None:
    mask = "00110101"
    problem = _build_problem(
        problem_id="procedural-debug-lines",
        rule=lambda bits: _bits_xor(bits, mask),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = solve_bit_manipulation_procedural(problem, debug=True)

    assert result.trace is not None
    assert "DEBUG:" in result.trace
    assert "phase1_survivors" in result.trace
    assert result.trace.strip().splitlines()[-1] == rf"\boxed{{{problem.answer}}}"


def test_bit_slicing_can_be_disabled() -> None:
    problem = _build_problem(
        problem_id="procedural-bit-slicing-disabled",
        rule=_interleave_even_then_odd,
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101", "11010010"),
    )

    result = solve_bit_manipulation_procedural(problem, allow_bit_slicing=False)

    assert result.mode == "unsolved"
    assert result.prediction == ""
    assert result.trace is not None
    assert "Fallback: bit-slicing disabled." in result.trace


def test_conditional_residual_majority_template_contract() -> None:
    problem = _build_problem(
        problem_id="procedural-conditional-majority-template",
        rule=lambda bits: _bits_xor(
            _shl(bits, 1),
            _majority(bits, _shr(bits, 1), _rev(bits)),
        ),
        question="01000110",
        inputs=(
            "00101100",
            "10001111",
            "11101011",
            "01101101",
            "11111101",
            "11111001",
            "11011000",
            "01010101",
        ),
    )

    result = _solve_or_xfail(problem)

    assert result.prediction == problem.answer
    assert result.mode == "conditional_residual"
    assert result.chosen_formula is not None
    assert "MAJ(" in result.chosen_formula
    assert result.trace is not None
    _assert_trace_contract(result.trace, problem.answer)


def test_conditional_residual_choice_template_contract() -> None:
    problem = _build_problem(
        problem_id="procedural-conditional-choice-template",
        rule=lambda bits: _bits_xor(
            _rotl(bits, 2),
            _choice(bits, _shl(bits, 1), _shr(bits, 2)),
        ),
        question="01000110",
        inputs=(
            "00101100",
            "10001111",
            "11101011",
            "01101101",
            "11111101",
            "11111001",
            "11011000",
            "01010101",
        ),
    )

    result = _solve_or_xfail(problem)

    assert result.prediction == problem.answer
    assert result.mode == "conditional_residual"
    assert result.chosen_formula is not None
    assert "CHOICE(" in result.chosen_formula
    assert result.trace is not None
    _assert_trace_contract(result.trace, problem.answer)
