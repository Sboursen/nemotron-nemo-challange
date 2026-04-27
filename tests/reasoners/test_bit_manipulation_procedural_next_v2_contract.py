from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from reasoners.bit_manipulation_procedural import (
    solve_bit_manipulation_procedural_next_v2,
)
from reasoners.bit_manipulation_procedural.solver_next_v2 import (
    _phase1_base_ops_int,
    _phase2_binary_ops,
    _unary_seed_ops_int,
)
from reasoners.store_types import Example, Problem


def _bits_xor(a: str, b: str) -> str:
    return "".join("1" if x != y else "0" for x, y in zip(a, b))


def _shl(bits: str, k: int) -> str:
    return bits[k:] + ("0" * k)


def _bit_not(bits: str) -> str:
    return "".join("1" if bit == "0" else "0" for bit in bits)


def _rotl(bits: str, k: int) -> str:
    return bits[k:] + bits[:k]


def _rev(bits: str) -> str:
    return bits[::-1]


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


def test_next_solver_constant_mask() -> None:
    mask = "00110101"
    problem = _build_problem(
        problem_id="procedural-next-constant-mask",
        rule=lambda bits: _bits_xor(bits, mask),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = solve_bit_manipulation_procedural_next_v2(problem)

    assert result.prediction == problem.answer
    assert result.mode == "constant_xor_mask"
    assert result.trace is not None
    assert result.trace.strip().endswith(rf"\boxed{{{problem.answer}}}")


def test_next_solver_global_base() -> None:
    problem = _build_problem(
        problem_id="procedural-next-global-base",
        rule=_rev,
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = solve_bit_manipulation_procedural_next_v2(problem)

    assert result.prediction == problem.answer
    assert result.mode == "global_base_op"
    assert result.chosen_formula == "REV"


def test_next_solver_global_base_rotl7() -> None:
    problem = _build_problem(
        problem_id="procedural-next-global-base-rotl7",
        rule=lambda bits: _rotl(bits, 7),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = solve_bit_manipulation_procedural_next_v2(problem)

    assert result.prediction == problem.answer
    assert result.mode == "global_base_op"
    assert result.chosen_formula == "ROTL7"


def test_next_solver_global_base_rotl4_for_nibble_rule() -> None:
    problem = _build_problem(
        problem_id="procedural-next-global-base-rotl4",
        rule=lambda bits: _rotl(bits, 4),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = solve_bit_manipulation_procedural_next_v2(problem)

    assert result.prediction == problem.answer
    assert result.mode == "global_base_op"
    assert result.chosen_formula == "ROTL4"


def test_next_solver_has_expanded_public_headers() -> None:
    mask = "00110101"
    problem = _build_problem(
        problem_id="procedural-next-header-contract",
        rule=lambda bits: _bits_xor(bits, mask),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = solve_bit_manipulation_procedural_next_v2(problem)

    assert result.trace is not None
    expected_headers = (
        "[PHASE 1: BASE OPS SEARCH]",
        "[PHASE 2: BINARY OPS SEARCH]",
        "[PHASE 3: TERNARY OPS SEARCH]",
        "[PHASE 4: CONDITIONAL RESIDUAL ANALYSIS]",
        "[PHASE 5: RULE SYNTHESIS]",
        "[PHASE 6: TARGET EXECUTION]",
    )
    last_index = -1
    for header in expected_headers:
        idx = result.trace.find(header)
        assert idx > last_index
        last_index = idx


def test_next_solver_phase2_binary_ops_are_nonredundant() -> None:
    ops = _phase2_binary_ops()
    op_names = {name.split("(", 1)[0] for name, _, _ in ops}

    assert op_names == {"XOR", "AND", "OR"}
    for name, _, _ in ops:
        left, right = name[name.find("(") + 1 : name.rfind(")")].split(",")
        assert left != right


def test_next_solver_has_no_zero_shift_or_rotate_ops() -> None:
    unary_names = [name for name, _, _ in _unary_seed_ops_int()]
    phase1_names = [name for name, _, _ in _phase1_base_ops_int()]

    for name in unary_names + phase1_names:
        assert "SHL0" not in name
        assert "SHR0" not in name
        assert "ROTL0" not in name


def test_next_solver_base_plus_mask() -> None:
    mask = "00001111"
    problem = _build_problem(
        problem_id="procedural-next-base-plus-mask",
        rule=lambda bits: _bits_xor(_rotl(bits, 1), mask),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = solve_bit_manipulation_procedural_next_v2(problem)

    assert result.prediction == problem.answer
    assert result.mode == "base_plus_mask"
    assert result.chosen_formula is not None
    assert "ROTL1" in result.chosen_formula
    assert mask in result.chosen_formula


def test_next_solver_conditional_pairwise() -> None:
    problem = _build_problem(
        problem_id="procedural-next-conditional-pairwise",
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

    result = solve_bit_manipulation_procedural_next_v2(problem)

    assert result.prediction == problem.answer
    assert result.mode in {"global_base_op", "conditional_residual"}
    assert result.chosen_formula is not None
    assert "SHL2" in result.chosen_formula
    assert "SHL6" in result.chosen_formula


def test_next_solver_has_no_bit_slicing_fallback() -> None:
    problem = _build_problem(
        problem_id="procedural-next-no-bitslice",
        rule=_interleave_even_then_odd,
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101", "11010010"),
    )

    result = solve_bit_manipulation_procedural_next_v2(problem)

    assert result.mode == "unsolved"
    assert result.prediction == ""
    assert result.trace is not None
    assert "bit-slicing" not in result.trace.lower()
