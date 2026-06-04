from __future__ import annotations

from reasoners.bit_manipulation import reasoning_bit_manipulation
from reasoners.bit_manipulation.input import (
    BitInvestigationProblem,
    QueryRow,
    load_investigation_problems,
    normalize_bit_investigation_input,
)

from .fixtures import (
    CANONICAL_PROBLEMS_JSONL,
    REQUIRED_FIXTURE_IDS,
    assert_exactly_one_boxed_answer,
    load_required_fixture_payloads,
    problem_from_fixture_payload,
)


EXPECTED_TARGET_INPUTS = {
    "0031df9c": "11010000",
    "00066667": "00110100",
    "000b53cf": "11100000",
    "01d894fb": "01111000",
    "004ef7c7": "01010101",
    "01e395d0": "11010100",
    "0ec17d2e": "10011111",
}


def test_required_fixtures_normalize_to_investigation_problems() -> None:
    normalized = load_investigation_problems(ids=REQUIRED_FIXTURE_IDS)

    assert tuple(problem.id for problem in normalized) == REQUIRED_FIXTURE_IDS
    for problem in normalized:
        assert isinstance(problem, BitInvestigationProblem)
        assert problem.target_input == EXPECTED_TARGET_INPUTS[problem.id]
        assert problem.query_row == QueryRow(
            row_id="Query_Row", input_value=problem.target_input
        )
        assert all(
            example.row_id == f"Row_{index}"
            for index, example in enumerate(problem.examples, start=1)
        )
        assert all(len(example.input_value) == 8 for example in problem.examples)
        assert all(len(example.output_value) == 8 for example in problem.examples)
        assert problem.chosen_formula
        assert problem.phase_label
        assert problem.artifact_metadata.source_path == str(CANONICAL_PROBLEMS_JSONL)
        assert problem.artifact_metadata.line_number > 0
        assert problem.artifact_metadata.gold_answer is not None
        assert problem.artifact_metadata.prediction is not None
        assert problem.artifact_metadata.correct is True
        assert problem.artifact_metadata.validated_correct is True
        assert problem.artifact_metadata.formula_replay_error is None
        assert not hasattr(problem, "target")


def test_store_problem_adapter_selects_canonical_row_by_id() -> None:
    payloads = load_required_fixture_payloads()

    for fixture_id in REQUIRED_FIXTURE_IDS:
        problem = problem_from_fixture_payload(payloads[fixture_id])
        problem.question = "00000000"
        problem.answer = "11111111"
        normalized = normalize_bit_investigation_input(problem)

        assert normalized.id == fixture_id
        assert normalized.target_input == EXPECTED_TARGET_INPUTS[fixture_id]
        assert (
            normalized.artifact_metadata.gold_answer
            == payloads[fixture_id]["gold_answer"]
        )


def test_direct_normalized_problem_is_accepted_without_reloading() -> None:
    normalized = load_investigation_problems(ids=(REQUIRED_FIXTURE_IDS[0],))[0]

    assert normalize_bit_investigation_input(normalized) is normalized
    assert_exactly_one_boxed_answer(reasoning_bit_manipulation(normalized), "00110100")


def test_loader_limit_preserves_canonical_order() -> None:
    normalized = load_investigation_problems(limit=2)

    assert [problem.id for problem in normalized] == ["00066667", "000b53cf"]
