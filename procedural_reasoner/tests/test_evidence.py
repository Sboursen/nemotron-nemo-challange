from __future__ import annotations

from dataclasses import asdict

from procedural_reasoner.evidence import (
    build_candidate_evidence_bundle,
    build_observation_evidence_bundle,
    build_trace_snapshot,
)
from procedural_reasoner.step_state import build_step_identity, VisibleColumnRecord


def _col(name: str, values: list[str], idx: int = 1) -> VisibleColumnRecord:
    return VisibleColumnRecord(
        column_id=name,
        expression=f"{name}(IN)",
        raw_expression=f"{name}(IN)",
        rows=tuple(values),
        produced_by_step_id="Step_1",
        consumed_node_ids=(idx,),
        source_column_ids=("IN",),
        creation_index=idx,
        diff_column_id=f"Diff_{name}_X_OUT",
    )


def test_trace_snapshot_builds_semantic_columns_and_normalized_diff_keys() -> None:
    snapshot = build_trace_snapshot(
        build_step_identity(2),
        in_values=["10110001", "11110000", "10101010"],
        out_values=["00000000", "00000001", "?"],
        materialized_columns=[_col("Col_1", ["00000000", "00000011", "?"])],
        example_count=2,
    )

    assert [column.key for column in snapshot.visible_columns] == [
        "IN",
        "OUT",
        "Col_1",
    ]
    assert [column.kind for column in snapshot.visible_columns] == [
        "input",
        "output",
        "derived",
    ]
    assert [column.key for column in snapshot.diff_columns] == ["Diff_Col_1_X_OUT"]
    assert snapshot.diff_columns[0].values == ("00000000", "00000010", "?")


def test_trace_snapshot_represents_exact_and_near_row_patterns_structurally() -> None:
    snapshot = build_trace_snapshot(
        build_step_identity(2),
        in_values=["10110001", "11110000", "10101010"],
        out_values=["00000000", "00000001", "?"],
        materialized_columns=[_col("Col_1", ["00000000", "00000011", "?"])],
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
        materialized_columns=[_col("Col_1", ["00000000", "00000011", "?"])],
        example_count=2,
    )

    serialized = asdict(snapshot)
    assert serialized["step"]["token"] == "Step_1"
    assert serialized["diff_columns"][0]["key"] == "Diff_Col_1_X_OUT"
    assert serialized["diff_columns"][0]["exact_row_pattern"] == {
        "kind": "exact",
        "row_indices": (0,),
    }


def test_observation_evidence_bundle_extracts_structured_patterns_and_relations() -> (
    None
):
    snapshot = build_trace_snapshot(
        build_step_identity(1),
        in_values=["10110001", "11110000", "10101010"],
        out_values=["00000000", "00000000", "?"],
        materialized_columns=[_col("Col_1", ["00000000", "00000000", "?"])],
        example_count=2,
    )

    bundle = build_observation_evidence_bundle(snapshot)

    assert bundle.pattern_definitions[0].pattern_id == "P1"
    assert bundle.pattern_definitions[0].target_column == "OUT"
    assert bundle.pattern_definitions[0].matched_examples[0].row_id == "Row_0"
    assert bundle.relation_evidence[0].relation_id == "R1"
    assert bundle.relation_evidence[0].source_column == "Col_1"
    assert bundle.relation_evidence[0].target_column == "OUT"
    assert bundle.relation_evidence[0].exact_rows == (0, 1)


def test_candidate_evidence_bundle_keeps_local_and_observation_namespaces_separate() -> (
    None
):
    snapshot = build_trace_snapshot(
        build_step_identity(1),
        in_values=["10110001", "11110000", "10101010"],
        out_values=["00000000", "00000000", "?"],
        materialized_columns=[_col("Col_1", ["00000000", "00000000", "?"])],
        example_count=2,
    )
    observation_bundle = build_observation_evidence_bundle(snapshot)

    candidate_bundle = build_candidate_evidence_bundle(
        candidate_label="SHL_1",
        candidate_expression="SHL_1(IN)",
        candidate_values=["00000000", "00000000", "?"],
        in_values=["10110001", "11110000", "10101010"],
        out_values=["00000000", "00000000", "?"],
        materialized_columns=[_col("Col_1", ["00000000", "00000000", "?"])],
        example_count=2,
        observation_bundle=observation_bundle,
    )

    assert candidate_bundle.pattern_definitions[0].pattern_id == "CP1"
    assert candidate_bundle.relation_evidence[0].relation_id == "CR1"
    assert all(ref[0] in {"P", "R"} for ref in candidate_bundle.observation_refs)
    assert "R1" in candidate_bundle.observation_refs


def test_evidence_bundles_serialize_cleanly() -> None:
    snapshot = build_trace_snapshot(
        build_step_identity(1),
        in_values=["10110001", "11110000", "10101010"],
        out_values=["00000000", "00000000", "?"],
        materialized_columns=[_col("Col_1", ["00000000", "00000000", "?"])],
        example_count=2,
    )

    observation_bundle = build_observation_evidence_bundle(snapshot)
    candidate_bundle = build_candidate_evidence_bundle(
        candidate_label="SHL_1",
        candidate_expression="SHL_1(IN)",
        candidate_values=["00000000", "00000000", "?"],
        in_values=["10110001", "11110000", "10101010"],
        out_values=["00000000", "00000000", "?"],
        materialized_columns=[_col("Col_1", ["00000000", "00000000", "?"])],
        example_count=2,
        observation_bundle=observation_bundle,
    )

    observation_payload = asdict(observation_bundle)
    candidate_payload = asdict(candidate_bundle)
    assert observation_payload["pattern_definitions"][0]["pattern_id"] == "P1"
    assert observation_payload["relation_evidence"][0]["relation_id"] == "R1"
    assert candidate_payload["pattern_definitions"][0]["pattern_id"] == "CP1"
    assert candidate_payload["relation_evidence"][0]["relation_id"] == "CR1"


def test_observation_evidence_bundles_for_step_1_contain_no_diff_columns() -> None:
    snapshot = build_trace_snapshot(
        build_step_identity(1),
        in_values=["10110001", "11110000", "10101010"],
        out_values=["00000000", "00000000", "?"],
        materialized_columns=[],
        example_count=2,
    )
    bundle = build_observation_evidence_bundle(snapshot)
    assert len(bundle.relation_evidence) == 0
    assert len(snapshot.diff_columns) == 0


def test_candidate_evidence_bundles_compare_against_out_and_visible_columns() -> None:
    snapshot = build_trace_snapshot(
        build_step_identity(2),
        in_values=["10110001", "11110000", "10101010"],
        out_values=["00000000", "00000000", "?"],
        materialized_columns=[
            _col("Col_1", ["00000000", "00000000", "?"], idx=1),
            _col("Col_2", ["11111111", "11111111", "?"], idx=2),
        ],
        example_count=2,
    )
    observation_bundle = build_observation_evidence_bundle(snapshot)

    candidate_bundle = build_candidate_evidence_bundle(
        candidate_label="SHL_1",
        candidate_expression="SHL_1(IN)",
        candidate_values=["00000000", "00000000", "?"],
        in_values=["10110001", "11110000", "10101010"],
        out_values=["00000000", "00000000", "?"],
        materialized_columns=[
            _col("Col_1", ["00000000", "00000000", "?"], idx=1),
            _col("Col_2", ["11111111", "11111111", "?"], idx=2),
        ],
        example_count=2,
        observation_bundle=observation_bundle,
    )

    relation_targets = [
        evidence.target_column for evidence in candidate_bundle.relation_evidence
    ]
    assert relation_targets == ["OUT", "Col_1", "Col_2"]
