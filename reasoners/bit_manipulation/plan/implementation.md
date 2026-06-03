# Bit Manipulation Reasoner Implementation Plan

This document turns the research plan into an implementation architecture for the native bit-manipulation reasoner.

The implementation must be new code under:

```text
references/tonghuikang/reasoners/bit_manipulation/
```

It may reuse concepts, invariants, data categories, and exact semantics from `references/tonghuikang/procedural_cot_reasoner/`, but it must not port the old solver architecture or copy legacy public DTO classes.

## Canonical Input Source

The first implementation has one canonical problem source:

```text
references/tonghuikang/investigations/bit_manipulation/problems.jsonl
```

Absolute path in the current workspace:

```text
/home/enai/Projects/kaggle/nemotron-mrc/references/tonghuikang/investigations/bit_manipulation/problems.jsonl
```

Every accepted row must contain a formula in `chosen_formula`. The formula is always expected to exist. If a row lacks a usable formula, the row is malformed for this reasoner and must hard-fail/skip.

The artifact field `target` is the old artifact name for the query-row input. Normalize it immediately to `target_input`. New implementation code and DTO fields should use `target_input`, not `target`, except inside the input loader where artifact-field mapping is explicit.

## Input Row Schema

Required accepted-row fields:

- `id`: non-empty string problem id.
- `examples`: non-empty list of support rows.
- `examples[*].input_value`: 8-bit binary string support-row `IN`.
- `examples[*].output_value`: 8-bit binary string support-row `OUT`.
- `target`: 8-bit binary string query-row `IN`; normalize to `target_input`.
- `chosen_formula`: non-empty formula string.
- `phase_label`: non-empty string metadata.
- `formula_replay_error`: must be `null` for accepted rows.
- `validated_correct`: must be `true` for accepted rows.

Optional or metadata fields:

- `solved_phase`: integer metadata when present.
- `correct`: if present, must be `true` for accepted rows.
- `gold_answer`: hidden evaluation-only answer; never public proof evidence.
- `prediction`: existing evaluation-only prediction; never public proof evidence.
- `original_prompt`, `prompt`, or `question`: optional prompt text, never needed for proof reconstruction.

Normalized input DTO:

```python
@dataclass(frozen=True)
class BitInvestigationExample:
    row_id: str
    input_value: str
    output_value: str


@dataclass(frozen=True)
class BitInvestigationProblem:
    id: str
    examples: tuple[BitInvestigationExample, ...]
    target_input: str
    chosen_formula: str
    phase_label: str
    solved_phase: int | None
    original_prompt: str | None
    artifact_metadata: BitInvestigationMetadata


@dataclass(frozen=True)
class BitInvestigationMetadata:
    source_path: str
    line_number: int
    gold_answer: str | None
    prediction: str | None
    correct: bool | None
    validated_correct: bool | None
    formula_replay_error: str | None
```

`artifact_metadata` is private/debug metadata. It must not be copied into the public proof DTO except for safe identifiers like `problem_id`.

Suggested row ids:

- support rows: `Row_1`, `Row_2`, ... in artifact order.
- query row: `Query_Row`.

The query row is evaluated for every materialized column, but it has no public `OUT` and must not be compared to `OUT`.

All public row values remain 8-bit binary strings. Do not convert proof-facing row values to decimal or hexadecimal. The proof is bit/slice-facing, so binary strings are the canonical DTO representation.

## Batch 1 DTO Schema Decisions

The v1 implementation uses frozen dataclasses internally and explicit stable serialization to plain dict/list payloads at output boundaries. Use tuples for immutable collections inside dataclasses and serialize them as lists for JSON-like payloads.

Do not add DTO versioning yet. The first implementation is one schema version. If incompatible schemas are needed later, add versioning as a separate design decision.

Every major DTO object should include a `dto_kind` field to make the public/private boundary machine-checkable. Use `dto_kind="public"` for public proof DTO objects and `dto_kind="private"` only for private/debug objects that are never passed to the rewrite layer. The disclosure validator must reject any public proof payload that contains `dto_kind="private"`.

Canonical public proof root:

```python
@dataclass(frozen=True)
class BitProofDTO:
    dto_kind: Literal["public"]
    problem_id: str
    support_rows: tuple[BitProofRow, ...]
    query_row: BitProofRow
    column_plan: tuple[ColumnPlanNode, ...]
    steps: tuple[BitProofStep, ...]
    root_column_id: str
    final_answer_path: FinalAnswerPath
    final_answer: str
    validation_summary: ProofValidationSummary
```

`column_plan` is the public materialization schedule derived from the private formula DAG. It says which visible public columns are materialized, in which step, from which public sources, and with which public expression. It is not formula provenance and must not include private formula DAG node ids.

Canonical proof row:

```python
@dataclass(frozen=True)
class BitProofRow:
    dto_kind: Literal["public"]
    row_id: str
    row_role: Literal["support", "query"]
    input_value: str
    output_value: str | None
```

Support rows have `output_value`. The query row always has `output_value=None`. Public DTOs must not expose `gold_answer`, query-row `OUT`, or any alias that implies the query output was observed.

Canonical public column-plan node:

```python
@dataclass(frozen=True)
class ColumnPlanNode:
    dto_kind: Literal["public"]
    column_id: str
    step_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    is_root: bool
```

`IN` is always part of the visible trace. A `ColumnPlanNode` may use `IN` as a source for unary, binary, or ternary operators when the public expression is directly evaluable from visible sources. Same-wave candidates are still not visible to one another until the next step. `OUT`, diff columns, private aliases, inline nested expressions, and private formula ids are never legal composition sources.

Pattern-family literals are split by detector domain:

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

`Step1UnaryPatternFamily` records evidence for direct transformations from `IN`. `Step2CompositionPatternFamily` records evidence for binary/ternary compositions over visible sources and includes fallback families. Keep the split in code and documentation because the detectors answer different questions.

Support levels:

```python
SupportLevel = Literal["direct", "partial", "diagnostic", "fallback"]
```

- `direct`: the evidence covers the required row/bit/branch conditions for the family with no mismatches.
- `partial`: the evidence supports the operation but has incomplete branch, row, or bit coverage, with no contradiction in applicable facts.
- `diagnostic`: the evidence is useful for inspection or rewrite context but is not sufficient to justify the operation family by itself, or it includes mismatches/ambiguous constants.
- `fallback`: the evidence comes from fallback composition families and is lower-preference support even when mechanically correct.

Candidate ids are step-local and reset each step. For example, `Step_1` can map `candidate_1 -> Col_1` and `candidate_2 -> Col_2`, while `Step_2` can separately map `candidate_1 -> Col_3`. Candidate ids must be interpreted with their `step_id`; stable public identity is the materialized `Col_N`.

Evidence ids are globally unique within a `BitProofDTO` and assigned deterministically in traversal order. Use non-legacy prefixes such as `PE_1` for pattern evidence, `PB_1` for pattern bundles, `VE_1` for validation/local evidence, `CE_1` for composition evidence, and `CMP_1` for comparisons. Do not use old id families such as `P*`, `C*`, `H*`, `S*`, `CP*`, `CR*`, `D*`, or `G*`.

Stable ordering rules:

- rows: support rows as `Row_1..Row_N` in artifact order, then `Query_Row` only in computation contexts.
- bits: descending public bit order `7, 6, 5, 4, 3, 2, 1, 0`.
- slices: inclusive public labels; `b7..b6` includes both `b7` and `b6`.
- column plan: ascending `Col_N`.
- steps: ascending `Step_N`.
- materializations within a step: ascending assigned `Col_N`.
- candidates within a step: ascending `candidate_N`.
- evidence: deterministic family order, then row order, then bit/slice order.

Use required fields for ids, step scope, subject refs, expressions, operators, source refs, row values, computation flags, and support levels. Use empty tuples for absent collections. Use `None` only for genuinely unavailable scalar values, such as query-row `output_value` or non-root `root_outcome`.

## Batch 2 Column-Plan Lowering Decisions

Lowering starts from the parsed and normalized formula AST, not from ad hoc string matching. The parser may accept top-level infix ` XOR ` at depth `0`, but lowering must convert it into the normal `XOR(left,right)` AST form before any public column-plan work. Public DTO expressions must always use flat functional rendering, never infix rendering.

Normalize operators before lowering:

- `CH` becomes `CHOICE`.
- `ROTR_k` becomes `ROTL_(8-k)%8`.
- compact suffixes render with underscores, such as `SHL_1` and `ROTL_2`.
- fused negated shift/rotate leaves render as `NOT_SHL_k(IN)`, `NOT_SHR_k(IN)`, and `NOT_ROTL_k(IN)`.

Formula traversal and public ordering:

- Traverse the normalized formula tree with deterministic post-order DFS.
- Preserve artifact argument order for traversal.
- Use canonical structural keys only for equivalence and deduping, not for first-occurrence `Col_N` order.
- Assign each unique operation node a first-seen traversal index.
- Derive materialization waves from dependency visibility, with ties by first-seen traversal index.
- For commutative public expression rendering, sort public refs by public source order: `IN` first, then `Col_N` numerically.
- For `CHOICE`, preserve selector, true-source, false-source order exactly.

`Col_N` assignment:

- Public columns are assigned only to operation nodes, never to `IN`.
- `Step_1` assigns `Col_N` to all unique required unary leaves in traversal order.
- `Step_2+` assigns `Col_N` to composition nodes wave by wave.
- Within a wave, assign `Col_N` in ascending first-seen traversal order.
- If the same canonical subexpression appears multiple times, assign one `Col_N` at first materialization and reuse it later.
- If the root has already been materialized because of deduping, mark that existing `Col_N` as `is_root=True`; do not create a duplicate root column.
- If no progress is possible while unmaterialized operation nodes remain, hard-fail with a column-plan lowering/source-policy failure.

Materialization-wave rules:

- `Step_1` materializes all required unary leaves.
- `Step_2` materializes every composition node whose sources are visible before `Step_2`.
- Later `Step_N` materializes every remaining composition node whose sources are visible before `Step_N`.
- A composition source is visible if it is `IN` or an already-materialized `Col_N` from a prior completed step.
- Columns created inside a step become visible only after the step completes.
- Multiple independent composition nodes can materialize in the same step.

Deduping rules:

- Dedup structurally equivalent formula subexpressions after operator normalization.
- Dedup commutative operation keys for `XOR`, `AND`, `OR`, and `MAJ`.
- Preserve ordered keys for `CHOICE(selector,true_source,false_source)`.
- Do not dedup expressions merely because they produce the same support-row values.
- Do not algebraically simplify expressions.
- Do not collapse `ROTL_0(IN)` into `IN`.
- Do not collapse `XOR(x,x)` into a constant.
- Do not collapse `AND(x,x)` or `OR(x,x)` into `x`.
- Do not rewrite `MAJ` or `CHOICE` into lower-level gates.

Repeated operands are legal when they come from the formula. `XOR(Col_1,Col_1)`, `AND(Col_1,Col_1)`, `OR(Col_1,Col_1)`, `MAJ(Col_1,Col_1,Col_2)`, and `CHOICE(Col_1,Col_2,Col_2)` stay explicit if they appear. `source_refs` may contain duplicate refs. Calculation evaluates duplicate refs mechanically, and validation proves the computed value rather than relying on algebraic simplification.

Root edge cases:

- A root formula that is a single unary leaf is supported in v1. Example: `ROTL_6(IN)` materializes `Col_1 = ROTL_6(IN)` in `Step_1` and sets `root_column_id="Col_1"`.
- A root formula such as `NOT(SHL_k(IN))` is supported as a fused Step_1 expression such as `NOT_SHL_k(IN)`.
- A bare root formula `IN` hard-fails in v1 as `unsupported_formula_shape` because the public DTO requires a `root_column_id`, and identity materialization would require a separate public operator/evidence decision.
- Formula constants hard-fail in v1 as unsupported. Shift and rotate suffix amounts are operator parameters, not formula constants.

`MAJ` and `CHOICE` remain single ternary materializations in v1. `MAJ` is symmetric for canonical-key deduping. `CHOICE` preserves argument order. Do not lower `CHOICE` into `AND/OR/NOT`, and do not lower `MAJ` into pairwise gates.

Canonical public expression rendering:

- use no spaces.
- use only `IN` and `Col_N` as public source refs in v1.
- render unary expressions as `SHL_1(IN)`, `SHR_4(IN)`, `ROTL_3(IN)`, `NOT(IN)`, `NOT_SHL_7(IN)`, `NOT_SHR_2(IN)`, or `NOT_ROTL_5(IN)`.
- render composition expressions as flat expressions such as `XOR(Col_1,Col_2)`, `AND(IN,Col_1)`, or `CHOICE(Col_1,IN,Col_2)`.
- never render nested public expressions such as `XOR(SHL_1(IN),Col_2)`.
- never render private aliases such as `XOR(U1,U2)`.

Stress-case lowering for problem `0ec17d2e`:

```text
Formula:
AND(NOT(SHL4(IN)),OR(ROTL2(IN),NOT(SHR1(IN)))) XOR XOR(SHR1(IN),ROTL2(IN))

Normalized AST root:
XOR(
  AND(NOT(SHL4(IN)), OR(ROTL2(IN), NOT(SHR1(IN)))),
  XOR(SHR1(IN), ROTL2(IN))
)

Step_1:
  Col_1 = NOT_SHL_4(IN)
  Col_2 = ROTL_2(IN)
  Col_3 = NOT_SHR_1(IN)
  Col_4 = SHR_1(IN)

Step_2:
  Col_5 = OR(Col_2,Col_3)
  Col_6 = XOR(Col_2,Col_4)

Step_3:
  Col_7 = AND(Col_1,Col_5)

Step_4:
  Col_8 = XOR(Col_6,Col_7)
```

In this case `ROTL_2(IN)` is one public column reused by both the `OR` branch and residual `XOR` branch. `NOT(SHR1(IN))` becomes the fused `NOT_SHR_1(IN)` leaf, while `SHR_1(IN)` is separately materialized because it appears independently in the residual `XOR` branch.

## Batch 3 Pattern-Generation Algorithm Decisions

Pattern generation is formula-guided evidence reconstruction, not operation discovery. `column_plan.py` has already scoped the current frontier materialization. `patterns.py` must generate public, structured evidence for that current candidate/result column from visible sources and computed candidate values. It must not search arbitrary visible source combinations, invent off-formula candidates, or treat support-row `OUT` as the default pattern target for intermediate columns.

Target discipline:

- Step_1 pattern evidence compares `IN` with the current unary candidate/result value.
- Step_2+ pattern evidence compares visible operation sources with the current composition candidate/result value.
- Support-row `OUT` comparison belongs to validation, root outcome checks, diagnostic comparison records, and candidate-frontier composition evidence.
- Query rows may appear in calculation and final-answer paths, but they never contribute observed-output pattern evidence.

Step_1 unary pattern generation:

- Build a deterministic `UnaryBitMapping` from the public operator semantics before grouping evidence.
- Emit row/slice evidence by applying the mapping to every support row and comparing the expected candidate bit with the computed candidate bit.
- Merge adjacent compatible result bits into maximal contiguous public bit slices in descending public bit order.
- Use `same_slice_equality` when result bits equal same-position `IN` bits.
- Use `inverted_slice_equality` when result bits equal inverted same-position `IN` bits. This is the first-class evidence family for `NOT(IN)` and must not be represented as offset-zero shifted evidence.
- Use `shifted_slice_equality` for `SHL_k`, `SHR_k`, and `ROTL_k` body/wrap mappings.
- Use `inverted_shifted_slice_equality` for `NOT_SHL_k`, `NOT_SHR_k`, and `NOT_ROTL_k` body/wrap mappings.
- Use `constant_region` only for fixed shift fill-edge bits in Step_1 pattern evidence. It must not create standalone public `ZERO`, `ONES`, or `CONST_*` materializations.

Step_1 body, fill, and wrap split:

- `SHL_k(IN)`: body `result b7..bk = source b(7-k)..b0`; right-edge fill `result b(k-1)..b0 = 0`.
- `SHR_k(IN)`: left-edge fill `result b7..b(8-k) = 0`; body `result b(7-k)..b0 = source b7..bk`.
- `NOT_SHL_k(IN)`: inverted body plus right-edge fill `1`.
- `NOT_SHR_k(IN)`: inverted body plus left-edge fill `1`.
- `ROTL_k(IN)`: shifted body plus wraparound shifted evidence; no fill-edge constant evidence.
- `NOT_ROTL_k(IN)`: inverted shifted body plus inverted wraparound evidence; no fill-edge constant evidence.

`constant_region` is evidence-only shift/rotate disambiguation. Shifts have fill-edge `constant_region` evidence. Rotates require wraparound `shifted_slice_equality` or `inverted_shifted_slice_equality` evidence. If a wrapped source slice happens to look constant across support rows, record that as partial or diagnostic coverage rather than treating the constant-looking edge as conclusive shift evidence.

Step_2+ primary composition evidence:

- `XOR(a,b)`: generate `conditional_follow_pattern` for condition `b=0` with reference `a`, and `conditional_invert_pattern` for condition `b=1` with reference `a`.
- `AND(a,b)`: generate `conditional_force_zero_pattern` for condition `b=0`, and `conditional_follow_pattern` for condition `b=1` with reference `a`.
- `OR(a,b)`: generate `conditional_follow_pattern` for condition `b=0` with reference `a`, and `conditional_force_one_pattern` for condition `b=1`.
- For symmetric binary operators, compute both orientations internally. Emit the best orientation by default. Emit the reverse orientation only as diagnostic evidence when the primary orientation is weak and the reverse adds missing branch coverage. Tie-break by public source order.
- Detector orientation is evidence metadata. It must not rewrite the public expression or change the Batch 2 public source ordering.
- `CHOICE(selector,true_source,false_source)`: generate one `selector_split_pattern` using formula/source-ref roles exactly. Selector bit `1` expects the true source; selector bit `0` expects the false source. Do not permute roles or search swapped branches.
- `MAJ(a,b,c)`: generate one `consensus_pattern` over the three hypothesis source refs. For each bit, expected result is `1` when at least two sources are `1`, otherwise `0`.

Fallback composition evidence:

- Fallback families are optional, capped, and emitted only when primary behavioral families do not adequately support the current on-formula operation.
- `truth_table_signature_pattern`: compact counts by observed source-bit tuple. For each tuple, record expected result bit, applicable count, match count, mismatch count, and affected rows/slices. Sort tuples lexicographically.
- `xor_difference_pattern`: for `XOR`, record that `result XOR source_a == source_b` and/or `result XOR source_b == source_a` over support rows/bits.
- `one_support_intersection_pattern`: for `AND`, record that result `1` bits are exactly the intersection of source `1` bits, with result-one, intersection-one, missing, and excess counts.
- `zero_support_intersection_pattern`: for `OR`, record that result `0` bits are exactly the intersection of source `0` bits, with result-zero, intersection-zero, missing, and excess counts.
- Fallback evidence targets the candidate/result value. It should refer to support-row `OUT` only when validation or candidate-frontier composition evidence explicitly scopes an `OUT` comparison.

Pattern DTO records stay prose-free. They should include enum-like fields such as `family`, `relation`, `step_id`, `subject_ref`, `operator_supported`, `expression`, `source_refs`, `role_binding`, `coverage`, `branch_coverage`, `row_evidence`, `slice_evidence`, `bit_summary`, and `support_level`.

## Batch 4 Support-Level Policy Decisions

Support levels describe public evidence quality. They are not materialization gates. The private formula prior scopes the on-formula frontier operation, while `calculation.py` and `validation.py` decide whether the mechanically computed candidate is correct. `patterns.py` must assign support levels honestly even when validation later proves the computed column exactly.

Coverage thresholds from the old detector code are reused as default adequacy thresholds, not as old search-era pass/fail gates:

```python
MIN_APPLICABLE_BITS = 12
MIN_APPLICABLE_ROWS = 3
MIN_EXACT_ROWS = 1
```

Do not reuse old `MAX_EXCLUDED_ROWS = 1` as an acceptance threshold. In the new proof DTO, excluded or mismatched rows are disclosed, but any mismatch prevents `direct` and `partial` pattern support.

Threshold policy:

- `MIN_APPLICABLE_BITS = 12` remains the default adequacy threshold for behavioral Step_2+ branch evidence.
- Apply threshold caps for operation geometry: required applicable bits are `min(12, max_possible_applicable_bits_for_family_or_branch)`.
- Do not apply the 12-bit threshold blindly to finite unary regions such as shift fill edges or narrow wrap slices.
- `MIN_APPLICABLE_ROWS = 3` remains the default row-coverage threshold, capped by the number of available support rows.
- For narrow unary/fill regions, a row is applicable when the operation-defined region exists and every relevant bit is evaluated.
- `MIN_EXACT_ROWS = 1` remains a sanity floor. Evidence with zero exact applicable rows is `diagnostic`.

Record-level support policy:

- `direct`: required family/branch evidence is present, applicable coverage meets the capped adequacy thresholds, at least one exact applicable row exists, and there are zero mismatched bits.
- `partial`: evidence supports the operation with no contradictions, but coverage is incomplete. Examples include too few applicable rows/bits, one exact but under-covered branch, or a rotate wrap slice that is visible but not diverse enough to fully disambiguate.
- `diagnostic`: evidence is useful for inspection or rewrite context but is insufficient or contradictory. Any mismatched bit caps the record at `diagnostic`.
- `fallback`: evidence comes from fallback composition families and is mechanically consistent, but it is lower-preference support than primary behavioral evidence.

Branch and constant policy:

- For `XOR`, `AND`, and `OR`, both operation-required branches must be represented for `direct` bundle support.
- Missing condition-zero or condition-one coverage lowers otherwise exact primary evidence to `partial` and records `missing_condition_zero_branch` or `missing_condition_one_branch`.
- Weak but non-contradictory branch coverage records `weak_branch_coverage` and is `partial`.
- Mismatched branch evidence records `bit_mismatch_present` or `row_mismatch_present` and is `diagnostic`.
- For shifts, `constant_region` can be direct fill-edge evidence only when it matches the operation-defined shift fill edge.
- For rotates, a constant-looking wrapped slice is not conclusive rotate evidence. Mark it `partial` or `diagnostic` with `coincidental_constant_possible` rather than treating it as shift-like constant evidence.

Bundle-level support policy:

- A primary evidence bundle is `direct` only when all required primary families/branches are direct.
- A primary evidence bundle is `partial` when all required evidence is contradiction-free but at least one required family/branch is incomplete or weak.
- A primary evidence bundle is `diagnostic` when any required primary evidence has mismatches or is only inspection-useful.
- If fallback families are needed to carry the explanation because primary families are weak or absent, the bundle support level is `fallback`, not `direct`.
- Fallback evidence can coexist with direct or partial primary evidence as supplemental data, but supplemental fallback records must not downgrade an otherwise direct primary bundle.

## Batch 5 Evidence Compactness And Exhaustiveness Decisions

The public proof DTO should be exhaustive for replay and audit, but it should not duplicate the same facts in every view. Use replayable visible-trace deltas in the public DTO, not full visible table snapshots at every step.

Visible trace storage policy:

- The initial visible trace is reconstructable from `support_rows`, `query_row`, and the implicit public `IN`/support-row `OUT` values.
- Each `BitProofStep` records `visible_columns_before` and `visible_columns_after` as ordered public refs.
- Each materialization records a `VisibleTraceDelta` with the newly added `Col_N`, its expression, all support-row values, and the computed query-row value.
- Do not store full repeated visible table snapshots in every public step.
- Private/debug artifacts may store full visible snapshots, but those records must be `dto_kind="private"` and must not enter public proof DTOs or rewrite input.

Full public matrices that are always emitted:

- Every materialized candidate gets a full `ComputedColumn` matrix.
- Every support row and the query row get a `ComputedRowValue` for every materialized column.
- Every `ComputedRowValue` includes one `BitCalculation` for each public bit `b7..b0`.
- Root support-row comparison to `OUT` is full-row and full-bit; every support row and every bit must be checkable.
- The final-answer path includes the root column id, root expression, root computed query value, and final answer.

Pattern evidence is a compact evidence view over the full computation, not the exhaustive computation matrix itself. Pattern records must include complete coverage counts over their applicable rows/bits, but they should avoid duplicating every covered bit when a slice record already proves the relation.

Pattern compactness policy:

```python
MAX_PATTERN_SLICES_PER_FAMILY = 6
MAX_LOCAL_STRUCTURAL_EVIDENCE_PER_CANDIDATE = 6
```

- Step_1 operation-defined slices are semantically required and should be emitted completely. These slices are small: body, fill edge, and wraparound segments.
- Step_2+ pattern slice summaries are capped at `MAX_PATTERN_SLICES_PER_FAMILY` per evidence family.
- Select capped slices deterministically: direct/supporting slices first, wider slices first, stronger support level first, then row order, then descending public bit order.
- If relevant slices are omitted because of the cap, record `omitted_slice_count` and `omitted_reason="slice_cap"` in the coverage metadata.
- `PatternBitEvidence` is not emitted for every row/bit when slice evidence already covers that bit.
- Emit `PatternBitEvidence` only for exceptions, boundary bits, mismatches, non-applicable bits, fallback tuple details, or facts that cannot be represented cleanly by a slice summary.
- `bit_summary` remains allowed as aggregate per-bit coverage, but it must not become a duplicated full row/bit matrix when `ComputedColumn.bit_calculations` already provides the exhaustive computation.

Local structural evidence is optional and compact. Emit at most `MAX_LOCAL_STRUCTURAL_EVIDENCE_PER_CANDIDATE` records per candidate. Use the Batch 6 local structural precedence policy for selection: family priority first, then wider slices, then deterministic public bit-slice order, with exact-same-slice and same-family subslice suppression. Omitted records must be counted in metadata when omission is due to caps or overlap suppression.

`rewrite_input.py` receives a pruned structured view derived from the public DTO, not a different proof. The rewrite input should include the locked final answer, final-answer path, column plan, materialization summaries, selected pattern bundles, selected slice summaries, support-level summaries, and validation summaries. It should not include full `BitCalculation` matrices by default. Full matrices remain in the public DTO for replay and disclosure validation.

Rewrite pruning must preserve final-answer immutability and validation meaning. It may remove redundant detail for prompt size, but it must not hide validation failures, alter support levels, alter root equality status, or change the locked final answer.

## Batch 6 Validation Signal Algorithm Decisions

Validation-signal detectors are public summaries over public computation matrices. They are not private formula provenance, not formula discovery, and not materialization gates. The computed row values, bit values, slice values, counts, densities, distinct-value sets, support levels, and selected `LocalStructuralEvidence` records are safe public DTO data because they are all derivable from the full public `ComputedColumn` matrix.

The threshold policy itself is also not private. It may be documented and exposed in debug/calibration summaries. Public proof DTO records may include the computed counts and densities; they do not have to repeat the literal threshold constants on every record unless that proves useful for disclosure validation or rewrite input.

Validation evidence has three separate domains:

- `LocalStructuralEvidence` describes structure inside the computed candidate/result value only. It must not compare against support-row `OUT`.
- `ColumnComparison` compares a candidate/column against support-row `OUT`, a prior visible column, or a same-frontier candidate.
- `CompositionEvidence` computes an anonymous formula-scoped composition over current candidate ids and/or visible public sources (`IN` or prior-step `Col_N`) and compares that composed value to support-row `OUT` without naming future result columns or future steps.

Keep `stable_matching_slice_to_out` and `stable_differing_slice_to_out` out of `LocalEvidenceFamily`. They compare to support-row `OUT`, so they belong in `ColumnComparison.slice_summary` or composition-evidence slice summaries. Local structural families for v1 are only:

```python
LocalEvidenceFamily = Literal[
    "constant_region",
    "stable_slice_value",
    "sparse_region",
    "dense_region",
    "one_support_region",
    "zero_support_region",
]
```

Provisional v1 local structural generation rules:

- `constant_region`: emit when every support-row bit in a candidate slice is `0`, or every support-row bit in the slice is `1`. Any slice width is allowed. The record includes `constant_value`, `one_count`, `zero_count`, `total_bits`, `observed_values_by_row`, and row/slice evidence.
- `sparse_region`: emit when `one_count / total_bits <= 0.25`. Any slice width is allowed because single-bit sparse facts often survive useful aggregate testing.
- `dense_region`: emit when `one_count / total_bits >= 0.75`. Any slice width is allowed because single-bit dense facts often survive useful aggregate testing.
- `stable_slice_value`: emit when `width >= 2`, `distinct_value_count <= 2`, and `most_common_value_row_count >= min(3, support_row_count)`. This avoids noisy one-bit stable records, since any one-bit slice has at most two possible values.
- `one_support_region`: emit when `width >= 2` and `0 < one_count <= max(2, total_bits // 8)`.
- `zero_support_region`: emit when `width >= 2` and `0 < zero_count <= max(2, total_bits // 8)`.

These thresholds are provisional implementation defaults, not mathematically final. They should be treated the same way as Batch 4 support thresholds: deterministic defaults that must be calibrated against the real artifact distribution during implementation.

Local structural precedence and selection:

- `constant_region` takes precedence over `stable_slice_value` for the same slice.
- Selection priority is `constant_region`, then `sparse_region`/`dense_region`, then `stable_slice_value`, then `one_support_region`/`zero_support_region`.
- Within a priority group, prefer wider slices first, then deterministic public bit-slice order.
- Suppress exact-same-slice duplicates across all local evidence families. If `sparse_region b7..b4` is selected, do not also select `one_support_region b7..b4`; if `dense_region b3` is selected, do not also select `zero_support_region b3`.
- Suppress strict sub-slices of an already selected slice within the same family, unless a later calibration run proves that a narrower slice carries materially better rewrite or validation value.
- Keep the Batch 5 cap: `MAX_LOCAL_STRUCTURAL_EVIDENCE_PER_CANDIDATE = 6`.
- If candidate local records are omitted because of cap or overlap suppression, record compact metadata such as `omitted_local_evidence_count`, `omitted_reason="local_evidence_cap"`, `omitted_reason="same_slice_duplicate"`, or `omitted_reason="same_family_subslice"`.

Preliminary validation-signal experiments were run read-only against real `problems.jsonl` rows before documenting these defaults. These scripts were ad hoc in-memory checks and did not write files. During implementation, convert this work into repeatable calibration scripts or tests.

First probe, three real problems:

- `00066667`: `XOR(SHL1(IN),NOT(SHL7(IN)))`
- `000b53cf`: `CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))`
- `0ec17d2e`: `AND(NOT(SHL4(IN)),OR(ROTL2(IN),NOT(SHR1(IN)))) XOR XOR(SHR1(IN),ROTL2(IN))`

Observed useful records:

- `00066667`, `SHL_1(IN)`: `constant_region b0 = 0` across 8 support rows.
- `00066667`, `NOT(SHL_7(IN))`: `dense_region b7..b0` with `one_count=57`, `total_bits=64`, `density=0.891`, plus `constant_region b6..b0 = 1111111`.
- `000b53cf`, `SHR_1(IN)`: `sparse_region b7..b4` with `one_count=9`, `total_bits=36`, `density=0.25`.
- `0ec17d2e`, `NOT(SHL_4(IN))`: `constant_region b3..b0 = 1111` across 7 support rows and dense high-width slices.
- `0ec17d2e`, `OR(ROTL_2(IN),NOT(SHR_1(IN)))`: `dense_region b7..b0` with `one_count=44`, `total_bits=56`, `density=0.786`.

The first probe showed that the original broad `stable_slice_value: distinct_value_count <= 2` rule was too noisy. Every one-bit slice has at most two distinct values, so it created trivial records such as `stable_slice_value b0 distinct_values=["0", "1"]`. This led to the `width >= 2` requirement and the `most_common_value_row_count >= min(3, support_row_count)` requirement.

Second probe, three new real problems:

- `0031df9c`: `ROTL6(IN)`.
- `004ef7c7`: `OR(SHR3(IN),XOR(ROTL1(IN),NOT(SHL3(IN))))`.
- `00754598`: `XOR(SHL3(IN),SHR2(IN))`.

Impact of the refined rule against the broad rule:

```text
0031df9c:
  raw signals: 10
  refined candidates: 2
  selected public records: 2

004ef7c7:
  raw signals: 125
  refined candidates: 67
  selected public records: 21

00754598:
  raw signals: 60
  refined candidates: 23
  selected public records: 9
```

Examples from that run:

- `004ef7c7`, `SHR_3(IN)`: `constant_region b7..b5 = 000`, `sparse_region b7..b1 density=0.232`, and `stable_slice_value b7..b4 distinct=["0000", "0001"]`.
- `004ef7c7`, `NOT(SHL_3(IN))`: `constant_region b2..b0 = 111`, `dense_region b7..b0 density=0.750`, and `stable_slice_value b3..b0 distinct=["0111", "1111"]`.
- `00754598`, `SHL_3(IN)`: `constant_region b2..b0 = 000`, `sparse_region b4..b0 density=0.244`, and `stable_slice_value b3..b0 distinct=["0000", "1000"]`.
- `00754598`, `SHR_2(IN)`: `constant_region b7..b6 = 00`, `sparse_region b7..b4 density=0.167`, and `stable_slice_value b7..b5 distinct=["000", "001"]`.

That run also showed exact-same-slice redundancy between density and support-region families, for example a one-bit `dense_region b4` paired with `zero_support_region b4`. This led to exact-same-slice duplicate suppression and the `width >= 2` requirement for `one_support_region` and `zero_support_region`.

Third probe, aggregate over the full accepted artifact set:

```text
accepted problems parsed: 1579
operation-like materialized columns evaluated: 5348
parse failures: 0
```

Compared local-selection variants:

```text
A: support regions allow width >= 1; suppress only density/support exact duplicates
B: support regions require width >= 2; suppress only density/support exact duplicates
C: support regions require width >= 2; suppress exact-same-slice duplicates across all families
D: support regions require width >= 2; density also requires width >= 2; exact-same-slice unique
```

Aggregate results:

```text
A:
  selected public records: 20592
  average selected per column: 3.850
  empty columns: 351
  single-bit support-region records: 3783

B:
  selected public records: 16809
  average selected per column: 3.143
  empty columns: 467
  single-bit support-region records: 0

C:
  selected public records: 15983
  average selected per column: 2.989
  empty columns: 467
  single-bit support-region records: 0

D:
  selected public records: 13145
  average selected per column: 2.458
  empty columns: 1294
  single-bit support-region records: 0
  single-bit density records: 0
```

Use variant C as the provisional implementation default. Variant C keeps local evidence compact, removes single-bit support-region noise, preserves useful single-bit density facts, and does not make local evidence too sparse. Do not use variant D as a default because requiring density width `>= 2` increased empty local-evidence columns from `467` to `1294`.

During implementation, build a repeatable detector-calibration loop before locking thresholds. The loop should run over the full accepted artifact set and produce aggregate reports for both validation-signal detectors and earlier pattern detectors. At minimum, report:

- total accepted problems and parsed failures.
- operation-like columns evaluated.
- records emitted per family.
- average selected records per column.
- empty local-evidence columns.
- cap omissions and overlap-suppression omissions.
- single-bit record counts by family.
- support-level distribution by family.
- examples for each family and each suppression reason.
- root versus non-root distributions.
- formula/operator distributions for columns receiving no local evidence.
- rewrite payload size impact after pruning.

The calibration loop should not tune only local validation detectors. Re-run equivalent experiments for previously documented pattern detectors:

- Step_1 unary pattern families: confirm body/fill/wrap slice grouping does not over-emit or under-emit on all current unary leaves.
- Step_1 `constant_region`: quantify shift fill-edge evidence versus rotate wraparound coincidental constants and verify `coincidental_constant_possible` cases.
- Step_2+ `XOR`, `AND`, and `OR` branch evidence: quantify missing branch coverage, weak branch coverage, reverse-orientation diagnostic value, and support-level distribution.
- `CHOICE` selector splits: quantify selector branch balance and rows/bits where one branch is absent.
- `MAJ` consensus evidence: quantify consensus/minority cases and compactness.
- fallback families: quantify how often fallback is needed, whether fallback bundles would carry explanations, and how many records are emitted after caps.
- pattern compactness: quantify `MAX_PATTERN_SLICES_PER_FAMILY = 6` omissions and whether selected slices remain representative.
- rewrite pruning: check that selected pattern bundles plus selected local structural records give enough structured material without duplicating full computation matrices.

Thresholds may be adjusted after calibration, but any adjustment must preserve the public/private boundary, deterministic ordering, cap accounting, and full computation matrices. Calibration summaries can be private debug artifacts if they contain raw unpruned evidence or parser/formula metadata; public DTOs must contain only the selected public evidence records and public omission metadata.

## Batch 7 Candidate-Frontier Composition Evidence Decisions

Candidate-frontier composition evidence is optional public validation context for the current materialization wave. It computes anonymous formula-adjacent compositions over current `candidate_N` ids and already-visible public sources, then compares the anonymous composed value to visible support-row `OUT`. It is not formula search, not a materialization rule, and not a final-answer path.

The private formula prior may choose which candidate groups to evidence, but the public DTO must expose only public row/bit/slice facts. It must not expose future result `Col_N` ids, future `Step_N` ids, private formula parent node ids, private formula-node ids, formula provenance, rejected/off-formula alternatives, or query-row `OUT` comparisons.

Formula-adjacent group selection for v1:

- After current-wave candidates are mechanically computed but before new public `Col_N` ids are assigned, inspect only immediate formula parent nodes of current-wave candidates.
- Emit a `CompositionEvidence` record only when all operands of that immediate parent are available as current step-local `candidate_N`, visible `IN`, or prior-step visible `Col_N`.
- Do not enumerate all candidate pairs.
- Do not enumerate all operators.
- Do not compare every anonymous composition to `OUT` and choose the best-looking one.
- Do not emit contrast/rejected anonymous compositions.
- Do not explain why the private formula prior chose the group.

Composition source kinds for v1:

```python
CompositionSourceKind = Literal[
    "candidate",
    "visible_column",
    "input",
]
```

Use `ref_kind="input"` with `ref_id="IN"` for `IN` sources. This is required because `IN` is always visible, and accepted artifact formulas include formula-adjacent groups such as `AND(IN,candidate_1)`. Do not model `IN` as a public `Col_N`.

Composition scopes for v1:

```python
CompositionScope = Literal[
    "candidate_frontier",
    "candidate_with_visible_source",
]
```

- `candidate_frontier`: all operands are current step-local candidates, or the useful distinction is the same-wave candidate group.
- `candidate_with_visible_source`: at least one operand is a current step-local candidate and at least one operand is an already-visible public source, either `IN` or prior-step `Col_N`.

Binary candidate-with-visible-source evidence:

- Applies to `XOR`, `AND`, and `OR` parent operations where one operand is a current candidate and another operand is visible before the step.
- Preserve public source roles as `left_operand` and `right_operand` after applying Batch 2 public source ordering for symmetric operators.
- Support `IN` exactly like another visible public source for evidence computation, but never as a materialized column.
- Example source refs: `candidate_1 + Col_3`, `Col_1 + candidate_2`, or `IN + candidate_1`.

Binary candidate-with-candidate evidence:

- Applies to formula-adjacent `XOR`, `AND`, and `OR` parent operations whose operands are current candidates in the same wave.
- Emit one anonymous `CompositionEvidence` record for the immediate formula-adjacent parent operation when all operands are available, unless the deterministic compactness cap prunes it.
- Same-wave candidate composition evidence does not change source legality. A current candidate cannot become a materialization source for another current candidate inside the same step.

Ternary `CHOICE` evidence:

- Preserve formula roles exactly: `selector`, `true_source`, and `false_source`.
- Do not permute roles and do not search swapped branches.
- Emit one `CompositionEvidence` record when at least one operand is a current candidate and all operands are current candidates or visible sources.
- Row/bit evidence records selector bit, chosen branch, source bits, composed bit, support-row `OUT` bit, XOR-diff bit, and match/differ status.

Ternary `MAJ` evidence:

- Treat operands as symmetric `majority_source` roles.
- Public source ordering for symmetric roles is `IN`, then ascending visible `Col_N`, then ascending `candidate_N`.
- Emit one `CompositionEvidence` record when at least one operand is a current candidate and all operands are current candidates or visible sources.
- Row/bit evidence records source bit triple, majority bit, support-row `OUT` bit, XOR-diff bit, match/differ status, and whether the result came from full consensus or a two-vs-one majority.

Support-row and query-row policy:

- Composition evidence compares anonymous composed values to support-row `OUT` only.
- The query row may have source values and anonymous composed values in private/debug calibration if useful, but the public `CompositionEvidence` must not expose anonymous query-row composed values as an answer path and must not compare query row to `OUT`.
- The final answer always comes from the materialized public root column's computed query value, never from an anonymous composition evidence record.

Composition evidence emission is deterministic in v1. If an immediate formula-adjacent parent group has all operands available as current candidates or visible sources, emit its `CompositionEvidence` unless the deterministic compactness cap prunes it; do not use a subjective support-row `OUT` fit threshold to decide whether it is worth emitting. Weak or mismatching selected evidence should be emitted with the appropriate support level. Composition evidence can still be absent without weakening materialization: absence means no immediate formula-adjacent group had all operands available, or the evidence was pruned by the cap. Materialization correctness is carried by source legality, mechanical computation, pattern evidence, local validation, comparisons, and root outcome when applicable.

Evidence id and linking policy:

- `CompositionEvidence.evidence_id` uses globally unique `CE_N` ids from the Batch 1 evidence id lifecycle.
- Each `CompositionEvidence` belongs to the current `StepCandidateFrontierValidation`.
- Each current candidate's `ColumnValidation.composition_evidence_refs` lists the `CE_N` ids where that candidate appears in `source_refs`.
- If a later materialized column corresponds to the anonymous parent composition, the later column may cite the older `CE_N` only as prior frontier context. The `CE_N` is not a source, not formula provenance, and not proof that the later materialization was already public.
- `composition_evidence_refs` must never point to future columns, future steps, private formula nodes, or off-formula alternatives.

Compactness cap for v1:

```python
MAX_COMPOSITION_EVIDENCE_PER_STEP = 4
```

The accepted-artifact probe found `1,751` formula-adjacent frontier composition opportunities across `1,579` parsed accepted formulas, in `1,434` problems. The maximum observed groups per step was `2`, and the maximum observed groups per problem was `4`. Use a per-step cap of `4` to cover current artifacts with slack while keeping rewrite payloads bounded.

If a future step has more than four formula-adjacent groups, select deterministically:

- root-adjacent parent groups first, if this can be determined privately without exposing future ids.
- groups with more current candidates before groups with fewer current candidates.
- ternary groups before binary groups when both are otherwise equally relevant.
- first-seen parent traversal order from Batch 2 as the final tie-break.

When groups are omitted because of the cap, record public omission metadata such as `omitted_composition_evidence_count` and `omitted_reason="composition_evidence_cap"`. Omission metadata must not name omitted future result columns or private formula nodes.

Read-only artifact probe results used for this decision:

```text
accepted formulas parsed: 1579
parse failures: 0
frontier composition opportunities: 1751
problems with frontier composition opportunities: 1434
max groups per step: 2
max groups per problem: 4

candidate_with_candidate: 1155
ternary_candidate_with_candidate: 316
candidate_with_visible_source: 280

operator mix:
  candidate_with_candidate XOR: 742
  candidate_with_candidate AND: 217
  candidate_with_candidate OR: 196
  ternary candidate CHOICE: 202
  ternary candidate MAJ: 114
  candidate_with_visible_source OR: 171
  candidate_with_visible_source XOR: 61
  candidate_with_visible_source AND: 48

source mixes:
  candidate + candidate: 1155
  candidate + candidate + candidate: 316
  visible Col_N + candidate: 269
  IN + candidate: 11
```

## Batch 8 Rewrite Input Contract Decisions

`rewrite_input.py` owns structured packaging for downstream rewrite. It does not generate natural-language proof prose, does not call an LLM, and does not decide the answer. It receives an already validated public `BitProofDTO` and produces a smaller public rewrite-facing payload derived from that DTO.

The rewrite boundary has three distinct objects:

- `BitProofDTO`: exhaustive public proof and replay/audit source of truth.
- `BitRewriteInput`: pruned public structured payload derived from `BitProofDTO` for rewrite/rendering.
- rewrite renderer/adapter: downstream component that may turn `BitRewriteInput` into markdown text.

Do not collapse these layers. The proof DTO remains prose-free and exhaustive. The rewrite input remains structured and public. Markdown rendering belongs to a separate rewrite boundary adapter, not to pattern generation, validation, DTO construction, or solver evidence logic.

Canonical `BitRewriteInput` shape for v1:

```python
@dataclass(frozen=True)
class BitRewriteInput:
    dto_kind: Literal["public"]
    support_rows: tuple[BitProofRow, ...]
    query_row: BitProofRow
    target_input: str
    column_plan: tuple[RewriteColumnPlanNode, ...]
    steps: tuple[RewriteStep, ...]
    root_column_id: str
    final_answer_path: RewriteFinalAnswerPath
    final_answer: str
    boxed_final_answer: str
    validation_summary: RewriteValidationSummary
    rewrite_contract: RewriteValidationContract
```

`boxed_final_answer` is always `f"\\boxed{{{final_answer}}}"`. `final_answer` remains the raw 8-bit binary string. Both values are public and locked before any rewrite/rendering happens.

`BitRewriteInput` intentionally omits `problem_id`. Debug/export paths may carry problem ids outside the payload, but the rewrite renderer and final CoT do not need the problem id.

Recommended nested rewrite payload records:

```python
@dataclass(frozen=True)
class RewriteColumnPlanNode:
    dto_kind: Literal["public"]
    column_id: str
    step_id: str
    expression: str
    source_refs: tuple[str, ...]
    is_root: bool


@dataclass(frozen=True)
class RewriteStep:
    dto_kind: Literal["public"]
    step_id: str
    visible_columns_before: tuple[str, ...]
    frontier_summary: RewriteFrontierSummary | None
    materializations: tuple[RewriteMaterializationSummary, ...]
    visible_columns_after: tuple[str, ...]


@dataclass(frozen=True)
class RewriteMaterializationSummary:
    dto_kind: Literal["public"]
    candidate_id: str
    column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    computed_support_values: tuple[RewriteRowValue, ...]
    computed_query_value: str
    pattern_bundles: tuple[RewritePatternBundleSummary, ...]
    validation: RewriteColumnValidationSummary
    omitted_detail: RewriteOmissionSummary


@dataclass(frozen=True)
class RewriteFinalAnswerPath:
    dto_kind: Literal["public"]
    source: Literal["materialized_public_root_column"]
    step_id: str
    root_column_id: str
    root_expression: str
    computed_query_value: str
    final_answer: str
    boxed_final_answer: str
```

`RewriteFrontierSummary` may include selected Batch 7 `CompositionEvidence` summaries and cap metadata. `RewritePatternBundleSummary` may include selected pattern family, support level, branch coverage, selected slice summaries, and omission metadata. `RewriteColumnValidationSummary` may include root/non-root comparison status, selected local structural evidence, selected comparison summaries, support levels, and root outcome. It should not include the full `BitCalculation` matrix by default.

Rewrite input includes:

- support rows and query row with 8-bit binary values.
- locked raw and boxed final answer.
- final-answer path.
- ordered public column plan.
- ordered step summaries.
- ordered materialization summaries.
- selected pattern bundles and selected pattern slices.
- selected local structural evidence.
- selected comparison summaries.
- selected candidate-frontier composition summaries.
- CoT-facing evidence packets for turning structured evidence into rigorous public prose.
- support-level and validation summaries.
- cap/omission metadata from compact evidence views.
- a `rewrite_contract` used to validate any rendered markdown.

Rewrite input excludes:

- private formula DAG ids.
- private canonical structural keys.
- hidden/gold answers.
- problem id.
- query-row `OUT` or query-row comparison to `OUT`.
- raw artifact/debug metadata.
- full `BitCalculation` matrices by default.
- full repeated visible-trace snapshots.
- rejected/off-formula candidate framing.
- old public search/deduction fields.
- natural-language proof prose.

Evidence ordering passed to rewrite is deterministic:

- support rows in artifact order, then query row.
- column plan by ascending `Col_N`.
- steps by ascending `Step_N`.
- candidate-frontier composition summaries before materializations for the step they belong to.
- materializations within a step by ascending assigned `Col_N`.
- pattern bundles by deterministic evidence id/family order.
- selected slices by the Batch 5 compactness order.
- validation summaries by local structural, comparison, composition refs, then root outcome.
- final-answer path repeated at the end of the payload as the locked final result context.

Rewrite pruning rules:

- Pruning mutates only `BitRewriteInput`, never `BitProofDTO`.
- Full public DTO remains the replay/audit/disclosure source of truth.
- Pruning may remove redundant row/bit detail already available in the public DTO.
- Pruning must preserve final-answer path, root equality status, validation failures, support levels, selected evidence ids, cap omission counts, and omitted reasons.
- Pruning must not hide validation failures, alter support levels, alter root equality status, or change the locked answer.

Final-answer immutability checks before packaging:

- `final_answer` is an 8-bit binary string.
- `final_answer == final_answer_path.computed_query_value`.
- `final_answer == root_column.computed_query_value`.
- `boxed_final_answer == f"\\boxed{{{final_answer}}}"`.
- root column matches every support-row `OUT`.
- no anonymous composition evidence is used as a final-answer path.

Final-answer immutability checks after optional LLM rewrite:

- rendered output must be non-empty CoT markdown.
- rendered output must not be JSON-shaped.
- rendered output must contain exactly one authoritative `\\boxed{...}` final-answer rendering.
- a separate `Answer:` line is not part of v1 because `reasoning.py` extracts from boxed answers.
- the rendered boxed value must equal `BitRewriteInput.boxed_final_answer`.
- substring-only mentions of the answer do not count.
- conflicting answer renderings fail validation.
- required CoT step/materialization/evidence coverage from `rewrite_contract` must appear in the expected order.

The existing public API compatibility requirement is text-first. `references/tonghuikang/reasoning.py` calls `reasoning_bit_manipulation(problem)`, expects `str | None`, and extracts the submission answer from `\\boxed{...}`. Therefore v1 should not make the external public API return a bare structured payload by default.

Public API decision for v1:

- `build_bit_manipulation_proof_dto(problem)` returns `BitProofDTO` for internal/tests/debug use.
- `build_bit_rewrite_input(dto)` returns `BitRewriteInput` for rewrite/rendering.
- `reasoning_bit_manipulation(problem)` returns markdown text with exactly one `\\boxed{answer}` when solved.
- `reasoning_bit_manipulation(problem)` returns `None` when proof construction, disclosure validation, or rewrite input packaging hard-fails.
- `reasoning_bit_manipulation(problem)` accepts the existing `reasoners.store_types.Problem` object passed by `reasoning.py` and normalizes it internally; internal tests may pass a normalized `BitInvestigationProblem` directly.
- Optional future APIs may expose the structured DTO or rewrite input explicitly, but that is not the default `reasoning.py` integration path.

Deterministic minimal text belongs in the rewrite boundary, not in the proof DTO or procedural evidence core. It is a fallback renderer/adapter that consumes `BitRewriteInput` and mechanically emits minimal CoT from locked public fields and CoT-facing evidence packets. It is allowed because `reasoning.py` requires text with a boxed answer. It must not invent facts, add private details, or create old-style private search prose.

Rewrite failure fallback:

- If proof construction, root validation, disclosure validation, or rewrite input packaging fails, return `None`; do not render fallback text from an invalid proof.
- If optional LLM rewrite is disabled, unavailable, times out, returns JSON-shaped output, omits required CoT step/materialization/evidence coverage, includes forbidden private/artifact language, changes order, omits the boxed answer, duplicates the boxed answer, or changes the answer, return deterministic fallback CoT generated from `BitRewriteInput`.
- Log LLM rewrite failures privately if artifact/debug policy enables logging.
- Never ask the LLM to repair a failed proof.
- Never alter `final_answer` or `boxed_final_answer` during fallback.

LLM rewrite output template is intentionally not finalized in Batch 8. The current preferred direction is constrained prompt-grounded public solver-trace CoT, not JSON and not an internal audit report. The exact section template, required sections, evidence density, CoT evidence-packet shape, and rewrite-dot prompt rules need a separate design pass. Track that as the next checklist batch before implementation.

## Batch 9 CoT Rewrite Direction Decisions

The final markdown output after optional LLM rewrite is called the CoT. The CoT is the SFT training target. It should read like public reasoning from the original `data/train.csv` prompt, not like an audit dump of internal DTO state.

CoT content scope:

- start from the initial prompt-visible truth table containing only `IN` and support-row `OUT`.
- include the target input from the prompt.
- progress step by step through public solver reasoning.
- for each step, turn selected pattern/validation/composition evidence into prose observations.
- introduce candidates from the visible trace.
- explain why the solver evidence supports materialization.
- materialize columns and show their computed truth tables.
- use materialized columns in later steps.
- validate the root column against every support-row `OUT`.
- evaluate the target input through the materialized root path.
- end with exactly one `\\boxed{...}` answer.

CoT exclusion scope:

- no problem id.
- no artifact paths or raw JSONL metadata.
- no `chosen_formula`, `gold_answer`, `prediction`, `validated_correct`, or `formula_replay_error`.
- no private formula DAG ids or canonical structural keys.
- no private formula provenance or hidden-answer language.
- no raw DTO/evidence ids unless they are intentionally mapped into local CoT aliases.
- no rejected/off-formula candidate framing.

Recommended local CoT naming is hybrid: introduce `Candidate N -> Col_N`, then use `Col_N` after materialization. This mirrors public materialization while keeping later target calculations compact.

`BitRewriteInput` should eventually include a CoT projection or CoT-facing evidence packets. These packets are structured, not prose. They should carry enough facts for the LLM to write rigorous proof markdown without inventing evidence: evidence role, family, subject label, expression, source labels, selected slices, branch behavior, support level, mismatch counts, example row facts, omission metadata, materialization reason, and prose intent.

The exact rewrite-dot prompt is not finalized. The prompt should instruct the LLM to follow the public solver trace, convert evidence packets into coherent prose, avoid private/artifact language, avoid inventing evidence, and preserve the locked boxed answer. The deterministic fallback should also render a minimal CoT from the same CoT-facing evidence, not a generic audit table.

## Hard-Fail Policy

Unsupported means hard fail and skip the problem entirely.

Hard fail applies to:

- input file missing.
- invalid JSON.
- schema violation.
- invalid 8-bit binary value.
- `chosen_formula` missing or empty.
- `formula_replay_error` not null.
- `validated_correct` not true.
- `correct` present and false.
- formula parse failure.
- unsupported operator.
- unsupported formula shape.
- formula replay mismatch on support rows.
- column-plan lowering failure.
- source-policy violation.
- pattern generation invariant failure.
- candidate calculation failure.
- validation invariant failure.
- disclosure validator failure.
- rewrite input packaging failure.

Hard fail behavior:

- no public proof DTO.
- no rewrite input.
- no natural-language proof text.
- public API returns `None` for the problem.
- structured failure metadata remains private and is persisted only in opt-in debug/export mode.

Do not emit partial proofs. Do not downgrade unsupported formulas to weak evidence. Do not ask the LLM rewrite layer to repair solver failures.

## Errors And Logging

Use typed errors and structured failure records.

Suggested public implementation types:

```python
@dataclass(frozen=True)
class BitReasonerFailure:
    problem_id: str | None
    code: BitReasonerFailureCode
    stage: BitReasonerStage
    message: str
    details: Mapping[str, object]


class BitReasonerHardFail(RuntimeError):
    failure: BitReasonerFailure
```

Suggested failure codes:

- `input_file_missing`
- `input_json_invalid`
- `input_schema_invalid`
- `input_not_validated_correct`
- `formula_missing`
- `formula_parse_error`
- `unsupported_operator`
- `unsupported_formula_shape`
- `formula_replay_mismatch`
- `column_plan_error`
- `source_policy_violation`
- `pattern_generation_error`
- `candidate_calculation_error`
- `validation_invariant_failed`
- `disclosure_validator_failed`
- `rewrite_input_packaging_failed`

Suggested stages:

- `input_load`
- `input_normalize`
- `formula_parse`
- `formula_replay`
- `column_plan`
- `pattern_generation`
- `candidate_calculation`
- `validation`
- `dto_build`
- `disclosure_validation`
- `rewrite_input`

Structured failure/debug-export contract:

- structured `BitReasonerFailure` details may exist in memory during normal execution, but normal `reasoning.py` execution must not persist them.
- explicit debug/export private records may include `problem_id`, artifact path, line number, stage, code, formula string, compact details, private formula DAG/debug details, and stack traces.
- public DTO must not include failure records, private formula DAG node ids, formula provenance, `gold_answer`, or query-row `OUT`.
- batch summaries should aggregate by failure code and stage.

## Artifact And Debug Policy

Normal `references/tonghuikang/reasoning.py` execution should stay text-first and clean. It should call `reasoning_bit_manipulation(problem)`, write final reasoning text only when the API returns non-`None`, update status/submission, and skip cleanly on `None`. It must not save public DTOs, rewrite inputs, private debug artifacts, or skip records during normal execution.

Artifact export is opt-in debug/batch tooling. The default is:

```python
debug_artifacts_enabled = False
```

Use a repo-local debug root when explicit artifact export is enabled:

```text
references/tonghuikang/.tmp/bit-manipulation-reasoner/
```

Canonical debug/export layout:

```text
runs/
  {run_id}/
    public/
      {problem_id}/
        bit_proof_dto.json
        rewrite_input.json
        rendered_cot.md
        render_status.json
        steps/
          Step_1/
            step_dto.json
            visible_trace_before.json
            materializations.json
            pattern_evidence.json
            calculations.json
            validation.json
            visible_trace_delta.json
          Step_2/
            step_dto.json
            visible_trace_before.json
            frontier_composition_evidence.json
            materializations.json
            pattern_evidence.json
            calculations.json
            validation.json
            visible_trace_delta.json
    private/
      {problem_id}/
        failure.json
        formula_debug.json
        formula_dag.json
        solver_debug.json
        calibration_debug.json
        steps/
          Step_1/
            formula_nodes.json
            lowering_debug.json
            raw_detector_debug.json
            raw_calculation_debug.json
          Step_2/
            formula_nodes.json
            lowering_debug.json
            raw_detector_debug.json
            raw_composition_debug.json
            raw_calculation_debug.json
    status/
      {problem_id}.json
  batches/
    {batch_id}/
      batch_request.json
      run_summary.jsonl
      failure_summary.json
      skipped.jsonl
      solved.jsonl
```

`public/{problem_id}/bit_proof_dto.json` is the authoritative complete public proof artifact. Files under `public/{problem_id}/steps/Step_N/` are derived views extracted from that DTO for step inspection. They must not become a second source of truth.

Public per-step artifact meanings:

- `step_dto.json`: complete public `BitProofStep` slice for the step, including visible columns before/after, candidates, materializations, evidence refs, validation refs, and root marker when applicable.
- `visible_trace_before.json`: public visible state before the step: support-row `IN`, support-row `OUT`, target input, and prior materialized `Col_N` values. It must not include query-row `OUT`.
- `materializations.json`: new `Col_N` bindings created in the step, including step-local candidate id, public column id, expression, operator, source refs, support-row values, and computed query value.
- `pattern_evidence.json`: selected public pattern evidence for materialized candidates in the step.
- `calculations.json`: public mechanical computations for materialized columns in the step. This may be large, but it remains public and replayable.
- `validation.json`: computation validation, local structural evidence, comparisons, composition evidence refs, and root outcome when this step materializes the root.
- `visible_trace_delta.json`: added columns and values needed to replay the visible trace after the step.
- `frontier_composition_evidence.json`: Step_2+ public anonymous composition evidence when emitted. It must not name future columns, private parent nodes, or off-formula alternatives.

Private per-step artifacts are allowed only in explicit debug/export mode. They may contain formula DAG node ids, canonical structural keys, raw detector candidates, cap losers, raw calibration matrices, stack traces, parser state, and failure context. They must never feed `rewrite_input.py`, optional LLM rewrite, deterministic fallback CoT rendering, public DTO construction, or final `reasoning.py` output.

Skipped problem behavior:

- Normal `reasoning.py`: `reasoning_bit_manipulation(problem)` returns `None`; the caller marks `rule_unknown`; no skip file is written.
- Explicit debug/batch export: write `skipped.jsonl` with `problem_id`, `stage`, `code`, compact message, and optional source line. Do not write public proof DTOs or rewrite inputs for skipped problems. Private `failure.json` may include formula/debug details.

Batch summaries should be compact aggregates. `failure_summary.json` should include attempted/solved/skipped counts plus failures grouped by code and stage. `run_summary.jsonl` should include one compact record per attempted problem with paths relative to the batch directory.

Strict isolation rules:

- Public artifacts may feed `rewrite_input.py` only through validated public DTO objects, not by reading private debug files.
- Private artifacts must not be passed to disclosure validation as public data.
- Private artifacts must not enter `BitRewriteInput`.
- Private artifacts must not enter CoT or fallback rendering.
- Public artifacts must never contain `dto_kind="private"`.

## Planned Package Modules

Preferred package shape:

```text
references/tonghuikang/reasoners/bit_manipulation/
  __init__.py
  input.py
  errors.py
  bit_ops.py
  formula.py
  column_plan.py
  trace.py
  patterns.py
  calculation.py
  validation.py
  disclosure.py
  dto.py
  rewrite_input.py
  solver.py
  plan/
    research.md
    exploration.md
    nomenclature.md
    implementation.md
    additional_checklist.md
```

`__init__.py`:

- exports `reasoning_bit_manipulation(problem)`.
- keeps the external package surface small.
- should not expose private formula-DAG/debug helpers.

`input.py`:

- defines `DEFAULT_PROBLEMS_PATH` pointing to the canonical JSONL file.
- loads JSONL rows deterministically.
- validates accepted-row schema.
- normalizes artifact field `target` to `target_input`.
- assigns stable support row ids.
- filters or fails rows according to the accepted-row policy.
- returns `BitInvestigationProblem` objects.
- may provide `load_bit_investigation_problems(path=DEFAULT_PROBLEMS_PATH)`.
- may provide `select_bit_investigation_problem(problems, problem_id=None, limit=None)`.

`errors.py`:

- defines `BitReasonerFailure`.
- defines failure-code and stage literal types or enums.
- defines `BitReasonerHardFail`.
- provides helpers for wrapping exceptions with stage/code/problem context.

`bit_ops.py`:

- implements exact 8-bit operations.
- validates 8-bit binary strings.
- implements `NOT`, `SHL`, `SHR`, `ROTL`, `AND`, `OR`, `XOR`, `MAJ`, `CHOICE`.
- normalizes public `ROTR_k` use through formula parsing, not as a distinct public materialization.
- provides bit-label helpers for `b7` through `b0`.
- provides inclusive public slice helpers such as `b5..b3`.
- provides XOR-diff helpers.
- provides per-bit calculation helpers used by `calculation.py`.

`formula.py`:

- parses `chosen_formula` into a small AST.
- canonicalizes operators and amounts.
- normalizes `CH` to `CHOICE`.
- normalizes `ROTR_k` to `ROTL_(8-k)%8`.
- handles fused public unary forms like `NOT_SHL_7(IN)` when rendering public columns.
- rejects unsupported operators and unsupported formula shapes by hard fail.
- exposes a private formula DAG representation to `column_plan.py`.
- never emits private DAG node ids into public DTOs.

`column_plan.py`:

- lowers the formula DAG into public `Col_N` materializations.
- assigns stable `Col_N` ids.
- assigns stable step-local candidate ids such as `candidate_1` before materialization.
- groups independent nodes into the same materialization wave when all sources are visible before the wave.
- enforces Step_1 unary and Step_2+ composition separation.
- enforces source legality: `IN` is always visible; Step_2+ may use `IN` and already-visible `Col_N` sources, but not same-wave candidates, `OUT`, diff columns, private aliases, inline nested expressions, or private formula ids.
- deduplicates equivalent formula subexpressions when safe and deterministic.
- hard-fails unsupported shapes.

`trace.py`:

- owns visible-trace construction and updates.
- initializes support rows with `IN` and `OUT`.
- initializes query row with `target_input` and unknown `OUT`.
- stores visible columns before each step.
- applies visible trace deltas after a step completes.
- keeps same-wave candidates unavailable as sources until the next wave.

`patterns.py`:

- builds `PatternEvidence` and `PatternEvidenceBundle` records.
- emits Step_1 unary evidence families.
- emits Step_2+ behavioral evidence families.
- emits fallback evidence families only when primary behavioral evidence is inadequate.
- computes role binding, branch coverage, row evidence, bit evidence, slice evidence, unary bit mappings, and compact truth-table signatures.
- reports direct/partial/diagnostic/fallback support through structured fields, not prose.

`calculation.py`:

- evaluates each operation hypothesis mechanically over every support row and the query row.
- builds `ComputedColumn`, `ComputedRowValue`, and `BitCalculation` records.
- keeps computation independent from pattern evidence.
- treats missing source values as hard-fail source-policy or trace errors.

`validation.py`:

- builds `ComputationValidation`.
- builds `LocalStructuralEvidence`.
- builds `ColumnComparison` records.
- builds `StepCandidateFrontierValidation` and `CompositionEvidence` records.
- applies Batch 7 formula-adjacent candidate-frontier composition group selection.
- caps composition evidence at `MAX_COMPOSITION_EVIDENCE_PER_STEP = 4` and records omission metadata.
- builds root outcome records.
- validates support-row root equality to `OUT`.
- validates query-row computation without comparing it to `OUT`.
- applies the provisional Batch 6 local structural detector thresholds deterministically.
- records cap and overlap-suppression metadata for compact local structural records.
- keeps comparison-to-`OUT` relations separate from local structural evidence.

`disclosure.py`:

- validates public/private DTO boundaries.
- rejects private formula node ids.
- rejects formula provenance fields.
- rejects query-row `OUT` leakage.
- rejects query-row comparison to `OUT`.
- rejects future result ids inside candidate-frontier composition evidence.
- rejects private formula parent ids, future step ids, off-formula alternatives, and anonymous query-row answer paths inside composition evidence.
- rejects inline composition expressions such as `XOR(SHL_1(IN),Col_2)`.
- rejects illegal sources such as `OUT`, same-wave candidates used as materialization sources, private aliases, stale columns, inline nested expressions, and diff columns.
- rejects private DTO objects or `dto_kind="private"` records inside public proof and rewrite payloads.
- checks final boxed answer equals root computed query value.
- validates `BitRewriteInput` contains only public DTO records and no private/debug payload.
- validates `BitRewriteInput.boxed_final_answer` equals the locked raw final answer.

`dto.py`:

- defines canonical public DTO dataclasses.
- owns stable serialization order.
- owns required/optional field policy.
- includes `dto_kind` classification on major public and private DTO objects.
- should keep public DTO fields prose-free.
- should not include artifact debug metadata except safe identifiers.

`rewrite_input.py`:

- packages the proof DTO for the later LLM rewrite layer.
- does not generate natural-language proof prose itself.
- locks the final answer to the root computed query value.
- builds `BitRewriteInput` from an already validated `BitProofDTO`.
- prunes selected evidence for prompt/rendering size without mutating the public proof DTO.
- carries omission metadata for pruned evidence.
- builds `boxed_final_answer` from the locked raw binary answer.
- builds a `rewrite_contract` for downstream markdown validation.
- can provide a deterministic fallback CoT renderer as a rewrite-boundary fallback, but that renderer must consume `BitRewriteInput` and must not become part of proof DTO construction.

`solver.py`:

- coordinates normalized problem input, formula parsing, formula replay, column planning, visible trace, patterns, calculation, validation, DTO construction, disclosure validation, and rewrite input packaging.
- catches `BitReasonerHardFail` at the problem boundary.
- returns `None` on skipped problem through the public API.
- never emits partial public proofs.
- returns text with exactly one boxed answer through `reasoning_bit_manipulation(problem)` when the validated proof can be packaged and rendered.
- may fall back from optional LLM CoT to deterministic fallback CoT, but only after `BitRewriteInput` has been built from a valid proof.

## Old Reasoner Concepts To Reuse With Zero Legacy Code

The old reasoner is a reference for decisions, not an implementation dependency.

Do not copy these old modules wholesale. Reimplement the needed behavior in the new module names above, with the new nomenclature and no old public search/deduction abstractions.

Reusable concept sources:

- `procedural_cot_reasoner/investigation_loader.py`: default `problems.jsonl` location, JSONL loading pattern, accepted-row checks, deterministic id/limit selection.
- `procedural_cot_reasoner/runtime/models.py`: investigation problem/example categories. Rename `target` to `target_input` immediately.
- `procedural_cot_reasoner/core/bit_ops.py`: exact 8-bit operation semantics for NOT, shifts, rotate-left, AND, OR, XOR, MAJ, CH/CHOICE.
- `procedural_cot_reasoner/core/expressions.py`: operator parsing, `CH` -> `CHOICE`, `ROTR` -> `ROTL`, arity checks, commutative canonicalization.
- `procedural_cot_reasoner/core/formula.py`: recursive formula parsing and canonical rendering concepts.
- `procedural_cot_reasoner/core/dag.py`: topological DAG construction concept and stable traversal idea.
- `procedural_cot_reasoner/core/evaluator.py`: in-process formula and flat-expression evaluation over batches with query-row unknown `OUT` handling.
- `procedural_cot_reasoner/core/step_rules.py`: step legality, source validation, public column source rules, canonical expression checks.
- `procedural_cot_reasoner/core/bit_labels.py`: bit-label and slice-label conventions.
- `procedural_cot_reasoner/private_solver/formula_replay.py`: formula replay and public trace construction concepts. Do not reuse one-composition-per-step replay; replace it with materialization waves.
- `procedural_cot_reasoner/private_solver/trace_updater.py`: diff/XOR helper ideas. Do not expose diff columns as legal composition sources.
- `procedural_cot_reasoner/observation/slice_patterns.py`: slice grouping and contiguous range concepts.
- `procedural_cot_reasoner/observation/detectors.py`: behavioral detector families for Step_2+ evidence.
- `procedural_cot_reasoner/observation/unary_grouping.py`: unary grouping concepts, but not old hypothesis wording.
- `procedural_cot_reasoner/observation/claim_builder.py`: old mapping from detector families to operation families. Reuse only as implementation knowledge.
- `procedural_cot_reasoner/candidates/evaluator.py`: computed-row values, matching/differing bits, XOR deltas, residual/redundancy/complementarity raw measurements.
- `procedural_cot_reasoner/candidates/local_evidence.py`: candidate-local structural evidence concepts such as stable regions and constant regions.
- `procedural_cot_reasoner/contracts/validator.py`: validator mindset: unique ids, expression/operator match, source legality, reference integrity.
- `procedural_cot_reasoner/grounding/final_answer.py`: final-answer path invariants.
- `procedural_cot_reasoner/rewrite/adapter.py`: downstream rewrite guardrail ideas only; the new procedural solver still emits structured data, not proof prose.
- old tests under `procedural_cot_reasoner/tests/`: source of expected semantics and regression cases.

Old concepts not to reuse as public objects:

- `PatternClaim`.
- `DeductionOutput`.
- candidate search and rejection framing.
- `CandidateSeed` as a public layer.
- legacy ids such as `P*`, `C*`, `H*`, `S*`, `CP*`, `CR*`, `D*`, `G*`, or `Step_N_Cand_*`.
- one-composition-per-step replay.
- prose fields like `relationship_text`, `mechanism_hint`, `transformation_note`, `search_hint`, `claim_summary`, `why_it_matches`.

## End-To-End Build Flow

Batch/problem boundary:

```text
input.py loads canonical problems.jsonl
  -> validates accepted rows
  -> normalizes target to target_input
  -> creates BitInvestigationProblem
  -> solver.py processes each problem independently
  -> hard-fail skips only the failing problem
```

Problem solver flow:

```text
BitInvestigationProblem
  -> parse chosen_formula
  -> replay formula on support rows and query row as private check
  -> lower formula into public column plan
  -> initialize visible trace
  -> build Step_1 evidence/calculation/validation/materializations
  -> build Step_2+ evidence/calculation/validation/materializations wave by wave
  -> validate root support-row OUT equality
  -> compute final answer from root computed_query_value
  -> build public proof DTO
  -> run disclosure validator
  -> package BitRewriteInput
  -> render validated CoT markdown or deterministic fallback CoT
```

Per-step flow:

```text
visible trace before step
  -> current frontier operations from column_plan.py
  -> PatternEvidenceBundle and PatternEvidence from patterns.py
  -> OperationHypothesis for each frontier candidate
  -> ComputedColumn from calculation.py
  -> ColumnValidation from validation.py
  -> optional StepCandidateFrontierValidation for same-wave candidates
  -> Materialization and VisibleTraceDelta
  -> visible trace after step
```

## First Implementation Scope

Implement first:

- canonical input loader for `problems.jsonl`.
- typed hard-fail errors and structured failure payloads.
- exact 8-bit operations.
- formula parser/canonicalizer for current artifact formulas.
- column-plan lowering with Step_1 and Step_2+ waves.
- support/query row visible trace.
- candidate calculation over support rows plus query row.
- disclosure validator skeleton.
- final answer path from root computed query value.

Then implement evidence in this order:

- Step_1 unary pattern evidence for `SHL`, `SHR`, `ROTL`, `NOT`, fused negated unary forms.
- Step_2+ `XOR`, `AND`, `OR` behavioral evidence.
- Step_2+ `CHOICE` and `MAJ` behavioral evidence.
- fallback pattern families only after primary evidence is stable.
- local structural validation evidence.
- candidate-frontier `CompositionEvidence`.
- detector calibration harness/reporting for validation signals and pattern evidence before treating thresholds as stable.
- candidate-frontier composition cap and omission accounting with `MAX_COMPOSITION_EVIDENCE_PER_STEP = 4`.
- `BitRewriteInput` packaging with locked raw and boxed final answer.
- deterministic fallback CoT renderer for `reasoning.py` compatibility.

The first implementation should be narrow, exact, and strict. It is better to skip unsupported problems than to emit noisy proof artifacts.

## Implementation Invariants

Input invariants:

- every accepted support row has 8-bit `IN` and 8-bit `OUT`.
- query row has 8-bit `target_input` and no public `OUT`.
- `chosen_formula` exists.
- accepted rows are validated by artifact metadata.

Formula invariants:

- every operator is supported by v1.
- every formula shape lowers to public materialized columns.
- `ROTR_k` is normalized to `ROTL_(8-k)%8` before public output.
- unsupported formulas hard-fail.

Column-plan invariants:

- `Col_N` numbering is stable.
- Step_1 materializes unary leaves.
- Step_2+ materializes composition waves.
- no same-wave candidate is a source for another same-wave materialization.
- Step_2+ sources may be `IN` or already-visible `Col_N` columns.

Pattern invariants:

- pattern evidence uses support rows only and targets the current candidate/result value, not query-row `OUT` or default intermediate `OUT` comparison.
- query row does not contribute observed output evidence.
- branch coverage is explicit.
- support level is structured.
- fallback families are capped and only emitted when needed.

Calculation invariants:

- every materialized column has values for every support row and the query row.
- every bit calculation uses public bit labels `b7` through `b0`.
- missing source values hard-fail.

Validation invariants:

- root column matches every support-row `OUT`.
- non-root comparison to `OUT` is diagnostic only.
- query row is never compared to `OUT`.
- final answer equals root computed query value.

Disclosure invariants:

- no private formula DAG node ids in public DTO.
- no formula provenance in public DTO.
- no future result ids in candidate-frontier composition evidence.
- no prose explanation fields in DTO.
- no hidden oracle fields in DTO.

## Test Matrix And Implementation Readiness

The test matrix is now tiered so the first implementation can advance without waiting for the deferred exact CoT template contract. Tests should be added in the same order as the implementation slices. It is acceptable for later-tier tests to be absent until the corresponding module exists; it is not acceptable for implemented modules to lack their tier tests.

Because `references/tonghuikang/pyproject.toml` currently points default pytest discovery at `.claude`, do not use bare pytest as the package signal. Run explicit package-scoped commands from `references/tonghuikang/`:

```text
uv run --frozen pytest reasoners/bit_manipulation/tests -q
uv run --frozen ruff format reasoners/bit_manipulation
uv run --frozen ruff check reasoners/bit_manipulation
```

Add narrower pytest targets during each implementation slice, then run the package slice before considering the slice complete.

### Tier 0: Scaffold And API Smoke

Create these tests before or alongside the first package files:

- `reasoners/bit_manipulation/__init__.py` exports `reasoning_bit_manipulation` because `references/tonghuikang/reasoning.py` already imports that symbol.
- `reasoning_bit_manipulation(problem)` returns `None` for hard-failed rows at the public boundary.
- Successful API output contains exactly one authoritative `\boxed{...}` once rendering exists.
- Normal `reasoning.py` compatibility is preserved: `None` maps to `rule_unknown`, successful text writes normally, and normal execution writes no DTO/debug artifacts.

The first implementation slice should create the public package API early, even if the proof/evidence internals are still skeletal.

### Tier 1: Deterministic Core Units

Input tests:

- load a known row from canonical `problems.jsonl`.
- normalize artifact `target` to `target_input`.
- deterministic problem selection by id and limit.
- reject missing `chosen_formula`.
- reject malformed binary strings and invalid accepted-row schemas.
- convert input failures into typed hard-fail records that return `None` at the API boundary.

Bit operation tests:

- exact 8-bit `NOT`, `SHL`, `SHR`, `ROTL`, `AND`, `OR`, `XOR`, `MAJ`, and `CHOICE`.
- invalid bit strings and invalid shift amounts fail loudly.
- all proof-facing values remain raw 8-bit strings with no `0b`, decimal, or hex rendering.

Formula/parser tests:

- compact operator syntax such as `SHL1(IN)` and underscored syntax such as `SHL_1(IN)`.
- nested formula parsing and canonicalization.
- top-level infix ` XOR ` parses then lowers to normal `XOR(left,right)` AST form.
- `ROTR_k` normalizes to `ROTL_(8-k)%8`.
- `CH` normalizes to `CHOICE`.
- fused negated unary rendering emits `NOT_SHL_k(IN)`, `NOT_SHR_k(IN)`, and `NOT_ROTL_k(IN)`.
- bare root `IN` and formula constants hard-fail in v1.

Column-plan/source-policy tests:

- Step_1 unary wave grouping.
- Step_2+ composition wave grouping.
- stable `Col_N` numbering.
- equivalent subexpression deduping.
- repeated operands remain explicit, for example `XOR(Col_1,Col_1)`.
- Step_2+ allows visible `IN` as a composition source, including `XOR(Col_1,IN)`. This intentionally differs from the old `procedural_cot_reasoner` source-policy test that rejected `XOR(Col_1,IN)`.
- reject `OUT`, diff columns, private aliases, inline nested expressions, unknown/future columns, and same-wave candidate sources.

### Tier 2: Artifact-Backed Integration Fixtures

Use canonical rows from `references/tonghuikang/investigations/bit_manipulation/problems.jsonl` as integration fixtures:

| Problem id | Purpose | Expected public path |
| --- | --- | --- |
| `0031df9c` | unary root `ROTL6(IN)` | `Step_1`, answer `00110100` |
| `00066667` | binary root `XOR(SHL1(IN),NOT(SHL7(IN)))` | `Step_1`, `Step_2`, answer `10010111` |
| `000b53cf` | ternary `CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))` | `CHOICE`, answer `01000011` |
| `01d894fb` | binary `AND(SHL2(IN),ROTL3(IN))` | `AND`, answer `11000000` |
| `004ef7c7` | nested multi-wave `OR(SHR3(IN),XOR(...))` | multiple waves, answer `11111111` |
| `01e395d0` | three-wave public trace | `SHR_4(IN)`, `ROTL_3(IN)`, `NOT_SHL_7(IN)`, `XOR(Col_2,Col_3)`, `OR(Col_1,Col_4)`, answer `01011101` |
| `0ec17d2e` | stress formula with reused subexpressions | root `Col_8`, answer `00111111` |

These fixtures should validate public step ids, public expressions, root support-row equality, final answer, and disclosure cleanliness. They should not assert old search ids, old candidate ids, old deduction records, or old artifact directory names.

### Tier 3: DTO, Disclosure, And Final Answer

DTO/disclosure tests:

- DTO dataclasses serialize stably to dict/list payloads.
- every public DTO object has `dto_kind="public"`.
- disclosure validator rejects any nested `dto_kind="private"`.
- public DTO contains no `chosen_formula`, `gold_answer`, `prediction`, `correct`, `validated_correct`, `formula_replay_error`, private formula DAG ids, private canonical structural keys, query-row `OUT`, old legacy ids, or procedural prose fields.
- no future column appears as a visible source.
- query row is computed for every materialized column but never compared to `OUT`.

Final-answer tests:

- every root column value equals support-row `OUT` for every support row.
- final answer equals the root column's computed query-row value.
- final answer path is derived from public materialized columns, not private formula/gold-answer metadata.

### Tier 4: Evidence And Calibration

Evidence tests can be added after mechanical calculation/root validation is stable:

- Step_1 families: `same_slice_equality`, `inverted_slice_equality`, `shifted_slice_equality`, `inverted_shifted_slice_equality`, and `constant_region`.
- Step_2+ families: XOR follow/invert, AND force-zero/follow, OR follow/force-one, `CHOICE` selector split, and `MAJ` consensus.
- fallback families are capped and lower-priority.
- candidate calculation covers every support row, the query row, and every bit `b7..b0`.
- local structural evidence suppresses exact same-slice duplicates.
- one-bit `stable_slice_value` and one-bit support-region noise are suppressed while one-bit sparse/dense evidence remains allowed.
- candidate-frontier composition evidence covers candidate-candidate, candidate-visible-column, and candidate-`IN` groups.
- `CHOICE` selector/true/false roles and `MAJ` majority-source roles are preserved.
- `MAX_COMPOSITION_EVIDENCE_PER_STEP = 4` cap accounting reports omissions without future-id leakage.
- composition evidence may be absent without weakening materialization.

The detector calibration harness should first run over a small accepted-problem sample, then over the full accepted artifact set once the implementation is stable enough. Reports must include aggregate counts for validation signals, Step_1 pattern detectors, Step_2+ pattern detectors, support-level distributions, cap omissions, and representative examples.

### Tier 5: Rewrite Input And Fallback Rendering

The exact CoT template remains deferred. For the initial implementation, test only the locked rewrite/fallback guardrails:

- `BitRewriteInput` has stable ordering.
- rewrite pruning preserves final-answer path, validation status, support levels, and omission metadata.
- deterministic fallback CoT contains exactly one `\boxed{answer}` and no separate strict `Answer:` line.
- optional LLM validation rejects JSON-shaped output, missing boxed answer, duplicate/conflicting boxed answers, forbidden private/artifact language, and unknown CoT aliases/raw ids.
- full CoT template rendering waits until the CoT contract batch resumes.
