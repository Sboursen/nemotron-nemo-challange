"""Role-blind candidate evaluation."""

from __future__ import annotations

from ..contracts.schemas import (
    CandidateExcludedExample,
    CandidateMatchedExample,
    CandidateOutput,
    CandidateRecord,
    ObservationOutput,
)
from ..core.bit_ops import xor_bits
from ..core.expressions import parse_expression
from ..core.evaluator import Evaluator
from .attachment import augment_refs_from_shared_claims, build_observation_refs
from .local_evidence import build_candidate_local_records
from .plan import CandidateFitAssessment, CandidatePlan


def _candidate_source_column_ids(expression: str) -> list[str]:
    try:
        return list(parse_expression(expression).arguments)
    except ValueError:
        return []


def _describe_fit_behavior(matched_rows: list[str], excluded_rows: list[str]) -> str:
    if matched_rows and not excluded_rows:
        if len(matched_rows) == 1:
            return f"matches OUT on {matched_rows[0]}"
        return f"matches OUT on {', '.join(matched_rows)}"
    if excluded_rows and not matched_rows:
        if len(excluded_rows) == 1:
            return f"differs from OUT on {excluded_rows[0]}"
        return f"differs from OUT on {', '.join(excluded_rows)}"
    return f"matches OUT on {', '.join(matched_rows)}; differs on {', '.join(excluded_rows)}"


def _describe_materialization_value(
    matched_rows: list[str], excluded_rows: list[str]
) -> str:
    if matched_rows and not excluded_rows:
        return "would preserve a clean visible-row match"
    if len(excluded_rows) == 1:
        return "would preserve a useful near-match for next-step comparison"
    if matched_rows:
        return "would expose a partially aligned intermediate for comparison"
    return "would expose a contradiction-heavy intermediate"


def _evaluate_candidate_values(
    *, evaluator: Evaluator, expression: str, row_count: int, candidate_id: str
) -> list[str]:
    try:
        candidate_values = evaluator.evaluate(expression, step_label=None)
    except Exception as exc:  # pragma: no cover - exercised via tests with monkeypatch
        raise RuntimeError(
            f"Failed to evaluate candidate {candidate_id} expression '{expression}'"
        ) from exc
    if len(candidate_values) != row_count:
        raise RuntimeError(
            f"Candidate {candidate_id} expression '{expression}' returned {len(candidate_values)} rows; expected {row_count}"
        )
    return candidate_values


def evaluate_candidates(
    *,
    candidate_plans: list[CandidatePlan],
    observation: ObservationOutput,
    columns: dict[str, list[str]],
    example_count: int,
) -> tuple[CandidateOutput, list[CandidateFitAssessment]]:
    evaluator = Evaluator(columns["IN"])
    for name, values in columns.items():
        if name != "IN":
            evaluator.state[name] = values
    out_values = columns["OUT"]

    candidates: list[CandidateRecord] = []
    candidate_pattern_records = []
    candidate_relation_records = []
    assessments: list[CandidateFitAssessment] = []
    local_counter = 1

    for plan in candidate_plans:
        candidate_values = _evaluate_candidate_values(
            evaluator=evaluator,
            expression=plan.expression,
            row_count=len(out_values),
            candidate_id=plan.candidate_id,
        )

        matched_rows: list[str] = []
        excluded_rows: list[str] = []
        matched_examples: list[CandidateMatchedExample] = []
        excluded_examples: list[CandidateExcludedExample] = []
        visible_trace_value: list[str] = []
        target_value = (
            candidate_values[example_count]
            if example_count < len(candidate_values)
            else None
        )
        for row_index in range(example_count):
            row_id = f"Row_{row_index}"
            candidate_value = candidate_values[row_index]
            target_value = out_values[row_index]
            visible_trace_value.append(candidate_value)
            if candidate_value == target_value:
                matched_rows.append(row_id)
                if len(matched_examples) < 3:
                    matched_examples.append(
                        CandidateMatchedExample(
                            row_id=row_id,
                            candidate_value=candidate_value,
                            target_value=target_value,
                            why_it_matches="candidate output equals OUT on this visible row",
                        )
                    )
            else:
                excluded_rows.append(row_id)
                if len(excluded_examples) < 2:
                    diff = (
                        xor_bits(candidate_value, target_value)
                        if len(candidate_value) == 8 and len(target_value) == 8
                        else "?"
                    )
                    excluded_examples.append(
                        CandidateExcludedExample(
                            row_id=row_id,
                            candidate_value=candidate_value,
                            target_value=target_value,
                            why_it_fails=f"candidate differs from OUT with xor diff {diff}",
                        )
                    )

        observation_refs = build_observation_refs(
            seed_refs=plan.seed_refs,
            observation=observation,
        )
        observation_refs = augment_refs_from_shared_claims(
            current_refs=observation_refs,
            observation=observation,
            source_column_ids=_candidate_source_column_ids(plan.expression),
            expression=plan.expression,
            matched_rows=matched_rows,
            excluded_rows=excluded_rows,
        )
        new_pattern_records, new_relation_records, candidate_refs, local_counter = (
            build_candidate_local_records(
                candidate_id=plan.candidate_id,
                candidate_value_rows=candidate_values,
                out_values=out_values,
                matched_rows=matched_rows,
                excluded_rows=excluded_rows,
                matched_examples=matched_examples,
                excluded_examples=excluded_examples,
                counter=local_counter,
            )
        )
        candidate_pattern_records.extend(new_pattern_records)
        candidate_relation_records.extend(new_relation_records)

        if excluded_rows:
            fit_classification = (
                "near_fit" if len(excluded_rows) == 1 else "partial_fit"
            )
        else:
            fit_classification = "strong_fit"
        fit_explanation = _describe_fit_behavior(matched_rows, excluded_rows)
        candidates.append(
            CandidateRecord(
                candidate_id=plan.candidate_id,
                label=plan.label,
                expression=plan.expression,
                seed_refs=plan.seed_refs,
                observation_refs=observation_refs,
                candidate_refs=candidate_refs,
                matched_rows=matched_rows,
                excluded_rows=excluded_rows,
                matched_examples=matched_examples,
                excluded_examples=excluded_examples,
                symbolic_relation="candidate behavior is compared row-by-row against OUT",
                fit_explanation=fit_explanation,
                materialization_value=_describe_materialization_value(
                    matched_rows, excluded_rows
                ),
            )
        )
        assessments.append(
            CandidateFitAssessment(
                candidate_id=plan.candidate_id,
                fit_classification=fit_classification,
                visible_trace_value=tuple(visible_trace_value),
                target_value=target_value,
                matched_rows=tuple(matched_rows),
                excluded_rows=tuple(excluded_rows),
                candidate_ref_ids=tuple(candidate_refs),
            )
        )
    return (
        CandidateOutput(
            step_id=observation.step_id,
            candidate_pattern_records=candidate_pattern_records,
            candidate_relation_records=candidate_relation_records,
            candidates=candidates,
        ),
        assessments,
    )
