"""Deterministic example selection helpers for observation artifacts."""

from __future__ import annotations

from ..contracts.schemas import ObservationExcludedExample, ObservationMatchedExample


def build_observation_examples(
    *,
    source_column_ids: list[str],
    target_column_id: str,
    supported_rows: list[str],
    excluded_rows: list[str],
    columns: dict[str, list[str]],
    note: str,
) -> tuple[list[ObservationMatchedExample], list[ObservationExcludedExample]]:
    matched_examples = [
        ObservationMatchedExample(
            row_id=row_id,
            source_values={
                column_id: columns[column_id][_row_index(row_id)]
                for column_id in source_column_ids
            },
            target_value=columns[target_column_id][_row_index(row_id)],
            observed_bits="visible row support",
            note=note,
        )
        for row_id in supported_rows[:3]
    ]
    excluded_examples = [
        ObservationExcludedExample(
            row_id=row_id,
            source_values={
                column_id: columns[column_id][_row_index(row_id)]
                for column_id in source_column_ids
            },
            target_value=columns[target_column_id][_row_index(row_id)],
            observed_bits="visible row contradiction",
            note=note,
        )
        for row_id in excluded_rows[:2]
    ]
    return matched_examples, excluded_examples


def _row_index(row_id: str) -> int:
    return int(row_id.split("_", 1)[1])
