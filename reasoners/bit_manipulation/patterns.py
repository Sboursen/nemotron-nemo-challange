"""Formula-guided public pattern evidence for materialized bit columns."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping

from reasoners.bit_manipulation.bit_ops import (
    bit_and,
    bit_choice,
    bit_maj,
    bit_or,
    bit_xor,
)
from reasoners.bit_manipulation.calculation import ComputedColumn, ComputedRowValue


MIN_APPLICABLE_BITS = 12
MIN_APPLICABLE_ROWS = 3
MIN_EXACT_ROWS = 1

_UNARY_EXPRESSION_RE = re.compile(r"^(NOT_)?(NOT|SHL|SHR|ROTL)(?:_(\d+))?\(IN\)$")


@dataclass(frozen=True)
class BitSlice:
    start_bit: int
    end_bit: int
    label: str
    width: int


@dataclass(frozen=True)
class PatternCoverage:
    applicable_row_count: int
    applicable_bit_count: int
    exact_row_count: int
    matched_bit_count: int
    mismatched_bit_count: int
    non_applicable_bit_count: int
    omitted_slice_count: int
    omitted_reason: str | None
    support_level: str


@dataclass(frozen=True)
class PatternBranchCoverage:
    branch_name: str
    condition_value: int | None
    applicable_row_count: int
    applicable_bit_count: int
    exact_row_count: int
    matched_bit_count: int
    mismatched_bit_count: int
    missing_reason: str | None
    support_level: str


@dataclass(frozen=True)
class PatternSourceRole:
    source_ref: str
    role: str


@dataclass(frozen=True)
class PatternRoleBinding:
    operator: str
    family: str
    source_roles: tuple[PatternSourceRole, ...]
    orientation: str
    condition_value: int | None
    force_value: int | None


@dataclass(frozen=True)
class PatternRowEvidence:
    row_id: str
    source_values: Mapping[str, str]
    candidate_value: str
    expected_value: str
    applicable: bool
    matched: bool
    mismatch_bits: tuple[int, ...]


@dataclass(frozen=True)
class PatternBitSummary:
    bit: int
    bit_label: str
    applicable_rows: tuple[str, ...]
    matched_rows: tuple[str, ...]
    mismatched_rows: tuple[str, ...]
    non_applicable_rows: tuple[str, ...]
    support_level: str


@dataclass(frozen=True)
class PatternSliceSummary:
    bit_slice: BitSlice
    source_slice_values_by_row: Mapping[str, Mapping[str, str]]
    candidate_slice_values_by_row: Mapping[str, str]
    expected_slice_values_by_row: Mapping[str, str]
    matched_rows: tuple[str, ...]
    mismatched_rows: tuple[str, ...]
    relation: str
    support_level: str
    coincidental_constant_possible: bool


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
    role_binding: Mapping[str, str]
    public_evidence_slices: tuple[VisiblePatternSliceEvidence, ...]
    public_evidence_bits: tuple[VisiblePatternBitEvidence, ...]


@dataclass(frozen=True)
class UnaryBitMapping:
    result_bit: int
    result_bit_label: str
    source_ref: str
    source_bit: int | None
    source_bit_label: str | None
    mapping_kind: str


@dataclass(frozen=True)
class TruthTableSignatureEvidence:
    source_tuple: tuple[int, ...]
    expected_result_bit: int
    applicable_count: int
    match_count: int
    mismatch_count: int
    affected_rows: tuple[str, ...]
    affected_slices: tuple[BitSlice, ...]


@dataclass(frozen=True)
class FallbackRowSummary:
    row_id: str
    matched_bit_count: int
    mismatched_bit_count: int
    relation_value: str
    expected_value: str


@dataclass(frozen=True)
class FallbackBitSummary:
    bit: int
    bit_label: str
    matched_rows: tuple[str, ...]
    mismatched_rows: tuple[str, ...]


@dataclass(frozen=True)
class FallbackSliceSummary:
    bit_slice: BitSlice
    matched_rows: tuple[str, ...]
    mismatched_rows: tuple[str, ...]
    relation: str


@dataclass(frozen=True)
class XorDifferencePatternEvidence:
    dto_kind: str
    evidence_id: str
    orientation: str
    exact_row_count: int
    matched_bit_count: int
    mismatched_bit_count: int
    row_summaries: tuple[FallbackRowSummary, ...]
    bit_summary: tuple[FallbackBitSummary, ...]
    slice_summary: tuple[FallbackSliceSummary, ...]


@dataclass(frozen=True)
class OneSupportIntersectionPatternEvidence:
    dto_kind: str
    evidence_id: str
    result_one_count: int
    intersection_one_count: int
    missing_one_count: int
    excess_one_count: int
    row_summaries: tuple[FallbackRowSummary, ...]
    bit_summary: tuple[FallbackBitSummary, ...]
    slice_summary: tuple[FallbackSliceSummary, ...]


@dataclass(frozen=True)
class ZeroSupportIntersectionPatternEvidence:
    dto_kind: str
    evidence_id: str
    result_zero_count: int
    intersection_zero_count: int
    missing_zero_count: int
    excess_zero_count: int
    row_summaries: tuple[FallbackRowSummary, ...]
    bit_summary: tuple[FallbackBitSummary, ...]
    slice_summary: tuple[FallbackSliceSummary, ...]


@dataclass(frozen=True)
class PatternEvidence:
    dto_kind: str
    evidence_id: str
    step_id: str
    subject_ref: str
    family: str
    operator_supported: str
    expression: str
    source_refs: tuple[str, ...]
    pattern_target_ref: str
    role_binding: PatternRoleBinding
    coverage: PatternCoverage
    branch_coverage: tuple[PatternBranchCoverage, ...]
    row_evidence: tuple[PatternRowEvidence, ...]
    bit_summary: tuple[PatternBitSummary, ...]
    slice_summary: tuple[PatternSliceSummary, ...]
    unary_mapping: tuple[UnaryBitMapping, ...]
    fallback_signature: TruthTableSignatureEvidence | None
    fallback_evidence: (
        XorDifferencePatternEvidence
        | OneSupportIntersectionPatternEvidence
        | ZeroSupportIntersectionPatternEvidence
        | None
    )
    support_level: str


@dataclass(frozen=True)
class PatternEvidenceBundle:
    dto_kind: str
    bundle_id: str
    step_id: str
    subject_ref: str
    operator_supported: str
    expression: str
    evidence_ids: tuple[str, ...]
    required_families: tuple[str, ...]
    present_families: tuple[str, ...]
    missing_families: tuple[str, ...]
    branch_coverage: tuple[PatternBranchCoverage, ...]
    fallback_evidence: tuple[
        TruthTableSignatureEvidence
        | XorDifferencePatternEvidence
        | OneSupportIntersectionPatternEvidence
        | ZeroSupportIntersectionPatternEvidence,
        ...,
    ]
    coverage: PatternCoverage
    support_level: str


@dataclass(frozen=True)
class SourceVisibility:
    dto_kind: str
    visible_columns_before: tuple[str, ...]
    required_source_columns: tuple[str, ...]
    all_sources_visible: bool
    illegal_sources: tuple[str, ...]


@dataclass(frozen=True)
class EvidenceCoverage:
    dto_kind: str
    support_row_count: int
    comparable_row_count: int
    supported_bit_count: int
    comparable_bit_count: int
    supported_slices: tuple[BitSlice, ...]
    uncovered_slices: tuple[BitSlice, ...]
    rows_with_direct_support: tuple[str, ...]
    rows_with_partial_support: tuple[str, ...]
    rows_with_diagnostic_support: tuple[str, ...]


@dataclass(frozen=True)
class OperationHypothesis:
    dto_kind: str
    step_id: str
    candidate_id: str
    result_column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    pattern_bundles: tuple[PatternEvidenceBundle, ...]
    pattern_evidence: tuple[PatternEvidence, ...]
    visible_pattern_observations: tuple[VisiblePatternObservation, ...]
    computed_column_ref: str
    validation_ref: str | None
    evidence_refs: tuple[str, ...]
    source_visibility: SourceVisibility
    coverage: EvidenceCoverage


class PatternEvidenceBuilder:
    def __init__(self, support_row_count: int) -> None:
        self._support_row_count = support_row_count
        self._next_evidence = 1
        self._next_bundle = 1

    def build_hypothesis(
        self,
        *,
        step_id: str,
        candidate_id: str,
        column: ComputedColumn,
        visible_columns_before: tuple[str, ...],
        visible_target_ref: str | None = None,
        visible_target_values_by_row: Mapping[str, str] | None = None,
    ) -> OperationHypothesis:
        if step_id == "Step_1":
            evidence, required = self._unary_evidence(step_id, column)
        else:
            evidence, required = self._composition_evidence(step_id, column)
        bundle = self._bundle(step_id, column, evidence, required)
        coverage = self._hypothesis_coverage(evidence)
        source_visibility = self._source_visibility(column, visible_columns_before)
        visible_observations = _visible_pattern_observations(
            step_id=step_id,
            column=column,
            visible_columns_before=visible_columns_before,
            visible_target_ref=visible_target_ref,
            visible_target_values_by_row=visible_target_values_by_row,
        )
        return OperationHypothesis(
            dto_kind="public",
            step_id=step_id,
            candidate_id=candidate_id,
            result_column_id=column.column_id,
            expression=column.expression,
            operator=column.operator,
            source_refs=column.source_refs,
            pattern_bundles=(bundle,),
            pattern_evidence=evidence,
            visible_pattern_observations=visible_observations,
            computed_column_ref=column.column_id,
            validation_ref=None,
            evidence_refs=(
                bundle.bundle_id,
                *(item.evidence_id for item in evidence),
                *(
                    item.evidence_id
                    for item in bundle.fallback_evidence
                    if hasattr(item, "evidence_id")
                ),
            ),
            source_visibility=source_visibility,
            coverage=coverage,
        )

    def _unary_evidence(
        self, step_id: str, column: ComputedColumn
    ) -> tuple[tuple[PatternEvidence, ...], tuple[str, ...]]:
        mappings = _unary_mappings(column.expression)
        families: list[tuple[str, tuple[UnaryBitMapping, ...]]] = []
        for family in (
            "same_slice_equality",
            "inverted_slice_equality",
            "shifted_slice_equality",
            "inverted_shifted_slice_equality",
            "constant_region",
        ):
            family_mappings = tuple(
                mapping for mapping in mappings if _unary_family(mapping) == family
            )
            if family_mappings:
                families.append((family, family_mappings))
        evidence = tuple(
            self._pattern_evidence(
                step_id=step_id,
                column=column,
                family=family,
                role_binding=_role_binding(column, family),
                branch_coverage=(),
                row_evidence=_row_evidence(column, None),
                bit_summary=_bit_summary(column, family_mappings),
                slice_summary=_unary_slice_summary(column, family_mappings),
                unary_mapping=family_mappings,
                fallback_signature=None,
                fallback_evidence=None,
                support_level=_unary_support_level(column, family_mappings),
            )
            for family, family_mappings in families
        )
        return evidence, tuple(family for family, _ in families)

    def _composition_evidence(
        self, step_id: str, column: ComputedColumn
    ) -> tuple[tuple[PatternEvidence, ...], tuple[str, ...]]:
        primary_families = _required_composition_families(column.operator)
        evidence = [
            self._composition_primary_pattern(step_id, column, family)
            for family in primary_families
        ]
        if any(item.support_level != "direct" for item in evidence):
            evidence.extend(self._fallback_patterns(step_id, column))
        return tuple(evidence), primary_families

    def _composition_primary_pattern(
        self, step_id: str, column: ComputedColumn, family: str
    ) -> PatternEvidence:
        condition_value, force_value = _condition_and_force(column.operator, family)
        orientation_sources = _composition_orientation_sources(column)
        condition_source_ref = (
            orientation_sources[1]
            if orientation_sources is not None and condition_value is not None
            else None
        )
        branch_coverage = _composition_branch_coverage(
            column, family, condition_value, condition_source_ref
        )
        support_level = _primary_support_level(branch_coverage)
        return self._pattern_evidence(
            step_id=step_id,
            column=column,
            family=family,
            role_binding=_role_binding(
                column,
                family,
                condition_value=condition_value,
                force_value=force_value,
                orientation_sources=orientation_sources,
            ),
            branch_coverage=branch_coverage,
            row_evidence=_row_evidence(column, condition_value, condition_source_ref),
            bit_summary=_composition_bit_summary(
                column, condition_value, condition_source_ref
            ),
            slice_summary=_composition_slice_summary(column, family, support_level),
            unary_mapping=(),
            fallback_signature=None,
            fallback_evidence=None,
            support_level=support_level,
        )

    def _fallback_patterns(
        self, step_id: str, column: ComputedColumn
    ) -> tuple[PatternEvidence, ...]:
        families = ["truth_table_signature_pattern"]
        if column.operator == "XOR":
            families.append("xor_difference_pattern")
        elif column.operator == "AND":
            families.append("one_support_intersection_pattern")
        elif column.operator == "OR":
            families.append("zero_support_intersection_pattern")
        support_level = "diagnostic" if _mismatched_bit_count(column) else "fallback"
        return tuple(
            self._pattern_evidence(
                step_id=step_id,
                column=column,
                family=family,
                role_binding=_role_binding(column, family),
                branch_coverage=(),
                row_evidence=_row_evidence(column, None, None),
                bit_summary=_composition_bit_summary(column, None, None),
                slice_summary=_composition_slice_summary(column, family, support_level),
                unary_mapping=(),
                fallback_signature=_truth_table_signature(column)
                if family == "truth_table_signature_pattern"
                else None,
                fallback_evidence=None,
                support_level=support_level,
            )
            for family in families
        )

    def _operator_fallback_details(
        self, column: ComputedColumn, family: str
    ) -> tuple[
        XorDifferencePatternEvidence
        | OneSupportIntersectionPatternEvidence
        | ZeroSupportIntersectionPatternEvidence,
        ...,
    ]:
        if family == "xor_difference_pattern":
            mismatched_bits = _mismatched_bit_count(column)
            exact_row_count = sum(
                1
                for row in _support_rows(column)
                if row.computed_value == _expected_value(column, row)
            )
            matched_bit_count = (_support_row_count(column) * 8) - mismatched_bits
            return tuple(
                XorDifferencePatternEvidence(
                    dto_kind="public",
                    evidence_id=self._next_pattern_evidence_id(),
                    orientation=orientation,
                    exact_row_count=exact_row_count,
                    matched_bit_count=matched_bit_count,
                    mismatched_bit_count=mismatched_bits,
                    row_summaries=_fallback_row_summaries(column),
                    bit_summary=_fallback_bit_summary(column),
                    slice_summary=_fallback_slice_summary("xor_difference_matches"),
                )
                for orientation in (
                    "result_xor_left_equals_right",
                    "result_xor_right_equals_left",
                )
            )
        if family == "one_support_intersection_pattern":
            result_ones = _count_result_bits(column, "1")
            expected_ones = _count_expected_bits(column, "1")
            return (
                OneSupportIntersectionPatternEvidence(
                    dto_kind="public",
                    evidence_id=self._next_pattern_evidence_id(),
                    result_one_count=result_ones,
                    intersection_one_count=min(result_ones, expected_ones),
                    missing_one_count=max(0, expected_ones - result_ones),
                    excess_one_count=max(0, result_ones - expected_ones),
                    row_summaries=_fallback_row_summaries(column),
                    bit_summary=_fallback_bit_summary(column),
                    slice_summary=_fallback_slice_summary(
                        "one_support_intersection_matches"
                    ),
                ),
            )
        if family == "zero_support_intersection_pattern":
            result_zeroes = _count_result_bits(column, "0")
            expected_zeroes = _count_expected_bits(column, "0")
            return (
                ZeroSupportIntersectionPatternEvidence(
                    dto_kind="public",
                    evidence_id=self._next_pattern_evidence_id(),
                    result_zero_count=result_zeroes,
                    intersection_zero_count=min(result_zeroes, expected_zeroes),
                    missing_zero_count=max(0, expected_zeroes - result_zeroes),
                    excess_zero_count=max(0, result_zeroes - expected_zeroes),
                    row_summaries=_fallback_row_summaries(column),
                    bit_summary=_fallback_bit_summary(column),
                    slice_summary=_fallback_slice_summary(
                        "zero_support_intersection_matches"
                    ),
                ),
            )
        return ()

    def _pattern_evidence(
        self,
        *,
        step_id: str,
        column: ComputedColumn,
        family: str,
        role_binding: PatternRoleBinding,
        branch_coverage: tuple[PatternBranchCoverage, ...],
        row_evidence: tuple[PatternRowEvidence, ...],
        bit_summary: tuple[PatternBitSummary, ...],
        slice_summary: tuple[PatternSliceSummary, ...],
        unary_mapping: tuple[UnaryBitMapping, ...],
        fallback_signature: TruthTableSignatureEvidence | None,
        fallback_evidence: (
            XorDifferencePatternEvidence
            | OneSupportIntersectionPatternEvidence
            | ZeroSupportIntersectionPatternEvidence
            | None
        ),
        support_level: str,
    ) -> PatternEvidence:
        evidence_id = self._next_pattern_evidence_id()
        coverage = _coverage(
            support_row_count=_support_row_count(column),
            applicable_row_count=sum(1 for row in row_evidence if row.applicable),
            applicable_bit_count=sum(
                len(summary.applicable_rows) for summary in bit_summary
            ),
            exact_row_count=sum(
                1 for row in row_evidence if row.applicable and row.matched
            ),
            matched_bit_count=sum(len(summary.matched_rows) for summary in bit_summary),
            mismatched_bit_count=sum(
                len(summary.mismatched_rows) for summary in bit_summary
            ),
            support_level=support_level,
        )
        return PatternEvidence(
            dto_kind="public",
            evidence_id=evidence_id,
            step_id=step_id,
            subject_ref=column.column_id,
            family=family,
            operator_supported=column.operator,
            expression=column.expression,
            source_refs=column.source_refs,
            pattern_target_ref=column.column_id,
            role_binding=role_binding,
            coverage=coverage,
            branch_coverage=branch_coverage,
            row_evidence=row_evidence,
            bit_summary=bit_summary,
            slice_summary=slice_summary,
            unary_mapping=unary_mapping,
            fallback_signature=fallback_signature,
            fallback_evidence=fallback_evidence,
            support_level=support_level,
        )

    def _bundle(
        self,
        step_id: str,
        column: ComputedColumn,
        evidence: tuple[PatternEvidence, ...],
        required_families: tuple[str, ...],
    ) -> PatternEvidenceBundle:
        present = tuple(item.family for item in evidence)
        missing = tuple(family for family in required_families if family not in present)
        primary_evidence = tuple(
            item for item in evidence if item.family in required_families
        )
        support_level = _bundle_support_level(primary_evidence, missing)
        branch_coverage = tuple(
            branch for item in primary_evidence for branch in item.branch_coverage
        )
        fallback_evidence = tuple(
            item
            for pattern in evidence
            for item in (pattern.fallback_signature,)
            + self._operator_fallback_details(column, pattern.family)
            if item is not None
        )
        coverage = _merge_coverage(
            tuple(item.coverage for item in evidence), support_level
        )
        return PatternEvidenceBundle(
            dto_kind="public",
            bundle_id=self._next_pattern_bundle_id(),
            step_id=step_id,
            subject_ref=column.column_id,
            operator_supported=column.operator,
            expression=column.expression,
            evidence_ids=tuple(item.evidence_id for item in evidence),
            required_families=required_families,
            present_families=present,
            missing_families=missing,
            branch_coverage=branch_coverage,
            fallback_evidence=fallback_evidence,
            coverage=coverage,
            support_level=support_level,
        )

    def _source_visibility(
        self, column: ComputedColumn, visible_columns_before: tuple[str, ...]
    ) -> SourceVisibility:
        legal = set(visible_columns_before) | {"IN"}
        illegal = tuple(ref for ref in column.source_refs if ref not in legal)
        required_columns = tuple(ref for ref in column.source_refs if ref != "IN")
        return SourceVisibility(
            dto_kind="public",
            visible_columns_before=visible_columns_before,
            required_source_columns=required_columns,
            all_sources_visible=not illegal,
            illegal_sources=illegal,
        )

    def _hypothesis_coverage(
        self, evidence: tuple[PatternEvidence, ...]
    ) -> EvidenceCoverage:
        slices = tuple(
            slice_summary.bit_slice
            for item in evidence
            for slice_summary in item.slice_summary
        )
        rows_with_direct = _rows_for_support(evidence, "direct")
        rows_with_partial = _rows_for_support(evidence, "partial")
        rows_with_diagnostic = _rows_for_support(evidence, "diagnostic")
        return EvidenceCoverage(
            dto_kind="public",
            support_row_count=self._support_row_count,
            comparable_row_count=self._support_row_count,
            supported_bit_count=sum(
                item.coverage.matched_bit_count for item in evidence
            ),
            comparable_bit_count=self._support_row_count * 8,
            supported_slices=slices,
            uncovered_slices=(),
            rows_with_direct_support=rows_with_direct,
            rows_with_partial_support=rows_with_partial,
            rows_with_diagnostic_support=rows_with_diagnostic,
        )

    def _next_pattern_evidence_id(self) -> str:
        evidence_id = self._peek_evidence_id()
        self._next_evidence += 1
        return evidence_id

    def _peek_evidence_id(self) -> str:
        return f"PE_{self._next_evidence}"

    def _next_pattern_bundle_id(self) -> str:
        bundle_id = f"PB_{self._next_bundle}"
        self._next_bundle += 1
        return bundle_id


def _unary_mappings(expression: str) -> tuple[UnaryBitMapping, ...]:
    match = _UNARY_EXPRESSION_RE.fullmatch(expression)
    if match is None:
        return ()
    not_prefix, operator, amount_text = match.groups()
    amount = int(amount_text or 0)
    mappings: list[UnaryBitMapping] = []
    for index, result_bit in enumerate(range(7, -1, -1)):
        source_bit: int | None
        kind: str
        if operator == "NOT":
            source_bit = result_bit
            kind = "inverted"
        elif operator == "SHL":
            source_bit = result_bit - amount
            kind = "shifted"
            if source_bit < 0:
                source_bit = None
                kind = "fill_one" if not_prefix else "fill_zero"
        elif operator == "SHR":
            source_bit = result_bit + amount
            kind = "shifted"
            if source_bit > 7:
                source_bit = None
                kind = "fill_one" if not_prefix else "fill_zero"
        else:
            source_bit = (result_bit - amount) % 8
            kind = "inverted_shifted" if not_prefix else "wraparound"
        if not_prefix and kind == "shifted":
            kind = "inverted_shifted"
        mappings.append(
            UnaryBitMapping(
                result_bit=result_bit,
                result_bit_label=f"b{result_bit}",
                source_ref="IN",
                source_bit=source_bit,
                source_bit_label=f"b{source_bit}" if source_bit is not None else None,
                mapping_kind=kind,
            )
        )
    return tuple(mappings)


def _unary_family(mapping: UnaryBitMapping) -> str:
    if mapping.mapping_kind == "same":
        return "same_slice_equality"
    if mapping.mapping_kind == "inverted":
        return "inverted_slice_equality"
    if mapping.mapping_kind in {"shifted", "wraparound"}:
        return "shifted_slice_equality"
    if mapping.mapping_kind == "inverted_shifted":
        return "inverted_shifted_slice_equality"
    return "constant_region"


def _unary_support_level(
    column: ComputedColumn, mappings: tuple[UnaryBitMapping, ...]
) -> str:
    if _slice_is_coincidental_constant(column, mappings):
        return "partial"
    return "direct" if _support_row_count(column) >= 1 and mappings else "diagnostic"


def _slice_is_coincidental_constant(
    column: ComputedColumn, mappings: tuple[UnaryBitMapping, ...]
) -> bool:
    if not mappings or not all(
        mapping.mapping_kind == "wraparound" for mapping in mappings
    ):
        return False
    indexes = tuple(_bit_index(mapping.result_bit) for mapping in mappings)
    values = {
        "".join(row.computed_value[index] for index in indexes)
        for row in _support_rows(column)
    }
    return len(values) == 1


def _unary_slice_summary(
    column: ComputedColumn, mappings: tuple[UnaryBitMapping, ...]
) -> tuple[PatternSliceSummary, ...]:
    if not mappings:
        return ()
    support_level = _unary_support_level(column, mappings)
    coincidental = _slice_is_coincidental_constant(column, mappings)
    bit_slice = _bit_slice(mappings[0].result_bit, mappings[-1].result_bit)
    indexes = tuple(_bit_index(mapping.result_bit) for mapping in mappings)
    return (
        PatternSliceSummary(
            bit_slice=bit_slice,
            source_slice_values_by_row={
                row.row_id: {
                    "IN": _source_slice(row.source_values["IN"], mappings),
                }
                for row in _support_rows(column)
            },
            candidate_slice_values_by_row={
                row.row_id: "".join(row.computed_value[index] for index in indexes)
                for row in _support_rows(column)
            },
            expected_slice_values_by_row={
                row.row_id: "".join(row.computed_value[index] for index in indexes)
                for row in _support_rows(column)
            },
            matched_rows=tuple(row.row_id for row in _support_rows(column)),
            mismatched_rows=(),
            relation=mappings[0].mapping_kind,
            support_level=support_level,
            coincidental_constant_possible=coincidental,
        ),
    )


def _source_slice(source_value: str, mappings: tuple[UnaryBitMapping, ...]) -> str:
    bits = []
    for mapping in mappings:
        if mapping.source_bit is None:
            bits.append("1" if mapping.mapping_kind == "fill_one" else "0")
        else:
            bits.append(source_value[_bit_index(mapping.source_bit)])
    return "".join(bits)


def _required_composition_families(operator: str) -> tuple[str, ...]:
    if operator == "XOR":
        return ("conditional_follow_pattern", "conditional_invert_pattern")
    if operator == "AND":
        return ("conditional_force_zero_pattern", "conditional_follow_pattern")
    if operator == "OR":
        return ("conditional_follow_pattern", "conditional_force_one_pattern")
    if operator == "CHOICE":
        return ("selector_split_pattern",)
    if operator == "MAJ":
        return ("consensus_pattern",)
    return ("truth_table_signature_pattern",)


def _condition_and_force(operator: str, family: str) -> tuple[int | None, int | None]:
    if operator in {"XOR", "AND", "OR"}:
        if family in {"conditional_invert_pattern", "conditional_force_one_pattern"}:
            return 1, 1 if family == "conditional_force_one_pattern" else None
        if family == "conditional_force_zero_pattern":
            return 0, 0
        return 0 if operator in {"XOR", "OR"} else 1, None
    return None, None


def _composition_orientation_sources(column: ComputedColumn) -> tuple[str, str] | None:
    if column.operator not in {"XOR", "AND", "OR"} or len(column.source_refs) != 2:
        return None
    public_order = (column.source_refs[0], column.source_refs[1])
    reversed_order = (column.source_refs[1], column.source_refs[0])
    public_score = _orientation_score(column, public_order, public_order_rank=0)
    reversed_score = _orientation_score(column, reversed_order, public_order_rank=-1)
    return public_order if public_score >= reversed_score else reversed_order


def _orientation_score(
    column: ComputedColumn, source_refs: tuple[str, str], *, public_order_rank: int
) -> tuple[int, int, int, int, int, int]:
    branch_coverages = tuple(
        branch
        for family in _required_composition_families(column.operator)
        for branch in _composition_branch_coverage(
            column,
            family,
            _condition_and_force(column.operator, family)[0],
            source_refs[1],
        )
    )
    direct_branch_count = sum(
        branch.support_level == "direct" for branch in branch_coverages
    )
    exact_row_count = sum(branch.exact_row_count for branch in branch_coverages)
    matched_bit_count = sum(branch.matched_bit_count for branch in branch_coverages)
    mismatched_bit_count = sum(
        branch.mismatched_bit_count for branch in branch_coverages
    )
    applicable_bits = tuple(branch.applicable_bit_count for branch in branch_coverages)
    branch_balance = (
        -abs(applicable_bits[0] - applicable_bits[1])
        if len(applicable_bits) == 2
        else 0
    )
    return (
        direct_branch_count,
        exact_row_count,
        matched_bit_count,
        -mismatched_bit_count,
        branch_balance,
        public_order_rank,
    )


def _composition_branch_coverage(
    column: ComputedColumn,
    family: str,
    condition_value: int | None,
    condition_source_ref: str | None = None,
) -> tuple[PatternBranchCoverage, ...]:
    if column.operator in {"XOR", "AND", "OR"}:
        branch = _branch_coverage(column, family, condition_value, condition_source_ref)
        return (branch,)
    if column.operator == "CHOICE":
        return (
            _branch_coverage(column, family, 0, None),
            _branch_coverage(column, family, 1, None),
        )
    if column.operator == "MAJ":
        return (_branch_coverage(column, family, None, None),)
    return ()


def _branch_coverage(
    column: ComputedColumn,
    family: str,
    condition_value: int | None,
    condition_source_ref: str | None,
) -> PatternBranchCoverage:
    applicable_by_row: dict[str, int] = {}
    mismatched_by_row: dict[str, int] = {}
    for row in _support_rows(column):
        applicable_bits = 0
        mismatch_bits = 0
        for index in range(8):
            if _bit_applies(column, row, index, condition_value, condition_source_ref):
                applicable_bits += 1
                if row.computed_value[index] != _expected_value(column, row)[index]:
                    mismatch_bits += 1
        if applicable_bits:
            applicable_by_row[row.row_id] = applicable_bits
            if mismatch_bits:
                mismatched_by_row[row.row_id] = mismatch_bits
    applicable_bit_count = sum(applicable_by_row.values())
    mismatched_bit_count = sum(mismatched_by_row.values())
    matched_bit_count = applicable_bit_count - mismatched_bit_count
    support_row_count = _support_row_count(column)
    exact_row_count = sum(
        1 for row_id in applicable_by_row if row_id not in mismatched_by_row
    )
    support_level = _support_level(
        applicable_by_row,
        applicable_bit_count,
        mismatched_bit_count,
        support_row_count=support_row_count,
        max_possible_applicable_bits=support_row_count * 8,
    )
    missing_reason = None
    if mismatched_bit_count:
        missing_reason = (
            "row_mismatch_present"
            if len(mismatched_by_row) > 1
            else "bit_mismatch_present"
        )
    elif not applicable_by_row:
        missing_reason = (
            "missing_condition_zero_branch"
            if condition_value == 0
            else "missing_condition_one_branch"
        )
    elif support_level == "partial":
        missing_reason = "weak_branch_coverage"
    return PatternBranchCoverage(
        branch_name=f"{family}:{condition_value}"
        if condition_value is not None
        else family,
        condition_value=condition_value,
        applicable_row_count=len(applicable_by_row),
        applicable_bit_count=applicable_bit_count,
        exact_row_count=exact_row_count,
        matched_bit_count=matched_bit_count,
        mismatched_bit_count=mismatched_bit_count,
        missing_reason=missing_reason,
        support_level=support_level,
    )


def _bit_applies(
    column: ComputedColumn,
    row: ComputedRowValue,
    index: int,
    condition_value: int | None,
    condition_source_ref: str | None = None,
) -> bool:
    if column.operator in {"XOR", "AND", "OR"}:
        source_ref = condition_source_ref or column.source_refs[1]
        return int(row.source_values[source_ref][index]) == condition_value
    if column.operator == "CHOICE":
        return int(row.source_values[column.source_refs[0]][index]) == condition_value
    return True


def _primary_support_level(branches: tuple[PatternBranchCoverage, ...]) -> str:
    if not branches:
        return "diagnostic"
    if any(branch.mismatched_bit_count for branch in branches):
        return "diagnostic"
    if all(branch.support_level == "direct" for branch in branches):
        return "direct"
    return "partial"


def _support_level(
    applicable_by_row: Mapping[str, int],
    applicable_bit_count: int,
    mismatches: int,
    *,
    support_row_count: int,
    max_possible_applicable_bits: int,
) -> str:
    if mismatches:
        return "diagnostic"
    required_rows = min(MIN_APPLICABLE_ROWS, support_row_count)
    required_bits = min(MIN_APPLICABLE_BITS, max_possible_applicable_bits)
    if (
        required_rows > 0
        and required_bits > 0
        and len(applicable_by_row) >= required_rows
        and applicable_bit_count >= required_bits
        and len(applicable_by_row) >= MIN_EXACT_ROWS
    ):
        return "direct"
    if applicable_by_row:
        return "partial"
    return "diagnostic"


def _composition_bit_summary(
    column: ComputedColumn,
    condition_value: int | None,
    condition_source_ref: str | None = None,
) -> tuple[PatternBitSummary, ...]:
    summaries: list[PatternBitSummary] = []
    expected_by_row = {
        row.row_id: _expected_value(column, row) for row in _support_rows(column)
    }
    for index, bit in enumerate(range(7, -1, -1)):
        applicable = tuple(
            row.row_id
            for row in _support_rows(column)
            if condition_value is None
            or _bit_applies(column, row, index, condition_value, condition_source_ref)
        )
        matched = tuple(
            row.row_id
            for row in _support_rows(column)
            if row.row_id in applicable
            and row.computed_value[index] == expected_by_row[row.row_id][index]
        )
        mismatched = tuple(row_id for row_id in applicable if row_id not in matched)
        non_applicable = tuple(
            row.row_id for row in _support_rows(column) if row.row_id not in applicable
        )
        summaries.append(
            PatternBitSummary(
                bit=bit,
                bit_label=f"b{bit}",
                applicable_rows=applicable,
                matched_rows=matched,
                mismatched_rows=mismatched,
                non_applicable_rows=non_applicable,
                support_level="diagnostic"
                if mismatched
                else "direct"
                if applicable
                else "diagnostic",
            )
        )
    return tuple(summaries)


def _visible_pattern_observations(
    *,
    step_id: str,
    column: ComputedColumn,
    visible_columns_before: tuple[str, ...],
    visible_target_ref: str | None,
    visible_target_values_by_row: Mapping[str, str] | None,
) -> tuple[VisiblePatternObservation, ...]:
    if step_id == "Step_1" and column.source_refs == ("IN",):
        return _visible_unary_observations(
            step_id=step_id,
            column=column,
            visible_columns_before=visible_columns_before,
        )
    if len(column.source_refs) != 2 or visible_target_values_by_row is None:
        return ()
    if visible_target_ref != "OUT" or column.operator not in {"XOR", "OR", "AND"}:
        return ()
    reference_ref, condition_ref = column.source_refs
    observations: list[VisiblePatternObservation] = []
    if column.operator in {"XOR", "OR"}:
        observations.append(
            _visible_binary_observation(
                observation_id="VPO_1",
                step_id=step_id,
                column=column,
                visible_columns_before=visible_columns_before,
                visible_target_ref=visible_target_ref,
                visible_target_values_by_row=visible_target_values_by_row,
                family="conditional_follow_pattern",
                condition_value="0",
                reference_ref=reference_ref,
                condition_ref=condition_ref,
                relation=f"{visible_target_ref} follows {reference_ref} where {condition_ref} is 0",
                target_relation="follow",
                force_value=None,
            )
        )
    if column.operator == "XOR":
        observations.append(
            _visible_binary_observation(
                observation_id="VPO_2",
                step_id=step_id,
                column=column,
                visible_columns_before=visible_columns_before,
                visible_target_ref=visible_target_ref,
                visible_target_values_by_row=visible_target_values_by_row,
                family="conditional_invert_pattern",
                condition_value="1",
                reference_ref=reference_ref,
                condition_ref=condition_ref,
                relation=f"{visible_target_ref} is NOT {reference_ref} where {condition_ref} is 1",
                target_relation="invert",
                force_value=None,
            )
        )
    elif column.operator == "OR":
        observations.append(
            _visible_binary_observation(
                observation_id="VPO_2",
                step_id=step_id,
                column=column,
                visible_columns_before=visible_columns_before,
                visible_target_ref=visible_target_ref,
                visible_target_values_by_row=visible_target_values_by_row,
                family="conditional_force_one_pattern",
                condition_value="1",
                reference_ref=reference_ref,
                condition_ref=condition_ref,
                relation=f"{visible_target_ref} is 1 where {condition_ref} is 1",
                target_relation="force",
                force_value="1",
            )
        )
    elif column.operator == "AND":
        observations.extend(
            (
                _visible_binary_observation(
                    observation_id="VPO_1",
                    step_id=step_id,
                    column=column,
                    visible_columns_before=visible_columns_before,
                    visible_target_ref=visible_target_ref,
                    visible_target_values_by_row=visible_target_values_by_row,
                    family="conditional_force_zero_pattern",
                    condition_value="0",
                    reference_ref=reference_ref,
                    condition_ref=condition_ref,
                    relation=f"{visible_target_ref} is 0 where {condition_ref} is 0",
                    target_relation="force",
                    force_value="0",
                ),
                _visible_binary_observation(
                    observation_id="VPO_2",
                    step_id=step_id,
                    column=column,
                    visible_columns_before=visible_columns_before,
                    visible_target_ref=visible_target_ref,
                    visible_target_values_by_row=visible_target_values_by_row,
                    family="conditional_follow_pattern",
                    condition_value="1",
                    reference_ref=reference_ref,
                    condition_ref=condition_ref,
                    relation=f"{visible_target_ref} follows {reference_ref} where {condition_ref} is 1",
                    target_relation="follow",
                    force_value=None,
                ),
            )
        )
    return tuple(
        observation for observation in observations if observation.public_evidence_bits
    )


def _visible_unary_observations(
    *,
    step_id: str,
    column: ComputedColumn,
    visible_columns_before: tuple[str, ...],
) -> tuple[VisiblePatternObservation, ...]:
    observations: list[VisiblePatternObservation] = []
    for index, (family, mappings) in enumerate(_unary_mapping_groups(column), start=1):
        observations.append(
            _visible_unary_observation(
                observation_id=(f"VPO_{column.column_id.removeprefix('Col_')}_{index}"),
                step_id=step_id,
                column=column,
                visible_columns_before=visible_columns_before,
                family=family,
                mappings=mappings,
                visible_target_ref=(
                    f"Target_Explaining_Bundle_{column.column_id.removeprefix('Col_')}"
                ),
            )
        )
    return tuple(observations)


def _unary_mapping_groups(
    column: ComputedColumn,
) -> tuple[tuple[str, tuple[UnaryBitMapping, ...]], ...]:
    mappings = _unary_mappings(column.expression)
    groups: list[tuple[str, tuple[UnaryBitMapping, ...]]] = []
    for family in (
        "same_slice_equality",
        "inverted_slice_equality",
        "shifted_slice_equality",
        "inverted_shifted_slice_equality",
        "constant_region",
    ):
        family_mappings = tuple(
            mapping for mapping in mappings if _unary_family(mapping) == family
        )
        if family_mappings:
            groups.append((family, family_mappings))
    return tuple(groups)


def _visible_unary_observation(
    *,
    observation_id: str,
    step_id: str,
    column: ComputedColumn,
    visible_columns_before: tuple[str, ...],
    family: str,
    mappings: tuple[UnaryBitMapping, ...],
    visible_target_ref: str,
) -> VisiblePatternObservation:
    bit_labels = tuple(mapping.result_bit_label for mapping in mappings)
    slices: list[VisiblePatternSliceEvidence] = []
    bits: list[VisiblePatternBitEvidence] = []
    relation = f"{visible_target_ref} is explained by visible IN bit slices"
    for row in _support_rows(column):
        source_bits = tuple(
            row.source_values["IN"][_bit_index(mapping.source_bit)]
            if mapping.source_bit is not None
            else "1"
            if mapping.mapping_kind == "fill_one"
            else "0"
            for mapping in mappings
        )
        target_bits = tuple(
            _visible_unary_target_bit(row.source_values["IN"], mapping)
            for mapping in mappings
        )
        slices.append(
            VisiblePatternSliceEvidence(
                dto_kind="public",
                evidence_ref=f"{observation_id}:{row.row_id}:slice",
                observation_id=observation_id,
                row_id=row.row_id,
                visible_source_refs=("IN",),
                visible_target_ref=visible_target_ref,
                bit_labels=bit_labels,
                source_bits_by_ref={"IN": source_bits},
                target_bits=target_bits,
                relation=relation,
            )
        )
        bits.extend(
            VisiblePatternBitEvidence(
                dto_kind="public",
                evidence_ref=f"{observation_id}:{row.row_id}:{mapping.result_bit_label}",
                observation_id=observation_id,
                row_id=row.row_id,
                bit_label=mapping.result_bit_label,
                visible_source_refs=("IN",),
                visible_target_ref=visible_target_ref,
                source_bits_by_ref={"IN": source_bit},
                target_bit=target_bit,
                relation=relation,
            )
            for mapping, source_bit, target_bit in zip(
                mappings, source_bits, target_bits, strict=True
            )
        )
    return VisiblePatternObservation(
        dto_kind="public",
        observation_id=observation_id,
        step_id=step_id,
        visible_columns_before=visible_columns_before,
        family=family,
        visible_sources=("IN",),
        visible_target=visible_target_ref,
        role_binding={
            "source_ref": "IN",
            "target_ref": visible_target_ref,
            "target_role": "target_explaining_bundle",
        },
        public_evidence_slices=tuple(slices),
        public_evidence_bits=tuple(bits),
    )


def _visible_unary_target_bit(source_value: str, mapping: UnaryBitMapping) -> str:
    if mapping.source_bit is None:
        return "1" if mapping.mapping_kind == "fill_one" else "0"
    bit = source_value[_bit_index(mapping.source_bit)]
    if mapping.mapping_kind in {"inverted", "inverted_shifted"}:
        return "1" if bit == "0" else "0"
    return bit


def _visible_binary_observation(
    *,
    observation_id: str,
    step_id: str,
    column: ComputedColumn,
    visible_columns_before: tuple[str, ...],
    visible_target_ref: str,
    visible_target_values_by_row: Mapping[str, str],
    family: str,
    condition_value: str,
    reference_ref: str,
    condition_ref: str,
    relation: str,
    target_relation: str,
    force_value: str | None,
) -> VisiblePatternObservation:
    slices: list[VisiblePatternSliceEvidence] = []
    bits: list[VisiblePatternBitEvidence] = []
    for row in _support_rows(column):
        target_value = visible_target_values_by_row[row.row_id]
        matching_indexes = tuple(
            index
            for index in range(8)
            if row.source_values[condition_ref][index] == condition_value
            and _visible_binary_relation_matches(
                source_bit=row.source_values[reference_ref][index],
                target_bit=target_value[index],
                target_relation=target_relation,
                force_value=force_value,
            )
        )
        bit_labels = tuple(f"b{7 - index}" for index in matching_indexes)
        source_bits = {
            reference_ref: tuple(
                row.source_values[reference_ref][index] for index in matching_indexes
            ),
            condition_ref: tuple(
                row.source_values[condition_ref][index] for index in matching_indexes
            ),
        }
        target_bits = tuple(target_value[index] for index in matching_indexes)
        slices.append(
            VisiblePatternSliceEvidence(
                dto_kind="public",
                evidence_ref=f"{observation_id}:{row.row_id}:slice",
                observation_id=observation_id,
                row_id=row.row_id,
                visible_source_refs=column.source_refs,
                visible_target_ref=visible_target_ref,
                bit_labels=bit_labels,
                source_bits_by_ref=source_bits,
                target_bits=target_bits,
                relation=relation,
            )
        )
        bits.extend(
            VisiblePatternBitEvidence(
                dto_kind="public",
                evidence_ref=f"{observation_id}:{row.row_id}:{bit_label}",
                observation_id=observation_id,
                row_id=row.row_id,
                bit_label=bit_label,
                visible_source_refs=column.source_refs,
                visible_target_ref=visible_target_ref,
                source_bits_by_ref={
                    reference_ref: row.source_values[reference_ref][index],
                    condition_ref: row.source_values[condition_ref][index],
                },
                target_bit=target_value[index],
                relation=relation,
            )
            for index, bit_label in zip(matching_indexes, bit_labels, strict=True)
        )
    return VisiblePatternObservation(
        dto_kind="public",
        observation_id=observation_id,
        step_id=step_id,
        visible_columns_before=visible_columns_before,
        family=family,
        visible_sources=column.source_refs,
        visible_target=visible_target_ref,
        role_binding={
            "condition_ref": condition_ref,
            "condition_value": condition_value,
            "reference_ref": reference_ref,
            "target_ref": visible_target_ref,
        },
        public_evidence_slices=tuple(slices),
        public_evidence_bits=tuple(bits),
    )


def _visible_binary_relation_matches(
    *,
    source_bit: str,
    target_bit: str,
    target_relation: str,
    force_value: str | None,
) -> bool:
    if target_relation == "follow":
        return target_bit == source_bit
    if target_relation == "invert":
        return target_bit != source_bit
    return target_bit == force_value


def _bit_summary(
    column: ComputedColumn, mappings: tuple[UnaryBitMapping, ...]
) -> tuple[PatternBitSummary, ...]:
    mapped_bits = {mapping.result_bit for mapping in mappings}
    expected_by_row = {
        row.row_id: _expected_value(column, row) for row in _support_rows(column)
    }
    summaries: list[PatternBitSummary] = []
    for bit in range(7, -1, -1):
        index = _bit_index(bit)
        applicable = (
            tuple(row.row_id for row in _support_rows(column))
            if bit in mapped_bits
            else ()
        )
        matched = tuple(
            row.row_id
            for row in _support_rows(column)
            if bit in mapped_bits
            and row.computed_value[index] == expected_by_row[row.row_id][index]
        )
        mismatched = tuple(row_id for row_id in applicable if row_id not in matched)
        summaries.append(
            PatternBitSummary(
                bit=bit,
                bit_label=f"b{bit}",
                applicable_rows=applicable,
                matched_rows=matched,
                mismatched_rows=mismatched,
                non_applicable_rows=()
                if bit in mapped_bits
                else tuple(row.row_id for row in _support_rows(column)),
                support_level="diagnostic"
                if mismatched
                else "direct"
                if bit in mapped_bits
                else "diagnostic",
            )
        )
    return tuple(summaries)


def _composition_slice_summary(
    column: ComputedColumn, family: str, support_level: str
) -> tuple[PatternSliceSummary, ...]:
    expected_by_row = {
        row.row_id: _expected_value(column, row) for row in _support_rows(column)
    }
    matched_rows = tuple(
        row.row_id
        for row in _support_rows(column)
        if row.computed_value == expected_by_row[row.row_id]
    )
    mismatched_rows = tuple(
        row.row_id for row in _support_rows(column) if row.row_id not in matched_rows
    )
    bit_slice = _bit_slice(7, 0)
    return (
        PatternSliceSummary(
            bit_slice=bit_slice,
            source_slice_values_by_row={
                row.row_id: dict(row.source_values) for row in _support_rows(column)
            },
            candidate_slice_values_by_row={
                row.row_id: row.computed_value for row in _support_rows(column)
            },
            expected_slice_values_by_row={
                row.row_id: expected_by_row[row.row_id] for row in _support_rows(column)
            },
            matched_rows=matched_rows,
            mismatched_rows=mismatched_rows,
            relation=family,
            support_level=support_level,
            coincidental_constant_possible=False,
        ),
    )


def _row_evidence(
    column: ComputedColumn,
    condition_value: int | None,
    condition_source_ref: str | None = None,
) -> tuple[PatternRowEvidence, ...]:
    return tuple(
        _row_evidence_for_row(column, row, condition_value, condition_source_ref)
        for row in _support_rows(column)
    )


def _row_evidence_for_row(
    column: ComputedColumn,
    row: ComputedRowValue,
    condition_value: int | None,
    condition_source_ref: str | None = None,
) -> PatternRowEvidence:
    mismatch_bits: list[int] = []
    applicable = False
    expected = _expected_value(column, row)
    for index, bit in enumerate(range(7, -1, -1)):
        if condition_value is None or _bit_applies(
            column, row, index, condition_value, condition_source_ref
        ):
            applicable = True
            if row.computed_value[index] != expected[index]:
                mismatch_bits.append(bit)
    return PatternRowEvidence(
        row_id=row.row_id,
        source_values=dict(row.source_values),
        candidate_value=row.computed_value,
        expected_value=expected,
        applicable=applicable,
        matched=applicable and not mismatch_bits,
        mismatch_bits=tuple(mismatch_bits),
    )


def _role_binding(
    column: ComputedColumn,
    family: str,
    *,
    condition_value: int | None = None,
    force_value: int | None = None,
    orientation_sources: tuple[str, str] | None = None,
) -> PatternRoleBinding:
    source_refs = column.source_refs
    roles = {
        1: ("unary_source",),
        2: ("left_operand", "right_operand"),
        3: ("selector", "true_source", "false_source")
        if column.operator == "CHOICE"
        else ("majority_source", "majority_source", "majority_source"),
    }[len(column.source_refs)]
    if orientation_sources is not None:
        source_refs = orientation_sources
    return PatternRoleBinding(
        operator=column.operator,
        family=family,
        source_roles=tuple(
            PatternSourceRole(source_ref=ref, role=role)
            for ref, role in zip(source_refs, roles, strict=True)
        ),
        orientation="symmetric"
        if column.operator in {"XOR", "AND", "OR", "MAJ"}
        else "hypothesis",
        condition_value=condition_value,
        force_value=force_value,
    )


def _truth_table_signature(column: ComputedColumn) -> TruthTableSignatureEvidence:
    affected_rows = tuple(row.row_id for row in _support_rows(column))
    mismatches = sum(
        row.computed_value[index] != _expected_value(column, row)[index]
        for row in _support_rows(column)
        for index in range(8)
    )
    total = len(affected_rows) * 8
    return TruthTableSignatureEvidence(
        source_tuple=(),
        expected_result_bit=0,
        applicable_count=total,
        match_count=total - mismatches,
        mismatch_count=mismatches,
        affected_rows=affected_rows,
        affected_slices=(_bit_slice(7, 0),),
    )


def _fallback_row_summaries(column: ComputedColumn) -> tuple[FallbackRowSummary, ...]:
    return tuple(_fallback_row_summary(column, row) for row in _support_rows(column))


def _fallback_row_summary(
    column: ComputedColumn, row: ComputedRowValue
) -> FallbackRowSummary:
    expected = _expected_value(column, row)
    mismatched = sum(row.computed_value[index] != expected[index] for index in range(8))
    return FallbackRowSummary(
        row_id=row.row_id,
        matched_bit_count=8 - mismatched,
        mismatched_bit_count=mismatched,
        relation_value=row.computed_value,
        expected_value=expected,
    )


def _fallback_bit_summary(column: ComputedColumn) -> tuple[FallbackBitSummary, ...]:
    summaries: list[FallbackBitSummary] = []
    for index, bit in enumerate(range(7, -1, -1)):
        matched = tuple(
            row.row_id
            for row in _support_rows(column)
            if row.computed_value[index] == _expected_value(column, row)[index]
        )
        mismatched = tuple(
            row.row_id for row in _support_rows(column) if row.row_id not in matched
        )
        summaries.append(
            FallbackBitSummary(
                bit=bit,
                bit_label=f"b{bit}",
                matched_rows=matched,
                mismatched_rows=mismatched,
            )
        )
    return tuple(summaries)


def _expected_value(column: ComputedColumn, row: ComputedRowValue) -> str:
    values = tuple(row.source_values[ref] for ref in column.source_refs)
    if column.operator == "XOR":
        return bit_xor(values[0], values[1])
    if column.operator == "AND":
        return bit_and(values[0], values[1])
    if column.operator == "OR":
        return bit_or(values[0], values[1])
    if column.operator == "CHOICE":
        return bit_choice(values[0], values[1], values[2])
    if column.operator == "MAJ":
        return bit_maj(values[0], values[1], values[2])
    if len(values) == 1:
        return _expected_unary_value(column, row)
    raise ValueError(f"Unsupported pattern operator: {column.operator}")


def _expected_unary_value(column: ComputedColumn, row: ComputedRowValue) -> str:
    result = ["0"] * 8
    mappings = _unary_mappings(column.expression)
    source = row.source_values[column.source_refs[0]]
    for mapping in mappings:
        index = _bit_index(mapping.result_bit)
        if mapping.source_bit is None:
            bit = "1" if mapping.mapping_kind == "fill_one" else "0"
        else:
            bit = source[_bit_index(mapping.source_bit)]
            if mapping.mapping_kind in {"inverted", "inverted_shifted"}:
                bit = "1" if bit == "0" else "0"
        result[index] = bit
    return "".join(result)


def _fallback_slice_summary(relation: str) -> tuple[FallbackSliceSummary, ...]:
    return (
        FallbackSliceSummary(
            bit_slice=_bit_slice(7, 0),
            matched_rows=(),
            mismatched_rows=(),
            relation=relation,
        ),
    )


def _coverage(
    *,
    support_row_count: int,
    applicable_row_count: int,
    applicable_bit_count: int,
    exact_row_count: int,
    matched_bit_count: int,
    mismatched_bit_count: int,
    support_level: str,
) -> PatternCoverage:
    comparable_bits = support_row_count * 8
    return PatternCoverage(
        applicable_row_count=applicable_row_count,
        applicable_bit_count=applicable_bit_count,
        exact_row_count=exact_row_count,
        matched_bit_count=matched_bit_count,
        mismatched_bit_count=mismatched_bit_count,
        non_applicable_bit_count=max(0, comparable_bits - applicable_bit_count),
        omitted_slice_count=0,
        omitted_reason=None,
        support_level=support_level,
    )


def _merge_coverage(
    coverages: tuple[PatternCoverage, ...], support_level: str
) -> PatternCoverage:
    if not coverages:
        return _coverage(
            support_row_count=0,
            applicable_row_count=0,
            applicable_bit_count=0,
            exact_row_count=0,
            matched_bit_count=0,
            mismatched_bit_count=0,
            support_level="diagnostic",
        )
    return PatternCoverage(
        applicable_row_count=max(
            coverage.applicable_row_count for coverage in coverages
        ),
        applicable_bit_count=sum(
            coverage.applicable_bit_count for coverage in coverages
        ),
        exact_row_count=max(coverage.exact_row_count for coverage in coverages),
        matched_bit_count=sum(coverage.matched_bit_count for coverage in coverages),
        mismatched_bit_count=sum(
            coverage.mismatched_bit_count for coverage in coverages
        ),
        non_applicable_bit_count=sum(
            coverage.non_applicable_bit_count for coverage in coverages
        ),
        omitted_slice_count=sum(coverage.omitted_slice_count for coverage in coverages),
        omitted_reason=None,
        support_level=support_level,
    )


def _bundle_support_level(
    evidence: tuple[PatternEvidence, ...], missing: tuple[str, ...]
) -> str:
    if missing:
        return "partial"
    if evidence and all(item.support_level == "direct" for item in evidence):
        return "direct"
    if any(item.support_level == "diagnostic" for item in evidence):
        return "diagnostic"
    if any(item.support_level == "partial" for item in evidence):
        return "partial"
    return "fallback" if evidence else "diagnostic"


def _rows_for_support(
    evidence: tuple[PatternEvidence, ...], support_level: str
) -> tuple[str, ...]:
    rows = {
        row.row_id
        for item in evidence
        if item.support_level == support_level
        for row in item.row_evidence
        if row.matched
    }
    return tuple(sorted(rows, key=lambda row_id: int(row_id.split("_")[1])))


def _support_rows(column: ComputedColumn) -> tuple[ComputedRowValue, ...]:
    return tuple(row for row in column.row_values if not row.is_query_row)


def _support_row_count(column: ComputedColumn) -> int:
    return len(_support_rows(column))


def _count_result_bits(column: ComputedColumn, bit_value: str) -> int:
    return sum(row.computed_value.count(bit_value) for row in _support_rows(column))


def _count_expected_bits(column: ComputedColumn, bit_value: str) -> int:
    return sum(
        _expected_value(column, row).count(bit_value) for row in _support_rows(column)
    )


def _mismatched_bit_count(column: ComputedColumn) -> int:
    return sum(
        row.computed_value[index] != _expected_value(column, row)[index]
        for row in _support_rows(column)
        for index in range(8)
    )


def _bit_index(bit: int) -> int:
    return 7 - bit


def _bit_slice(start_bit: int, end_bit: int) -> BitSlice:
    label = f"b{start_bit}" if start_bit == end_bit else f"b{start_bit}..b{end_bit}"
    return BitSlice(
        start_bit=start_bit,
        end_bit=end_bit,
        label=label,
        width=abs(start_bit - end_bit) + 1,
    )
