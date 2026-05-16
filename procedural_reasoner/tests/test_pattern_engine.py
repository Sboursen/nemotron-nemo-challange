from __future__ import annotations

from procedural_reasoner.pattern_engine import extract_patterns, select_patterns


def test_select_patterns_keeps_widest_out_mapping() -> None:
    patterns = extract_patterns(
        {
            "IN": ["10011011", "01111011"],
            "OUT": ["10101011", "10110111"],
        },
        example_count=2,
    )

    selected = select_patterns(patterns, target_column="OUT")
    same_position_mappings = {
        pattern.bit_mapping
        for pattern in selected
        if pattern.pattern_type == "same_position_slice_equality"
        and pattern.source_column == "IN"
        and pattern.target_column == "OUT"
    }

    assert "IN b5..b3 -> OUT b2..b0" in same_position_mappings
    assert "IN b4..b3 -> OUT b1..b0" not in same_position_mappings
    assert "IN b5..b4 -> OUT b2..b1" not in same_position_mappings
    assert all(pattern.target_column == "OUT" for pattern in selected)


def test_select_patterns_keeps_candidate_focused_patterns() -> None:
    candidate = "ROTL_5(IN)"
    patterns = extract_patterns(
        {
            "IN": ["10011011", "01111011"],
            "OUT": ["10101011", "10110111"],
            candidate: ["01110011", "01101111"],
        },
        example_count=2,
    )

    selected = select_patterns(
        patterns,
        required_columns={candidate},
        target_column="OUT",
    )

    assert selected
    assert all(
        candidate in {pattern.source_column, pattern.target_column}
        for pattern in selected
    )
    assert all(pattern.target_column == "OUT" for pattern in selected)
    assert all(pattern.source_column != "IN" for pattern in selected)
