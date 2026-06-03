# Standalone Contract: Pattern, Validation, And Composition Evidence

This file is the local source of truth for public evidence generation. Evidence is formula-guided structured data, not operation discovery and not prose.

## Stable Ordering And Support Levels

Ordering rules:

- rows: support rows as `Row_1..Row_N` in artifact order; include `Query_Row` only in computation contexts.
- bits: descending public bit order `7, 6, 5, 4, 3, 2, 1, 0`.
- slices: inclusive public labels, e.g. `b7..b6`.
- column plan: ascending `Col_N`.
- steps: ascending `Step_N`.
- materializations within a step: ascending assigned `Col_N`.
- candidates within a step: ascending `candidate_N`.
- evidence: deterministic family order, then row order, then bit/slice order.

Pattern family priority order:

- Step_1: `same_slice_equality`, `inverted_slice_equality`, `shifted_slice_equality`, `inverted_shifted_slice_equality`, `constant_region`.
- Step_2+ primary: `conditional_follow_pattern`, `conditional_invert_pattern`, `conditional_force_zero_pattern`, `conditional_force_one_pattern`, `selector_split_pattern`, `consensus_pattern`.
- Step_2+ fallback: `truth_table_signature_pattern`, `xor_difference_pattern`, `one_support_intersection_pattern`, `zero_support_intersection_pattern`.
- Local structural: `constant_region`, then `sparse_region`, then `dense_region`, then `stable_slice_value`, then `one_support_region`, then `zero_support_region`.

```python
SupportLevel = Literal["direct", "partial", "diagnostic", "fallback"]
BranchLimitation = Literal[
    "missing_condition_zero_branch",
    "missing_condition_one_branch",
    "weak_branch_coverage",
    "bit_mismatch_present",
    "row_mismatch_present",
    "not_applicable_to_operator",
]

MIN_APPLICABLE_BITS = 12
MIN_APPLICABLE_ROWS = 3
MIN_EXACT_ROWS = 1

MAX_PATTERN_SLICES_PER_FAMILY = 6
MAX_LOCAL_STRUCTURAL_EVIDENCE_PER_CANDIDATE = 6
MAX_COMPOSITION_EVIDENCE_PER_STEP = 4
```

Support-level policy:

- `direct`: required family/branch evidence is present, applicable coverage meets capped adequacy thresholds, at least one exact applicable row exists, and there are zero mismatched bits.
- `partial`: evidence supports the operation with no contradictions but coverage is incomplete.
- `diagnostic`: evidence is useful for inspection or rewrite context but is insufficient, ambiguous, or contradictory. Any mismatched bit caps the record at `diagnostic`.
- `fallback`: evidence comes from fallback composition families and is lower-preference support than primary behavioral evidence.
- Support levels are evidence quality only; they are not materialization gates.
- Do not reuse old `MAX_EXCLUDED_ROWS = 1` as an acceptance threshold.
- Apply threshold caps for operation geometry: required applicable bits are `min(12, max_possible_applicable_bits_for_family_or_branch)`.
- `MIN_APPLICABLE_ROWS = 3` is capped by the number of available support rows.
- Evidence with zero exact applicable rows is `diagnostic`.

Deterministic evidence terms:

- `meaningful direct evidence` means `support_level="direct"` after capped row/bit thresholds, at least one exact applicable row, and zero mismatched bits.
- `weak_branch_coverage` means both required branches exist but at least one branch has fewer than `min(MIN_APPLICABLE_ROWS, support_row_count)` applicable rows, fewer than `min(MIN_APPLICABLE_BITS, max_possible_applicable_bits_for_branch)` applicable bits, or zero exact applicable rows.
- Primary behavioral families adequately support an operation when every required primary family is present, every required branch has meaningful direct evidence, and all primary family records have zero mismatched bits.
- Fallback triggers when primary behavioral families do not adequately support the operation and fallback evidence can be computed from visible public sources without contradictions.

Branch/constant policy:

- `XOR`, `AND`, and `OR` require both operation-required branches represented for direct bundle support.
- Missing condition-zero or condition-one coverage lowers otherwise exact primary evidence to `partial` and records `missing_condition_zero_branch` or `missing_condition_one_branch`.
- Weak but non-contradictory branch coverage records `weak_branch_coverage` and is `partial`.
- Mismatched branch evidence records `bit_mismatch_present` or `row_mismatch_present` and is `diagnostic`.
- Shift `constant_region` can be direct fill-edge evidence only when it matches the operation-defined shift fill edge.
- Rotate constant-looking wrapped slices are not conclusive shift evidence. Mark them `partial` or `diagnostic` with `coincidental_constant_possible`.

## Pattern Families

```python
Step1UnaryPatternFamily = Literal[
    "same_slice_equality",
    "inverted_slice_equality",
    "shifted_slice_equality",
    "inverted_shifted_slice_equality",
    "constant_region",
]

Step2CompositionPatternFamily = Literal[
    "conditional_follow_pattern",
    "conditional_invert_pattern",
    "conditional_force_zero_pattern",
    "conditional_force_one_pattern",
    "selector_split_pattern",
    "consensus_pattern",
    "truth_table_signature_pattern",
    "xor_difference_pattern",
    "one_support_intersection_pattern",
    "zero_support_intersection_pattern",
]

PatternFamily = Step1UnaryPatternFamily | Step2CompositionPatternFamily
```

Pattern generation rules:

- Generate evidence only for formula-guided planned columns.
- Do not search arbitrary source combinations.
- Do not invent off-formula candidates.
- Ordinary pattern evidence targets the candidate/result value, not support-row `OUT`.
- Step_1 evidence compares `IN` with the current unary candidate/result value.
- Step_2+ evidence compares visible operation sources with the current composition candidate/result value.
- Support-row `OUT` comparison belongs to validation, root outcome checks, diagnostic comparison records, and candidate-frontier composition evidence.
- Query rows may appear in calculation/final-answer paths but never provide observed-output pattern evidence.

## Pattern And Hypothesis Schemas

```python
@dataclass(frozen=True)
class OperationHypothesis:
    dto_kind: Literal["public"]
    step_id: str
    candidate_id: str
    result_column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    pattern_bundles: tuple[PatternEvidenceBundle, ...]
    pattern_evidence: tuple[PatternEvidence, ...]
    computed_column_ref: str
    validation_ref: str | None
    evidence_refs: tuple[str, ...]
    source_visibility: SourceVisibility
    coverage: EvidenceCoverage


@dataclass(frozen=True)
class SourceVisibility:
    dto_kind: Literal["public"]
    visible_columns_before: tuple[str, ...]
    required_source_columns: tuple[str, ...]
    all_sources_visible: bool
    illegal_sources: tuple[str, ...]


@dataclass(frozen=True)
class EvidenceCoverage:
    dto_kind: Literal["public"]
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
class PatternEvidenceBundle:
    dto_kind: Literal["public"]
    bundle_id: str
    step_id: str
    subject_ref: str
    operator_supported: str
    expression: str
    evidence_ids: tuple[str, ...]
    required_families: tuple[PatternFamily, ...]
    present_families: tuple[PatternFamily, ...]
    missing_families: tuple[PatternFamily, ...]
    branch_coverage: tuple[PatternBranchCoverage, ...]
    fallback_evidence: tuple[FallbackPatternEvidence, ...]
    coverage: PatternCoverage
    support_level: SupportLevel


@dataclass(frozen=True)
class PatternEvidence:
    dto_kind: Literal["public"]
    evidence_id: str
    step_id: str
    subject_ref: str
    family: PatternFamily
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
    fallback_evidence: FallbackPatternEvidence | None
    support_level: SupportLevel
```

Supporting shared records:

```python
@dataclass(frozen=True)
class BitSlice:
    start_bit: int
    end_bit: int
    label: str  # inclusive public label such as "b7..b5" or "b0"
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
    support_level: SupportLevel


@dataclass(frozen=True)
class PatternBranchCoverage:
    branch_name: str
    condition_value: int | None
    applicable_row_count: int
    applicable_bit_count: int
    exact_row_count: int
    matched_bit_count: int
    mismatched_bit_count: int
    missing_reason: BranchLimitation | None
    support_level: SupportLevel


@dataclass(frozen=True)
class PatternRoleBinding:
    operator: str
    family: PatternFamily
    source_roles: tuple[PatternSourceRole, ...]
    orientation: Literal["hypothesis", "symmetric"]
    condition_value: int | None
    force_value: int | None


@dataclass(frozen=True)
class PatternSourceRole:
    source_ref: str
    role: Literal[
        "unary_source",
        "left_operand",
        "right_operand",
        "selector",
        "true_source",
        "false_source",
        "majority_source",
    ]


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
    support_level: SupportLevel


@dataclass(frozen=True)
class PatternSliceSummary:
    bit_slice: BitSlice
    source_slice_values_by_row: Mapping[str, Mapping[str, str]]
    candidate_slice_values_by_row: Mapping[str, str]
    expected_slice_values_by_row: Mapping[str, str]
    matched_rows: tuple[str, ...]
    mismatched_rows: tuple[str, ...]
    relation: str
    support_level: SupportLevel
    coincidental_constant_possible: bool


@dataclass(frozen=True)
class UnaryBitMapping:
    result_bit: int
    result_bit_label: str
    source_ref: str
    source_bit: int | None
    source_bit_label: str | None
    mapping_kind: Literal["same", "inverted", "shifted", "inverted_shifted", "fill_zero", "fill_one", "wraparound"]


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
    relation: Literal[
        "xor_difference_matches",
        "one_support_intersection_matches",
        "zero_support_intersection_matches",
    ]


@dataclass(frozen=True)
class XorDifferencePatternEvidence:
    dto_kind: Literal["public"]
    evidence_id: str
    orientation: Literal["result_xor_left_equals_right", "result_xor_right_equals_left"]
    exact_row_count: int
    matched_bit_count: int
    mismatched_bit_count: int
    row_summaries: tuple[FallbackRowSummary, ...]
    bit_summary: tuple[FallbackBitSummary, ...]
    slice_summary: tuple[FallbackSliceSummary, ...]


@dataclass(frozen=True)
class OneSupportIntersectionPatternEvidence:
    dto_kind: Literal["public"]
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
    dto_kind: Literal["public"]
    evidence_id: str
    result_zero_count: int
    intersection_zero_count: int
    missing_zero_count: int
    excess_zero_count: int
    row_summaries: tuple[FallbackRowSummary, ...]
    bit_summary: tuple[FallbackBitSummary, ...]
    slice_summary: tuple[FallbackSliceSummary, ...]


FallbackPatternEvidence = (
    TruthTableSignatureEvidence
    | XorDifferencePatternEvidence
    | OneSupportIntersectionPatternEvidence
    | ZeroSupportIntersectionPatternEvidence
)
```

`OperationHypothesis` is a fresh native structured descriptor. It is not the old procedural claim/hypothesis object and must not include prose fields such as `transformation_note`, `search_hint`, or `claim_summary`.

`OperationHypothesis.computed_column_ref` uses the public materialized `Col_N` whose `ComputedColumn` matrix carries the mechanical calculation. `validation_ref` is `None` until validation exists, then uses the public validation id. `evidence_refs` contains only public `PB_N`, `PE_N`, `VE_N`, `CE_N`, or `CMP_N` ids. It must not contain private formula ids, canonical keys, parser ids, artifact paths, or nonexistent computation-only id families.

`PatternEvidence` must enumerate visible facts: support-row source values, candidate/result target values, expected result values, relation enums, applicability, match flags, missing coverage, and mismatched coverage. It is not enough to name a family.

## Step_1 Unary Evidence

- Build a deterministic `UnaryBitMapping` from public operator semantics before grouping evidence.
- Emit row/slice evidence by applying the mapping to every support row and comparing expected candidate bit with computed candidate bit.
- Merge adjacent compatible result bits into maximal contiguous public bit slices in descending public bit order.
- `same_slice_equality`: result bits equal same-position `IN` bits.
- `inverted_slice_equality`: result bits equal inverted same-position `IN` bits; this is first-class evidence for `NOT(IN)`.
- `shifted_slice_equality`: `SHL_k`, `SHR_k`, and `ROTL_k` body/wrap mappings.
- `inverted_shifted_slice_equality`: `NOT_SHL_k`, `NOT_SHR_k`, and `NOT_ROTL_k` body/wrap mappings.
- `constant_region`: only fixed shift fill-edge bits in Step_1 pattern evidence; it must not create standalone constants.
- Rotates need wraparound shifted evidence, not fill-edge constants.

Step_1 body/fill/wrap split:

- `SHL_k(IN)`: body `result b7..bk = source b(7-k)..b0`; right-edge fill `result b(k-1)..b0 = 0`.
- `SHR_k(IN)`: left-edge fill `result b7..b(8-k) = 0`; body `result b(7-k)..b0 = source b7..bk`.
- `NOT_SHL_k(IN)`: inverted body plus right-edge fill `1`.
- `NOT_SHR_k(IN)`: inverted body plus left-edge fill `1`.
- `ROTL_k(IN)`: shifted body plus wraparound shifted evidence; no fill-edge constant evidence.
- `NOT_ROTL_k(IN)`: inverted shifted body plus inverted wraparound evidence; no fill-edge constant evidence.

## Step_2+ Pattern Evidence

- `XOR(a,b)`: generate `conditional_follow_pattern` for condition `b=0` with reference `a`, and `conditional_invert_pattern` for condition `b=1` with reference `a`.
- `AND(a,b)`: generate `conditional_force_zero_pattern` for condition `b=0`, and `conditional_follow_pattern` for condition `b=1` with reference `a`.
- `OR(a,b)`: generate `conditional_follow_pattern` for condition `b=0` with reference `a`, and `conditional_force_one_pattern` for condition `b=1`.
- For symmetric binary operators, compute both orientations internally. Emit the best orientation by default. Emit reverse orientation only as diagnostic evidence when primary orientation is weak and reverse adds missing branch coverage. Tie-break by public source order.
- Detector orientation is evidence metadata. It must not rewrite the public expression or change public source ordering.
- `CHOICE(selector,true_source,false_source)`: generate one `selector_split_pattern` using roles exactly. Selector bit `1` expects true source; selector bit `0` expects false source.
- `MAJ(a,b,c)`: generate one `consensus_pattern`; expected result is `1` when at least two sources are `1`, else `0`.

Fallback families:

- `truth_table_signature_pattern`: compact counts by observed source-bit tuple.
- `xor_difference_pattern`: for `XOR`, record that `result XOR source_a == source_b` and/or `result XOR source_b == source_a`.
- `one_support_intersection_pattern`: for `AND`, record result-one/intersection-one/missing/excess counts.
- `zero_support_intersection_pattern`: for `OR`, record result-zero/intersection-zero/missing/excess counts.
- Fallback evidence is optional, capped, and emitted only when primary behavioral families do not adequately support the current on-formula operation.

Orientation scoring for symmetric binary primary evidence:

- Score each orientation by tuple `(direct_branch_count, exact_row_count, matched_bit_count, -mismatched_bit_count, branch_balance, public_source_order_rank)`.
- `branch_balance` is the negative absolute difference between applicable bit counts for the two required branches, so more balanced branch coverage wins.
- `public_source_order_rank` is `0` for the expression's public source order and `-1` for the reversed orientation, so expression order wins ties.
- Emit only the winning orientation unless the reverse orientation adds a missing required branch; reverse additions are `diagnostic` unless they independently satisfy direct support.

## Compactness

- Step_1 operation-defined body/fill/wrap slices are semantically required and should be emitted completely.
- Step_2+ pattern slice summaries are capped at `MAX_PATTERN_SLICES_PER_FAMILY` per evidence family.
- Select capped slices deterministically by support level (`direct`, `partial`, `fallback`, `diagnostic`), family priority, descending matched row count, descending matched bit count, descending orientation score when applicable, lower mismatch count, lower start bit label order by public display (`b7` before `b6`), wider slices, then evidence id order.
- If relevant slices are omitted because of the cap, record `omitted_slice_count` and `omitted_reason="slice_cap"`.
- Per-bit pattern detail is not emitted for every row/bit when slice evidence already covers that bit.
- Emit bit evidence only for exceptions, boundary bits, mismatches, non-applicable bits, fallback tuple details, or facts not cleanly represented by a slice summary.

## Validation Evidence

Validation has five layers:

- computation validation: mandatory mechanical proof that the candidate was computed from legal visible sources.
- local structural evidence: optional row/bit/slice structure inside the computed candidate itself.
- comparison evidence: optional comparisons to `OUT`, prior visible columns, or other current-step candidates.
- composition evidence: optional candidate-frontier evidence over candidate ids and visible sources.
- root outcome: mandatory only for the final root candidate, which must match visible support-row `OUT`.

```python
@dataclass(frozen=True)
class ColumnValidation:
    dto_kind: Literal["public"]
    candidate_id: str
    column_id: str | None
    expression: str
    is_root_column: bool
    computation: ComputationValidation
    local_structural_evidence: tuple[LocalStructuralEvidence, ...]
    comparisons: tuple[ColumnComparison, ...]
    composition_evidence_refs: tuple[str, ...]
    root_outcome: RootOutcome | None


LocalEvidenceFamily = Literal[
    "constant_region",
    "stable_slice_value",
    "sparse_region",
    "dense_region",
    "one_support_region",
    "zero_support_region",
]


@dataclass(frozen=True)
class LocalStructuralEvidence:
    dto_kind: Literal["public"]
    evidence_id: str
    family: LocalEvidenceFamily
    subject_ref: str
    bit_slice: BitSlice
    support_rows: tuple[str, ...]
    excluded_rows: tuple[str, ...]
    observed_values_by_row: Mapping[str, str]
    expected_value: str | None
    support_level: Literal["direct", "partial", "diagnostic"]
    row_slices: tuple[LocalRowSliceEvidence, ...]


@dataclass(frozen=True)
class ColumnComparison:
    dto_kind: Literal["public"]
    comparison_id: str
    left_ref: str
    right_kind: Literal["OUT", "visible_column", "candidate_frontier"]
    right_ref: str | None
    role: Literal["root_required", "diagnostic_only", "frontier_diagnostic"]
    row_comparisons: tuple[ComparisonRow, ...]
    bit_summary: tuple[BitValidationSummary, ...]
    slice_summary: tuple[SliceComparison, ...]
```

Supporting validation records:

```python
@dataclass(frozen=True)
class ComputationValidation:
    dto_kind: Literal["public"]
    source_visibility: SourceVisibility
    computed_rows: tuple[ComputedRowValue, ...]
    all_support_rows_computed: bool
    query_row_computed: bool


@dataclass(frozen=True)
class LocalRowSliceEvidence:
    row_id: str
    bit_slice: BitSlice
    observed_value: str
    matches_family: bool


@dataclass(frozen=True)
class ComparisonRow:
    row_id: str
    left_value: str
    right_value: str | None
    xor_diff: str | None
    matching_bits: tuple[int, ...]
    differing_bits: tuple[int, ...]
    availability: Literal["available", "unavailable_query_out_unknown"]


@dataclass(frozen=True)
class BitValidationSummary:
    bit: int
    bit_label: str
    matching_rows: tuple[str, ...]
    differing_rows: tuple[str, ...]
    unavailable_rows: tuple[str, ...]
    support_level: Literal["direct", "partial", "diagnostic"]


@dataclass(frozen=True)
class SliceComparison:
    bit_slice: BitSlice
    relation: Literal[
        "full_row_match",
        "full_row_differs",
        "stable_matching_slice_to_out",
        "stable_differing_slice_to_out",
        "stable_matching_slice_to_visible_column",
        "stable_differing_slice_to_visible_column",
        "same_frontier_exact_match",
        "same_frontier_inverse_match",
        "same_frontier_low_xor_distance",
    ]
    matching_rows: tuple[str, ...]
    differing_rows: tuple[str, ...]
    support_level: Literal["direct", "partial", "diagnostic"]


@dataclass(frozen=True)
class RootOutcome:
    dto_kind: Literal["public"]
    root_column_id: str
    comparison_id: str
    all_support_rows_match: bool
    mismatched_rows: tuple[str, ...]
    mismatched_bits_by_row: Mapping[str, tuple[int, ...]]
```

Local structural evidence must not compare to support-row `OUT`. `stable_matching_slice_to_out` and `stable_differing_slice_to_out` belong in `ColumnComparison.slice_summary`, not `LocalStructuralEvidence`.

Local structural generation defaults:

- `constant_region`: every support-row bit in a candidate slice is `0`, or every support-row bit in the slice is `1`; any width allowed.
- `sparse_region`: `one_count / total_bits <= 0.25`; any width allowed.
- `dense_region`: `one_count / total_bits >= 0.75`; any width allowed.
- `stable_slice_value`: `width >= 2`, `distinct_value_count <= 2`, and `most_common_value_row_count >= min(3, support_row_count)`.
- `one_support_region`: `width >= 2` and `0 < one_count <= max(2, total_bits // 8)`.
- `zero_support_region`: `width >= 2` and `0 < zero_count <= max(2, total_bits // 8)`.

Selection uses variant C: local structural family priority first (`constant_region`, then `sparse_region`, then `dense_region`, then `stable_slice_value`, then `one_support_region`, then `zero_support_region`), wider slices first, deterministic public bit-slice order, exact-same-slice duplicate suppression across all families, and same-family strict subslice suppression. Preserve one-bit sparse/dense evidence, but suppress one-bit `stable_slice_value` and one-bit support-region noise. `same_frontier_low_xor_distance` means normalized XOR distance is at most two differing bits in the 8-bit row value for every included support row.

## Candidate-Frontier Composition Evidence

Composition evidence is optional public validation context for the current materialization wave. It computes anonymous formula-adjacent compositions over current `candidate_N` ids and already-visible public sources, then compares the anonymous composed value to visible support-row `OUT`.

It is not formula search, not a materialization rule, and not a final-answer path. It must not expose future result `Col_N`, future `Step_N`, private formula parent ids, private formula node ids, formula provenance, rejected/off-formula alternatives, query-row `OUT`, or anonymous query-row answer paths.

Selection rules:

- After current-wave candidates are mechanically computed but before new public `Col_N` ids are assigned, inspect only immediate formula parent nodes of current-wave candidates.
- Emit a `CompositionEvidence` record only when all operands of that immediate parent are available as current step-local `candidate_N`, visible `IN`, or prior-step visible `Col_N`.
- Do not enumerate all candidate pairs.
- Do not enumerate all operators.
- Do not choose best-looking anonymous compositions by `OUT`.
- Do not emit contrast/rejected anonymous compositions.
- Do not explain why the private formula prior chose the group.

Private formula DAG metadata needed for composition evidence:

- canonical formula node ids are private, nonserialized implementation keys.
- each private node records operator, normalized child node keys, parent node keys, and whether it is the root.
- parent groups are derived from this canonical AST before public `Col_N` assignment for the current wave.
- root-adjacent means the immediate parent is the root or lies on the private path from the current node to the root.
- public composition records expose only `CE_N`, `CMP_N`, `Step_N`, `candidate_N`, `IN`, `Col_N`, operator, public source roles, and support-row comparisons.

```python
CompositionSourceKind = Literal["candidate", "visible_column", "input"]
CompositionScope = Literal["candidate_frontier", "candidate_with_visible_source"]
CompositionSourceRoleName = Literal[
    "left_operand",
    "right_operand",
    "selector",
    "true_source",
    "false_source",
    "majority_source",
]


@dataclass(frozen=True)
class CompositionEvidence:
    dto_kind: Literal["public"]
    evidence_id: str
    scope: CompositionScope
    operator: Literal["XOR", "AND", "OR", "CHOICE", "MAJ"]
    source_refs: tuple[CompositionSourceRef, ...]
    comparison_ref: Literal["OUT"]
    row_evidence: tuple[CompositionRowEvidence, ...]
    bit_summary: tuple[CompositionBitSummary, ...]
    slice_summary: tuple[CompositionSliceSummary, ...]
    stable_slices: tuple[CompositionStableSlice, ...]
    support_level: Literal["direct", "partial", "diagnostic"]


@dataclass(frozen=True)
class CompositionSourceRef:
    ref_id: str
    ref_kind: CompositionSourceKind
    role: CompositionSourceRoleName
```

Candidate-frontier container and composition detail records:

```python
@dataclass(frozen=True)
class StepCandidateFrontierValidation:
    dto_kind: Literal["public"]
    step_id: str
    candidate_ids: tuple[str, ...]
    visible_columns_before: tuple[str, ...]
    composition_evidence: tuple[CompositionEvidence, ...]
    omitted_composition_evidence_count: int
    omitted_reason: str | None


@dataclass(frozen=True)
class CompositionRowEvidence:
    row_id: str
    source_values: Mapping[str, str]
    composed_value: str
    out_value: str
    composed_xor_diff: str
    matching_bits: tuple[int, ...]
    differing_bits: tuple[int, ...]
    bit_effects: tuple[CompositionBitEffect, ...]
    slice_effects: tuple[CompositionSliceEffect, ...]


@dataclass(frozen=True)
class CompositionBitEffect:
    bit: int
    source_bits: Mapping[str, int]
    composed_bit: int
    out_bit: int
    xor_diff_bit: int
    effect_kind: CompositionEffectKind


CompositionEffectKind = Literal[
    "xor_flip_matches_out",
    "xor_flip_differs_from_out",
    "xor_preserve_match",
    "xor_preserve_mismatch",
    "and_force_zero_matches_out",
    "and_force_zero_differs_from_out",
    "and_pass_through_matches_out",
    "and_pass_through_differs_from_out",
    "or_force_one_matches_out",
    "or_force_one_differs_from_out",
    "or_pass_through_matches_out",
    "or_pass_through_differs_from_out",
    "choice_true_branch_matches_out",
    "choice_true_branch_differs_from_out",
    "choice_false_branch_matches_out",
    "choice_false_branch_differs_from_out",
    "maj_consensus_matches_out",
    "maj_consensus_differs_from_out",
    "maj_minority_overridden",
]


@dataclass(frozen=True)
class CompositionBitSummary:
    bit: int
    bit_label: str
    source_bits_by_row: Mapping[str, Mapping[str, int]]
    composed_bits_by_row: Mapping[str, int]
    out_bits_by_row: Mapping[str, int]
    xor_diff_bits_by_row: Mapping[str, int]
    matching_rows: tuple[str, ...]
    differing_rows: tuple[str, ...]
    effect_counts: Mapping[CompositionEffectKind, int]
    support_level: Literal["direct", "partial", "diagnostic"]


@dataclass(frozen=True)
class CompositionSliceSummary:
    bit_slice: BitSlice
    source_slice_values_by_row: Mapping[str, Mapping[str, str]]
    composed_slice_values_by_row: Mapping[str, str]
    out_slice_values_by_row: Mapping[str, str]
    xor_diff_slices_by_row: Mapping[str, str]
    fully_matches_out_rows: tuple[str, ...]
    partially_matches_out_rows: tuple[str, ...]
    differing_rows: tuple[str, ...]
    relation: CompositionSliceRelation
    support_level: Literal["direct", "partial", "diagnostic"]


@dataclass(frozen=True)
class CompositionSliceEffect:
    bit_slice: BitSlice
    source_slice_values: Mapping[str, str]
    composed_slice: str
    out_slice: str
    xor_diff_slice: str
    relation: CompositionSliceRelation


@dataclass(frozen=True)
class CompositionStableSlice:
    bit_slice: BitSlice
    relation: CompositionSliceRelation
    rows: tuple[str, ...]
    support_level: Literal["direct", "partial", "diagnostic"]


CompositionSliceRelation = Literal[
    "composed_slice_matches_out",
    "composed_slice_partially_matches_out",
    "composed_slice_differs_from_out",
    "composed_constant_zero_matches_out",
    "composed_constant_one_matches_out",
    "composed_stable_value_matches_out",
    "composed_stable_value_differs_from_out",
]
```

Use `ref_kind="input"` and `ref_id="IN"` for `IN` sources. Do not model `IN` as a public `Col_N`.

Composition evidence emission is deterministic. If an immediate formula-adjacent parent group has all operands available, emit it unless the cap prunes it. Weak or mismatching selected evidence is emitted with appropriate support level. Absence does not weaken materialization correctness.

Cap selection for more than four groups:

- root-adjacent parent groups first if this can be determined privately without exposing future ids.
- groups with more current candidates before groups with fewer current candidates.
- ternary groups before binary groups when otherwise equal.
- first-seen parent traversal order as final tie-break.

When omitted, record public omission metadata such as `omitted_composition_evidence_count` and `omitted_reason="composition_evidence_cap"`. Omission metadata must not name omitted future result columns or private formula nodes.
