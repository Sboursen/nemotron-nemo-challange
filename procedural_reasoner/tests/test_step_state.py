from __future__ import annotations

from dataclasses import asdict

from procedural_reasoner.candidates import VisibleCandidate
from procedural_reasoner.step_state import (
    build_candidate_record,
    build_step_identity,
    parse_compaction_record,
)


def test_step_identity_serializes_cleanly_and_uses_normalized_diff_keys() -> None:
    identity = build_step_identity(2)

    assert asdict(identity) == {
        "step_number": 2,
        "token": "Step_B",
        "display_label": "Step B",
        "diff_key": "Diff_Step_B_OUT",
    }


def test_step_identity_continues_past_z() -> None:
    assert build_step_identity(26).token == "Step_Z"
    assert build_step_identity(27).token == "Step_AA"
    assert build_step_identity(28).token == "Step_AB"


def test_candidate_record_carries_definition_identity_for_direct_step_sources() -> None:
    candidate = VisibleCandidate(
        label="SHR_2",
        expression="SHR_2(Step_A)",
        values=["00101100", "00001111", "?"],
        operator="SHR",
        amount=2,
        is_on_formula=True,
        consumed_node_ids=(3,),
        source_node_ids=(3,),
    )

    record = build_candidate_record(candidate)

    assert record.base_operator == "SHR"
    assert record.amount == 2
    assert record.is_negated is False
    assert record.definition_key == "SHR_2"
    assert record.definition_keys == ("SHR_2",)
    assert record.source_labels == ("Step_A",)
    assert record.source_expressions == ("Step_A",)


def test_candidate_record_carries_definition_identity_for_fused_unary_forms() -> None:
    candidate = VisibleCandidate(
        label="NOT_SHL_7",
        expression="NOT_SHL_7(IN)",
        values=["10101110", "00010010", "?"],
        operator="NOT_SHL",
        amount=7,
        is_on_formula=True,
        consumed_node_ids=(2, 3),
        source_node_ids=(2, 3),
    )

    record = build_candidate_record(candidate)

    assert record.base_operator == "SHL"
    assert record.amount == 7
    assert record.is_negated is True
    assert record.definition_key == "NOT_SHL_7"
    assert record.definition_keys == ("NOT_SHL_7",)
    assert record.source_labels == ("IN",)
    assert record.source_expressions == ("IN",)


def test_compaction_record_extracts_sections_and_validates_chosen_expression() -> None:
    markdown = """#### Observations
Stable lower bits are preserved.

#### Candidates
- `SHL_1` -> `SHL_1(IN)` (`strong`): Grounded fit.

#### Deduction
SHL_1 best explains the visible trace.

#### Chosen Candidate
`SHL_1(IN)`
"""

    record = parse_compaction_record(
        markdown,
        expected_chosen_expression="SHL_1(IN)",
    )

    assert asdict(record) == {
        "observations": "Stable lower bits are preserved.",
        "candidates": "- `SHL_1` -> `SHL_1(IN)` (`strong`): Grounded fit.",
        "deduction": "SHL_1 best explains the visible trace.",
        "chosen_expression": "SHL_1(IN)",
        "raw_markdown": markdown,
    }


def test_compaction_record_rejects_legacy_candidate_evaluations_heading() -> None:
    markdown = """#### Observations
Stable lower bits are preserved.

#### Candidate Evaluations
- `SHL_1` -> `SHL_1(IN)` (`strong`): Grounded fit.

#### Deduction
SHL_1 best explains the visible trace.

#### Chosen Candidate
`SHL_1(IN)`
"""

    try:
        parse_compaction_record(markdown, expected_chosen_expression="SHL_1(IN)")
    except ValueError as exc:
        assert "observations, candidates, deduction, and chosen sections" in str(exc)
    else:
        raise AssertionError("legacy compaction heading should be rejected")
