"""End-to-end pipeline behavior tests."""

from __future__ import annotations

from ..core.bit_ops import shl, xor_bits
from ..pipeline import Pipeline, StepInput
from ..rewrite.adapter import RewriteConfig


def test_minimal_step1_path_is_deterministic() -> None:
    in_values = ["00000001", "00000010", "00000100"]
    out_values = [shl(value, 1) for value in in_values]
    step_input = StepInput(
        step_id="Step_1",
        columns={"IN": in_values + ["11110000"], "OUT": out_values + ["?"]},
        example_count=3,
        pattern_records=[
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "same",
                "operation_hint": "left-by-1 slice movement",
                "supported_rows": (0, 1, 2),
                "excluded_rows": (),
            }
        ],
    )
    pipeline = Pipeline(validate=True, rewrite_config=RewriteConfig(enabled=False))
    first = pipeline.run(
        problem_id="step1",
        target_input="11110000",
        steps=[step_input],
        final_formula="SHL_1",
        target_value=shl("11110000", 1),
        final_answer=shl("11110000", 1),
    )
    second = pipeline.run(
        problem_id="step1",
        target_input="11110000",
        steps=[step_input],
        final_formula="SHL_1",
        target_value=shl("11110000", 1),
        final_answer=shl("11110000", 1),
    )
    assert first.validation_errors == []
    assert first.final_text == second.final_text


def test_minimal_step2_path_and_rewrite_skip_policy() -> None:
    col_a = ["01010101", "11001100", "10101010", "00110011"]
    col_b = ["11110000", "00001111", "10100101", "01011010"]
    out_values = [xor_bits(a, b) for a, b in zip(col_a, col_b)]
    step_input = StepInput(
        step_id="Step_2",
        columns={
            "IN": col_a + ["11111111"],
            "OUT": out_values + ["?"],
            "A": col_a + ["11111111"],
            "B": col_b + ["00000000"],
        },
        example_count=4,
    )
    pipeline = Pipeline(
        validate=True,
        rewrite_config=RewriteConfig(enabled=True, missing_client_policy="skip"),
    )
    result = pipeline.run(
        problem_id="step2",
        target_input="11111111",
        steps=[step_input],
        final_formula="XOR(A,B)",
        target_value=xor_bits("11111111", "00000000"),
        final_answer=xor_bits("11111111", "00000000"),
    )
    assert result.final_text
    assert result.step_results[0].observation.step_kind == "composition"
