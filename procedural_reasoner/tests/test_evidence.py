from __future__ import annotations

from dataclasses import asdict

from procedural_reasoner.evidence import build_trace_snapshot
from procedural_reasoner.step_state import build_step_identity


def test_trace_snapshot_builds_semantic_columns_and_normalized_diff_keys() -> None:
    snapshot = build_trace_snapshot(
        build_step_identity(2),
        in_values=["10110001", "11110000", "10101010"],
        out_values=["00000000", "00000001", "?"],
        previous_steps={"Step_A": ["00000000", "00000011", "?"]},
        example_count=2,
    )

    assert [column.key for column in snapshot.visible_columns] == [
        "IN",
        "OUT",
        "Step_A",
    ]
    assert [column.key for column in snapshot.diff_columns] == ["Diff_Step_A_OUT"]
    assert snapshot.diff_columns[0].values == ("00000000", "00000010", "?")


def test_trace_snapshot_represents_exact_and_near_row_patterns_structurally() -> None:
    snapshot = build_trace_snapshot(
        build_step_identity(2),
        in_values=["10110001", "11110000", "10101010"],
        out_values=["00000000", "00000001", "?"],
        previous_steps={"Step_A": ["00000000", "00000011", "?"]},
        example_count=2,
    )

    diff = snapshot.diff_columns[0]
    assert diff.analysis.exact_row_indices == (0,)
    assert diff.analysis.near_row_indices_1 == (1,)
    assert diff.analysis.near_row_indices_2 == ()
    assert diff.exact_row_pattern.kind == "exact"
    assert diff.exact_row_pattern.row_indices == (0,)
    assert diff.near_row_pattern_1.kind == "near_1"
    assert diff.near_row_pattern_1.row_indices == (1,)


def test_trace_snapshot_serializes_cleanly() -> None:
    snapshot = build_trace_snapshot(
        build_step_identity(1),
        in_values=["10110001", "11110000", "10101010"],
        out_values=["00000000", "00000001", "?"],
        previous_steps={"Step_A": ["00000000", "00000011", "?"]},
        example_count=2,
    )

    serialized = asdict(snapshot)
    assert serialized["step"]["token"] == "Step_A"
    assert serialized["diff_columns"][0]["key"] == "Diff_Step_A_OUT"
    assert serialized["diff_columns"][0]["exact_row_pattern"] == {
        "kind": "exact",
        "row_indices": (0,),
    }
