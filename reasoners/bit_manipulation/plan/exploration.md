# Bit Manipulation Reasoner Exploration

This document records concrete decisions found in the old reasoner that are reusable for the new native bit-manipulation reasoner.

The goal is not to port `procedural_cot_reasoner`. The goal is to reuse proven contracts, low-level internals, evidence shapes, and validation invariants while removing old search/deduction framing from the public proof.

Use `nomenclature.md` for DTO vocabulary. In particular, reserve `target_input` for the query row `IN` value whose answer is needed; do not use `target` as a generic name for result columns, support-row `OUT`, or expected values.

## Reuse Stance

The old reasoner already solved many low-level and public-contract questions. We should reuse those decisions where they match the new philosophy:

- reuse exact 8-bit operation semantics
- reuse expression parsing and canonicalization rules
- reuse formula parsing and DAG construction internally
- reuse bit-label and slice-label conventions
- reuse source-policy validation rules
- reuse pattern-detector families as public evidence generators
- reuse candidate/computed-column validation measurements as `ColumnValidation` data
- reuse final-answer path invariants
- adapt visible-trace replay into materialization waves

Do not carry forward these old public abstractions:

- old solver orchestration
- `PatternClaim` as a public object
- `DeductionOutput`
- candidate selection language
- old search-centered framing
- legacy public ids such as `P*`, `C*`, `H*`, `S*`, `CP*`, `CR*`, `D*`, `G*`, or `Step_N_Cand_*`
- fit labels such as `strong_fit`, `weak_fit`, `near_fit`, or `decision_basis`
- one-composition-per-step replay

The new reasoner starts from an already-known correct formula. It reconstructs that formula as a public columnized proof. The DTO should disclose human-checkable evidence, not formula provenance.

## Old Files With Reusable Decisions

Primary old-reasoner files inspected:

- `references/tonghuikang/procedural_cot_reasoner/contracts/schemas.py`
- `references/tonghuikang/procedural_cot_reasoner/core/bit_ops.py`
- `references/tonghuikang/procedural_cot_reasoner/core/expressions.py`
- `references/tonghuikang/procedural_cot_reasoner/core/step_rules.py`
- `references/tonghuikang/procedural_cot_reasoner/core/bit_labels.py`
- `references/tonghuikang/procedural_cot_reasoner/core/formula.py`
- `references/tonghuikang/procedural_cot_reasoner/core/dag.py`
- `references/tonghuikang/procedural_cot_reasoner/core/evaluator.py`
- `references/tonghuikang/procedural_cot_reasoner/private_solver/formula_replay.py`
- `references/tonghuikang/procedural_cot_reasoner/private_solver/public_input_builder.py`
- `references/tonghuikang/procedural_cot_reasoner/private_solver/trace_updater.py`
- `references/tonghuikang/procedural_cot_reasoner/observation/slice_patterns.py`
- `references/tonghuikang/procedural_cot_reasoner/observation/unary_grouping.py`
- `references/tonghuikang/procedural_cot_reasoner/observation/detectors.py`
- `references/tonghuikang/procedural_cot_reasoner/observation/claim_builder.py`
- `references/tonghuikang/procedural_cot_reasoner/candidates/evaluator.py`
- `references/tonghuikang/procedural_cot_reasoner/candidates/local_evidence.py`
- `references/tonghuikang/procedural_cot_reasoner/grounding/final_answer.py`
- `references/tonghuikang/procedural_cot_reasoner/grounding/builder.py`
- `references/tonghuikang/procedural_cot_reasoner/rewrite/adapter.py`
- old tests under `references/tonghuikang/procedural_cot_reasoner/tests/`

## Public DTO Decisions To Reuse

`contracts/schemas.py` already contains useful public payload shapes. The new reasoner should not copy these classes directly, but it should reuse the data categories.

Reusable old schema categories:

- problem-level summary
- step-level summary
- detector/pattern evidence records
- operation hypothesis records
- proposed expression records
- computed row values
- materialized column bindings
- row-level matched/comparison examples
- bit-level aggregate evidence
- slice-level evidence
- final public answer path

Suggested new DTO names:

- `BitProofDTO`
- `BitProofStep`
- `PatternEvidence`
- `OperationHypothesis`
- `ComputedColumn`
- `ColumnValidation`
- `StepCandidateFrontierValidation`
- `CompositionEvidence`
- `Materialization`
- `FinalAnswerPath`

Old dataclasses with reusable field ideas:

- `ObservationMatchedExample`: row id, source values, support output value, observed bits. Do not carry forward explanatory-note prose fields.
- `ObservationExcludedExample`: row id, source values, support output value, observed bits. Do not carry forward explanatory-note prose fields.
- `CandidateMatchedExample`: row id, computed value, support output value, match bits/slices. Do not carry forward prose `why` fields.
- `CandidateExcludedExample`: row id, computed value, support output value, differing bits/slices. Do not carry forward prose `why` fields.
- `DetectorRecord`: detector family, source columns, support output reference, supported rows, excluded rows, row examples, condition/reference/selector/consensus metadata. When referencing old code this corresponds to `support_output_ref` (old `target_column_id`). Do not carry forward `relationship_text` or `mechanism_hint` prose fields.
- `OperationHypothesis`: operation-level grouped evidence, exact operator, expression, public sources, result column, source visibility, row/bit/slice evidence coverage. Do not carry forward `transformation_note`, `search_hint`, or prose labels.
- `CandidateSeed`: operator, arity, source columns, expression, supporting evidence refs.
- `CandidateRecord`: computed expression, row values, matching/excluded rows, bit totals, contiguous slice evidence, XOR deltas, residual/redundancy/complementarity summaries, materialization value summary.
- `GroundedStepSummary`: observations, computed columns, materialized columns, visible columns before/after step.
- `GroundedProblemSummary`: `target_input`, steps, final formula summary, query-row evaluation summary, final answer, final answer path.

New DTO correction:

The old schema used candidate/dependency language because the old reasoner was searching. The new DTO should keep the data but change the meaning:

- an on-formula frontier operation becomes a public `OperationHypothesis`
- applying that operation produces a `ComputedColumn`
- validation records how it behaves on every support row, every bit, and the query row
- current-step candidate-frontier validation can record anonymous composition evidence over `candidate_1`, `candidate_2`, etc. before public `Col_N` ids are assigned
- step-local ids such as `candidate_1` are validation refs, not legacy search ids or private DAG ids
- materialization follows from the known public column plan plus validation invariants
- non-root intermediate columns do not need to match `OUT`; their comparison to `OUT` is explanatory only
- the root column must match every support `OUT` row
- procedural-solver prose is not stored anywhere in the DTO; natural-language proof prose is produced later by the LLM rewrite layer from structured row/bit/slice data

## Expression Decisions To Reuse

`core/expressions.py` already answers most expression-surface questions.

Reusable functions and behavior:

- `parse_operator_token`
- `parse_expression`
- `normalize_expression`
- `lower_expression`

Supported base operators in the old expression parser:

- `NOT`
- `SHL`
- `SHR`
- `ROTL`
- `ROTR`
- `AND`
- `OR`
- `XOR`
- `MAJ`
- `CH`
- `CHOICE`

Public-normalization decisions:

- `CH` normalizes to `CHOICE`.
- `ROTR_k` normalizes to `ROTL_(8-k)%8`.
- `ROTR_3(IN)` normalizes to `ROTL_5(IN)`.
- `NOT_ROTR_3(IN)` should normalize to `NOT_ROTL_5(IN)`.
- fused negated unary forms are valid public expressions: `NOT_SHL_k(IN)`, `NOT_SHR_k(IN)`, `NOT_ROTL_k(IN)`.
- `NOT(IN)` is the only public unary negation form that stays as plain `NOT(...)`.
- commutative operators canonicalize argument order: `XOR`, `AND`, `OR`, `MAJ`.
- `CHOICE(selector,true_source,false_source)` preserves argument order.

Examples already covered by old tests:

```text
normalize_expression("ROTR_3(IN)") == "ROTL_5(IN)"
normalize_rotr("ROTR", 3) == ("ROTL", 5)
normalize_expression("XOR(B,A)") == "XOR(A,B)"
normalize_expression("MAJ(C,A,B)") == "MAJ(A,B,C)"
normalize_expression("CHOICE(S,T,F)") == "CHOICE(S,T,F)"
```

New reasoner decision:

Use the old parser/canonicalizer for internal normalization. The public DTO should emit canonical public expressions only:

```text
SHL_1(IN)
SHR_4(IN)
ROTL_3(IN)
NOT(IN)
NOT_SHL_7(IN)
NOT_SHR_2(IN)
NOT_ROTL_5(IN)
XOR(Col_1,Col_2)
OR(Col_1,Col_4)
MAJ(Col_1,Col_2,Col_3)
CHOICE(Col_1,Col_2,Col_3)
```

Public DTOs should not emit nested unary materializations such as:

```text
NOT(SHL_7(IN))
NOT(ROTL_5(IN))
XOR(SHL_1(IN),Col_2)
XOR(Col_1,IN)
```

## Source-Policy Decisions To Reuse

`core/step_rules.py` already defines the public source discipline we want.

Reusable objects and functions:

- `StepIdentity`
- `parse_step_id`
- `validate_expression_for_step`
- `validate_expression_sources_for_step`
- `UNARY_OPERATORS = {NOT, SHL, SHR, ROTL}`
- `FUSED_NEGATED_UNARY_PREFIXES = {NOT_SHL, NOT_SHR, NOT_ROTL}`
- `COMPOSITION_OPERATORS = {XOR, AND, OR, MAJ, CHOICE}`

Step source rules:

- `Step_1` expressions must use `IN` as their source.
- `Step_2+` expressions must use visible public `Col_N` sources only.
- `OUT` is not a legal expression source.
- `Diff_Col_N_X_OUT` is diagnostic and not a legal expression source by default.
- unknown columns are not legal sources.
- stale columns are not legal sources.
- private aliases such as `U1` are not legal sources.
- inline nested arguments are not legal sources in composition steps.
- `IN` is not a legal source for `Step_2+` compositions.

Old tests already cover invalid expressions like:

```text
SHR_1(U1)
XOR(Col_1,OUT)
XOR(Col_1,Diff_Col_1_X_OUT)
XOR(Col_1,Col_9)
XOR(Col_1,SHR_1(IN))
XOR(Col_1,IN)
```

New reasoner decision:

Reuse these source rules exactly for public DTO validation. The proof must never ask the later LLM rewrite layer to accept a hidden source.

## Bit Operation Decisions To Reuse

`core/bit_ops.py` contains exact 8-bit operation semantics.

Reusable operations:

- `not_bits`
- `shl`
- `shr`
- `rotl`
- `and_bits`
- `or_bits`
- `xor_bits`
- `maj_bits`
- `ch_bits`

Important operator detail:

- `VALID_OPS` does not include a distinct public `rotr` operation.
- `ROTR` can be parsed and normalized, but public reconstruction should spell it as equivalent `ROTL`.
- Composition surface has no negated binary or negated ternary operators.
- Allowed public composition operators are `AND`, `OR`, `XOR`, `MAJ`, and `CHOICE`.

`core/evaluator.py` is reusable for expression and formula evaluation:

- evaluates flat public expressions from visible columns
- evaluates nested formula ASTs internally
- handles unknown `?` rows
- can compute query-row expressions even when query-row `OUT` is unknown

New reasoner decision:

Use the old bit operations as the source of truth for all computed column values. The DTO should disclose the resulting values and comparisons, not a separate hand-written calculation.

## Bit-Label And Slice Decisions To Reuse

`core/bit_labels.py` already defines public bit labeling.

Decision:

- string index `0` is the most significant bit and renders as `b7`
- string index `7` is the least significant bit and renders as `b0`
- `bit_range_label(0,4)` renders as `b7..b4`
- `bit_range_label(4,4)` renders as `b3..b0`
- width `1` renders as a single label, e.g. `b3`
- `slice_bits(value,start,width)` uses machine indices but preserves public bit labels

Old tests verify:

```text
slice_bits("10110011", 0, 4) == "1011"
slice_bits("10110011", 4, 4) == "0011"
```

Reusable slice payload fields:

- `start_index`
- `width`
- `end_index_exclusive`
- `machine_indices`
- `machine_slice`, e.g. `value[0:4]`
- `bit_labels`, e.g. `b7..b4`
- support rows for the slice
- rows where the slice differs

New reasoner decision:

Use this convention everywhere. Do not invent another bit order in the new DTO or later LLM rewrite layer.

Public bit-slice labels are inclusive on both ends. `b5..b3` includes `b5`, `b4`, and `b3`; it is a width-3 public slice. Half-open ranges are allowed only in explicit machine fields such as `start_index` plus `end_index_exclusive`.

## Formula, DAG, And Column-Plan Decisions To Reuse

`core/formula.py` provides reusable formula parsing and canonicalization.

Reusable objects and functions:

- `FormulaNode(operator, arguments, amount)`
- `parse_formula`
- `canonicalize`
- `iter_nodes`

Formula parser behavior:

- accepts compact operation spellings such as `SHL1(IN)` and `SHL_1(IN)`
- accepts nested functional formulas
- accepts bare infix ` XOR ` at depth `0`
- rejects bare identifiers as complete formulas
- canonicalizes commutative formula arguments
- renders suffix operators in underscore form

`core/dag.py` provides useful internal DAG construction:

- `DagNode(node_id, operator, amount, label, dependencies, display_label=None)`
- `build_dag(formula)`
- topological node order
- stable numeric node ids
- deduped leaf identifiers

New reasoner decision:

Reuse formula parsing, canonicalization, and DAG construction internally. Do not expose private DAG node ids in the public DTO.

## Visible Trace Replay Decisions To Adapt

`private_solver/formula_replay.py` has the closest existing implementation to the new column-plan builder.

Reusable pieces:

- `_UNARY_OPERATORS = {NOT, SHL, SHR, ROTL}`
- `_COMPOSITION_OPERATORS = {XOR, AND, OR, MAJ, CHOICE}`
- `VisibleTraceStep`
- `VisibleTrace`
- `_MaterializedNode`
- `build_visible_trace(problem)` as a reference, not as-is
- `_render_supported_unary_expression`
- `_render_composition_expression`
- `_source_label`
- `_next_public_column_label`
- formula-required expression construction as a private implementation hint only

Old replay already does several things we want:

- parses the formula
- evaluates all support rows plus query row
- sets support `OUT` values from examples
- sets query-row `OUT` to `?`
- materializes unary leaves as public `Col_N`
- renders fused negated unary expressions such as `NOT_SHL_7(IN)`
- renders compositions over public columns such as `XOR(Col_2,Col_3)`
- deduplicates repeated equivalent subexpressions via `canonicalize`

Old replay behavior to change:

```text
The old replay appends one composition node per step.
The new reasoner needs composition waves.
```

New materialization-wave rule:

- `Step_1` materializes all required unary leaves.
- `Step_2+` repeatedly materializes every formula composition node whose sources are visible at the start of that wave.
- multiple independent composition nodes may materialize in the same step.
- columns created inside a step are not sources until the next step.

Known trace examples from old tests:

```text
Formula: OR(SHR_4(IN), XOR(ROTL_3(IN), NOT(SHL_7(IN))))

Step_1:
  Col_1 = SHR_4(IN)
  Col_2 = ROTL_3(IN)
  Col_3 = NOT_SHL_7(IN)

Step_2:
  Col_4 = XOR(Col_2,Col_3)

Step_3:
  Col_5 = OR(Col_1,Col_4)
```

```text
Formula: XOR(SHL1(IN), NOT(SHL7(IN)))

Step_1:
  Col_1 = SHL_1(IN)
  Col_2 = NOT_SHL_7(IN)

Step_2:
  Col_3 = XOR(Col_1,Col_2)
```

```text
Formula: XOR(SHL1(IN), SHL1(IN))

Public root: XOR(Col_1,Col_1)
Final query value: 00000000
```

## Step_1 Pattern Evidence Decisions To Reuse

Step_1 public unary evidence comes from:

- `observation/slice_patterns.py`
- `observation/unary_grouping.py`
- tests in `tests/test_observation.py`

Reusable detector families:

- `same_slice_equality`
- `inverted_slice_equality`
- `shifted_slice_equality`
- `inverted_shifted_slice_equality`
- `constant_region`

Family meanings:

- `same_slice_equality`: same-position `OUT` slice equals the same-position `IN` slice.
- `inverted_slice_equality`: same-position `OUT` slice equals the bitwise inverse of the same-position `IN` slice.
- `shifted_slice_equality`: `OUT` slice equals a shifted or wrapped `IN` slice.
- `inverted_shifted_slice_equality`: `OUT` slice equals the bitwise inverse of a shifted or wrapped `IN` slice.
- `constant_region`: `OUT` slice is consistently all `0`s or all `1`s.

`inverted_slice_equality` is a new public evidence family for the new reasoner. It makes `NOT(IN)` first-class instead of treating it as an offset-zero case of `inverted_shifted_slice_equality`.

Important boundary:

- Step_1 detectors compare visible `IN` and observed support `OUT`.
- They do not need private formula node ids.
- They do not use query-row answers.
- They should emit public pattern evidence, not materialization decisions.

Unary grouping decisions:

- old grouping uses `UnaryClusterKey(source_column_ids, support_output_ref (old target_column_id), movement_family, offset_bucket, polarity)`
- evidence is grouped by movement, polarity, and offset
- rightward wraparound evidence normalizes through `normalize_rotr("ROTR", offset)` into public `ROTL_(8-offset)`

Old tested behavior to reuse:

- direct same-position inversion supports `NOT(IN)` through `inverted_slice_equality`
- left-by-1 raw evidence supports `SHL_1(IN)`
- wraparound complementary evidence supports `ROTL_1(IN)`
- negated rotate requires wraparound evidence
- a single inverted left-by-1 pattern supports `NOT_SHL_1(IN)`, not `NOT_ROTL_1(IN)`
- constant left edge can support `SHR_3(IN)`
- constant right edge can support `NOT_SHL_3(IN)`
- interior constant region remains evidence but emits no materializable unary operation

Unary coverage by family:

- `NOT(IN)` uses `inverted_slice_equality` over the relevant same-position slices, ideally `b7..b0`.
- `SHL_k(IN)` uses `shifted_slice_equality` plus right-edge `constant_region = 0`.
- `SHR_k(IN)` uses `shifted_slice_equality` plus left-edge `constant_region = 0`.
- `ROTL_k(IN)` uses shifted and wraparound `shifted_slice_equality`.
- `NOT_SHL_k(IN)` uses `inverted_shifted_slice_equality` plus right-edge `constant_region = 1`.
- `NOT_SHR_k(IN)` uses `inverted_shifted_slice_equality` plus left-edge `constant_region = 1`.
- `NOT_ROTL_k(IN)` uses shifted and wraparound `inverted_shifted_slice_equality`.

Constants decision:

`constant_region` is reusable as evidence. Standalone `ZERO` and `ONES` are not v1 public materialized formula leaves.

The important reusable role for `constant_region` is Step_1 shift-vs-rotate disambiguation:

- shifts have a fill edge supported by `constant_region`
- rotates require wraparound slice evidence instead of fill-edge constant evidence
- `SHL_k(IN)` and `SHR_k(IN)` use `constant_region = 0` on the filled edge
- `NOT_SHL_k(IN)` and `NOT_SHR_k(IN)` use `constant_region = 1` on the filled edge
- `ROTL_k(IN)` and `NOT_ROTL_k(IN)` should be supported by wraparound `shifted_slice_equality` or `inverted_shifted_slice_equality`

Coincidental constants can happen when the would-be wrapped source slice is all `0`s or all `1`s on the support rows. In that case, keep the evidence structured and honest: mark coverage as partial or diagnostic rather than treating `constant_region` as a conclusive shift proof.

## Step_2+ Pattern Evidence Decisions To Reuse

Step_2+ public composition evidence comes from:

- `observation/detectors.py`
- `observation/claim_builder.py`
- tests in `tests/test_observation.py`

Reusable detector families:

- `conditional_follow_pattern`
- `conditional_invert_pattern`
- `conditional_force_zero_pattern`
- `conditional_force_one_pattern`
- `selector_split_pattern`
- `consensus_pattern`

These behavioral families are the primary Step_2+ evidence families. Use them by default because they are compact and natural for public reasoning.

Optional fallback families for the new reasoner:

- `truth_table_signature_pattern`
- `xor_difference_pattern`
- `one_support_intersection_pattern`
- `zero_support_intersection_pattern`

Fallback families should be used only when the behavioral families do not adequately support the current on-formula frontier operation in the current materialization wave. They are evidence repair tools, not default output. They can be noisy and expensive in tokens, especially `truth_table_signature_pattern`.

Old detector meanings:

- conditional follow: under a condition bit value, the expected result follows a reference column
- conditional invert: under a condition bit value, the expected result inverts a reference column
- conditional force zero: under a condition bit value, the expected result is forced to `0`
- conditional force one: under a condition bit value, the expected result is forced to `1`
- selector split: selector chooses between true-source and false-source columns
- consensus: the expected result follows the value agreed by at least two of three columns

Fallback detector meanings:

- truth-table signature: compactly states that the observed support bits match the truth table for the hypothesis operator
- XOR difference: for `XOR`, states that the differing bits between one source and support-row `OUT` are explained by the other source
- one-support intersection: for `AND`, states that output `1` bits are exactly where both sources are `1`
- zero-support intersection: for `OR`, states that output `0` bits are exactly where both sources are `0`

`truth_table_signature_pattern` should be summarized. Do not emit a long per-bit table unless no shorter evidence can make the current operation hypothesis publicly explainable.

Old detector thresholds:

```text
MIN_APPLICABLE_BITS = 12
MIN_APPLICABLE_ROWS = 3
MIN_EXACT_ROWS = 1
MAX_EXCLUDED_ROWS = 1
```

New reasoner decision:

These thresholds can be reused initially for evidence summarization, but they are not materialization gates. The private formula prior scopes which on-formula frontier operation is being reconstructed. Pattern evidence should honestly report whether the visible support is direct, partial, or diagnostic.

Step_2+ detectors are observation evidence only. They feed `PatternEvidence` and `OperationHypothesis`; they do not validate a candidate column.

The new reasoner should run Step_2+ detectors in current-frontier scoped mode. Before the step starts, the private formula prior has already scoped the on-formula frontier operation:

```text
candidate_id = candidate_1
result_column_id = Col_3
expression = XOR(Col_1,Col_2)
operator = XOR
required_source_columns = [Col_1, Col_2]
visible_columns_before = [IN, OUT, Col_1, Col_2]
```

Use that private scope to restrict detector work to the current operation hypothesis and hypothesis source columns. Do not reuse the old detector loop as broad formula search over every visible column combination. The detector stage should ask:

```text
Which row/bit/slice facts support this current operation hypothesis from these visible sources?
```

It should not ask:

```text
Which arbitrary source combination best explains OUT?
```

Scoped detector shapes to reuse:

```text
XOR(Col_a,Col_b):
  follow when condition=0 plus invert when condition=1

AND(Col_a,Col_b):
  force_zero when condition=0 plus follow when condition=1

OR(Col_a,Col_b):
  follow when condition=0 plus force_one when condition=1

CHOICE(Col_selector,Col_true,Col_false):
  selector_split with the hypothesis selector/true/false roles

MAJ(Col_a,Col_b,Col_c):
  consensus over the hypothesis source columns
```

For symmetric binary operators, the implementation may inspect both orientations for evidence quality:

```text
XOR(Col_a,Col_b):
  condition=Col_b, reference=Col_a
  condition=Col_a, reference=Col_b
```

Even when both orientations are inspected, the emitted `OperationHypothesis` must stay tied to the hypothesis expression and hypothesis source columns. Detector orientation is evidence metadata, not a license to rewrite the public materialization.

Detector evidence example for current `XOR(Col_1,Col_2)` hypothesis:

```text
PatternEvidence:
  family = conditional_follow_pattern
  operator_supported = XOR
  relation = conditional_follow
  row_id = Row_0
  bit_slice = b7..b5
  source_values = {Col_1: 101, Col_2: 000}
  expected_result_value = 101
  matches = true

PatternEvidence:
  family = conditional_invert_pattern
  operator_supported = XOR
  relation = conditional_invert
  row_id = Row_1
  bit_slice = b4..b2
  source_values = {Col_1: 010, Col_2: 111}
  expected_result_value = 101
  matches = true
```

This is not candidate validation. It is structured evidence that the current operation hypothesis has public behavioral support.

Old mapping decisions to reuse:

- follow plus invert maps to `XOR`
- force zero plus follow maps to `AND`
- follow plus force one maps to `OR`
- selector split maps to `CHOICE`
- consensus maps to `MAJ`

Old orientation decisions to reuse carefully:

- follow with condition `0` plus invert with condition `1` maps to `XOR(reference,condition)`
- force zero with condition `0` plus follow with condition `1` maps to `AND(reference,condition)`
- follow with condition `0` plus force one with condition `1` maps to `OR(reference,condition)`
- `selector_split_pattern` maps to `CHOICE(selector,true_source,false_source)`
- `consensus_pattern` maps to `MAJ(Col_1,Col_2,Col_3)`

Boundary for dual orientations:

Old code sometimes produced a hypothesis without a direct seed for boolean-dual orientations and relied on a later private mechanism to keep required formula expressions visible. The new reasoner should not fake public evidence. It can materialize the current on-formula frontier operation, but the evidence payload must disclose whether the detector support was direct, partial, or only diagnostic.

## Computed-Column Validation Decisions To Reuse

`candidates/evaluator.py` already implements a useful role-blind computation layer.

Validation has a separate responsibility from Step_2+ detectors. It mechanically evaluates hypothesis expressions, records local structure in computed candidates, emits comparison evidence, and can emit candidate-frontier composition evidence. It should not consume a detector pass/fail result as proof of correctness.

Do not encode this rule:

```text
candidate is valid because conditional_follow_pattern passed
```

Encode this split instead:

```text
PatternEvidence:
  detector row/bit/slice facts support the current operation hypothesis

ComputedColumn:
  hypothesis expression is evaluated over every support row and query row

ColumnValidation:
  computation correctness is recorded for every row and bit
  local structural evidence is recorded for stable intermediate-column patterns
  comparison evidence is recorded against OUT, visible columns, or same-step candidates
  composition evidence records anonymous operator results over candidate ids when useful
  root OUT agreement is required only for the root column
```

Concrete validation example for current `XOR(Col_1,Col_2)` hypothesis:

```text
RowComparison:
  row_id = Row_0
  source_values = {Col_1: 10101100, Col_2: 00110011}
  computed_value = 10011111
  observed_out = 10011111
  xor_diff = 00000000
  matching_bits = [7,6,5,4,3,2,1,0]
  differing_bits = []
```

Detector strength and validation strength must be reported independently. A candidate can match every support `OUT` bit while detector coverage is only partial because the examples do not exercise every branch. A detector can also find a behavioral slice while validation still records differing bits elsewhere. Preserve both facts in the DTO instead of collapsing one into the other.

For deeply nested formulas, non-root intermediate candidates usually do not match `OUT`. That is expected. Their validation should not be judged by whether `candidate_N XOR OUT` is all zero. Instead, preserve four kinds of evidence:

```text
ComputationValidation:
  candidate_N was computed exactly from legal visible source columns

LocalStructuralEvidence:
  candidate_N has stable row/bit/slice structure, such as constant regions or sparse support

ColumnComparison:
  candidate_N has diagnostic relationships to OUT, prior visible columns, or same-step candidates

CompositionEvidence:
  candidate_N participates in an anonymous operator composition with other candidate ids or visible columns, and the composed row/bit/slice values are compared against support-row OUT
```

Candidate-local structural evidence is the new structured replacement for the useful idea behind `candidates/local_evidence.py`. The old module stored prose `pattern_text` and `relation_text`; the new reasoner should store row/bit/slice data only.

Useful v1 local structural families:

- `constant_region`: a bit or slice is consistently all `0`s or all `1`s across support rows
- `stable_slice_value`: a slice takes the same value or a small repeated value set across support rows
- `sparse_region`: most bits in the slice are `0` across support rows
- `dense_region`: most bits in the slice are `1` across support rows
- `one_support_region`: `1` bits are concentrated in specific rows/slices
- `zero_support_region`: `0` bits are concentrated in specific rows/slices
- `stable_matching_slice_to_out`: a slice matches `OUT` consistently even when the full column does not
- `stable_differing_slice_to_out`: a slice differs from `OUT` consistently and can support residual reasoning

Example local evidence for an intermediate column:

```text
candidate_1 values:
  Row_0 = 00100000
  Row_1 = 00000000
  Row_2 = 00100000
  Row_3 = 00000000

LocalStructuralEvidence:
  family = constant_region
  subject_ref = candidate_1
  bit_slice = b7..b6
  observed_values_by_row = {Row_0: 00, Row_1: 00, Row_2: 00, Row_3: 00}
  expected_value = 00
  support_level = direct
```

Constants remain evidence only. A constant slice in an intermediate candidate does not create a standalone `ZERO`, `ONES`, or `CONST_*` materialized formula leaf.

Candidate-frontier composition evidence is the structured replacement for the useful part of old complementarity/residual summaries. The private solver may use the known formula as a prior to choose the operator and candidate set, but the public DTO only records anonymous candidate ids, rows, bits, slices, composed values, and `OUT` comparisons.

Allowed public evidence:

```text
CompositionEvidence:
  scope = candidate_frontier
  operator = AND
  source_refs = [candidate_1, candidate_2]
  comparison_ref = OUT
```

Forbidden public evidence:

```text
future_result_column_id = Col_4
future_step_id = Step_3
private_parent_formula_node_id = private_node_17
```

Composition evidence is not formula search. Do not try every operator over every candidate pair and choose the best-looking result. The operator and candidate set are scoped privately by the known formula; the emitted DTO records only the resulting public row/bit/slice facts.

Same-step candidate composition evidence does not change source legality. Current-step candidates can be composed for diagnostic validation after their values are computed, but they are not visible public sources for each other's materialization inside the same wave.

Example composition evidence for current-step candidates:

```text
CompositionEvidence:
  scope = candidate_frontier
  operator = AND
  source_refs = [candidate_1, candidate_2]
  comparison_ref = OUT

Row_1:
  candidate_1 = 10111001
  candidate_2 = 00111100
  composed_value = 00111000
  OUT = 00111011
  composed_xor_diff = 00000011
  matching_bits = [7,6,5,4,3,2]
  differing_bits = [1,0]

CompositionSliceSummary:
  bit_slice = b5..b3
  source_slice_values_by_row = {
    Row_1: {candidate_1: 101, candidate_2: 000},
    Row_4: {candidate_1: 011, candidate_2: 000},
    Row_7: {candidate_1: 110, candidate_2: 000},
    Row_8: {candidate_1: 100, candidate_2: 000},
  }
  composed_slice_values_by_row = {Row_1: 000, Row_4: 000, Row_7: 000, Row_8: 000}
  out_slice_values_by_row = {Row_1: 000, Row_4: 000, Row_7: 000, Row_8: 000}
  xor_diff_slices_by_row = {Row_1: 000, Row_4: 000, Row_7: 000, Row_8: 000}
  relation = composed_constant_zero_matches_out
  support_level = direct
```

`b5..b3` includes `b5`, `b4`, and `b3`; it is a three-bit slice.

`OUT`, `Diff_Col_N_X_OUT`, and anonymous composed values are not legal formula sources, cannot be used for query-row `OUT` comparison, and cannot become public materialized columns in v1 unless a later normal materialization assigns a public column through the standard step flow.

Reusable behavior:

- evaluate a hypothesis flat expression from visible columns
- compute values for every support row
- compute the query-row value
- compare support rows against visible `OUT` as root-required evidence only for the root column and as diagnostic evidence for non-root columns
- record local structural evidence for stable intermediate-column patterns
- optionally record support-row comparisons to prior visible columns and same-step candidates
- optionally record candidate-frontier `CompositionEvidence` over privately scoped operators and candidate ids
- preserve computed query value without scoring it against `OUT`
- keep `OUT` as `?` for the query row

Important old test invariant:

```text
computed_query_value is computed from query-row source columns.
The query row is not counted as matched or excluded against OUT.
```

Reusable validation fields:

- `matched_rows`
- `excluded_rows`
- matched row examples
- differing row examples
- `near_rows_hamming_le_1`
- `near_rows_hamming_le_2`
- `total_matching_bits`
- `total_comparable_bits`
- `best_contiguous_equal_bit_block`
- `summed_contiguous_equal_bit_blocks`
- `stable_matching_slices`
- `candidate_xor_diff_rows`
- `residual_summary`
- `redundancy_summary`
- `complementarity_summary`
- `materialization_value_summary`

Reusable `stable_matching_slices` fields:

- `start_index`
- `width`
- `end_index_exclusive`
- `bit_labels`
- `supported_rows`
- `excluded_rows`

New validation semantics:

- every materialized column must be correctly computed from legal visible sources
- every support row, bit, and slice should be represented in validation output
- comparison to `OUT` is explanatory for non-root intermediates
- non-root intermediates may differ from `OUT`
- candidate-frontier composition evidence uses candidate ids before public `Col_N` ids exist
- composition evidence never names future result columns, future steps, or private formula nodes
- the root column must match all support `OUT` rows
- the final answer must come from the root column computed query value

`candidates/local_evidence.py` is reusable as an idea for candidate-local pattern/relation evidence. Do not reuse old public ids like `CP*` or `CR*`.

## Final Answer Decisions To Reuse

`grounding/final_answer.py` already encodes the most important final-answer invariant:

```text
The public final answer comes from a materialized public column.
```

Reusable binding fields:

- `step_id`
- `column_id`
- `expression`
- `query_row_index`
- `computed_query_value`
- full row values for the materialized column

Reusable final path fields:

- `source = "materialized_public_column"`
- `step_id`
- `column_id`
- `expression`
- `query_row_index`
- `final_answer`

Old behavior to tighten:

Old `_select_final_binding` preferred a materialized candidate that matched all support rows but could keep a first binding otherwise. The new reasoner should require the root column to match every support `OUT` row because the formula is already known-correct.

`grounding/builder.py` has a useful invariant in `require_public_final_answer_path`: grounding fails if the public final answer path is missing required fields.

New reasoner decision:

No hidden internal value, gold answer, or hidden answer path may choose the final answer. The final answer is the computed query-row value of the materialized public root column.

## Rewrite Decisions To Reuse

`rewrite/adapter.py` has useful LLM rewrite guardrails. These are for the later rewrite layer, not for the procedural proof DTO.

Reusable validation principles:

- rewrite output must be non-empty markdown
- rewrite output must not be JSON
- final answer must appear exactly once
- final answer must not be altered
- required public tokens must appear
- step/candidate order must be preserved

New reasoner adjustment:

Keep final-answer immutability and ordered-step constraints for the later rewrite layer. Remove old candidate-decision token requirements because the new DTO has no public decision/search layer. The procedural solver should still emit only structured data.

## Public/Private Boundary Decisions To Reuse

`private_solver/public_input_builder.py` already enforced a useful boundary.

Public payloads must not expose private fields such as:

- `gold_answer`
- `chosen_formula`
- `on_formula`
- `private_node_id`
- `hidden_intermediate_target`

New reasoner decision:

The solver may use the known formula and formula DAG internally, but the proof DTO should expose only the public column plan, public expressions, computed values, pattern evidence, validation evidence, and final answer path.

## Diff Column Decisions To Reuse Carefully

`private_solver/trace_updater.py` can add diagnostic diff columns like:

```text
Diff_Col_N_X_OUT
```

Reusable idea:

- diff rows are useful diagnostics for explaining how a computed column differs from `OUT`
- query-row diff should remain `?` because query-row `OUT` is unknown

Boundary:

- diff columns are not legal expression sources
- diff columns are optional diagnostic evidence, not materialized formula columns

## Seed Planning Decisions To Translate

`seeds/planner.py` canonicalized and deduplicated equivalent seed expressions. That behavior is useful.

Reusable idea:

- canonicalize hypothesis expressions
- dedupe equivalent expressions
- keep deterministic public column numbering

Old behavior not to present publicly:

- private inclusion of formula expressions as a public explanation
- hidden answer-path language
- search-priority language

New reasoner translation:

Because the formula is supplied, the private on-formula expression set is known internally. Public evidence should describe the visible support for each current operation hypothesis without implying candidate search.

## Implementation Reuse Checklist

Use these old pieces directly or by thin adaptation first:

- `core/bit_ops.py` for exact 8-bit operations
- `core/expressions.py` for parsing and public canonicalization
- `core/step_rules.py` for public source validation
- `core/bit_labels.py` for bit and slice labels
- `core/formula.py` for formula parsing/canonicalization
- `core/dag.py` for internal DAG construction
- `core/evaluator.py` for support-row and query-row expression evaluation
- `private_solver/formula_replay.py` as the starting point for a new wave-based column-plan builder
- `observation/slice_patterns.py` and `observation/unary_grouping.py` for Step_1 evidence
- `observation/detectors.py` and `observation/claim_builder.py` for Step_2+ evidence
- `candidates/evaluator.py` for computed-column validation mechanics
- `candidates/evaluator.py` residual/redundancy/complementarity measurements as raw material for structured `CompositionEvidence`, not as prose summaries
- `grounding/final_answer.py` for final public answer path invariants
- `rewrite/adapter.py` for later LLM rewrite final-answer immutability and output validation ideas

## Required Adaptations For The New Reasoner

The old code is close but not philosophically identical. Required adaptations:

- replace one-composition-per-step replay with composition waves
- expose canonical public expressions only
- keep formula DAG ids private
- remove public search and deduction framing
- treat non-root comparison to `OUT` as explanatory evidence
- add candidate-frontier composition evidence for useful same-wave candidate combinations without exposing future columns
- require root column support-row agreement with `OUT`
- report detector evidence honestly even when direct detector support is partial
- keep constants as evidence only, not v1 materialized leaves
- normalize `ROTR` into public `ROTL`
- ensure final answer comes from materialized public root column
- define a new compact DTO instead of copying old schemas

## Proposed New DTO Shape

This is a translation of old reusable fields into new vocabulary.

```python
@dataclass(frozen=True)
class BitProofDTO:
    problem_id: str
    support_rows: list[BitProofRow]
    query_row: BitProofRow
    column_plan: list[PlannedColumn]
    steps: list[BitProofStep]
    root_column_id: str
    final_answer_path: FinalAnswerPath
    final_answer: str


@dataclass(frozen=True)
class BitProofStep:
    step_id: str
    visible_columns_before: list[str]
    candidate_frontier_validation: StepCandidateFrontierValidation | None
    materializations: list[Materialization]
    visible_columns_after: list[str]


@dataclass(frozen=True)
class Materialization:
    step_id: str
    candidate_id: str
    column_id: str
    expression: str
    operator: str
    source_column_ids: list[str]
    hypothesis: OperationHypothesis
    computed_column: ComputedColumn
    validation: ColumnValidation
    visible_trace_delta: VisibleTraceDelta


@dataclass(frozen=True)
class OperationHypothesis:
    step_id: str
    candidate_id: str
    result_column_id: str
    expression: str
    operator: str
    source_column_ids: list[str]
    support_output_ref: Literal["OUT"]
    pattern_bundles: list[PatternEvidenceBundle]
    pattern_evidence: list[PatternEvidence]
    source_visibility: SourceVisibility
    coverage: EvidenceCoverage


@dataclass(frozen=True)
class SourceVisibility:
    visible_columns_before: list[str]
    required_source_columns: list[str]
    all_sources_visible: bool
    illegal_sources: list[str]


@dataclass(frozen=True)
class EvidenceCoverage:
    support_row_count: int
    comparable_row_count: int
    supported_bit_count: int
    comparable_bit_count: int
    supported_slices: list[BitSlice]
    uncovered_slices: list[BitSlice]
    rows_with_direct_support: list[str]
    rows_with_partial_support: list[str]
    rows_with_diagnostic_support: list[str]


@dataclass(frozen=True)
class PatternEvidenceBundle:
    bundle_id: str
    step_id: str
    subject_ref: str
    operator_supported: str
    expression: str
    evidence_ids: list[str]
    required_families: list[PatternFamily]
    present_families: list[PatternFamily]
    missing_families: list[PatternFamily]
    branch_coverage: list[PatternBranchCoverage]
    coverage: PatternCoverage
    support_level: Literal["direct", "partial", "diagnostic", "fallback"]


@dataclass(frozen=True)
class PatternEvidence:
    evidence_id: str
    step_id: str
    subject_ref: str
    family: PatternFamily
    operator_supported: str
    expression: str
    source_column_ids: list[str]
    support_output_ref: Literal["OUT"]
    role_binding: PatternRoleBinding
    coverage: PatternCoverage
    branch_coverage: list[PatternBranchCoverage]
    row_evidence: list[PatternRowEvidence]
    bit_summary: list[PatternBitSummary]
    slice_summary: list[PatternSliceSummary]
    unary_mapping: list[UnaryBitMapping]
    fallback_signature: TruthTableSignatureEvidence | None


@dataclass(frozen=True)
class PatternRoleBinding:
    operator: str
    family: PatternFamily
    source_roles: list[PatternSourceRole]
    orientation: Literal["hypothesis", "symmetric"]
    condition_value: int | None
    force_value: int | None


@dataclass(frozen=True)
class PatternSourceRole:
    source_ref: str
    role: Literal[
        "unary_source",
        "condition",
        "reference",
        "selector",
        "true_source",
        "false_source",
        "majority_source",
        "left_operand",
        "right_operand",
    ]


@dataclass(frozen=True)
class PatternCoverage:
    support_row_count: int
    comparable_bit_count: int
    applicable_bit_count: int
    supported_bit_count: int
    mismatched_bit_count: int
    non_applicable_bit_count: int
    supported_rows: list[str]
    partial_rows: list[str]
    excluded_rows: list[str]
    supported_slices: list[BitSlice]
    uncovered_slices: list[BitSlice]
    support_level: Literal["direct", "partial", "diagnostic", "fallback"]
    limitation_codes: list[PatternLimitationCode]


PatternLimitationCode = Literal[
    "missing_condition_zero_branch",
    "missing_condition_one_branch",
    "weak_branch_coverage",
    "slice_only_support",
    "row_mismatch_present",
    "bit_mismatch_present",
    "coincidental_constant_possible",
    "fallback_family_used",
]


@dataclass(frozen=True)
class PatternBranchCoverage:
    branch_id: str
    branch_kind: Literal[
        "condition_zero",
        "condition_one",
        "selector_zero",
        "selector_one",
        "majority_zero",
        "majority_one",
        "unary_shift_body",
        "unary_fill_edge",
        "unary_wraparound",
    ]
    relation: EvidenceRelation
    applicable_rows: list[str]
    supported_rows: list[str]
    excluded_rows: list[str]
    applicable_bit_count: int
    supported_bit_count: int
    mismatched_bit_count: int
    supported_slices: list[BitSlice]
    uncovered_slices: list[BitSlice]


@dataclass(frozen=True)
class PatternRowEvidence:
    row_id: str
    source_values: dict[str, str]
    observed_out_value: str
    expected_result_value: str
    applicable_bits: list[int]
    matching_bits: list[int]
    differing_bits: list[int]
    non_applicable_bits: list[int]
    slice_evidence: list[PatternRowSliceEvidence]
    bit_evidence: list[PatternBitEvidence]


@dataclass(frozen=True)
class PatternRowSliceEvidence:
    row_id: str
    bit_slice: BitSlice
    source_slice_values: dict[str, str]
    observed_out_slice: str
    expected_result_slice: str
    relation: EvidenceRelation
    applicable_bits: list[int]
    matching_bits: list[int]
    differing_bits: list[int]
    non_applicable_bits: list[int]
    matches: bool


@dataclass(frozen=True)
class PatternBitEvidence:
    bit: int
    relation: EvidenceRelation
    source_bits: dict[str, int]
    observed_out_bit: int
    expected_result_bit: int
    applicable: bool
    matches: bool | None


@dataclass(frozen=True)
class PatternBitSummary:
    bit: int
    applicable_rows: list[str]
    supported_rows: list[str]
    mismatched_rows: list[str]
    non_applicable_rows: list[str]
    source_bits_by_row: dict[str, dict[str, int]]
    observed_out_bits_by_row: dict[str, int]
    expected_result_bits_by_row: dict[str, int]
    relation_counts: dict[EvidenceRelation, int]
    support_level: Literal["direct", "partial", "diagnostic", "fallback"]


@dataclass(frozen=True)
class PatternSliceSummary:
    bit_slice: BitSlice
    relation: EvidenceRelation
    applicable_rows: list[str]
    supported_rows: list[str]
    mismatched_rows: list[str]
    observed_out_slices_by_row: dict[str, str]
    expected_result_slices_by_row: dict[str, str]
    source_slices_by_row: dict[str, dict[str, str]]
    exact_match_rows: list[str]
    partial_match_rows: list[str]
    excluded_rows: list[str]
    support_level: Literal["direct", "partial", "diagnostic", "fallback"]


@dataclass(frozen=True)
class UnaryBitMapping:
    result_bit: int
    source_bit: int | None
    mapping_kind: Literal[
        "same_position",
        "shifted",
        "inverted_same_position",
        "inverted_shifted",
        "fill_zero",
        "fill_one",
        "wraparound",
        "inverted_wraparound",
    ]
    expected_transform: Literal["copy", "invert", "constant_zero", "constant_one"]


@dataclass(frozen=True)
class TruthTableSignatureEvidence:
    operator: str
    arity: int
    observed_signature_counts: dict[str, TruthTableSignatureCount]
    missing_signatures: list[str]
    mismatched_signatures: list[str]


@dataclass(frozen=True)
class TruthTableSignatureCount:
    input_signature: str
    expected_result_bit: int
    applicable_bit_count: int
    supported_bit_count: int
    mismatched_bit_count: int
    support_rows: list[str]
    support_bits: list[int]


@dataclass(frozen=True)
class BitSlice:
    start_bit: int
    end_bit: int
    label: str


@dataclass(frozen=True)
class ComputedColumn:
    expression: str
    operator: str
    source_column_ids: list[str]
    row_values: list[ComputedRowValue]
    computed_query_value: str


@dataclass(frozen=True)
class ComputedRowValue:
    row_id: str
    is_query_row: bool
    source_values: dict[str, str]
    computed_value: str
    bit_calculations: list[BitCalculation]


@dataclass(frozen=True)
class BitCalculation:
    bit: int
    source_bits: dict[str, int]
    computed_bit: int


@dataclass(frozen=True)
class ColumnValidation:
    candidate_id: str
    column_id: str | None
    expression: str
    is_root_column: bool
    computation: ComputationValidation
    local_structural_evidence: list[LocalStructuralEvidence]
    comparisons: list[ColumnComparison]
    composition_evidence_refs: list[str]
    root_outcome: RootOutcome | None


@dataclass(frozen=True)
class ComputationValidation:
    source_visibility: SourceVisibility
    computed_rows: list[ComputedRowValue]
    all_support_rows_computed: bool
    query_row_computed: bool


LocalEvidenceFamily = Literal[
    "constant_region",
    "stable_slice_value",
    "sparse_region",
    "dense_region",
    "one_support_region",
    "zero_support_region",
    "stable_matching_slice_to_out",
    "stable_differing_slice_to_out",
]


@dataclass(frozen=True)
class LocalStructuralEvidence:
    evidence_id: str
    family: LocalEvidenceFamily
    subject_ref: str
    bit_slice: BitSlice
    support_rows: list[str]
    excluded_rows: list[str]
    observed_values_by_row: dict[str, str]
    expected_value: str | None
    support_level: Literal["direct", "partial", "diagnostic"]
    row_slices: list[LocalRowSliceEvidence]


@dataclass(frozen=True)
class LocalRowSliceEvidence:
    row_id: str
    bit_slice: BitSlice
    observed_value: str
    matches_family: bool


ComparisonRightKind = Literal[
    "OUT",
    "visible_column",
    "candidate_frontier",
]


ComparisonRole = Literal[
    "root_required",
    "diagnostic_only",
    "frontier_diagnostic",
]


@dataclass(frozen=True)
class ColumnComparison:
    comparison_id: str
    left_ref: str
    right_kind: ComparisonRightKind
    right_ref: str | None
    role: ComparisonRole
    row_comparisons: list[ComparisonRow]
    bit_summary: list[BitValidationSummary]
    slice_summary: list[SliceValidationSummary]


@dataclass(frozen=True)
class ComparisonRow:
    row_id: str
    left_value: str
    right_value: str | None
    xor_diff: str | None
    matching_bits: list[int]
    differing_bits: list[int]
    availability: Literal[
        "available",
        "unavailable_query_out_unknown",
    ]


@dataclass(frozen=True)
class StepCandidateFrontierValidation:
    step_id: str
    candidate_ids: list[str]
    visible_columns_before: list[str]
    composition_evidence: list[CompositionEvidence]


CompositionScope = Literal[
    "candidate_frontier",
    "candidate_with_visible_column",
]


CompositionSourceKind = Literal[
    "candidate",
    "visible_column",
]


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
    evidence_id: str
    scope: CompositionScope
    operator: Literal["XOR", "AND", "OR", "CHOICE", "MAJ"]
    source_refs: list[CompositionSourceRef]
    comparison_ref: Literal["OUT"]
    row_evidence: list[CompositionRowEvidence]
    bit_summary: list[CompositionBitSummary]
    slice_summary: list[CompositionSliceSummary]
    stable_slices: list[CompositionStableSlice]
    support_level: Literal["direct", "partial", "diagnostic"]


@dataclass(frozen=True)
class CompositionSourceRef:
    ref_id: str
    ref_kind: CompositionSourceKind
    role: CompositionSourceRoleName


@dataclass(frozen=True)
class CompositionRowEvidence:
    row_id: str
    source_values: dict[str, str]
    composed_value: str
    out_value: str
    composed_xor_diff: str
    matching_bits: list[int]
    differing_bits: list[int]
    bit_effects: list[CompositionBitEffect]
    slice_effects: list[CompositionSliceEffect]


@dataclass(frozen=True)
class CompositionBitEffect:
    bit: int
    source_bits: dict[str, int]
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
    source_bits_by_row: dict[str, dict[str, int]]
    composed_bits_by_row: dict[str, int]
    out_bits_by_row: dict[str, int]
    xor_diff_bits_by_row: dict[str, int]
    matching_rows: list[str]
    differing_rows: list[str]
    effect_counts: dict[CompositionEffectKind, int]
    support_level: Literal["direct", "partial", "diagnostic"]


@dataclass(frozen=True)
class CompositionSliceSummary:
    bit_slice: BitSlice
    source_slice_values_by_row: dict[str, dict[str, str]]
    composed_slice_values_by_row: dict[str, str]
    out_slice_values_by_row: dict[str, str]
    xor_diff_slices_by_row: dict[str, str]
    fully_matches_out_rows: list[str]
    partially_matches_out_rows: list[str]
    differing_rows: list[str]
    relation: CompositionSliceRelation
    support_level: Literal["direct", "partial", "diagnostic"]


@dataclass(frozen=True)
class CompositionSliceEffect:
    bit_slice: BitSlice
    source_slice_values: dict[str, str]
    composed_slice: str
    out_slice: str
    xor_diff_slice: str
    relation: CompositionSliceRelation


CompositionSliceRelation = Literal[
    "composed_slice_matches_out",
    "composed_slice_partially_matches_out",
    "composed_slice_differs_from_out",
    "composed_constant_zero_matches_out",
    "composed_constant_one_matches_out",
    "composed_stable_value_matches_out",
    "composed_stable_value_differs_from_out",
]


@dataclass(frozen=True)
class CompositionStableSlice:
    bit_slice: BitSlice
    composed_value: str
    out_value: str | None
    support_rows: list[str]
    excluded_rows: list[str]
    relation: CompositionSliceRelation


@dataclass(frozen=True)
class RootOutcome:
    comparison_id: str
    all_support_rows_match: bool
    total_matching_bits: int
    total_comparable_bits: int


@dataclass(frozen=True)
class SliceComparison:
    bit_slice: BitSlice
    left_slice: str
    right_slice: str | None
    xor_diff_slice: str | None
    matches: bool


@dataclass(frozen=True)
class BitValidationSummary:
    bit: int
    left_bits_by_row: dict[str, int]
    right_bits_by_row: dict[str, int | None]
    matching_rows: list[str]
    differing_rows: list[str]


@dataclass(frozen=True)
class SliceValidationSummary:
    bit_slice: BitSlice
    matching_rows: list[str]
    differing_rows: list[str]


@dataclass(frozen=True)
class VisibleTraceDelta:
    added_column_id: str
    added_expression: str
    visible_columns_before: list[str]
    visible_columns_after: list[str]
    values_by_row: dict[str, str]
    computed_query_value: str


@dataclass(frozen=True)
class FinalAnswerPath:
    source: Literal["materialized_public_column"]
    step_id: str
    column_id: str
    expression: str
    query_row_index: int
    final_answer: str
```

`EvidenceRelation` should be enum-like data, not prose:

```python
EvidenceRelation = Literal[
    "same_slice",
    "inverted_slice",
    "shifted_slice",
    "inverted_shifted_slice",
    "constant_zero",
    "constant_one",
    "conditional_follow",
    "conditional_invert",
    "conditional_force_zero",
    "conditional_force_one",
    "selector_true_branch",
    "selector_false_branch",
    "consensus",
    "truth_table_signature",
    "xor_difference",
    "one_support_intersection",
    "zero_support_intersection",
]
```

`PatternEvidence` must enumerate every row/slice/bit fact that supports the hypothesis. It is not enough to say that `conditional_follow_pattern` supports `XOR`; the DTO must show the rows, bit slices, source values, observed support-row `OUT` values, expected result values, relation kind, applicability, coverage, and match flags.

`PatternEvidenceBundle` groups related evidence families for one operation hypothesis and prevents overclaiming. For example, `XOR` support should distinguish follow-branch coverage from invert-branch coverage; missing branch coverage should lower the bundle support level even if one emitted branch is direct.

`OperationHypothesis` groups the data for one exact materialization. It does not discover, rank, or explain candidates in prose. Its job is to prove that this operation is public, directly calculable, and supported by visible evidence.

`ComputedColumn` is the mechanical evaluation of the hypothesis expression over every support row and the query row. It must enumerate per-bit calculations.

`ColumnValidation` records computation correctness, local structural evidence, comparison evidence, composition-evidence references, and root outcome. Direct comparison to support-row `OUT` is root-required only for the root column and diagnostic for non-root columns. The query row has computed candidate values but no public `OUT` comparison.

`StepCandidateFrontierValidation` owns evidence involving multiple not-yet-materialized candidates in the same step. It can record `CompositionEvidence` for anonymous operator results over `candidate_1`, `candidate_2`, and already-visible companions. This evidence must not name future result columns, future steps, private parent formula nodes, or private formula ids.

`Materialization` records the visible trace delta: the new column did not exist before the step, its sources were visible before the step, its values were computed for all rows, and the column is visible after the step.

Naming can still change during implementation. The important decision is the shape: problem -> ordered steps -> candidate frontier validation -> materializations -> pattern evidence -> operation hypothesis -> computed values -> validation -> visible trace delta -> final public answer path.

## Settled Decisions From Exploration

These are no longer open questions for v1:

- public bit labels use `b7` for string index `0` and `b0` for string index `7`
- public `ROTR` is normalized to `ROTL`
- public unary negation uses fused names such as `NOT_SHL_7(IN)`
- public compositions use `Col_N` sources only
- `CHOICE` preserves argument order
- `MAJ`, `XOR`, `AND`, and `OR` canonicalize source order
- constants can be evidence but are not standalone v1 materialized leaves
- diff columns are diagnostics and not expression sources
- candidate-frontier composition evidence uses candidate ids before new `Col_N` ids exist
- composition evidence can be formula-prior-scoped privately but cannot expose future result columns, future steps, private parent formula nodes, or private formula ids
- candidate-local structural evidence captures stable intermediate-column row/bit/slice patterns
- query-row `OUT` stays unknown during validation
- query-row computed values are still calculated for every materialized column
- non-root columns do not need to match `OUT`
- root column must match support `OUT`
- final answer must come from the materialized public root column
- old formula parsing, DAG, bit ops, evaluator, source rules, and bit labels are reusable
- old visible-trace replay must be adapted to waves before reuse
