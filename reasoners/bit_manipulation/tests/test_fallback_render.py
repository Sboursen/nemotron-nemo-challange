from __future__ import annotations

import pytest

from reasoners.bit_manipulation import reasoning_bit_manipulation
from reasoners.bit_manipulation.dto import build_bit_manipulation_proof_dto
from reasoners.bit_manipulation.rewrite_input import (
    build_bit_rewrite_input,
    render_deterministic_fallback,
    validate_rendered_rewrite,
)

from .fixtures import (
    REQUIRED_FIXTURE_IDS,
    assert_exactly_one_boxed_answer,
    load_required_fixture_payloads,
    problem_from_fixture_payload,
)


EXPECTED_TARGET_ANSWERS = {
    "0031df9c": "00110100",
    "00066667": "10010111",
    "000b53cf": "01000011",
    "01d894fb": "11000000",
    "004ef7c7": "11111111",
    "01e395d0": "01011101",
    "0ec17d2e": "00111111",
}


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_deterministic_fallback_renders_stable_public_markdown(fixture_id: str) -> None:
    payload = load_required_fixture_payloads()[fixture_id]
    rewrite_input = build_bit_rewrite_input(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )

    rendered = render_deterministic_fallback(rewrite_input)

    assert rendered.startswith("# Bit manipulation proof")
    assert "## Support rows" in rendered
    assert "## Target evaluation" in rendered
    assert "Answer:" not in rendered
    assert_exactly_one_boxed_answer(rendered, EXPECTED_TARGET_ANSWERS[fixture_id])
    assert validate_rendered_rewrite(rendered, rewrite_input) == ()


@pytest.mark.parametrize("fixture_id", REQUIRED_FIXTURE_IDS)
def test_public_api_routes_required_fixtures_through_validated_fallback(
    fixture_id: str,
) -> None:
    payload = load_required_fixture_payloads()[fixture_id]

    output = reasoning_bit_manipulation(problem_from_fixture_payload(payload))

    assert output is not None
    assert output.startswith("# Bit manipulation proof")
    assert_exactly_one_boxed_answer(output, EXPECTED_TARGET_ANSWERS[fixture_id])


@pytest.mark.parametrize(
    ("rendered", "expected_error"),
    [
        ('{"answer": "00110100"}', "JSON-shaped"),
        ("# Proof\nNo final box", "boxed"),
        ("# Proof\n\\boxed{00110100}\n\\boxed{11111111}", "exactly one"),
        ("# Proof\nProblem uses problem_id.\n\\boxed{00110100}", "forbidden"),
        ("# Proof\nMentions formula_provenance.\n\\boxed{00110100}", "forbidden"),
        ("# Proof\nMentions artifact_path.\n\\boxed{00110100}", "forbidden"),
        ("# Proof\nMentions a generated artifact.\n\\boxed{00110100}", "forbidden"),
        ("# Proof\nLegacy P1 explains it.\n\\boxed{00110100}", "unknown"),
        ("# Proof\nCol_999 appears.\n\\boxed{00110100}", "unknown"),
        ("# Proof\ncandidate_999 appears.\n\\boxed{00110100}", "unknown"),
        ("# Proof\ncandidate_N appears.\n\\boxed{00110100}", "unknown"),
        ("# Proof\n\\boxed{11111111}", "match locked"),
        ("# Proof\nAnswer: 00110100\n\\boxed{00110100}", "Answer"),
    ],
)
def test_render_validation_rejects_malformed_or_private_output(
    rendered: str, expected_error: str
) -> None:
    payload = load_required_fixture_payloads()[REQUIRED_FIXTURE_IDS[0]]
    rewrite_input = build_bit_rewrite_input(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )

    errors = validate_rendered_rewrite(rendered, rewrite_input)

    assert any(expected_error in error for error in errors)


def test_render_validation_rejects_required_materialization_omission() -> None:
    rewrite_input = _rewrite_input_for_fixture(REQUIRED_FIXTURE_IDS[0])
    rendered = render_deterministic_fallback(rewrite_input)
    materialization_id = rewrite_input.rewrite_contract.required_materialization_ids[0]

    errors = validate_rendered_rewrite(
        rendered.replace(materialization_id, "materialization"), rewrite_input
    )

    assert any("omitted required materialization" in error for error in errors)


def test_render_validation_rejects_materializations_before_producing_steps() -> None:
    rewrite_input = _rewrite_input_for_fixture(REQUIRED_FIXTURE_IDS[0])
    pre_step_coverage = [
        *rewrite_input.rewrite_contract.required_column_ids,
        *rewrite_input.rewrite_contract.required_materialization_ids,
    ]
    rendered = "\n".join(
        [
            "# Bit manipulation proof",
            "Required ids listed too early:",
            ", ".join(pre_step_coverage),
            "## Steps",
            *(
                f"### {step_id}"
                for step_id in rewrite_input.rewrite_contract.required_step_ids
            ),
            "## Final answer",
            rewrite_input.boxed_final_answer,
        ]
    )

    errors = validate_rendered_rewrite(rendered, rewrite_input)

    assert any("from producing step" in error for error in errors)


def test_render_validation_accepts_evidence_represented_by_pattern_summary() -> None:
    rewrite_input = _rewrite_input_for_fixture(REQUIRED_FIXTURE_IDS[0])
    rendered = render_deterministic_fallback(rewrite_input)

    errors = validate_rendered_rewrite(rendered, rewrite_input)

    assert errors == ()


def test_render_validation_rejects_required_evidence_without_id_or_summary() -> None:
    rewrite_input = _rewrite_input_for_fixture(REQUIRED_FIXTURE_IDS[0])
    rendered = render_deterministic_fallback(rewrite_input)
    bundle_id = rewrite_input.steps[0].materializations[0].pattern_bundles[0].bundle_id
    rendered_without_bundle_summary = "\n".join(
        line for line in rendered.splitlines() if bundle_id not in line
    )

    errors = validate_rendered_rewrite(rendered_without_bundle_summary, rewrite_input)

    assert any("omitted required evidence" in error for error in errors)


def test_render_validation_rejects_answer_like_text_after_boxed_final_answer() -> None:
    rewrite_input = _rewrite_input_for_fixture(REQUIRED_FIXTURE_IDS[0])
    rendered = (
        f"{render_deterministic_fallback(rewrite_input)}\n{rewrite_input.final_answer}"
    )

    errors = validate_rendered_rewrite(rendered, rewrite_input)

    assert any("last answer-like expression" in error for error in errors)


def test_render_validation_rejects_alternative_binary_answer_after_boxed_final_answer() -> (
    None
):
    rewrite_input = _rewrite_input_for_fixture(REQUIRED_FIXTURE_IDS[0])
    rendered = f"{render_deterministic_fallback(rewrite_input)}\nFinal result: 11111111"

    errors = validate_rendered_rewrite(rendered, rewrite_input)

    assert any("last answer-like expression" in error for error in errors)


def test_deterministic_fallback_orders_0ec17d2e_step_4_phase_13_records() -> None:
    rewrite_input = _rewrite_input_for_fixture("0ec17d2e")

    rendered = render_deterministic_fallback(rewrite_input)
    step_4_render = rendered[
        rendered.index("### Step_4") : rendered.index("## Root validation")
    ]

    expected_order = [
        "Visible before:",
        "Visible pattern observations:",
        "Operation introduction OI_8:",
        "Operation-pattern validation target:",
        "materializes Col_8 = XOR(Col_6,Col_7)",
        "Support computations:",
        "Query_Row computation:",
        "Operation-pattern validation result:",
        "Root-output validation target:",
        "Root-output validation result:",
    ]

    cursor = -1
    for text in expected_order:
        index = step_4_render.find(text, cursor + 1)
        assert index != -1, text
        cursor = index
    assert rendered.index("Root-output validation result:") < rendered.index(
        "## Target evaluation"
    )
    assert rendered.index("## Target evaluation") < rendered.index("## Final answer")
    assert "conditional_follow_pattern" in step_4_render
    assert "conditional_invert_pattern" in step_4_render
    assert validate_rendered_rewrite(rendered, rewrite_input) == ()


def _rewrite_input_for_fixture(fixture_id: str):
    payload = load_required_fixture_payloads()[fixture_id]
    return build_bit_rewrite_input(
        build_bit_manipulation_proof_dto(problem_from_fixture_payload(payload))
    )
