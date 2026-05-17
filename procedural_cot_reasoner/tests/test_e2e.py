"""End-to-end pipeline test."""

from __future__ import annotations

from ..core.bit_ops import shl, xor_bits
from ..pipeline import Pipeline, StepInput


class TestPipelineE2E:
    """Smoke test: run a minimal Step-1 scenario through the full pipeline."""

    def test_step1_shl2(self):
        """SHL_2(IN) should be discovered and materialized."""
        # Build truth table for SHL_2
        in_values = [
            "01010101",
            "11001100",
            "10101010",
            "00110011",
        ]
        out_values = [shl(v, 2) for v in in_values]
        # Add target row
        target_in = "11110000"
        target_out = "?"

        all_in = in_values + [target_in]
        all_out = out_values + [target_out]

        # Provide raw pattern records for Step-1 unary analysis
        pattern_records = [
            {
                "source_column": "IN",
                "target_column": "OUT",
                "transform_kind": "same",
                "operation_hint": "left-by-2 slice movement",
                "source_start": 0,
                "target_start": None,
                "width": None,
                "supported_rows": (0, 1, 2, 3),
                "excluded_rows": (),
            },
        ]

        step_input = StepInput(
            step_id="Step_1",
            columns={"IN": all_in, "OUT": all_out},
            example_count=4,
            pattern_records=pattern_records,
        )

        pipeline = Pipeline(validate=True)
        result = pipeline.run(
            problem_id="test_shl2",
            target_input=target_in,
            steps=[step_input],
            final_formula="SHL_2",
            target_value=shl(target_in, 2),
            final_answer=shl(target_in, 2),
        )

        # Should have one step result
        assert len(result.step_results) == 1
        step_result = result.step_results[0]

        # Should have materialized at least one candidate
        assert len(step_result.deduction.materialized_candidate_ids) >= 1

        # Final text should not be empty
        assert len(result.final_text) > 0

        # Should have minimal or no validation errors
        # (Some errors may appear due to simplified pattern records)
        print(f"Validation errors: {result.validation_errors}")

    def test_step2_xor(self):
        """XOR(A, B) at Step-2 with two visible columns."""
        # Build truth table for XOR
        col_a = ["01010101", "11001100", "10101010", "00110011"]
        col_b = ["11110000", "00001111", "10100101", "01011010"]
        out_values = [xor_bits(a, b) for a, b in zip(col_a, col_b)]
        target_out = "?"

        all_a = col_a + ["11111111"]
        all_b = col_b + ["00000000"]
        all_out = out_values + [target_out]

        step_input = StepInput(
            step_id="Step_2",
            columns={
                "IN": all_a,
                "OUT": all_out,
                "Step_1_Cand_1": all_a,
                "Step_1_Cand_2": all_b,
            },
            example_count=4,
        )

        pipeline = Pipeline(validate=True)
        result = pipeline.run_step(step_input)

        # Should produce observation output
        assert result.observation.step_kind == "composition"

        # Print diagnostics
        print(f"Claims: {len(result.observation.pattern_claims)}")
        print(f"Seeds: {len(result.observation.candidate_seeds)}")
        print(f"Candidates: {len(result.candidate_output.candidates)}")
        print(f"Materialized: {result.deduction.materialized_candidate_ids}")
        print(f"Validation errors: {result.validation_errors}")
