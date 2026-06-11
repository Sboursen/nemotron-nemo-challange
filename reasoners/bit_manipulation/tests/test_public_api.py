from __future__ import annotations

from pathlib import Path

from reasoners.bit_manipulation import reasoning_bit_manipulation

from .fixtures import (
    REQUIRED_FIXTURE_IDS,
    assert_exactly_one_boxed_answer,
    load_required_fixture_payloads,
    problem_from_fixture_payload,
)


ARTIFACT_ROOT = Path(".tmp/bit-manipulation-reasoner")

EXPECTED_TARGET_ANSWERS = {
    "0031df9c": "00110100",
    "00066667": "10010111",
    "000b53cf": "01000011",
    "01d894fb": "11000000",
    "004ef7c7": "11111111",
    "01e395d0": "01011101",
    "0ec17d2e": "00111111",
}

FORBIDDEN_OLD_PUBLIC_COT_TERMS = (
    "## Column plan",
    "## Target",
    "## Target evaluation",
    "## Steps",
    "Visible before:",
    "Visible pattern observations:",
    "Linked visible observations:",
    "Pattern bundle",
    "Evidence bundle:",
    "Validation:",
    "Root-output validation",
    "## Composition observations",
    "candidate_",
    "PE_",
    "PB_",
    "VE_",
    "CMP_",
    "IO_VPO_",
    "VPO_",
    "Target_Explaining_Bundle",
)


def test_public_api_returns_none_for_malformed_problem() -> None:
    assert reasoning_bit_manipulation(object()) is None


def test_required_real_fixtures_are_locatable() -> None:
    payloads = load_required_fixture_payloads()

    assert set(payloads) == set(REQUIRED_FIXTURE_IDS)


def test_public_api_solves_required_real_fixtures() -> None:
    payloads = load_required_fixture_payloads()

    for fixture_id in REQUIRED_FIXTURE_IDS:
        problem = problem_from_fixture_payload(payloads[fixture_id])
        assert_exactly_one_boxed_answer(
            reasoning_bit_manipulation(problem), EXPECTED_TARGET_ANSWERS[fixture_id]
        )


def test_public_api_outputs_no_old_report_or_debug_terms() -> None:
    payloads = load_required_fixture_payloads()

    for fixture_id in REQUIRED_FIXTURE_IDS:
        output = reasoning_bit_manipulation(
            problem_from_fixture_payload(payloads[fixture_id])
        )
        assert output is not None
        for forbidden in FORBIDDEN_OLD_PUBLIC_COT_TERMS:
            assert forbidden not in output


def test_normal_public_api_calls_write_no_artifacts() -> None:
    payloads = load_required_fixture_payloads()

    if ARTIFACT_ROOT.exists():
        before = {path.relative_to(ARTIFACT_ROOT) for path in ARTIFACT_ROOT.rglob("*")}
    else:
        before = set()

    reasoning_bit_manipulation(
        problem_from_fixture_payload(payloads[REQUIRED_FIXTURE_IDS[0]])
    )

    if ARTIFACT_ROOT.exists():
        after = {path.relative_to(ARTIFACT_ROOT) for path in ARTIFACT_ROOT.rglob("*")}
    else:
        after = set()

    assert after == before
