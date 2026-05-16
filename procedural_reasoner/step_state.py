"""Semantic step-state records shared across rendering layers."""

from __future__ import annotations

from dataclasses import dataclass

from .candidates import VisibleCandidate


def _split_top_level_args(text: str) -> tuple[str, ...]:
    if not text:
        return ()

    args: list[str] = []
    current: list[str] = []
    depth = 0
    for char in text:
        if char == "," and depth == 0:
            arg = "".join(current).strip()
            if arg:
                args.append(arg)
            current = []
            continue
        if char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        current.append(char)

    tail = "".join(current).strip()
    if tail:
        args.append(tail)
    return tuple(args)


def _extract_source_expressions(expression: str) -> tuple[str, ...]:
    open_paren = expression.find("(")
    close_paren = expression.rfind(")")
    if open_paren < 0 or close_paren <= open_paren:
        return ()
    return _split_top_level_args(expression[open_paren + 1 : close_paren])


def _normalize_reference_name(source_expression: str) -> str:
    return source_expression


def _build_definition_identity(
    operator: str,
    amount: int | None,
) -> tuple[str, str, int | None, bool, tuple[str, ...]]:
    is_negated = operator.startswith("NOT_")
    base_operator = operator.removeprefix("NOT_")
    operator_key = f"{operator}_{amount}" if amount is not None else operator
    definition_key = operator_key
    definition_keys = (definition_key,)
    return base_operator, definition_key, amount, is_negated, definition_keys


@dataclass(frozen=True)
class StepIdentity:
    step_number: int
    token: str
    display_label: str


@dataclass(frozen=True)
class VisibleColumnRecord:
    column_id: str
    expression: str
    raw_expression: str
    rows: tuple[str, ...]
    produced_by_step_id: str
    consumed_node_ids: tuple[int, ...]
    source_column_ids: tuple[str, ...]
    creation_index: int
    diff_column_id: str


@dataclass(frozen=True)
class ReasoningStepRecord:
    step_id: str
    trace_snapshot: object
    observation_input: dict | None = None
    observation_output: dict | None = None
    candidate_input: dict | None = None
    candidate_output: dict | None = None
    deduction_input: dict | None = None
    deduction_output: dict | None = None
    materialized_column_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class CandidateRecord:
    candidate_id: str
    label: str
    expression: str
    raw_expression: str
    rows: tuple[str, ...]
    operator: str
    base_operator: str
    amount: int | None
    is_negated: bool
    definition_key: str
    definition_keys: tuple[str, ...]
    source_labels: tuple[str, ...]
    source_expressions: tuple[str, ...]
    is_on_formula: bool
    consumed_node_ids: tuple[int, ...]
    source_node_ids: tuple[int, ...]
    evidence_bundle: object | None = None


@dataclass(frozen=True)
class ObservationRecord:
    step: StepIdentity
    evidence_bundle: object


@dataclass(frozen=True)
class CandidateEvaluationRecord:
    candidate_id: str
    label: str
    expression: str
    summary: str
    observation_refs: tuple[str, ...]
    candidate_refs: tuple[str, ...]
    matched_examples: tuple[dict[str, object], ...]
    excluded_examples: tuple[dict[str, object], ...]
    exception_analysis: str
    implication_for_search: str


@dataclass(frozen=True)
class DeductionRecord:
    summary: str
    matched_examples: tuple[dict[str, object], ...]
    excluded_examples: tuple[dict[str, object], ...]
    exception_analysis: str
    implication_for_search: str
    materialized_candidate_ids: tuple[str, ...]


@dataclass(frozen=True)
class GroundedObservationRecord:
    entry_id: str
    kind: str
    name: str
    evidence_refs: tuple[str, ...]
    summary: str
    matched_examples: tuple[str, ...]
    excluded_examples: tuple[str, ...]
    exception_analysis: str
    implication_for_search: str


@dataclass(frozen=True)
class GroundedCandidateSummaryRecord:
    candidate_id: str
    label: str
    expression: str
    observation_refs: tuple[str, ...]
    candidate_refs: tuple[str, ...]
    summary: str
    matched_examples: tuple[str, ...]
    excluded_examples: tuple[str, ...]
    exception_analysis: str
    implication_for_search: str


@dataclass(frozen=True)
class GroundedDeductionSummaryRecord:
    summary: str
    matched_examples: tuple[str, ...]
    excluded_examples: tuple[str, ...]
    exception_analysis: str
    implication_for_search: str
    materialized_candidate_ids: tuple[str, ...]


@dataclass(frozen=True)
class GroundedMaterializedColumnRecord:
    column_id: str
    candidate_id: str
    expression: str
    source_column_ids: tuple[str, ...]
    diff_column_id: str
    target_value: str


@dataclass(frozen=True)
class GroundedStepSummaryRecord:
    step_id: str
    observations: tuple[GroundedObservationRecord, ...]
    candidate_summaries: tuple[GroundedCandidateSummaryRecord, ...]
    deduction_summary: GroundedDeductionSummaryRecord
    materialized_columns: tuple[GroundedMaterializedColumnRecord, ...]


@dataclass(frozen=True)
class GroundedProblemSummaryRecord:
    problem_id: str
    target_input: str
    step_summaries: tuple[GroundedStepSummaryRecord, ...]
    final_formula_summary: str
    target_evaluation_summary: str
    final_answer: str


@dataclass(frozen=True)
class RewriteStepRecord:
    step_id: str
    observations: str
    candidate_evaluation: str
    materialization_decision: str


@dataclass(frozen=True)
class RewriteRecord:
    target_problem: str
    steps: tuple[RewriteStepRecord, ...]
    formula_assembly: str
    final_answer: str
    raw_json: str


def build_step_identity(step_number: int) -> StepIdentity:
    token = f"Step_{step_number}"
    return StepIdentity(
        step_number=step_number,
        token=token,
        display_label=f"Step {step_number}",
    )


def build_candidate_record(
    candidate: VisibleCandidate,
    *,
    candidate_id: str,
    evidence_bundle: object | None = None,
) -> CandidateRecord:
    source_expressions = _extract_source_expressions(candidate.expression)
    base_operator, definition_key, amount, is_negated, definition_keys = (
        _build_definition_identity(candidate.operator, candidate.amount)
    )
    return CandidateRecord(
        candidate_id=candidate_id,
        label=candidate.label,
        expression=candidate.expression,
        raw_expression=candidate.raw_expression or candidate.expression,
        rows=tuple(candidate.rows),
        operator=candidate.operator,
        base_operator=base_operator,
        amount=amount,
        is_negated=is_negated,
        definition_key=definition_key,
        definition_keys=definition_keys,
        source_labels=tuple(
            _normalize_reference_name(source_expression)
            for source_expression in source_expressions
        ),
        source_expressions=tuple(
            _normalize_reference_name(source_expression)
            for source_expression in source_expressions
        ),
        is_on_formula=candidate.is_on_formula,
        consumed_node_ids=candidate.consumed_node_ids,
        source_node_ids=candidate.source_node_ids,
        evidence_bundle=evidence_bundle,
    )
