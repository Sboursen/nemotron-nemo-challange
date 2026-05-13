from __future__ import annotations

from pathlib import Path

import pytest

from procedural_reasoner.investigation_loader import (
    InvestigationRow,
    load_investigation_rows,
)

DATA_PATH = (
    Path(__file__).resolve().parents[2]
    / "investigations"
    / "bit_manipulation"
    / "problems.jsonl"
)


@pytest.fixture()
def all_rows() -> list[InvestigationRow]:
    return load_investigation_rows(DATA_PATH)


class TestLoadInvestigationRows:
    def test_returns_nonempty_list(self, all_rows: list[InvestigationRow]) -> None:
        assert len(all_rows) > 0

    def test_filters_to_validated_correct_only(
        self, all_rows: list[InvestigationRow]
    ) -> None:
        # All loaded rows must have validated_correct semantics
        for row in all_rows:
            assert row.chosen_formula  # non-empty formula

    def test_expected_count_matches_precomputed(
        self, all_rows: list[InvestigationRow]
    ) -> None:
        # We precomputed that 1579 rows pass the filter
        assert len(all_rows) == 1579

    def test_row_fields_are_populated(self, all_rows: list[InvestigationRow]) -> None:
        for row in all_rows[:10]:
            assert isinstance(row.id, str) and len(row.id) > 0
            assert isinstance(row.examples, list) and len(row.examples) > 0
            assert isinstance(row.target, str) and len(row.target) == 8
            assert isinstance(row.gold_answer, str) and len(row.gold_answer) == 8
            assert isinstance(row.phase_label, str) and row.phase_label.startswith(
                "phase"
            )
            assert isinstance(row.chosen_formula, str) and len(row.chosen_formula) > 0

    def test_examples_have_input_and_output_values(
        self, all_rows: list[InvestigationRow]
    ) -> None:
        for row in all_rows[:10]:
            for example in row.examples:
                assert "input_value" in example
                assert "output_value" in example
                assert len(example["input_value"]) == 8
                assert len(example["output_value"]) == 8

    def test_known_fixture_row_00066667_is_present(
        self, all_rows: list[InvestigationRow]
    ) -> None:
        row = next((r for r in all_rows if r.id == "00066667"), None)
        assert row is not None
        assert row.chosen_formula == "XOR(SHL1(IN),NOT(SHL7(IN)))"
        assert row.target == "00110100"
        assert row.gold_answer == "10010111"
        assert row.phase_label == "phase2_binary"
        assert len(row.examples) == 8

    def test_known_fixture_row_0031df9c_is_present(
        self, all_rows: list[InvestigationRow]
    ) -> None:
        row = next((r for r in all_rows if r.id == "0031df9c"), None)
        assert row is not None
        assert row.chosen_formula == "ROTL6(IN)"
        assert row.phase_label == "phase1_base"

    def test_known_fixture_row_000b53cf_is_present(
        self, all_rows: list[InvestigationRow]
    ) -> None:
        row = next((r for r in all_rows if r.id == "000b53cf"), None)
        assert row is not None
        assert row.chosen_formula == "CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))"
        assert row.phase_label == "phase3_ternary"

    def test_known_fixture_row_fa3cd146_is_present(
        self, all_rows: list[InvestigationRow]
    ) -> None:
        row = next((r for r in all_rows if r.id == "fa3cd146"), None)
        assert row is not None
        assert " XOR " in row.chosen_formula
        assert row.phase_label == "phase5_residual"

    def test_default_path_loads_successfully(self) -> None:
        rows = load_investigation_rows()
        assert len(rows) > 0

    def test_missing_path_raises_file_not_found(self) -> None:
        with pytest.raises(FileNotFoundError):
            load_investigation_rows(Path("/nonexistent/path.jsonl"))
