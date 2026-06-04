from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import reasoning
from reasoners.bit_manipulation.solver import reasoning_bit_manipulation
from reasoners.store_types import Example, Problem

from .fixtures import (
    REQUIRED_FIXTURE_IDS,
    assert_exactly_one_boxed_answer,
    load_required_fixture_payloads,
    problem_from_fixture_payload,
)
from .test_public_api import EXPECTED_TARGET_ANSWERS


ARTIFACT_ROOT = Path(".tmp/bit-manipulation-reasoner")
PRIVATE_RENDER_TERMS = (
    "problem_id",
    "chosen_formula",
    "formula_dag",
    "canonical_key",
    "artifact_metadata",
    "validated_correct",
    "gold_answer",
    "prediction",
    "target OUT",
    "query OUT",
    "private",
    ".tmp/",
    "debug",
)


def test_reasoning_py_uses_public_bit_manipulation_import_path() -> None:
    assert reasoning.GENERATORS["bit_manipulation"] is reasoning_bit_manipulation


def test_solver_import_boundary_does_not_load_optional_tooling() -> None:
    script = """
import sys
from reasoners.bit_manipulation.solver import reasoning_bit_manipulation

optional_modules = (
    "reasoners.bit_manipulation.debug_export",
    "reasoners.bit_manipulation.batch",
    "reasoners.bit_manipulation.calibration",
)
loaded = [name for name in optional_modules if name in sys.modules]
if loaded:
    raise SystemExit(f"optional tooling imported on solver path: {loaded}")
if reasoning_bit_manipulation is None:
    raise SystemExit("solver import failed")
"""

    result = subprocess.run(
        [sys.executable, "-c", script],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr or result.stdout


def test_repo_problem_adapter_uses_only_id_for_canonical_lookup() -> None:
    payload = load_required_fixture_payloads()["0031df9c"]
    poisoned_problem = Problem(
        id=str(payload["id"]),
        category="bit_manipulation",
        examples=[Example("00000000", "11111111")],
        question="11111111",
        answer="not-the-canonical-answer",
        prompt="chosen_formula gold_answer prediction problem_id private debug",
    )

    output = reasoning_bit_manipulation(poisoned_problem)

    assert_exactly_one_boxed_answer(output, EXPECTED_TARGET_ANSWERS["0031df9c"])
    assert output is not None
    lower_output = output.lower()
    assert "not-the-canonical-answer" not in output
    assert not any(term.lower() in lower_output for term in PRIVATE_RENDER_TERMS)


def test_none_response_remains_reasoning_rule_unknown_compatible() -> None:
    missing_problem = Problem(
        id="not-a-bit-investigation-id",
        category="bit_manipulation",
        examples=[],
        question="",
        answer="",
    )

    assert reasoning.GENERATORS["bit_manipulation"](missing_problem) is None


def test_required_fixture_sweep_uses_repo_problem_shape_and_clean_output() -> None:
    payloads = load_required_fixture_payloads()

    for fixture_id in REQUIRED_FIXTURE_IDS:
        output = reasoning_bit_manipulation(
            problem_from_fixture_payload(payloads[fixture_id])
        )

        assert_exactly_one_boxed_answer(output, EXPECTED_TARGET_ANSWERS[fixture_id])
        assert output is not None
        assert len(re.findall(r"\\boxed\{[^{}]+\}", output)) == 1
        lower_output = output.lower()
        assert not any(term.lower() in lower_output for term in PRIVATE_RENDER_TERMS)


def test_required_fixture_sweep_writes_no_normal_artifacts() -> None:
    payloads = load_required_fixture_payloads()

    before = _artifact_snapshot()
    for fixture_id in REQUIRED_FIXTURE_IDS:
        reasoning_bit_manipulation(problem_from_fixture_payload(payloads[fixture_id]))
    after = _artifact_snapshot()

    assert after == before


def _artifact_snapshot() -> set[Path]:
    if not ARTIFACT_ROOT.exists():
        return set()
    return {path.relative_to(ARTIFACT_ROOT) for path in ARTIFACT_ROOT.rglob("*")}
