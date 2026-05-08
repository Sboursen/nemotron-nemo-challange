from __future__ import annotations

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from investigators.bit_manipulation import evaluator as bit_evaluator
from investigators.bit_manipulation.solver import BitManipulationResult
from investigators.bit_manipulation.solver import evaluate_formula
from investigators.bit_manipulation.solver import _phase1_base_ops_int
from investigators.bit_manipulation.solver import _phase1_meta
from investigators.bit_manipulation.solver import solve_bit_manipulation
from investigators.bit_manipulation.solver import solve_bit_manipulation_batch
from investigators.bit_manipulation.solver import solve_bit_manipulation_with_trace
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


def test_phase1_omits_pruned_base_ops() -> None:
    base_names = {name for name, _, _ in _phase1_base_ops_int()}
    meta = _phase1_meta()

    for name in (
        "ZERO",
        "ONES",
        "NOT(ZERO)",
        "NOT(ONES)",
        "REV",
        "NOT(REV(IN))",
    ):
        assert name not in base_names
        assert name not in meta.names


def test_has_expanded_public_headers() -> None:
    problem = _build_problem(
        problem_id="procedural-next-v7-header-contract",
        rule=lambda bits: _bits_xor(bits, "00110101"),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    result = solve_bit_manipulation(problem, with_trace=True)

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


def test_nested_binary_exact() -> None:
    def _rule(bits: str) -> str:
        return _bits_xor(_rotl(bits, 3), _bits_and(_rotl(bits, 1), _shr(bits, 2)))

    problem = _build_problem(
        problem_id="procedural-next-v7-nested-binary",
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

    result = solve_bit_manipulation(problem)

    assert result.prediction == problem.answer
    assert result.solved_phase == 4
    assert result.chosen_formula is not None
    assert (
        evaluate_formula(result.chosen_formula, problem.question) == result.prediction
    )


def test_residual_exact() -> None:
    def _rule(bits: str) -> str:
        base = _bits_and(
            _bits_or(_shl(bits, 2), _shr(bits, 1)),
            _bits_xor(_shl(bits, 2), _shr(bits, 3)),
        )
        return _bits_xor(base, _bit_not(_rotl(bits, 7)))

    problem = _build_problem(
        problem_id="procedural-next-v7-residual",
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

    result = solve_bit_manipulation(problem, with_trace=True)

    assert result.prediction == problem.answer
    assert result.solved_phase == 5
    assert result.trace is not None
    assert "Found residual template" in result.trace
    assert result.chosen_formula is not None
    assert "XOR" in result.chosen_formula
    assert "ROTL7" in result.chosen_formula
    assert (
        evaluate_formula(result.chosen_formula, problem.question) == result.prediction
    )


def test_ternary_before_nested() -> None:
    problem = _build_problem(
        problem_id="procedural-next-v7-ternary-last",
        rule=lambda bits: _bits_choice(_shl(bits, 1), _shr(bits, 1), _rotl(bits, 2)),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101", "11111101"),
    )

    result = solve_bit_manipulation(problem)

    assert result.prediction == problem.answer
    assert result.solved_phase == 3
    assert result.chosen_formula is not None
    assert (
        evaluate_formula(result.chosen_formula, problem.question) == result.prediction
    )


def test_batch_api_preserves_order() -> None:
    p1 = _build_problem(
        problem_id="procedural-next-v7-batch-1",
        rule=lambda bits: _rotl(bits, 2),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )
    p2 = _build_problem(
        problem_id="procedural-next-v7-batch-2",
        rule=lambda bits: _bits_xor(
            _bits_and(
                _bits_or(_shl(bits, 2), _shr(bits, 1)),
                _bits_xor(_shl(bits, 2), _shr(bits, 3)),
            ),
            _bit_not(_rotl(bits, 7)),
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

    batch_results = solve_bit_manipulation_batch([p1, p2])
    single_1 = solve_bit_manipulation(p1)
    single_2 = solve_bit_manipulation(p2)

    assert len(batch_results) == 2
    assert batch_results[0].prediction == single_1.prediction
    assert batch_results[0].trace is None
    assert batch_results[0].solved_phase == single_1.solved_phase
    assert batch_results[1].prediction == single_2.prediction
    assert batch_results[1].trace is None
    assert batch_results[1].solved_phase == single_2.solved_phase


def test_trace_wrapper_returns_boxed_trace() -> None:
    problem = _build_problem(
        problem_id="procedural-next-v7-trace-wrapper",
        rule=lambda bits: _rotl(bits, 2),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )

    trace = solve_bit_manipulation_with_trace(problem)

    assert trace is not None
    assert "[PHASE 1: BASE OPS SEARCH]" in trace
    assert "\\boxed{" in trace


def test_batch_phase_progress_callback_reports_each_phase() -> None:
    p1 = _build_problem(
        problem_id="procedural-next-v7-progress-1",
        rule=lambda bits: _rotl(bits, 2),
        question="01000110",
        inputs=("00101100", "10001111", "11101011", "01101101"),
    )
    p2 = _build_problem(
        problem_id="procedural-next-v7-progress-2",
        rule=lambda bits: _bits_xor(
            _bits_and(
                _bits_or(_shl(bits, 2), _shr(bits, 1)),
                _bits_xor(_shl(bits, 2), _shr(bits, 3)),
            ),
            _bit_not(_rotl(bits, 7)),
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

    progress = []
    batch_results = solve_bit_manipulation_batch(
        [p1, p2],
        phase_progress_callback=progress.append,
    )

    assert len(batch_results) == 2
    assert [item.phase for item in progress] == [1, 2, 3, 4, 5]
    assert all(item.elapsed_seconds >= 0.0 for item in progress)
    assert progress[-1].cumulative_solved == 2
    assert progress[-1].remaining == 0


def test_evaluator_writes_examples_target_and_gold_answer(
    tmp_path: Path,
    monkeypatch,
) -> None:
    problem = Problem(
        id="bit-evaluator-schema",
        category="bit_manipulation",
        examples=[
            Example("00101100", "01011000"),
            Example("10001111", "00011111"),
        ],
        question="01000110",
        answer="10001100",
    )

    def _fake_load_all() -> list[Problem]:
        return [problem]

    def _fake_solve_batch(problems, phase_progress_callback=None):
        return [
            BitManipulationResult(
                trace=None,
                prediction="10001100",
                chosen_formula="ROTL1(IN)",
                solved_phase=1,
            )
        ]

    monkeypatch.setattr(bit_evaluator.Problem, "load_all", staticmethod(_fake_load_all))
    monkeypatch.setattr(
        bit_evaluator, "solve_bit_manipulation_batch", _fake_solve_batch
    )

    run_dir = bit_evaluator.run_investigation(tmp_path / "run")
    rows = [
        json.loads(line)
        for line in (run_dir / "problems.jsonl").read_text().splitlines()
        if line
    ]

    assert len(rows) == 1
    assert rows[0] == {
        "id": "bit-evaluator-schema",
        "examples": [
            {"input_value": "00101100", "output_value": "01011000"},
            {"input_value": "10001111", "output_value": "00011111"},
        ],
        "target": "01000110",
        "gold_answer": "10001100",
        "prediction": "10001100",
        "correct": True,
        "validated_correct": True,
        "solved_phase": 1,
        "phase_label": "phase1_base",
        "chosen_formula": "ROTL1(IN)",
        "formula_replay_error": None,
    }
