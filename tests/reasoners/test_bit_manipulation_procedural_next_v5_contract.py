from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from reasoners.bit_manipulation_procedural import (
    solve_bit_manipulation_procedural_next_v5,
)
from reasoners.bit_manipulation_procedural import (
    solve_bit_manipulation_procedural_next_v5_batch,
)
from reasoners.bit_manipulation_procedural.solver_next_v5 import _phase3_meta
from reasoners.store_types import Example, Problem


def _bits_xor(a: str, b: str) -> str:
    return "".join("1" if x != y else "0" for x, y in zip(a, b))


def _bits_and(a: str, b: str) -> str:
    return "".join("1" if x == "1" and y == "1" else "0" for x, y in zip(a, b))


def _bits_or(a: str, b: str) -> str:
    return "".join("1" if x == "1" or y == "1" else "0" for x, y in zip(a, b))


def _bits_maj(a: str, b: str, c: str) -> str:
    return _bits_or(_bits_or(_bits_and(a, b), _bits_and(a, c)), _bits_and(b, c))


def _bits_choice(s: str, t: str, f: str) -> str:
    return _bits_or(_bits_and(s, t), _bits_and(_bit_not(s), f))


def _shl(bits: str, k: int) -> str:
    return bits[k:] + ("0" * k)


def _shr(bits: str, k: int) -> str:
    return ("0" * k) + bits[:-k]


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


def test_next_v5_constant_mask() -> None:
    mask = "00110101"
    problem = _build_problem(
        problem_id="procedural-next-v3-constant-mask",
        rule=lambda bits: _bits_xor(bits, mask),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = solve_bit_manipulation_procedural_next_v5(problem)

    assert result.prediction == problem.answer
    assert result.mode == "constant_xor_mask"
    assert result.trace is not None
    assert result.trace.strip().endswith(rf"\boxed{{{problem.answer}}}")


def test_next_v5_global_base() -> None:
    problem = _build_problem(
        problem_id="procedural-next-v3-global-base",
        rule=_rev,
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = solve_bit_manipulation_procedural_next_v5(problem)

    assert result.prediction == problem.answer
    assert result.mode == "global_base_op"
    assert result.chosen_formula == "REV"


def test_next_v5_global_base_rotl7() -> None:
    problem = _build_problem(
        problem_id="procedural-next-v3-global-base-rotl7",
        rule=lambda bits: _rotl(bits, 7),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = solve_bit_manipulation_procedural_next_v5(problem)

    assert result.prediction == problem.answer
    assert result.mode == "global_base_op"
    assert result.chosen_formula == "ROTL7"


def test_next_v5_has_expanded_public_headers() -> None:
    mask = "00110101"
    problem = _build_problem(
        problem_id="procedural-next-v3-header-contract",
        rule=lambda bits: _bits_xor(bits, mask),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = solve_bit_manipulation_procedural_next_v5(problem)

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


def test_next_v5_phase3_excludes_negated_ternary_ops() -> None:
    meta = _phase3_meta()

    assert not any(name.startswith("NOT(MAJ(") for name in meta.names)
    assert not any(name.startswith("NOT(CHOICE(") for name in meta.names)
    assert set(int(code) for code in meta.op_codes) == {0, 1}


def test_next_v5_base_plus_mask() -> None:
    mask = "00001111"
    problem = _build_problem(
        problem_id="procedural-next-v3-base-plus-mask",
        rule=lambda bits: _bits_xor(_rotl(bits, 1), mask),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = solve_bit_manipulation_procedural_next_v5(problem)

    assert result.prediction == problem.answer
    assert result.mode == "base_plus_mask"
    assert result.chosen_formula is not None
    assert "ROTL1" in result.chosen_formula
    assert mask in result.chosen_formula


def test_next_v5_conditional_pairwise() -> None:
    problem = _build_problem(
        problem_id="procedural-next-v3-conditional-pairwise",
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

    result = solve_bit_manipulation_procedural_next_v5(problem)

    assert result.prediction == problem.answer
    assert result.mode in {"global_base_op", "conditional_residual"}
    assert result.chosen_formula is not None
    assert "SHL2" in result.chosen_formula
    assert "SHL6" in result.chosen_formula


def test_next_v5_has_no_bit_slicing_fallback() -> None:
    problem = _build_problem(
        problem_id="procedural-next-v3-no-bitslice",
        rule=_interleave_even_then_odd,
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101", "11010010"),
    )

    result = solve_bit_manipulation_procedural_next_v5(problem)

    assert result.mode == "unsolved"
    assert result.prediction == ""
    assert result.trace is not None
    assert "bit-slicing" not in result.trace.lower()


def test_next_v5_batch_api_preserves_order() -> None:
    p1 = _build_problem(
        problem_id="procedural-next-v3-batch-1",
        rule=lambda bits: _bits_xor(bits, "00110011"),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )
    p2 = _build_problem(
        problem_id="procedural-next-v3-batch-2",
        rule=_rev,
        question="11110000",
        inputs=(
            "00101100",
            "10001111",
            "11101011",
            "01101101",
            "11111101",
            "11111001",
            "11011000",
            "10001110",
            "10011001",
            "01100100",
        ),
    )

    batch_results = solve_bit_manipulation_procedural_next_v5_batch([p1, p2])
    single_1 = solve_bit_manipulation_procedural_next_v5(p1)
    single_2 = solve_bit_manipulation_procedural_next_v5(p2)

    assert len(batch_results) == 2
    assert batch_results[0].prediction == single_1.prediction
    assert batch_results[0].mode == single_1.mode
    assert batch_results[1].prediction == single_2.prediction
    assert batch_results[1].mode == single_2.mode


def test_next_v5_forces_phase4_conditional_residual() -> None:
    def _rule(bits: str) -> str:
        base = _bits_maj(_shr(bits, 1), _rotl(bits, 2), _bit_not(_shl(bits, 2)))
        template = _bits_or(_shr(bits, 1), _bit_not(_shl(bits, 1)))
        return _bits_xor(base, template)

    problem = _build_problem(
        problem_id="procedural-next-v3-phase4-residual",
        rule=_rule,
        question="11100000",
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

    result = solve_bit_manipulation_procedural_next_v5(problem)

    assert result.prediction == problem.answer
    assert result.mode == "conditional_residual"
    assert result.trace is not None
    assert "[PHASE 4: CONDITIONAL RESIDUAL ANALYSIS]" in result.trace
    assert "Found residual template" in result.trace
    assert result.chosen_formula is not None
    assert "XOR" in result.chosen_formula


def test_next_v5_phase4_accepts_phase3_template() -> None:
    def _rule(bits: str) -> str:
        base = _bits_maj(_shl(bits, 1), _rotl(bits, 2), _bit_not(_shr(bits, 2)))
        template = _bits_choice(_rotl(bits, 1), _shl(bits, 3), _shr(bits, 1))
        return _bits_xor(base, template)

    problem = _build_problem(
        problem_id="procedural-next-v5-phase4-phase3-template",
        rule=_rule,
        question="11100000",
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

    result = solve_bit_manipulation_procedural_next_v5(problem)

    assert result.prediction == problem.answer
    assert result.mode == "conditional_residual"
    assert result.trace is not None
    assert "Found residual template" in result.trace
    assert result.chosen_formula is not None
    assert "MAJ(" in result.chosen_formula
    assert "CHOICE(" in result.chosen_formula
