"""Candidate-local public evidence builders."""

from __future__ import annotations

from ..contracts import ids
from ..contracts.schemas import (
    CandidateExcludedExample,
    CandidateMatchedExample,
    CandidatePatternRecord,
    CandidateRelationRecord,
)


def build_candidate_local_records(
    *,
    candidate_id: str,
    candidate_value_rows: list[str],
    out_values: list[str],
    matched_rows: list[str],
    excluded_rows: list[str],
    matched_examples: list[CandidateMatchedExample],
    excluded_examples: list[CandidateExcludedExample],
    counter: int,
) -> tuple[list[CandidatePatternRecord], list[CandidateRelationRecord], list[str], int]:
    pattern_id = ids.make_candidate_pattern_id(counter)
    counter += 1
    relation_id = ids.make_candidate_relation_id(counter)
    counter += 1
    pattern_record = CandidatePatternRecord(
        pattern_id=pattern_id,
        candidate_id=candidate_id,
        supported_rows=matched_rows,
        excluded_rows=excluded_rows,
        matched_examples=matched_examples,
        excluded_examples=excluded_examples,
        pattern_text=(
            "candidate reproduces the visible OUT behavior on the supported rows"
            if matched_rows
            else "candidate does not reproduce any visible OUT rows"
        ),
    )
    relation_record = CandidateRelationRecord(
        relation_id=relation_id,
        candidate_id=candidate_id,
        supported_rows=matched_rows,
        excluded_rows=excluded_rows,
        matched_examples=matched_examples,
        excluded_examples=excluded_examples,
        relation_text=(
            "candidate output is compared directly against OUT across the visible rows"
        ),
    )
    return (
        [pattern_record],
        [relation_record],
        [pattern_id, relation_id],
        counter,
    )
