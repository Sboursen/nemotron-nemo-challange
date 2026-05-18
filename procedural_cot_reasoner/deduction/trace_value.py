"""Visible-trace-value helpers."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class VisibleTraceValue:
    candidate_id: str
    values: tuple[str, ...]
    mechanism_key: tuple[tuple[str, ...], str]
    matched_rows: tuple[str, ...]


def find_redundant_groups(trace_values: list[VisibleTraceValue]) -> list[list[str]]:
    groups: dict[tuple[tuple[str, ...], tuple[tuple[str, ...], str]], list[str]] = {}
    for trace_value in trace_values:
        groups.setdefault((trace_value.values, trace_value.mechanism_key), []).append(
            trace_value.candidate_id
        )
    return [
        candidate_ids for candidate_ids in groups.values() if len(candidate_ids) > 1
    ]


def has_distinct_visible_trace(
    candidate_trace: VisibleTraceValue,
    chosen_traces: list[VisibleTraceValue],
) -> bool:
    for chosen_trace in chosen_traces:
        if chosen_trace.mechanism_key != candidate_trace.mechanism_key:
            continue
        if chosen_trace.values != candidate_trace.values:
            continue
        if set(chosen_trace.matched_rows) & set(candidate_trace.matched_rows):
            return False
    return True
