"""Public validation and candidate-frontier composition evidence."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from reasoners.bit_manipulation.bit_ops import (
    bit_and,
    bit_choice,
    bit_maj,
    bit_or,
    bit_xor,
)
from reasoners.bit_manipulation.calculation import ComputedColumn
from reasoners.bit_manipulation.input import BitInvestigationProblem
from reasoners.bit_manipulation.patterns import BitSlice, VisiblePatternObservation
from reasoners.bit_manipulation.trace import ColumnPlanNode


MAX_LOCAL_STRUCTURAL_EVIDENCE_PER_CANDIDATE = 6
MAX_COMPOSITION_EVIDENCE_PER_STEP = 4


@dataclass(frozen=True)
class LocalRowSliceEvidence:
    row_id: str
    bit_slice: BitSlice
    observed_value: str
    matches_family: bool


@dataclass(frozen=True)
class LocalStructuralEvidence:
    dto_kind: str
    evidence_id: str
    family: str
    subject_ref: str
    bit_slice: BitSlice
    support_rows: tuple[str, ...]
    excluded_rows: tuple[str, ...]
    observed_values_by_row: Mapping[str, str]
    expected_value: str | None
    support_level: str
    row_slices: tuple[LocalRowSliceEvidence, ...]


@dataclass(frozen=True)
class ComparisonRow:
    row_id: str
    left_value: str
    right_value: str | None
    xor_diff: str | None
    matching_bits: tuple[int, ...]
    differing_bits: tuple[int, ...]
    availability: str


@dataclass(frozen=True)
class BitValidationSummary:
    bit: int
    bit_label: str
    matching_rows: tuple[str, ...]
    differing_rows: tuple[str, ...]
    unavailable_rows: tuple[str, ...]
    support_level: str


@dataclass(frozen=True)
class SliceComparison:
    bit_slice: BitSlice
    relation: str
    matching_rows: tuple[str, ...]
    differing_rows: tuple[str, ...]
    support_level: str


@dataclass(frozen=True)
class ColumnComparison:
    dto_kind: str
    comparison_id: str
    left_ref: str
    right_kind: str
    right_ref: str | None
    role: str
    row_comparisons: tuple[ComparisonRow, ...]
    bit_summary: tuple[BitValidationSummary, ...]
    slice_summary: tuple[SliceComparison, ...]


@dataclass(frozen=True)
class RootOutcome:
    dto_kind: str
    root_column_id: str
    comparison_id: str
    all_support_rows_match: bool
    mismatched_rows: tuple[str, ...]
    mismatched_bits_by_row: Mapping[str, tuple[int, ...]]


@dataclass(frozen=True)
class RootOutputValidationTarget:
    dto_kind: str
    root_column_id: str
    materialized_candidate_id: str
    visible_target_ref: str
    support_row_ids: tuple[str, ...]
    validation_scope: str


@dataclass(frozen=True)
class RootOutputValidationRowResult:
    dto_kind: str
    row_id: str
    materialized_value: str
    out_value: str
    matches_out: bool


@dataclass(frozen=True)
class RootOutputValidation:
    dto_kind: str
    root_column_id: str
    materialized_candidate_id: str
    visible_target_ref: str
    comparison_id: str
    all_support_rows_match: bool
    row_results: tuple[RootOutputValidationRowResult, ...]
    mismatched_rows: tuple[str, ...]


@dataclass(frozen=True)
class OperationPatternValidationTarget:
    dto_kind: str
    operation_introduction_ref: str
    linked_observation_ids: tuple[str, ...]
    column_id: str
    validation_scope: str


@dataclass(frozen=True)
class OperationPatternValidationBitResult:
    dto_kind: str
    evidence_ref: str
    observation_id: str
    row_id: str
    bit_label: str
    materialized_bit: str
    observed_target_bit: str
    realizes_observation: bool


@dataclass(frozen=True)
class OperationPatternValidationResult:
    dto_kind: str
    operation_introduction_ref: str
    linked_observation_ids: tuple[str, ...]
    all_observed_bits_realized: bool
    mismatched_evidence_refs: tuple[str, ...]
    bit_results: tuple[OperationPatternValidationBitResult, ...]


@dataclass(frozen=True)
class OperationPatternValidation:
    dto_kind: str
    target: OperationPatternValidationTarget
    result: OperationPatternValidationResult


@dataclass(frozen=True)
class CompositionSourceRef:
    ref_id: str
    ref_kind: str
    role: str


@dataclass(frozen=True)
class CompositionBitEffect:
    bit: int
    source_bits: Mapping[str, int]
    composed_bit: int
    reference_bit: int
    xor_diff_bit: int
    effect_kind: str


@dataclass(frozen=True)
class CompositionSliceEffect:
    bit_slice: BitSlice
    source_slice_values: Mapping[str, str]
    composed_slice: str
    reference_slice: str
    xor_diff_slice: str
    relation: str


@dataclass(frozen=True)
class CompositionRowEvidence:
    row_id: str
    source_values: Mapping[str, str]
    composed_value: str
    reference_value: str
    composed_reference_xor_diff: str
    matching_bits: tuple[int, ...]
    differing_bits: tuple[int, ...]
    bit_effects: tuple[CompositionBitEffect, ...]
    slice_effects: tuple[CompositionSliceEffect, ...]


@dataclass(frozen=True)
class CompositionBitSummary:
    bit: int
    bit_label: str
    source_bits_by_row: Mapping[str, Mapping[str, int]]
    composed_bits_by_row: Mapping[str, int]
    reference_bits_by_row: Mapping[str, int]
    xor_diff_bits_by_row: Mapping[str, int]
    matching_rows: tuple[str, ...]
    differing_rows: tuple[str, ...]
    effect_counts: Mapping[str, int]
    support_level: str


@dataclass(frozen=True)
class CompositionSliceSummary:
    bit_slice: BitSlice
    source_slice_values_by_row: Mapping[str, Mapping[str, str]]
    composed_slice_values_by_row: Mapping[str, str]
    reference_slice_values_by_row: Mapping[str, str]
    xor_diff_slices_by_row: Mapping[str, str]
    fully_matches_reference_rows: tuple[str, ...]
    partially_matches_reference_rows: tuple[str, ...]
    differing_rows: tuple[str, ...]
    relation: str
    support_level: str


@dataclass(frozen=True)
class CompositionStableSlice:
    bit_slice: BitSlice
    relation: str
    rows: tuple[str, ...]
    support_level: str


@dataclass(frozen=True)
class CompositionEvidence:
    dto_kind: str
    evidence_id: str
    scope: str
    operator: str
    source_refs: tuple[CompositionSourceRef, ...]
    comparison_ref: str
    row_evidence: tuple[CompositionRowEvidence, ...]
    bit_summary: tuple[CompositionBitSummary, ...]
    slice_summary: tuple[CompositionSliceSummary, ...]
    stable_slices: tuple[CompositionStableSlice, ...]
    support_level: str


@dataclass(frozen=True)
class StepCandidateFrontierValidation:
    dto_kind: str
    step_id: str
    candidate_ids: tuple[str, ...]
    visible_columns_before: tuple[str, ...]
    composition_evidence: tuple[CompositionEvidence, ...]
    omitted_composition_evidence_count: int
    omitted_reason: str | None


@dataclass(frozen=True)
class _CompositionGroup:
    operator: str
    source_refs: tuple[CompositionSourceRef, ...]
    comparison_ref: str
    priority_index: int
    root_adjacent: bool


class ValidationEvidenceBuilder:
    def __init__(self, problem: BitInvestigationProblem) -> None:
        self._problem = problem
        self._next_ve = 1
        self._next_cmp = 1
        self._next_ce = 1

    def local_structural_evidence(
        self, candidate_id: str, column: ComputedColumn
    ) -> tuple[LocalStructuralEvidence, ...]:
        support_values = _support_values(column)
        candidates = self._local_candidates(candidate_id, support_values)
        selected: list[LocalStructuralEvidence] = []
        used_slices: set[tuple[int, int]] = set()
        used_by_family: dict[str, list[tuple[int, int]]] = {}
        for family, bit_slice, expected in candidates:
            slice_key = (bit_slice.start_bit, bit_slice.end_bit)
            if slice_key in used_slices:
                continue
            if any(
                _strict_subslice(slice_key, prior)
                for prior in used_by_family.get(family, [])
            ):
                continue
            if bit_slice.width == 1 and family in {
                "stable_slice_value",
                "one_support_region",
                "zero_support_region",
            }:
                continue
            selected.append(
                self._local_evidence(
                    candidate_id, family, bit_slice, support_values, expected
                )
            )
            used_slices.add(slice_key)
            used_by_family.setdefault(family, []).append(slice_key)
            if len(selected) == MAX_LOCAL_STRUCTURAL_EVIDENCE_PER_CANDIDATE:
                break
        if selected:
            return tuple(selected)
        full = BitSlice(7, 0, "b7..b0", 8)
        return (
            self._local_evidence(
                candidate_id, "stable_slice_value", full, support_values, None
            ),
        )

    def comparisons(
        self,
        *,
        candidate_id: str,
        column: ComputedColumn,
        is_root_column: bool,
        visible_columns_before: tuple[str, ...],
        visible_values_by_column: Mapping[str, Mapping[str, str]],
        same_frontier: Mapping[str, ComputedColumn],
    ) -> tuple[ColumnComparison, ...]:
        comparisons = [
            self._comparison_to_out(
                candidate_id,
                column,
                role="root_required" if is_root_column else "diagnostic_only",
            )
        ]
        if visible_columns_before:
            right_ref = visible_columns_before[0]
            comparisons.append(
                self._comparison_to_values(
                    candidate_id,
                    column,
                    right_kind="visible_column",
                    right_ref=right_ref,
                    right_values=visible_values_by_column[right_ref],
                    role="diagnostic_only",
                )
            )
        same_candidate = next(
            (cid for cid in same_frontier if cid != candidate_id),
            None,
        )
        if same_candidate is not None:
            comparisons.append(
                self._comparison_to_values(
                    candidate_id,
                    column,
                    right_kind="candidate_frontier",
                    right_ref=same_candidate,
                    right_values=_support_values(same_frontier[same_candidate]),
                    role="frontier_diagnostic",
                )
            )
        return tuple(comparisons)

    def root_outcome(
        self, root_column_id: str, comparison: ColumnComparison
    ) -> RootOutcome:
        mismatched = tuple(
            row.row_id for row in comparison.row_comparisons if row.differing_bits
        )
        return RootOutcome(
            dto_kind="public",
            root_column_id=root_column_id,
            comparison_id=comparison.comparison_id,
            all_support_rows_match=not mismatched,
            mismatched_rows=mismatched,
            mismatched_bits_by_row={
                row.row_id: row.differing_bits
                for row in comparison.row_comparisons
                if row.differing_bits
            },
        )

    def root_output_validation_target(
        self, candidate_id: str, root_column_id: str, comparison: ColumnComparison
    ) -> RootOutputValidationTarget:
        return RootOutputValidationTarget(
            dto_kind="public",
            root_column_id=root_column_id,
            materialized_candidate_id=candidate_id,
            visible_target_ref="OUT",
            support_row_ids=tuple(row.row_id for row in comparison.row_comparisons),
            validation_scope="root_output_support_rows",
        )

    def root_output_validation(
        self, candidate_id: str, root_column_id: str, comparison: ColumnComparison
    ) -> RootOutputValidation:
        row_results = tuple(
            RootOutputValidationRowResult(
                dto_kind="public",
                row_id=row.row_id,
                materialized_value=row.left_value,
                out_value=row.right_value or "",
                matches_out=not row.differing_bits,
            )
            for row in comparison.row_comparisons
        )
        return RootOutputValidation(
            dto_kind="public",
            root_column_id=root_column_id,
            materialized_candidate_id=candidate_id,
            visible_target_ref="OUT",
            comparison_id=comparison.comparison_id,
            all_support_rows_match=all(row.matches_out for row in row_results),
            row_results=row_results,
            mismatched_rows=tuple(
                row.row_id for row in row_results if not row.matches_out
            ),
        )

    def operation_pattern_validation(
        self,
        *,
        column: ComputedColumn,
        operation_introduction_ref: str | None,
        visible_observations: tuple[VisiblePatternObservation, ...],
    ) -> OperationPatternValidation | None:
        if operation_introduction_ref is None or not visible_observations:
            return None
        linked_observation_ids = tuple(
            observation.observation_id for observation in visible_observations
        )
        rows_by_id = {row.row_id: row for row in column.row_values if not row.is_query_row}
        bit_results = tuple(
            _operation_pattern_bit_result(bit, rows_by_id[bit.row_id])
            for observation in visible_observations
            for bit in observation.public_evidence_bits
            if bit.row_id in rows_by_id
        )
        mismatched = tuple(
            result.evidence_ref
            for result in bit_results
            if not result.realizes_observation
        )
        return OperationPatternValidation(
            dto_kind="public",
            target=OperationPatternValidationTarget(
                dto_kind="public",
                operation_introduction_ref=operation_introduction_ref,
                linked_observation_ids=linked_observation_ids,
                column_id=column.column_id,
                validation_scope="operation_pattern_observed_bits",
            ),
            result=OperationPatternValidationResult(
                dto_kind="public",
                operation_introduction_ref=operation_introduction_ref,
                linked_observation_ids=linked_observation_ids,
                all_observed_bits_realized=not mismatched,
                mismatched_evidence_refs=mismatched,
                bit_results=bit_results,
            ),
        )

    def step_frontier(
        self,
        *,
        step_id: str,
        step_columns: Mapping[str, ComputedColumn],
        visible_columns_before: tuple[str, ...],
        visible_values_by_column: Mapping[str, Mapping[str, str]],
        column_plan: tuple[ColumnPlanNode, ...],
    ) -> StepCandidateFrontierValidation | None:
        candidate_ids = tuple(step_columns)
        groups = _composition_groups(
            step_id,
            candidate_ids,
            visible_columns_before,
            column_plan,
        )
        selected = groups[:MAX_COMPOSITION_EVIDENCE_PER_STEP]
        evidence = tuple(
            self._composition_record(
                operator=group[0],
                source_refs=group[1],
                comparison_ref=group[2],
                step_columns=step_columns,
                visible_values_by_column=visible_values_by_column,
            )
            for group in selected
        )
        omitted = max(0, len(groups) - len(selected))
        if not evidence and not omitted:
            return None
        return StepCandidateFrontierValidation(
            dto_kind="public",
            step_id=step_id,
            candidate_ids=candidate_ids,
            visible_columns_before=visible_columns_before,
            composition_evidence=evidence,
            omitted_composition_evidence_count=omitted,
            omitted_reason="composition_evidence_cap" if omitted else None,
        )

    def _local_candidates(
        self, candidate_id: str, support_values: Mapping[str, str]
    ) -> tuple[tuple[str, BitSlice, str | None], ...]:
        del candidate_id
        candidates: list[tuple[str, BitSlice, str | None]] = []
        slices = _all_slices()
        family_order = (
            "constant_region",
            "sparse_region",
            "dense_region",
            "stable_slice_value",
            "one_support_region",
            "zero_support_region",
        )
        for family in family_order:
            for bit_slice in slices:
                values = _slice_values(support_values, bit_slice)
                bits = "".join(values.values())
                total = len(bits)
                ones = bits.count("1")
                zeros = total - ones
                distinct = set(values.values())
                expected = None
                ok = False
                if family == "constant_region" and len(set(bits)) == 1:
                    ok = True
                    expected = bits[0] * bit_slice.width
                elif family == "sparse_region" and ones / total <= 0.25:
                    ok = True
                elif family == "dense_region" and ones / total >= 0.75:
                    ok = True
                elif family == "stable_slice_value" and bit_slice.width >= 2:
                    observed_values = tuple(values.values())
                    expected = max(distinct, key=observed_values.count)
                    ok = observed_values.count(expected) >= min(3, len(support_values))
                elif (
                    family == "one_support_region"
                    and bit_slice.width >= 2
                    and 0 < ones <= max(2, total // 8)
                ):
                    ok = True
                elif (
                    family == "zero_support_region"
                    and bit_slice.width >= 2
                    and 0 < zeros <= max(2, total // 8)
                ):
                    ok = True
                if ok:
                    candidates.append((family, bit_slice, expected))
        return tuple(candidates)

    def _local_evidence(
        self,
        candidate_id: str,
        family: str,
        bit_slice: BitSlice,
        support_values: Mapping[str, str],
        expected: str | None,
    ) -> LocalStructuralEvidence:
        observed = _slice_values(support_values, bit_slice)
        evidence = LocalStructuralEvidence(
            dto_kind="public",
            evidence_id=self._ve_id(),
            family=family,
            subject_ref=candidate_id,
            bit_slice=bit_slice,
            support_rows=tuple(observed),
            excluded_rows=(),
            observed_values_by_row=observed,
            expected_value=expected,
            support_level=_local_support_level(family, observed, expected),
            row_slices=tuple(
                LocalRowSliceEvidence(row_id, bit_slice, value, True)
                for row_id, value in observed.items()
            ),
        )
        return evidence

    def _comparison_to_out(
        self, candidate_id: str, column: ComputedColumn, role: str
    ) -> ColumnComparison:
        out_values = {row.row_id: row.output_value for row in self._problem.examples}
        return self._comparison_to_values(
            candidate_id,
            column,
            right_kind="OUT",
            right_ref=None,
            right_values=out_values,
            role=role,
        )

    def _comparison_to_values(
        self,
        left_ref: str,
        column: ComputedColumn,
        right_kind: str,
        right_ref: str | None,
        right_values: Mapping[str, str],
        role: str,
    ) -> ColumnComparison:
        rows = tuple(
            _comparison_row(
                row.row_id, row.computed_value, right_values.get(row.row_id)
            )
            for row in column.row_values
            if not row.is_query_row
        )
        return ColumnComparison(
            dto_kind="public",
            comparison_id=self._cmp_id(),
            left_ref=left_ref,
            right_kind=right_kind,
            right_ref=right_ref,
            role=role,
            row_comparisons=rows,
            bit_summary=_comparison_bit_summary(rows),
            slice_summary=(_comparison_slice(rows, right_kind),),
        )

    def _composition_record(
        self,
        *,
        operator: str,
        source_refs: tuple[CompositionSourceRef, ...],
        comparison_ref: str,
        step_columns: Mapping[str, ComputedColumn],
        visible_values_by_column: Mapping[str, Mapping[str, str]],
    ) -> CompositionEvidence:
        row_evidence = tuple(
            self._composition_row(
                example.row_id,
                visible_values_by_column[comparison_ref][example.row_id],
                operator,
                source_refs,
                step_columns,
                visible_values_by_column,
            )
            for example in self._problem.examples
        )
        bit_summary = _composition_bit_summary(row_evidence)
        support_level = (
            "direct"
            if all(not row.differing_bits for row in row_evidence)
            else "diagnostic"
        )
        full = BitSlice(7, 0, "b7..b0", 8)
        full_matches = tuple(
            row.row_id for row in row_evidence if not row.differing_bits
        )
        differs = tuple(row.row_id for row in row_evidence if row.differing_bits)
        relation = (
            "composed_slice_matches_reference"
            if not differs
            else "composed_slice_differs_from_reference"
        )
        return CompositionEvidence(
            dto_kind="public",
            evidence_id=self._ce_id(),
            scope="candidate_frontier"
            if sum(source.ref_kind == "candidate" for source in source_refs) > 1
            else "candidate_with_visible_source",
            operator=operator,
            source_refs=source_refs,
            comparison_ref=comparison_ref,
            row_evidence=row_evidence,
            bit_summary=bit_summary,
            slice_summary=(
                CompositionSliceSummary(
                    bit_slice=full,
                    source_slice_values_by_row={
                        row.row_id: row.source_values for row in row_evidence
                    },
                    composed_slice_values_by_row={
                        row.row_id: row.composed_value for row in row_evidence
                    },
                    reference_slice_values_by_row={
                        row.row_id: row.reference_value for row in row_evidence
                    },
                    xor_diff_slices_by_row={
                        row.row_id: row.composed_reference_xor_diff
                        for row in row_evidence
                    },
                    fully_matches_reference_rows=full_matches,
                    partially_matches_reference_rows=(),
                    differing_rows=differs,
                    relation=relation,
                    support_level=support_level,
                ),
            ),
            stable_slices=(
                CompositionStableSlice(
                    full, relation, full_matches or differs, support_level
                ),
            ),
            support_level=support_level,
        )

    def _composition_row(
        self,
        row_id: str,
        reference_value: str,
        operator: str,
        source_refs: tuple[CompositionSourceRef, ...],
        step_columns: Mapping[str, ComputedColumn],
        visible_values_by_column: Mapping[str, Mapping[str, str]],
    ) -> CompositionRowEvidence:
        values: dict[str, str] = {}
        for source in source_refs:
            if source.ref_kind == "input":
                values[source.ref_id] = _input_by_row(self._problem)[row_id]
            elif source.ref_kind == "candidate":
                values[source.ref_id] = _support_values(step_columns[source.ref_id])[
                    row_id
                ]
            else:
                values[source.ref_id] = visible_values_by_column[source.ref_id][row_id]
        composed = _evaluate_operator(
            operator, tuple(values[source.ref_id] for source in source_refs)
        )
        diff = _xor_string(composed, reference_value)
        matching, differing = _matching_bits(composed, reference_value)
        full = BitSlice(7, 0, "b7..b0", 8)
        relation = (
            "composed_slice_matches_reference"
            if not differing
            else "composed_slice_differs_from_reference"
        )
        return CompositionRowEvidence(
            row_id=row_id,
            source_values=values,
            composed_value=composed,
            reference_value=reference_value,
            composed_reference_xor_diff=diff,
            matching_bits=matching,
            differing_bits=differing,
            bit_effects=tuple(
                CompositionBitEffect(
                    bit=bit,
                    source_bits={
                        ref: int(value[index]) for ref, value in values.items()
                    },
                    composed_bit=int(composed[index]),
                    reference_bit=int(reference_value[index]),
                    xor_diff_bit=int(diff[index]),
                    effect_kind=_effect_kind(
                        operator,
                        source_refs,
                        values,
                        index,
                        composed[index] == reference_value[index],
                    ),
                )
                for index, bit in enumerate(range(7, -1, -1))
            ),
            slice_effects=(
                CompositionSliceEffect(
                    full, values, composed, reference_value, diff, relation
                ),
            ),
        )

    def _ve_id(self) -> str:
        evidence_id = f"VE_{self._next_ve}"
        self._next_ve += 1
        return evidence_id

    def _cmp_id(self) -> str:
        comparison_id = f"CMP_{self._next_cmp}"
        self._next_cmp += 1
        return comparison_id

    def _ce_id(self) -> str:
        evidence_id = f"CE_{self._next_ce}"
        self._next_ce += 1
        return evidence_id


def visible_values_by_column(
    columns: tuple[ComputedColumn, ...],
) -> dict[str, dict[str, str]]:
    return {column.column_id: _support_values(column) for column in columns}


def _composition_groups(
    step_id: str,
    candidate_ids: tuple[str, ...],
    visible_columns_before: tuple[str, ...],
    column_plan: tuple[ColumnPlanNode, ...],
) -> tuple[tuple[str, tuple[CompositionSourceRef, ...], str], ...]:
    col_to_candidate = {
        node.column_id: candidate_ids[index]
        for index, node in enumerate(
            [node for node in column_plan if node.step_id == step_id]
        )
    }
    groups: list[_CompositionGroup] = []
    root_column_id = next(
        (node.column_id for node in column_plan if node.is_root), None
    )
    parent_refs_by_column = {
        node.column_id: tuple(
            parent.column_id
            for parent in column_plan
            if node.column_id in parent.source_refs
        )
        for node in column_plan
    }
    for parent_index, parent in enumerate(column_plan):
        if parent.operator not in {"XOR", "AND", "OR", "CHOICE", "MAJ"}:
            continue
        if not any(ref in col_to_candidate for ref in parent.source_refs):
            continue
        refs: list[CompositionSourceRef] = []
        for role, source_ref in zip(
            _roles(parent.operator), parent.source_refs, strict=True
        ):
            if source_ref == "IN":
                refs.append(CompositionSourceRef("IN", "input", role))
            elif source_ref in col_to_candidate:
                refs.append(
                    CompositionSourceRef(
                        col_to_candidate[source_ref], "candidate", role
                    )
                )
            elif source_ref in visible_columns_before:
                refs.append(CompositionSourceRef(source_ref, "visible_column", role))
            else:
                refs = []
                break
        if refs:
            groups.append(
                _CompositionGroup(
                    operator=parent.operator,
                    source_refs=tuple(refs),
                    comparison_ref=parent.column_id,
                    priority_index=parent_index,
                    root_adjacent=_has_path_to_root(
                        parent.column_id, root_column_id, parent_refs_by_column
                    ),
                )
            )
    groups.sort(
        key=lambda group: (
            -int(group.root_adjacent),
            -sum(ref.ref_kind == "candidate" for ref in group.source_refs),
            -len(group.source_refs),
            group.priority_index,
        )
    )
    return tuple(
        (group.operator, group.source_refs, group.comparison_ref) for group in groups
    )


def _has_path_to_root(
    column_id: str,
    root_column_id: str | None,
    parent_refs_by_column: Mapping[str, tuple[str, ...]],
) -> bool:
    if root_column_id is None:
        return False
    pending = [column_id]
    seen: set[str] = set()
    while pending:
        current = pending.pop()
        if current == root_column_id:
            return True
        if current in seen:
            continue
        seen.add(current)
        pending.extend(parent_refs_by_column.get(current, ()))
    return False


def _support_values(column: ComputedColumn) -> dict[str, str]:
    return {
        row.row_id: row.computed_value
        for row in column.row_values
        if not row.is_query_row
    }


def _input_by_row(problem: BitInvestigationProblem) -> dict[str, str]:
    return {example.row_id: example.input_value for example in problem.examples}


def _all_slices() -> tuple[BitSlice, ...]:
    slices: list[BitSlice] = []
    for width in range(8, 0, -1):
        for start in range(7, width - 2, -1):
            end = start - width + 1
            slices.append(
                BitSlice(
                    start, end, f"b{start}..b{end}" if width > 1 else f"b{start}", width
                )
            )
    return tuple(slices)


def _slice_values(
    values_by_row: Mapping[str, str], bit_slice: BitSlice
) -> dict[str, str]:
    start_index = 7 - bit_slice.start_bit
    end_index = 8 - bit_slice.end_bit
    return {
        row_id: value[start_index:end_index] for row_id, value in values_by_row.items()
    }


def _strict_subslice(left: tuple[int, int], right: tuple[int, int]) -> bool:
    return right[0] >= left[0] and right[1] <= left[1] and left != right


def _comparison_row(row_id: str, left: str, right: str | None) -> ComparisonRow:
    if right is None:
        return ComparisonRow(
            row_id, left, None, None, (), (), "unavailable_query_out_unknown"
        )
    matching, differing = _matching_bits(left, right)
    return ComparisonRow(
        row_id, left, right, _xor_string(left, right), matching, differing, "available"
    )


def _operation_pattern_bit_result(
    bit: object, row: object
) -> OperationPatternValidationBitResult:
    bit_label = getattr(bit, "bit_label")
    index = 7 - int(bit_label.removeprefix("b"))
    materialized_bit = getattr(row, "computed_value")[index]
    observed_target_bit = getattr(bit, "target_bit")
    return OperationPatternValidationBitResult(
        dto_kind="public",
        evidence_ref=getattr(bit, "evidence_ref"),
        observation_id=getattr(bit, "observation_id"),
        row_id=getattr(bit, "row_id"),
        bit_label=bit_label,
        materialized_bit=materialized_bit,
        observed_target_bit=observed_target_bit,
        realizes_observation=materialized_bit == observed_target_bit,
    )


def _comparison_bit_summary(
    rows: tuple[ComparisonRow, ...],
) -> tuple[BitValidationSummary, ...]:
    return tuple(
        BitValidationSummary(
            bit=bit,
            bit_label=f"b{bit}",
            matching_rows=tuple(row.row_id for row in rows if bit in row.matching_bits),
            differing_rows=tuple(
                row.row_id for row in rows if bit in row.differing_bits
            ),
            unavailable_rows=tuple(
                row.row_id for row in rows if row.availability != "available"
            ),
            support_level="direct"
            if all(bit in row.matching_bits for row in rows)
            else "diagnostic",
        )
        for bit in range(7, -1, -1)
    )


def _comparison_slice(
    rows: tuple[ComparisonRow, ...], right_kind: str
) -> SliceComparison:
    full = BitSlice(7, 0, "b7..b0", 8)
    matching = tuple(row.row_id for row in rows if not row.differing_bits)
    differing = tuple(row.row_id for row in rows if row.differing_bits)
    if right_kind == "OUT":
        relation = "full_row_match" if not differing else "full_row_differs"
    elif right_kind == "visible_column":
        relation = (
            "stable_matching_slice_to_visible_column"
            if not differing
            else "stable_differing_slice_to_visible_column"
        )
    elif not differing:
        relation = "same_frontier_exact_match"
    elif all(len(row.differing_bits) <= 2 for row in rows):
        relation = "same_frontier_low_xor_distance"
    else:
        relation = "same_frontier_inverse_match"
    return SliceComparison(
        full, relation, matching, differing, "direct" if not differing else "diagnostic"
    )


def _matching_bits(left: str, right: str) -> tuple[tuple[int, ...], tuple[int, ...]]:
    matching: list[int] = []
    differing: list[int] = []
    for index, bit in enumerate(range(7, -1, -1)):
        (matching if left[index] == right[index] else differing).append(bit)
    return tuple(matching), tuple(differing)


def _xor_string(left: str, right: str) -> str:
    return "".join("1" if a != b else "0" for a, b in zip(left, right))


def _composition_bit_summary(
    rows: tuple[CompositionRowEvidence, ...],
) -> tuple[CompositionBitSummary, ...]:
    summaries: list[CompositionBitSummary] = []
    for index, bit in enumerate(range(7, -1, -1)):
        matching = tuple(
            row.row_id
            for row in rows
            if row.composed_value[index] == row.reference_value[index]
        )
        differing = tuple(
            row.row_id
            for row in rows
            if row.composed_value[index] != row.reference_value[index]
        )
        effect_counts: dict[str, int] = {}
        for row in rows:
            effect = row.bit_effects[index].effect_kind
            effect_counts[effect] = effect_counts.get(effect, 0) + 1
        summaries.append(
            CompositionBitSummary(
                bit=bit,
                bit_label=f"b{bit}",
                source_bits_by_row={
                    row.row_id: row.bit_effects[index].source_bits for row in rows
                },
                composed_bits_by_row={
                    row.row_id: int(row.composed_value[index]) for row in rows
                },
                reference_bits_by_row={
                    row.row_id: int(row.reference_value[index]) for row in rows
                },
                xor_diff_bits_by_row={
                    row.row_id: int(row.composed_reference_xor_diff[index])
                    for row in rows
                },
                matching_rows=matching,
                differing_rows=differing,
                effect_counts=effect_counts,
                support_level="direct" if not differing else "diagnostic",
            )
        )
    return tuple(summaries)


def _evaluate_operator(operator: str, values: tuple[str, ...]) -> str:
    if operator == "XOR":
        return bit_xor(values[0], values[1])
    if operator == "AND":
        return bit_and(values[0], values[1])
    if operator == "OR":
        return bit_or(values[0], values[1])
    if operator == "CHOICE":
        return bit_choice(values[0], values[1], values[2])
    if operator == "MAJ":
        return bit_maj(values[0], values[1], values[2])
    raise ValueError(f"Unsupported composition operator: {operator}")


def _roles(operator: str | None) -> tuple[str, ...]:
    if operator == "CHOICE":
        return ("selector", "true_source", "false_source")
    if operator == "MAJ":
        return ("majority_source", "majority_source", "majority_source")
    return ("left_operand", "right_operand")


def _local_support_level(
    family: str, observed: Mapping[str, str], expected: str | None
) -> str:
    if family != "stable_slice_value":
        return "direct"
    if expected is None:
        return "diagnostic"
    required = min(3, len(observed))
    if tuple(observed.values()).count(expected) >= required:
        return "direct"
    return "partial" if expected in observed.values() else "diagnostic"


def _effect_kind(
    operator: str,
    source_refs: tuple[CompositionSourceRef, ...],
    values: Mapping[str, str],
    index: int,
    matched: bool,
) -> str:
    suffix = "match" if matched else "mismatch"
    if operator == "XOR":
        right = values[source_refs[1].ref_id][index]
        branch = "flip" if right == "1" else "preserve"
        return f"xor_{branch}_{suffix}"
    if operator == "AND":
        right = values[source_refs[1].ref_id][index]
        branch = "pass_through" if right == "1" else "force_zero"
        return f"and_{branch}_{suffix}"
    if operator == "OR":
        right = values[source_refs[1].ref_id][index]
        branch = "force_one" if right == "1" else "pass_through"
        return f"or_{branch}_{suffix}"
    if operator == "CHOICE":
        selector = values[source_refs[0].ref_id][index]
        branch = "true_branch" if selector == "1" else "false_branch"
        return f"choice_{branch}_{suffix}"
    if operator == "MAJ":
        ones = sum(value[index] == "1" for value in values.values())
        if ones in {0, 3}:
            return f"maj_consensus_{suffix}"
        return "maj_minority_overridden"
    return f"composition_{suffix}"
