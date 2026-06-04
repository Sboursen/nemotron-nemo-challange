"""Public proof DTO construction and stable serialization."""

from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass, replace
from typing import Any, Mapping

from reasoners.bit_manipulation.calculation import (
    BitCalculationResult,
    ComputedColumn,
    FinalAnswerPath,
    TargetFormulaReplay,
    build_bit_calculation,
)
from reasoners.bit_manipulation.disclosure import validate_public_disclosure
from reasoners.bit_manipulation.formula import replay_formula
from reasoners.bit_manipulation.input import (
    BitInvestigationProblem,
    normalize_bit_investigation_input,
)
from reasoners.bit_manipulation.patterns import (
    OperationHypothesis,
    PatternEvidenceBuilder,
    SourceVisibility,
)
from reasoners.bit_manipulation.trace import (
    ColumnJustificationCard,
    ColumnPlanNode,
    VisibleTraceDelta,
    build_column_trace,
)
from reasoners.bit_manipulation.validation import (
    ColumnComparison,
    LocalStructuralEvidence,
    OperationPatternValidation,
    RootOutputValidation,
    RootOutputValidationTarget,
    RootOutcome,
    StepCandidateFrontierValidation,
    ValidationEvidenceBuilder,
    visible_values_by_column,
)


@dataclass(frozen=True)
class BitProofRow:
    dto_kind: str
    row_id: str
    row_role: str
    input_value: str
    output_value: str | None


@dataclass(frozen=True)
class VisibleObservationRoleBinding:
    dto_kind: str
    source_roles: Mapping[str, str]
    target_role: str


@dataclass(frozen=True)
class VisiblePatternSliceEvidence:
    dto_kind: str
    evidence_ref: str
    observation_id: str
    row_id: str
    visible_source_refs: tuple[str, ...]
    visible_target_ref: str
    bit_labels: tuple[str, ...]
    source_bits_by_ref: Mapping[str, tuple[str, ...]]
    target_bits: tuple[str, ...]
    relation: str


@dataclass(frozen=True)
class VisiblePatternBitEvidence:
    dto_kind: str
    evidence_ref: str
    observation_id: str
    row_id: str
    bit_label: str
    visible_source_refs: tuple[str, ...]
    visible_target_ref: str
    source_bits_by_ref: Mapping[str, str]
    target_bit: str
    relation: str


@dataclass(frozen=True)
class VisiblePatternObservation:
    dto_kind: str
    observation_id: str
    step_id: str
    visible_columns_before: tuple[str, ...]
    family: str
    visible_sources: tuple[str, ...]
    visible_target: str
    role_binding: VisibleObservationRoleBinding
    public_evidence_slices: tuple[VisiblePatternSliceEvidence, ...]
    public_evidence_bits: tuple[VisiblePatternBitEvidence, ...]


@dataclass(frozen=True)
class OperationIntroduction:
    dto_kind: str
    introduction_id: str
    step_id: str
    column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    linked_observation_ids: tuple[str, ...]
    signature_match: str | None
    introduction_role: str


@dataclass(frozen=True)
class Materialization:
    dto_kind: str
    step_id: str
    candidate_id: str
    column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    hypothesis: OperationHypothesis
    operation_introduction: OperationIntroduction | None
    computed_column: ComputedColumn
    validation: ColumnValidation
    visible_trace_delta: VisibleTraceDelta


@dataclass(frozen=True)
class BitProofStep:
    dto_kind: str
    step_id: str
    visible_columns_before: tuple[str, ...]
    candidate_frontier_validation: StepCandidateFrontierValidation | None
    materializations: tuple[Materialization, ...]
    visible_columns_after: tuple[str, ...]


@dataclass(frozen=True)
class ProofValidationSummary:
    dto_kind: str
    root_column_id: str
    root_comparison_id: str
    support_row_count: int
    all_support_rows_match: bool
    mismatched_support_rows: tuple[str, ...]
    query_row_evaluated: bool
    final_answer_locked: bool
    disclosure_validated: bool
    evidence_id_count_by_family: Mapping[str, int]
    support_level_counts: Mapping[str, int]
    omitted_public_evidence_counts: Mapping[str, int]
    validation_warnings: tuple[str, ...]


@dataclass(frozen=True)
class ComputationValidation:
    dto_kind: str
    source_visibility: SourceVisibility
    computed_rows: tuple[Any, ...]
    all_support_rows_computed: bool
    query_row_computed: bool


@dataclass(frozen=True)
class ColumnValidation:
    dto_kind: str
    candidate_id: str
    column_id: str | None
    expression: str
    is_root_column: bool
    computation: ComputationValidation
    local_structural_evidence: tuple[LocalStructuralEvidence, ...]
    comparisons: tuple[ColumnComparison, ...]
    composition_evidence_refs: tuple[str, ...]
    operation_pattern_validation: OperationPatternValidation | None
    root_output_validation_target: RootOutputValidationTarget | None
    root_output_validation: RootOutputValidation | None
    root_outcome: RootOutcome | None


@dataclass(frozen=True)
class BitProofDTO:
    dto_kind: str
    problem_id: str
    support_rows: tuple[BitProofRow, ...]
    query_row: BitProofRow
    column_plan: tuple[ColumnPlanNode, ...]
    steps: tuple[BitProofStep, ...]
    root_column_id: str
    target_formula_replay: TargetFormulaReplay
    final_answer_path: FinalAnswerPath
    final_answer: str
    validation_summary: ProofValidationSummary


def build_bit_manipulation_proof_dto(problem: object) -> BitProofDTO:
    normalized = normalize_bit_investigation_input(problem)
    replay_formula(normalized)
    trace = build_column_trace(normalized)
    calculation = build_bit_calculation(normalized, trace)
    dto = _build_public_dto(normalized, calculation, trace.visible_trace_deltas)
    validate_public_disclosure(dto)
    return dto


def serialize_bit_proof_dto(dto: BitProofDTO) -> dict[str, Any]:
    payload = _serialize(dto)
    if not isinstance(payload, dict):
        raise TypeError("BitProofDTO serialization did not produce a dict.")
    return payload


def _build_public_dto(
    problem: BitInvestigationProblem,
    calculation: BitCalculationResult,
    deltas: tuple[VisibleTraceDelta, ...],
) -> BitProofDTO:
    support_rows = tuple(
        BitProofRow(
            dto_kind="public",
            row_id=example.row_id,
            row_role="support",
            input_value=example.input_value,
            output_value=example.output_value,
        )
        for example in problem.examples
    )
    query_row = BitProofRow(
        dto_kind="public",
        row_id="Query_Row",
        row_role="query",
        input_value=problem.target_input,
        output_value=None,
    )
    steps = _build_steps(problem, calculation, deltas)
    root_comparison_id = _root_comparison_id(
        steps, calculation.root_validation.root_column_id
    )
    evidence_id_counts = _evidence_id_count_by_family(steps)
    support_level_counts = _support_level_counts(steps)
    return BitProofDTO(
        dto_kind="public",
        problem_id=problem.id,
        support_rows=support_rows,
        query_row=query_row,
        column_plan=calculation.column_plan,
        steps=steps,
        root_column_id=calculation.root_validation.root_column_id,
        target_formula_replay=calculation.target_formula_replay,
        final_answer_path=calculation.final_answer_path,
        final_answer=calculation.final_answer,
        validation_summary=ProofValidationSummary(
            dto_kind="public",
            root_column_id=calculation.root_validation.root_column_id,
            root_comparison_id=root_comparison_id,
            support_row_count=len(problem.examples),
            all_support_rows_match=calculation.root_validation.all_support_rows_match,
            mismatched_support_rows=calculation.root_validation.mismatched_support_rows,
            query_row_evaluated=calculation.root_validation.query_row_evaluated,
            final_answer_locked=True,
            disclosure_validated=True,
            evidence_id_count_by_family=evidence_id_counts,
            support_level_counts=support_level_counts,
            omitted_public_evidence_counts={},
            validation_warnings=(),
        ),
    )


def _build_steps(
    problem: BitInvestigationProblem,
    calculation: BitCalculationResult,
    deltas: tuple[VisibleTraceDelta, ...],
) -> tuple[BitProofStep, ...]:
    computed_by_column = {
        column.column_id: column for column in calculation.computed_columns
    }
    delta_by_column = {delta.added_column_id: delta for delta in deltas}
    evidence_builder = PatternEvidenceBuilder(
        support_row_count=sum(
            1
            for row in calculation.computed_columns[0].row_values
            if not row.is_query_row
        )
        if calculation.computed_columns
        else 0
    )
    validation_builder = ValidationEvidenceBuilder(problem)
    visible_values = visible_values_by_column(calculation.computed_columns)
    steps: list[BitProofStep] = []
    step_ids = tuple(dict.fromkeys(node.step_id for node in calculation.column_plan))
    for step_id in step_ids:
        nodes = tuple(
            node for node in calculation.column_plan if node.step_id == step_id
        )
        materializations: list[Materialization] = []
        step_computed_by_candidate: dict[str, ComputedColumn] = {}
        for index, node in enumerate(nodes, start=1):
            computed_column = computed_by_column[node.column_id]
            candidate_id = f"candidate_{index}"
            step_computed_by_candidate[candidate_id] = computed_column

        frontier = validation_builder.step_frontier(
            step_id=step_id,
            step_columns=step_computed_by_candidate,
            visible_columns_before=delta_by_column[
                nodes[0].column_id
            ].visible_columns_before,
            visible_values_by_column=visible_values,
            column_plan=calculation.column_plan,
        )
        for index, node in enumerate(nodes, start=1):
            computed_column = computed_by_column[node.column_id]
            candidate_id = f"candidate_{index}"
            target_out_visible = node.is_root or step_id in {"Step_2", "Step_3"}
            hypothesis = evidence_builder.build_hypothesis(
                step_id=step_id,
                candidate_id=candidate_id,
                column=computed_column,
                visible_columns_before=delta_by_column[
                    node.column_id
                ].visible_columns_before,
                visible_target_ref="OUT" if target_out_visible else None,
                visible_target_values_by_row=_support_out_by_row(problem)
                if target_out_visible
                else None,
            )
            validation = _column_validation(
                candidate_id=candidate_id,
                computed_column=computed_column,
                source_visibility=hypothesis.source_visibility,
                is_root_column=node.is_root,
                operation_introduction_ref=_operation_introduction_id(hypothesis),
                visible_observations=hypothesis.visible_pattern_observations,
                visible_columns_before=delta_by_column[
                    node.column_id
                ].visible_columns_before,
                visible_values_by_column=visible_values,
                same_frontier=step_computed_by_candidate,
                composition_evidence_refs=_composition_refs_for_candidate(
                    frontier, candidate_id
                ),
                validation_builder=validation_builder,
            )
            hypothesis = replace(
                hypothesis,
                validation_ref=validation.local_structural_evidence[0].evidence_id,
                evidence_refs=(
                    *hypothesis.evidence_refs,
                    *(e.evidence_id for e in validation.local_structural_evidence),
                    *(c.comparison_id for c in validation.comparisons),
                    *validation.composition_evidence_refs,
                ),
            )
            operation_introduction = _operation_introduction(
                step_id=step_id,
                node=node,
                hypothesis=hypothesis,
            )
            visible_trace_delta = replace(
                delta_by_column[node.column_id],
                column_justification_card=_column_justification_card(
                    node=node,
                    computed_column=computed_column,
                    hypothesis=hypothesis,
                    operation_introduction=operation_introduction,
                    validation=validation,
                ),
            )
            materializations.append(
                Materialization(
                    dto_kind="public",
                    step_id=step_id,
                    candidate_id=candidate_id,
                    column_id=node.column_id,
                    expression=node.expression,
                    operator=node.operator,
                    source_refs=node.source_refs,
                    hypothesis=hypothesis,
                    operation_introduction=operation_introduction,
                    computed_column=computed_column,
                    validation=validation,
                    visible_trace_delta=visible_trace_delta,
                )
            )
        materializations = tuple(materializations)
        first_delta = materializations[0].visible_trace_delta
        last_delta = materializations[-1].visible_trace_delta
        steps.append(
            BitProofStep(
                dto_kind="public",
                step_id=step_id,
                visible_columns_before=first_delta.visible_columns_before,
                candidate_frontier_validation=frontier,
                materializations=materializations,
                visible_columns_after=last_delta.visible_columns_after,
            )
        )
    return tuple(steps)


def _column_justification_card(
    *,
    node: ColumnPlanNode,
    computed_column: ComputedColumn,
    hypothesis: OperationHypothesis,
    operation_introduction: OperationIntroduction | None,
    validation: ColumnValidation,
) -> ColumnJustificationCard:
    linked_observation_ids = tuple(
        observation.observation_id
        for observation in hypothesis.visible_pattern_observations
    )
    visible_observation_evidence_refs = tuple(
        evidence.evidence_ref
        for observation in hypothesis.visible_pattern_observations
        for evidence in (
            *observation.public_evidence_slices,
            *observation.public_evidence_bits,
        )
    )
    operation_pattern_validation_refs = None
    if validation.operation_pattern_validation is not None:
        column_number = node.column_id.removeprefix("Col_")
        operation_pattern_validation_refs = {
            "target_id": f"OPVT_{column_number}",
            "result_id": f"OPVR_{column_number}",
            "operation_introduction_ref": (
                validation.operation_pattern_validation.target.operation_introduction_ref
            ),
            "target_column_id": validation.operation_pattern_validation.target.column_id,
            "linked_observation_ids": (
                validation.operation_pattern_validation.target.linked_observation_ids
            ),
            "result_operation_introduction_ref": (
                validation.operation_pattern_validation.result.operation_introduction_ref
            ),
        }
    root_output_validation_refs = None
    if validation.root_output_validation_target is not None:
        column_number = node.column_id.removeprefix("Col_")
        root_output_validation_refs = {
            "target_id": f"ROVT_{column_number}",
            "result_id": f"ROVR_{column_number}",
            "root_column_id": validation.root_output_validation_target.root_column_id,
            "visible_target_ref": (
                validation.root_output_validation_target.visible_target_ref
            ),
            "comparison_ref": validation.root_output_validation.comparison_id
            if validation.root_output_validation is not None
            else None,
        }
    return ColumnJustificationCard(
        dto_kind="public",
        column_id=node.column_id,
        expression=node.expression,
        expression_ref=f"column_plan:{node.column_id}:expression",
        operator=node.operator,
        operator_ref=f"column_plan:{node.column_id}:operator",
        source_refs=node.source_refs,
        computed_support_values={
            row.row_id: row.computed_value
            for row in computed_column.row_values
            if not row.is_query_row
        },
        computed_query_value=computed_column.computed_query_value,
        linked_visible_observation_ids=linked_observation_ids,
        pattern_family_names=tuple(
            dict.fromkeys(
                evidence.family
                for evidence in hypothesis.pattern_evidence
            )
        ),
        public_evidence_refs=tuple(
            dict.fromkeys(
                (
                    *hypothesis.evidence_refs,
                    *visible_observation_evidence_refs,
                    *(comparison.comparison_id for comparison in validation.comparisons),
                    *validation.composition_evidence_refs,
                )
            )
        ),
        operation_introduction_ref=operation_introduction.introduction_id
        if operation_introduction is not None
        else None,
        operation_pattern_validation_refs=operation_pattern_validation_refs,
        root_output_validation_refs=root_output_validation_refs,
        selection_rationale={
            "selection_rule": "materialized_column_visible_delta",
            "column_role": "root" if node.is_root else "intermediate",
            "source_policy": "visible_before_or_input",
            "evidence_ref_kinds": tuple(
                key
                for key, value in (
                    ("operation_introduction", operation_introduction),
                    ("operation_pattern_validation", operation_pattern_validation_refs),
                    ("root_output_validation", root_output_validation_refs),
                )
                if value is not None
            ),
        },
    )


def _operation_introduction(
    *, step_id: str, node: ColumnPlanNode, hypothesis: OperationHypothesis
) -> OperationIntroduction | None:
    linked_observation_ids = tuple(
        observation.observation_id
        for observation in hypothesis.visible_pattern_observations
    )
    if not linked_observation_ids:
        return None
    return OperationIntroduction(
        dto_kind="public",
        introduction_id=f"OI_{node.column_id.removeprefix('Col_')}",
        step_id=step_id,
        column_id=node.column_id,
        expression=node.expression,
        operator=node.operator,
        source_refs=node.source_refs,
        linked_observation_ids=linked_observation_ids,
        signature_match="; ".join(
            dict.fromkeys(
                observation.family
                for observation in hypothesis.visible_pattern_observations
            )
        ),
        introduction_role="root" if node.is_root else "intermediate",
    )


def _operation_introduction_id(hypothesis: OperationHypothesis) -> str | None:
    if not hypothesis.visible_pattern_observations:
        return None
    return f"OI_{hypothesis.result_column_id.removeprefix('Col_')}"


def _support_out_by_row(problem: BitInvestigationProblem) -> dict[str, str]:
    return {example.row_id: example.output_value for example in problem.examples}


def _root_comparison_id(steps: tuple[BitProofStep, ...], root_column_id: str) -> str:
    for materialization in _all_materializations(steps):
        if materialization.column_id != root_column_id:
            continue
        root_outcome = materialization.validation.root_outcome
        if root_outcome is None:
            raise ValueError("Root materialization is missing root outcome.")
        return root_outcome.comparison_id
    raise ValueError("Root materialization is missing from proof steps.")


def _composition_refs_for_candidate(
    frontier: StepCandidateFrontierValidation | None, candidate_id: str
) -> tuple[str, ...]:
    if frontier is None:
        return ()
    return tuple(
        evidence.evidence_id
        for evidence in frontier.composition_evidence
        if any(
            source.ref_kind == "candidate" and source.ref_id == candidate_id
            for source in evidence.source_refs
        )
    )


def _column_validation(
    *,
    candidate_id: str,
    computed_column: ComputedColumn,
    source_visibility: SourceVisibility,
    is_root_column: bool,
    operation_introduction_ref: str | None,
    visible_observations: tuple[Any, ...],
    visible_columns_before: tuple[str, ...],
    visible_values_by_column: Mapping[str, Mapping[str, str]],
    same_frontier: Mapping[str, ComputedColumn],
    composition_evidence_refs: tuple[str, ...],
    validation_builder: ValidationEvidenceBuilder,
) -> ColumnValidation:
    local = validation_builder.local_structural_evidence(candidate_id, computed_column)
    comparisons = validation_builder.comparisons(
        candidate_id=candidate_id,
        column=computed_column,
        is_root_column=is_root_column,
        visible_columns_before=visible_columns_before,
        visible_values_by_column=visible_values_by_column,
        same_frontier=same_frontier,
    )
    root_outcome = (
        validation_builder.root_outcome(computed_column.column_id, comparisons[0])
        if is_root_column
        else None
    )
    root_output_validation_target = (
        validation_builder.root_output_validation_target(
            candidate_id, computed_column.column_id, comparisons[0]
        )
        if is_root_column
        else None
    )
    root_output_validation = (
        validation_builder.root_output_validation(
            candidate_id, computed_column.column_id, comparisons[0]
        )
        if is_root_column
        else None
    )
    operation_pattern_validation = validation_builder.operation_pattern_validation(
        column=computed_column,
        operation_introduction_ref=operation_introduction_ref,
        visible_observations=visible_observations,
    )
    return ColumnValidation(
        dto_kind="public",
        candidate_id=candidate_id,
        column_id=computed_column.column_id,
        expression=computed_column.expression,
        is_root_column=is_root_column,
        computation=ComputationValidation(
            dto_kind="public",
            source_visibility=source_visibility,
            computed_rows=computed_column.row_values,
            all_support_rows_computed=all(
                not row.is_query_row and len(row.bit_calculations) == 8
                for row in computed_column.row_values
                if not row.is_query_row
            ),
            query_row_computed=any(
                row.is_query_row and len(row.bit_calculations) == 8
                for row in computed_column.row_values
            ),
        ),
        local_structural_evidence=local,
        comparisons=comparisons,
        composition_evidence_refs=composition_evidence_refs,
        operation_pattern_validation=operation_pattern_validation,
        root_output_validation_target=root_output_validation_target,
        root_output_validation=root_output_validation,
        root_outcome=root_outcome,
    )


def _evidence_id_count_by_family(
    steps: tuple[BitProofStep, ...],
) -> dict[str, int]:
    counts: dict[str, int] = {}
    for materialization in _all_materializations(steps):
        for bundle in materialization.hypothesis.pattern_bundles:
            _increment(counts, bundle.bundle_id.split("_", maxsplit=1)[0])
            for fallback in bundle.fallback_evidence:
                evidence_id = getattr(fallback, "evidence_id", None)
                if evidence_id is not None:
                    _increment(counts, evidence_id.split("_", maxsplit=1)[0])
        for evidence in materialization.hypothesis.pattern_evidence:
            _increment(counts, evidence.evidence_id.split("_", maxsplit=1)[0])
        for evidence in materialization.validation.local_structural_evidence:
            _increment(counts, evidence.evidence_id.split("_", maxsplit=1)[0])
        for comparison in materialization.validation.comparisons:
            _increment(counts, comparison.comparison_id.split("_", maxsplit=1)[0])
    for step in steps:
        if step.candidate_frontier_validation is not None:
            for evidence in step.candidate_frontier_validation.composition_evidence:
                _increment(counts, evidence.evidence_id.split("_", maxsplit=1)[0])
    return counts


def _support_level_counts(steps: tuple[BitProofStep, ...]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for materialization in _all_materializations(steps):
        for bundle in materialization.hypothesis.pattern_bundles:
            _increment(counts, bundle.support_level)
        for evidence in materialization.hypothesis.pattern_evidence:
            _increment(counts, evidence.support_level)
        for evidence in materialization.validation.local_structural_evidence:
            _increment(counts, evidence.support_level)
        for comparison in materialization.validation.comparisons:
            for summary in comparison.slice_summary:
                _increment(counts, summary.support_level)
    for step in steps:
        if step.candidate_frontier_validation is not None:
            for evidence in step.candidate_frontier_validation.composition_evidence:
                _increment(counts, evidence.support_level)
    return counts


def _all_materializations(
    steps: tuple[BitProofStep, ...],
) -> tuple[Materialization, ...]:
    return tuple(
        materialization for step in steps for materialization in step.materializations
    )


def _increment(counts: dict[str, int], key: str) -> None:
    counts[key] = counts.get(key, 0) + 1


def _serialize(value: Any) -> Any:
    if is_dataclass(value):
        return {
            field.name: _serialize(getattr(value, field.name))
            for field in fields(value)
        }
    if isinstance(value, tuple | list):
        return [_serialize(item) for item in value]
    if isinstance(value, Mapping):
        return {str(key): _serialize(item) for key, item in value.items()}
    return value
