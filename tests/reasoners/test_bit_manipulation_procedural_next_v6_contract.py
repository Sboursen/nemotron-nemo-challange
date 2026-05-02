from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from reasoners.bit_manipulation_procedural import (
    solve_bit_manipulation_procedural_next_v6,
)
from reasoners.bit_manipulation_procedural import (
    solve_bit_manipulation_procedural_next_v6_batch,
)
from reasoners.store_types import Example, Problem


def _bits_xor(a: str, b: str) -> str:
    return "".join("1" if x != y else "0" for x, y in zip(a, b))


def _bits_and(a: str, b: str) -> str:
    return "".join("1" if x == "1" and y == "1" else "0" for x, y in zip(a, b))


def _bits_or(a: str, b: str) -> str:
    return "".join("1" if x == "1" or y == "1" else "0" for x, y in zip(a, b))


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


def test_next_v6_constant_mask() -> None:
    mask = "00110101"
    problem = _build_problem(
        problem_id="procedural-next-v6-constant-mask",
        rule=lambda bits: _bits_xor(bits, mask),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = solve_bit_manipulation_procedural_next_v6(problem)

    assert result.prediction == problem.answer
    assert result.mode == "constant_xor_mask"
    assert result.solved_phase == 1


def test_next_v6_has_expanded_public_headers() -> None:
    problem = _build_problem(
        problem_id="procedural-next-v6-header-contract",
        rule=lambda bits: _bits_xor(bits, "00110101"),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = solve_bit_manipulation_procedural_next_v6(problem)

    assert result.trace is not None
    expected_headers = (
        "[PHASE 1: BASE OPS SEARCH]",
        "[PHASE 2: BINARY OPS SEARCH]",
        "[PHASE 3: TERNARY OPS SEARCH]",
        "[PHASE 4: NESTED BINARY OPS SEARCH]",
        "[PHASE 5: CONDITIONAL RESIDUAL ANALYSIS]",
        "[PHASE 6: RULE SYNTHESIS]",
        "[PHASE 7: TARGET EXECUTION]",
    )
    last_index = -1
    for header in expected_headers:
        idx = result.trace.find(header)
        assert idx > last_index
        last_index = idx


def test_next_v6_phase4_exact_p1_p2() -> None:
    def _rule(bits: str) -> str:
        return _bits_xor(_rev(bits), _bits_and(_rotl(bits, 1), _shr(bits, 2)))

    problem = _build_problem(
        problem_id="procedural-next-v6-phase4-p1-p2",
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

    result = solve_bit_manipulation_procedural_next_v6(problem)

    assert result.prediction == problem.answer
    assert result.mode == "global_base_op"
    assert result.solved_phase == 4
    assert result.chosen_formula is not None
    assert "REV" in result.chosen_formula
    assert "AND(" in result.chosen_formula


def test_next_v6_phase4_exact_p2_p2() -> None:
    def _rule(bits: str) -> str:
        left = _bits_xor(_shl(bits, 1), _rotl(bits, 2))
        right = _bits_and(_shr(bits, 1), _bit_not(_shl(bits, 2)))
        return _bits_or(left, right)

    problem = _build_problem(
        problem_id="procedural-next-v6-phase4-p2-p2",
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

    result = solve_bit_manipulation_procedural_next_v6(problem)

    assert result.prediction == problem.answer
    assert result.mode == "global_base_op"
    assert result.solved_phase == 4
    assert result.chosen_formula is not None
    assert result.chosen_formula.startswith("OR(")
    assert result.chosen_formula.count("XOR(") >= 1
    assert result.chosen_formula.count("AND(") >= 1


def test_next_v6_phase4_affine() -> None:
    mask = "00001111"

    def _rule(bits: str) -> str:
        base = _bits_or(
            _bits_xor(_shl(bits, 1), _rotl(bits, 2)),
            _bits_and(_shr(bits, 1), _bit_not(_shl(bits, 2))),
        )
        return _bits_xor(base, mask)

    problem = _build_problem(
        problem_id="procedural-next-v6-phase4-affine",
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

    result = solve_bit_manipulation_procedural_next_v6(problem)

    assert result.prediction == problem.answer
    assert result.mode == "base_plus_mask"
    assert result.solved_phase == 4
    assert result.chosen_formula is not None
    assert mask in result.chosen_formula


def test_next_v6_phase5_uses_phase4_candidates() -> None:
    def _rule(bits: str) -> str:
        base = _bits_or(
            _bits_xor(_shl(bits, 1), _rotl(bits, 2)),
            _bits_and(_shr(bits, 1), _bit_not(_shl(bits, 2))),
        )
        template = _bits_choice(_rotl(bits, 1), _shl(bits, 3), _shr(bits, 1))
        return _bits_xor(base, template)

    problem = _build_problem(
        problem_id="procedural-next-v6-phase5-phase4-candidate",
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

    result = solve_bit_manipulation_procedural_next_v6(problem)

    assert result.prediction == problem.answer
    assert result.mode == "conditional_residual"
    assert result.solved_phase == 5
    assert result.trace is not None
    assert "Found residual template" in result.trace
    assert result.chosen_formula is not None
    assert "CHOICE(" in result.chosen_formula
    assert "OR(" in result.chosen_formula


def test_next_v6_batch_api_preserves_order() -> None:
    p1 = _build_problem(
        problem_id="procedural-next-v6-batch-1",
        rule=lambda bits: _bits_xor(bits, "00110011"),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )
    p2 = _build_problem(
        problem_id="procedural-next-v6-batch-2",
        rule=lambda bits: _bits_or(
            _bits_xor(_shl(bits, 1), _rotl(bits, 2)),
            _bits_and(_shr(bits, 1), _bit_not(_shl(bits, 2))),
        ),
        question="11110000",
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

    batch_results = solve_bit_manipulation_procedural_next_v6_batch([p1, p2])
    single_1 = solve_bit_manipulation_procedural_next_v6(p1)
    single_2 = solve_bit_manipulation_procedural_next_v6(p2)

    assert len(batch_results) == 2
    assert batch_results[0].prediction == single_1.prediction
    assert batch_results[0].mode == single_1.mode
    assert batch_results[0].solved_phase == single_1.solved_phase
    assert batch_results[1].prediction == single_2.prediction
    assert batch_results[1].mode == single_2.mode
    assert batch_results[1].solved_phase == single_2.solved_phase
