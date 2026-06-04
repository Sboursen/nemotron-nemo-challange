# Phase 13: Visible-State Pattern Evidence Repair

Goal: repair the meaning, schema, rendering order, and tests for `pattern_evidence` so public evidence is derived from the current visible public state before candidate operations are revealed.

This phase is a corrective phase over the Phase 7/8 evidence model. It supersedes any earlier rule that says pattern evidence targets a hidden candidate/result column or proves a formula-guided candidate equals its own computed value.

## Hotfix Authority

This file is the authoritative hotfix specification for Phase 13 implementation.

For this phase only, this file supersedes all older bit-manipulation planning docs, local contracts, phase files, checklists, examples, rendered artifacts, and existing test expectations wherever they conflict. Older docs remain historical and may be referenced only for non-conflicting vocabulary, fixture ids, existing file names, public/private disclosure principles, and stable public API behavior.

Implementation agents must not pause Phase 13 to rewrite older docs first. If an older document says pattern evidence is formula-guided, targets candidate/result values, embeds expression/operator fields inside visible pattern evidence, permits unobserved intermediates, skips intermediate operation-pattern validation, or exposes aggregate recognizer statistics as public proof evidence, treat that older statement as superseded by this file.

When implementation discovers an ambiguity in this file, update this file first with the smallest clarifying hotfix note, then continue the red-green implementation loop.

## Problem Statement

The current evidence model makes `pattern_evidence` a post-hoc certificate for a formula-guided materialization:

```text
known operation -> compute hidden Col_N -> prove operation output equals Col_N
```

That is not valid public pattern evidence. It is tautological for intermediate columns because `Col_N` is created by applying the operation being "evidenced."

The corrected meaning is:

```text
visible_trace_before -> visible public observations -> introduce operation -> operation-pattern validation target -> materialize -> operation-pattern validation result -> visible_trace_delta
```

For root/final columns, add root-output validation and target formula replay:

```text
visible_trace_before -> visible public observations -> introduce operation -> operation-pattern validation target + root-output validation target OUT -> materialize -> operation-pattern validation result + root-output validation result -> target formula replay -> boxed answer -> visible_trace_delta
```

Intermediate columns do get operation-pattern validation. They do not get root-output equality validation unless they are the root/final column.

## Superseded Rules

These prior rules are wrong for public pattern evidence and must be removed or re-scoped as post-materialization audit/debug data:

- "Generate evidence only for formula-guided planned columns."
- "Ordinary pattern evidence targets the candidate/result value, not support-row `OUT`."
- "Step_1 evidence compares `IN` with the current unary candidate/result value."
- "Step_2+ evidence compares visible operation sources with the current composition candidate/result value."
- "Intermediate columns may be introduced without visible pattern observations."
- "Intermediate validation can be skipped because root validation will prove usefulness later."
- "Candidate-frontier composition evidence can justify a current materialization by comparing to a not-yet-visible parent column."
- "Public pattern observations should expose aggregate recognizer statistics such as branch bit counts, mismatch counts, candidate rankings, or threshold scores."

Formula-guided planning may still select what to materialize privately, but it must not be presented as public evidence.

## Correct Public Proof Order

Every rendered/public step must follow this order:

```text
1. visible_trace_before
2. mandatory visible public pattern observations
3. operation introduction linked to those observations
4. validation target declaration
5. materialization/calculation on support rows and query row
6. validation result
7. target formula replay and boxed answer, root/final step only
8. visible_trace_delta
```

Intermediate steps still have mandatory validation, but it is operation-pattern validation against the linked observations rather than equality to `OUT`:

```text
visible_trace_before -> mandatory observations -> operation introduction -> operation-pattern validation target -> materialization -> operation-pattern validation result -> visible_trace_delta
```

Root/final steps have both operation-pattern validation and root-output equality validation:

```text
visible_trace_before -> mandatory observations -> operation introduction -> operation-pattern validation target + root-output validation target -> materialization -> operation-pattern validation result + root-output validation result -> target formula replay -> boxed answer -> visible_trace_delta
```

## Local Contracts

This phase hotfix supersedes conflicting portions of these local contracts:

- [`contracts_trace_calculation.md`](contracts_trace_calculation.md) for visible trace, materialization waves, source policy, root validation, and final answer path.
- [`contracts_evidence.md`](contracts_evidence.md) for evidence family names, support levels, and validation/composition semantics.
- [`contracts_dto_disclosure.md`](contracts_dto_disclosure.md) for public/private policy, forbidden ids, serialization, and disclosure validation.
- [`contracts_rewrite_export_calibration.md`](contracts_rewrite_export_calibration.md) for rewrite input ordering, deterministic fallback rendering, debug/export layout, and calibration reports.

Use those contracts only where they do not conflict with this file. Phase 13 implementation may update tests and code without editing older contract documents first.

## Required Fixture Sweep

Rerun this sweep after every implementation/refinement pass:

- `0031df9c`
- `00066667`
- `000b53cf`
- `01d894fb`
- `004ef7c7`
- `01e395d0`
- `0ec17d2e`

Phase-appropriate fixture behavior: all seven fixtures still solve exactly, every introduced column has visible-state observations, every introduced column has operation-pattern validation, root steps additionally validate the single root candidate against `OUT`, final steps replay the formula to compute the boxed answer, and no public pattern observation targets a hidden candidate/result column.

## Terminology

### Visible Public State

At the start of each step, the visible public state is:

- support-row `IN` values.
- support-row `OUT` values.
- query-row `target_input`.
- previously materialized public columns from `visible_trace_before`.
- the structured justification cards for previously materialized public columns, including linked observation ids and operation-pattern validation refs.

The query row has no public `OUT`.

### Visible Pattern Observation

A visible pattern observation is evidence computed only from visible public state before a candidate operation is revealed.

It is structured slice/bit data, not prose. It records public source-to-`OUT` or public source-to-visible-target row/slice/bit relationships that match a named pattern family.

It may reference:

- `IN`.
- `OUT` for support rows.
- prior-step visible `Col_N` ids.
- public row ids.
- public bit ids.
- public support-row values.
- public support-row `OUT` slices or bits.
- public target-input source values when no answer value is exposed.

It must not reference:

- the introduced `Col_N`.
- `candidate_N` ids.
- operation names.
- expressions.
- hidden candidate/result values.
- private formula ids or formula provenance.
- future columns.
- same-wave candidates.
- query-row `OUT` or query-row answer values.
- aggregate private recognizer data such as branch applicable bit counts, mismatch counts, coverage ratios, thresholds, candidate rankings, or rejected alternatives.

The private recognizer may compute aggregate coverage and mismatch data to decide whether a pattern is strong enough. The public observation records only the actual matching support-row slices/bits and the family label.

### Operation Introduction

An operation introduction is where the candidate column becomes public after one or more visible observations exist:

```text
The observed family bundle matches the XOR signature, so introduce Col_8 = XOR(Col_6,Col_7).
```

This record may include:

- introduced column id.
- operation.
- expression.
- source refs.
- linked observation ids.
- whether the introduced column is root or intermediate.

The operation introduction is not itself pattern evidence. It is valid only when `linked_observation_ids` is non-empty and every linked observation is derived from visible public state.

### Operation-Pattern Validation

Operation-pattern validation is required for every introduced column.

It validates this claim:

```text
After materializing Col_N, the introduced operation realizes the linked visible pattern observations that justified the introduction.
```

For intermediate columns, this is the public validation. It is scoped to the observed slices/bits and does not claim `Col_N == OUT` globally.

### Root Validation

Root validation is the additional public validation for the single root/final candidate:

```text
Because Col_8 is the root column, Col_8 must equal OUT on every support row.
```

Root validation is separate from operation-pattern validation. Intermediate columns do not get root-output equality validation.

### Target Formula Replay

The final step computes the boxed answer by replaying the public materialized formula on the query row after support-row materialization and validation.

Formula replay must be step-by-step over public `Col_N` values. It must not compare the query row to `OUT`, and it must not use hidden/gold answer data.

## New DTO Concepts

Add or equivalent-refactor the public DTO around these concepts.

```python
@dataclass(frozen=True)
class VisiblePatternObservation:
    dto_kind: Literal["public"]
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
class VisiblePatternSliceEvidence:
    dto_kind: Literal["public"]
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
    dto_kind: Literal["public"]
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
class VisibleResidualTarget:
    dto_kind: Literal["public"]
    residual_id: str
    step_id: str
    derived_from_refs: tuple[str, ...]
    derivation_rule: str
    values_by_row: Mapping[str, str]
    allowed_use: Literal["visible_pattern_target"]


@dataclass(frozen=True)
class VisiblePublicSubgoal:
    dto_kind: Literal["public"]
    subgoal_id: str
    step_id: str
    derived_from_refs: tuple[str, ...]
    target_kind: str
    role_binding: Mapping[str, str]
    values_by_row: Mapping[str, str]
    allowed_use: Literal["visible_pattern_target"]


@dataclass(frozen=True)
class OperationIntroduction:
    dto_kind: Literal["public"]
    introduction_id: str
    step_id: str
    column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    linked_observation_ids: NonEmptyTuple[str, ...]
    signature_match: str | None
    introduction_role: Literal["root", "intermediate"]


@dataclass(frozen=True)
class OperationPatternValidationTarget:
    dto_kind: Literal["public"]
    step_id: str
    column_id: str
    operation_introduction_id: str
    linked_observation_ids: NonEmptyTuple[str, ...]
    required_relationship: Literal["operation_realizes_observations"]


@dataclass(frozen=True)
class OperationPatternValidationResult:
    dto_kind: Literal["public"]
    validation_id: str
    step_id: str
    column_id: str
    validation_target_id: str
    validated_observation_ids: NonEmptyTuple[str, ...]
    observation_results: tuple[OperationPatternObservationValidation, ...]
    validated_slice_refs: tuple[str, ...]
    validated_bit_refs: tuple[str, ...]
    result: Literal["passed", "failed"]


@dataclass(frozen=True)
class OperationPatternObservationValidation:
    dto_kind: Literal["public"]
    observation_id: str
    operation_introduction_id: str
    checked_slice_refs: tuple[str, ...]
    checked_bit_refs: tuple[str, ...]
    failed_slice_refs: tuple[str, ...]
    failed_bit_refs: tuple[str, ...]
    result: Literal["passed", "failed"]


@dataclass(frozen=True)
class RootOutputValidationTarget:
    dto_kind: Literal["public"]
    step_id: str
    root_column_id: str
    visible_target: Literal["OUT"]
    required_relationship: Literal["equals"]


@dataclass(frozen=True)
class RootOutputValidationResult:
    dto_kind: Literal["public"]
    validation_id: str
    step_id: str
    root_column_id: str
    comparison_ref: Literal["OUT"]
    row_results: tuple[RootOutputRowComparison, ...]
    result: Literal["passed", "failed"]


@dataclass(frozen=True)
class RootOutputRowComparison:
    dto_kind: Literal["public"]
    row_id: str
    root_value: str
    out_value: str
    matched: bool
    mismatch_bits: tuple[str, ...]


@dataclass(frozen=True)
class TargetFormulaReplay:
    dto_kind: Literal["public"]
    root_column_id: str
    replay_steps: tuple[QueryRowColumnReplay, ...]
    final_answer: str
    boxed_final_answer: str


@dataclass(frozen=True)
class QueryRowColumnReplay:
    dto_kind: Literal["public"]
    step_id: str
    column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    source_values: Mapping[str, str]
    output_value: str


@dataclass(frozen=True)
class ColumnJustificationCard:
    dto_kind: Literal["public"]
    column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    computed_support_values: Mapping[str, str]
    computed_query_value: str
    linked_observation_ids: NonEmptyTuple[str, ...]
    pattern_families: tuple[str, ...]
    public_evidence_refs: tuple[str, ...]
    operation_introduction_id: str
    operation_pattern_validation_target_id: str
    operation_pattern_validation_result_id: str
    root_output_validation_target_id: str | None
    root_output_validation_result_id: str | None
    selection_rationale: Mapping[str, object]


@dataclass(frozen=True)
class VisibleTraceDelta:
    dto_kind: Literal["public"]
    added_column_id: str
    added_expression: str
    visible_columns_before: tuple[str, ...]
    visible_columns_after: tuple[str, ...]
    values_by_row: Mapping[str, str]
    computed_query_value: str
    column_justification: ColumnJustificationCard
```

The exact field names may change during implementation, but the separation must not be lost. `NonEmptyTuple` may be implemented as a normal tuple with construction/disclosure validation enforcing at least one referenced observation.

Residuals and public subgoals are optional implementation tools, not proof loopholes. If used, they must be derived only from support-row `OUT`, prior visible columns, or other already visible public values; they need public ids, serialization, disclosure validation, and rendering order before they can justify an intermediate operation.

`selection_rationale` must be structured and prose-free: enum labels, observation ids, evidence refs, and visibility/source-policy flags are allowed; free-text explanations, scores, thresholds, private candidate rankings, rejected alternatives, hidden formula provenance, and aggregate recognizer debug statistics are forbidden.

## Public Artifact Layout

Update debug/export step artifacts.

Preferred per-step files:

```text
visible_trace_before.json
visible_pattern_observations.json
operation_introductions.json
operation_pattern_validation_target.json
materializations.json
operation_pattern_validation.json
root_output_validation_target.json # root step only
root_output_validation.json        # root step only
target_formula_replay.json         # root/final step only
visible_trace_delta.json
step_dto.json
```

`pattern_evidence.json` must either be removed or redefined to contain only visible pattern observations. It must not retain candidate-self records.

For backward-compatible local tooling, an explicit `post_materialization_audit.json` may temporarily hold old operation/candidate consistency checks, but it must not feed public rewrite input or be called pattern evidence.

## Source-Visibility Rules

Every visible pattern observation must pass these checks:

- `visible_sources` is a subset of `{IN, OUT} + visible_columns_before`.
- `visible_target` is `OUT` or a prior-step visible public column/subgoal.
- no source or target is the introduced column for the same step.
- no source or target is a same-wave candidate.
- no expression/operator string appears in the observation.
- no private formula provenance appears in the observation.
- no aggregate recognizer counts, scores, thresholds, rankings, or mismatch totals appear in the observation.

Step-specific constraints:

- Step 1 observations may reference only `IN` and support-row `OUT`.
- Step 2+ observations may reference `IN`, support-row `OUT`, and prior-step visible columns.
- Root observations should target `OUT`.
- Intermediate observations must target support-row `OUT`, support-row `OUT` slices/bits, a residual derived only from support-row `OUT` and prior visible columns, or an explicitly introduced visible public subgoal.

If no honest visible observation can justify an intermediate, do not introduce the column. The solver must search stronger patterns, derive a visible residual/subgoal, reorder/split the proof, or reject the candidate.

## Pattern Family Semantics

Preserve the existing family taxonomy, but retarget families to visible state.

### Step 1 Unary Families

Step 1 families compare visible `IN`-derived structure to visible support-row `OUT` structure or another visible target. They do not compare `IN` to hidden `Col_N`.

Families:

- `same_slice_equality`.
- `inverted_slice_equality`.
- `shifted_slice_equality`.
- `inverted_shifted_slice_equality`.
- `constant_region`.

Corrected example:

```text
VisiblePatternObservation:
  source = IN
  target = OUT
  family = shifted_slice_equality
  public_evidence_slices = support-row OUT slices/bits that match shifted IN slices/bits

OperationIntroduction:
  linked_observation_ids = [that shifted-slice observation]
  expression = SHR_1(IN)
```

If a Step 1 candidate has no visible `OUT`-facing support, do not introduce it. The recognizer must find better unary, residual, partition, or bundle evidence; otherwise the proof plan must be restructured or rejected.

### Step 2+ Binary Families

Step 2+ binary families describe visible relationships between visible sources and a visible target.

Public observation records carry the actual matching support-row slices/bits. They do not expose private branch counts, mismatch counts, coverage ratios, candidate rankings, or threshold decisions.

For `XOR(a,b)`:

```text
conditional_follow_pattern:
  condition = b
  condition_value = 0
  reference = a
  target follows reference

conditional_invert_pattern:
  condition = b
  condition_value = 1
  reference = a
  target is NOT reference

follow when b=0 + invert when b=1 => XOR(a,b)
```

For `AND(a,b)`:

```text
conditional_force_zero_pattern:
  condition = b
  condition_value = 0
  target is forced to 0

conditional_follow_pattern:
  condition = b
  condition_value = 1
  target follows reference a

force zero when b=0 + follow when b=1 => AND(a,b)
```

For `OR(a,b)`:

```text
conditional_follow_pattern:
  condition = b
  condition_value = 0
  target follows reference a

conditional_force_one_pattern:
  condition = b
  condition_value = 1
  target is forced to 1

follow when b=0 + force one when b=1 => OR(a,b)
```

For symmetric binary operators, orientation can be selected by evidence quality and public source order, but orientation selection must not rewrite public expression source order.

### Step 2+ Ternary Families

For `CHOICE(selector,true_source,false_source)`:

```text
selector_split_pattern:
  selector = 1 => target follows true_source
  selector = 0 => target follows false_source

selector split => CHOICE(selector,true_source,false_source)
```

For `MAJ(a,b,c)`:

```text
consensus_pattern:
  target = 1 when at least two sources are 1
  target = 0 otherwise

two-or-more consensus => MAJ(a,b,c)
```

### Fallback Families

Fallback families may remain, but they must target visible public values, not hidden candidate results:

- `truth_table_signature_pattern`.
- `xor_difference_pattern`.
- `one_support_intersection_pattern`.
- `zero_support_intersection_pattern`.

Any fallback that requires the hidden candidate result is not a visible pattern observation and must be moved to private/debug or post-materialization audit.

## Fixture-Specific Anchor: `0ec17d2e` Root Step

The corrected Step 4 for `0ec17d2e` is the canonical root example.

Visible before Step 4:

```text
Col_1, Col_2, Col_3, Col_4, Col_5, Col_6, Col_7, OUT
```

Visible observations:

```text
Observation family 1:
  family = conditional_follow_pattern
  condition = Col_7
  condition_value = 0
  reference = Col_6
  target = OUT
  public_evidence_slices = support-row bits where Col_7 is 0 and OUT follows Col_6.

Observation family 2:
  family = conditional_invert_pattern
  condition = Col_7
  condition_value = 1
  reference = Col_6
  target = OUT
  public_evidence_slices = support-row bits where Col_7 is 1 and OUT is NOT Col_6.
```

Example public row evidence:

```text
Row_1:
  Col_6 = 01010001
  Col_7 = 00101111
  OUT   = 01111110

  follow slice bits where Col_7=0: b7, b6, b4
    Col_6 bits = 0, 1, 1
    OUT bits   = 0, 1, 1

  invert slice bits where Col_7=1: b5, b3, b2, b1, b0
    Col_6 bits = 0, 0, 0, 0, 1
    OUT bits   = 1, 1, 1, 1, 0
```

Private recognizer/debug data may record that the follow and invert branches cover 27 and 29 support row-bits with zero mismatches. That aggregate data must not be exposed as public pattern evidence.

Operation introduction:

```text
The follow/invert observation bundle is the XOR signature.
Introduce Col_8 = XOR(Col_6,Col_7).
```

Root validation target:

```text
Col_8 must equal OUT on all support rows.
```

Operation-pattern validation target:

```text
The materialized XOR operation must realize the linked follow/invert observations.
```

Materialization:

```text
Compute Col_8 = XOR(Col_6,Col_7) for support rows and target input.
```

Operation-pattern validation result:

```text
The materialized Col_8 values realize the linked follow/invert observation slices.
```

Root validation result:

```text
All support rows match OUT.
Final answer is \boxed{00111111}.
```

Target formula replay:

```text
Replay public query-row Col_1..Col_8 calculations step by step.
Col_8 on the query row is 00111111.
Final answer is \boxed{00111111}.
```

## Intermediate-Column Policy

Intermediate columns require visible pattern observations and operation-pattern validation.

This requires stronger recognizers. It is not acceptable to introduce an intermediate because the private formula selected it, or because the operation output equals a hidden candidate result.

Allowed intermediate flow:

```text
visible_trace_before
visible pattern observations over support-row OUT, OUT slices/bits, visible residuals, or visible subgoals
operation introduction with non-empty linked_observation_ids
operation-pattern validation target
materialization/calculation
operation-pattern validation result
visible_trace_delta
```

Forbidden intermediate flow:

```text
operation expression first
candidate result second
pattern evidence that candidate equals candidate result
empty linked_observation_ids
root-output equality validation unless the column is the root/final column
```

Every intermediate column must answer this structured question:

```text
Which visible public pattern observations caused this column to be introduced, and how did the materialized operation realize those observations?
```

The answer is carried as structured observation, introduction, validation, and column-justification records. It is not stored as prose.

## Intermediate Pattern Recognition Requirements

The implementation must develop enough visible-state pattern recognition to justify all intermediate columns.

Required recognizer families:

- unary `IN` to support-row `OUT` slice/bit recognizers for Step 1.
- inverted unary `IN` to support-row `OUT` slice/bit recognizers for Step 1.
- constant-region recognizers only when attached to visible target-facing shift/fill evidence.
- partition recognizers where visible source bits split support-row `OUT` behavior.
- residual recognizers where a residual is derived only from support-row `OUT` and prior visible columns.
- bundle recognizers where a set of features jointly explains visible `OUT` structure.
- Step 2+ operator-signature recognizers for `XOR`, `AND`, `OR`, `CHOICE`, and `MAJ` against visible targets.

Allowed visible targets for intermediate recognition:

- support-row `OUT`.
- support-row `OUT` slices or bits.
- visible residuals derived only from support-row `OUT` and prior visible columns.
- explicitly introduced visible public subgoals.

Forbidden targets:

- hidden candidate results.
- the introduced `Col_N`.
- future parent columns.
- private formula nodes.
- same-wave candidates.
- query-row answer values.

## Candidate-Frontier Composition Evidence

Candidate-frontier composition evidence from Phase 8 must be re-scoped.

It must not act as pre-operation pattern evidence if its comparison target is not visible before the step.

Allowed uses:

- private/debug inspection.
- post-materialization audit, clearly separated from pattern observations.
- public context only after every referenced value has become visible and the artifact does not claim discovery evidence.

Forbidden uses:

- comparing current candidates to a future parent `Col_N` before that parent is introduced.
- using a not-yet-visible parent column as `visible_target`.
- presenting anonymous formula-adjacent composition as human-discoverable evidence.

## BDD/TDD Hotfix Loop

Implement Phase 13 as vertical red-green slices. Do not write all tests first and then all implementation.

For each slice:

1. Add one failing behavior test through an existing public test path or exported artifact path.
2. Implement the smallest code change that passes that test.
3. Run the focused test file.
4. Run neighboring tests for the touched behavior.
5. Refactor only while green.
6. Continue to the next slice.

Tests should verify observable behavior through public DTOs, rewrite payloads, rendered fallback text, or exported public/private artifacts. Avoid tests that depend on private helper names unless the private artifact is explicitly the behavior under test.

Use `0ec17d2e` Step 4 as the tracer bullet because it has the clearest visible target, `OUT`, and a known root expression `Col_8 = XOR(Col_6,Col_7)`.

## Vertical Implementation Slices

### Slice 1: Disclosure Guard For Visible Observations

Behavior: public visible observations reject candidate ids, expressions, operators, hidden candidate/result values, query-row `OUT`, private formula provenance, and aggregate recognizer statistics.

Test file: `reasoners/bit_manipulation/tests/test_disclosure_contract.py`.

Minimal green: add visible observation DTO shape and disclosure checks without changing solver output yet.

Focused verification:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q
```

### Slice 2: `0ec17d2e` Step 4 Visible Root Observations

Behavior: Step 4 public observations target support-row `OUT`, include `conditional_follow_pattern` and `conditional_invert_pattern`, and expose source-to-`OUT` row/slice/bit evidence rather than aggregate branch counts.

Test file: `reasoners/bit_manipulation/tests/test_pattern_evidence.py`.

Required Row 1 public evidence:

```text
Col_6 = 01010001
Col_7 = 00101111
OUT   = 01111110

follow bits where Col_7=0: b7, b6, b4
  Col_6 bits = 0, 1, 1
  OUT bits   = 0, 1, 1

invert bits where Col_7=1: b5, b3, b2, b1, b0
  Col_6 bits = 0, 0, 0, 0, 1
  OUT bits   = 1, 1, 1, 1, 0
```

Minimal green: generate root-step visible observations from `visible_trace_before` plus support-row `OUT` for Step 4 only.

Focused verification:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_pattern_evidence.py -q
```

### Slice 3: Operation Introduction After Observations

Behavior: Step 4 introduces `Col_8 = XOR(Col_6,Col_7)` only after visible observations exist, with non-empty `linked_observation_ids` resolving to those observations.

Test files: `test_pattern_evidence.py` and `test_rewrite_input.py`.

Minimal green: split operation introductions from pattern observations and preserve the existing materialized root calculation.

### Slice 4: Operation-Pattern Validation For Step 4

Behavior: after materializing `Col_8`, operation-pattern validation confirms the materialized `XOR` realizes the linked follow/invert observation slices.

Test file: `reasoners/bit_manipulation/tests/test_validation_composition.py`.

Minimal green: add operation-pattern validation target/result for the root step only.

### Slice 5: Root-Output Validation Split

Behavior: root-output validation is separate from operation-pattern validation and checks exactly one root candidate, `Col_8`, against support-row `OUT` for all rows.

Test file: `reasoners/bit_manipulation/tests/test_validation_composition.py`.

Minimal green: add `root_output_validation_target` and `root_output_validation` records while keeping existing final answer correctness.

### Slice 6: Target Formula Replay

Behavior: final answer is computed by ordered query-row replay of public `Col_N` values, ending with query-row `Col_8 = 00111111` and `\boxed{00111111}`, without using query-row `OUT`.

Test files: `test_final_answer.py` and `test_rewrite_input.py`.

Minimal green: add `target_formula_replay` and route final-answer path through it for the root/final step.

### Slice 7: Step 4 Artifact Layout

Behavior: debug export for Step 4 writes the new Phase 13 public files.

Required Step 4 files:

```text
visible_pattern_observations.json
operation_introductions.json
operation_pattern_validation_target.json
operation_pattern_validation.json
root_output_validation_target.json
root_output_validation.json
target_formula_replay.json
visible_trace_delta.json
```

Test file: `reasoners/bit_manipulation/tests/test_debug_export.py`.

Minimal green: write new files for Step 4. If old files remain for compatibility, `pattern_evidence.json` must contain only visible observations or be clearly replaced by the new file.

### Slice 8: Rewrite And Fallback Ordering

Behavior: rewrite input and deterministic fallback render visible observations before operation introduction, operation-pattern validation target before materialization, operation-pattern validation result after materialization, root-output validation after root materialization, and target formula replay after root-output validation.

Test files: `test_rewrite_input.py` and `test_fallback_render.py`.

Minimal green: reorder Step 4 rewrite packaging and fallback rendering without changing unrelated steps yet.

### Slice 9: Public/Private Aggregate Split

Behavior: public artifacts contain row/slice/bit evidence but do not expose branch aggregate counts `27`, `29`, `56`, mismatch totals, scores, thresholds, candidate rankings, or rejected alternatives. Private debug or calibration artifacts may carry those aggregate recognizer values.

Test files: `test_disclosure_contract.py` and `test_debug_export.py`.

Minimal green: move aggregate recognizer data out of public observations and into private/debug or calibration-only output.

### Slice 10: Step 1 Candidate-Self Evidence Removal

Behavior: Step 1 observations do not target `Col_1`, `Col_2`, `Col_3`, or `Col_4`; do not compare `IN` to hidden candidate/result values; and do not expose old direct `56/56` candidate-self evidence.

Test file: `reasoners/bit_manipulation/tests/test_pattern_evidence.py`.

Minimal green: remove or re-scope old Step 1 candidate-self public records. During this intermediate red-green stage only, it is acceptable to withhold Step 1 operation introductions until Slice 11, as long as no invalid public evidence is emitted and Phase 13 is not marked complete.

### Slice 11: Step 1 Mandatory Visible Observations

Behavior: every introduced Step 1 column has non-empty linked visible observations derived from `IN`, support-row `OUT`, support-row `OUT` slices/bits, visible residuals, public subgoals, or target-explaining bundles.

Test file: `reasoners/bit_manipulation/tests/test_pattern_evidence.py`.

Minimal green: add enough unary, residual, partition, or bundle recognizers to justify existing Step 1 columns, or restructure the public proof so unjustified Step 1 candidates are not introduced.

This is the hardest slice. Do not add an `unobserved_intermediate` escape hatch.

### Slice 12: Intermediate Operation-Pattern Validation

Behavior: every non-root Step 2/3 introduced column has visible observations, a non-empty operation introduction, operation-pattern validation target/result, and no root-output equality validation.

Test files: `test_pattern_evidence.py` and `test_validation_composition.py`.

Minimal green: extend visible-observation and operation-pattern-validation machinery from Step 4 to intermediate steps.

### Slice 13: Visible Trace Delta Justification Cards

Behavior: every `visible_trace_delta.json` carries a `ColumnJustificationCard` with column id, expression, operator, source refs, support/query values, linked observations, public evidence refs, operation introduction ref, operation-pattern validation refs, root-output refs when applicable, and structured selection rationale.

Test files: `test_column_trace.py` and `test_debug_export.py`.

Minimal green: populate the card for every introduced column and ensure the next step's `visible_trace_before` can expose prior cards/refs.

### Slice 14: Seven-Fixture Phase 13 Sweep

Behavior: all required fixtures still solve exactly and satisfy Phase 13 disclosure, ordering, artifact, validation, and replay rules.

Test files: run the full suite under `reasoners/bit_manipulation/tests`.

Minimal green: finish fixture-specific gaps without weakening the Phase 13 public/private boundary.

Focused verification:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests -q
uv run --frozen ruff format reasoners/bit_manipulation
uv run --frozen ruff check reasoners/bit_manipulation
```

## Calibration Expectations

The corrected evidence model should produce less direct evidence than the old model.

Expected changes:

- Step 1 direct `56/56` candidate-self evidence disappears.
- every introduced intermediate has visible observations and operation-pattern validation.
- some formerly planned intermediate candidates may be rejected or require proof restructuring if no visible observations can justify them.
- root steps should retain strong visible observations when the final operation is simple enough.
- aggregate support-level, branch-coverage, mismatch, and ranking data is private/debug or calibration-only, not public pattern evidence.

This is not a regression. It is evidence honesty.

Calibration reports must distinguish:

- visible observations emitted.
- operation introductions linked to observations.
- operation-pattern validation success.
- root-output validation success.
- target formula replay success.
- old/post-materialization audit records, if any.

## Acceptance Criteria

This phase is complete only when all of the following are true:

- This file declares hotfix authority over conflicting older docs, and implementation follows this file where conflicts exist.
- Public DTO separates visible observations from operation introductions.
- Public DTO defines checkable slice/bit observation evidence, operation-pattern validation details, root-output row comparisons, target formula replay steps, and column justification cards.
- Visible observations never reference hidden candidates, introduced columns, expressions, operators, or private formula provenance.
- Visible observations expose structured source-to-target support-row slices/bits, not prose and not private aggregate recognizer statistics.
- Every operation introduction has non-empty linked visible observations.
- Every introduced column has operation-pattern validation.
- Intermediate steps do not emit root-output equality validation records.
- Root steps state root-output validation target before calculation and validate the single root candidate against `OUT` after materialization.
- Final/root steps replay the public target formula step by step to compute the boxed answer after materialization and validation.
- `0ec17d2e` Step 4 emits visible `OUT`-targeted follow/invert source-to-`OUT` row/slice/bit observations, while 27/29 branch coverage and 56 combined bits remain private recognizer/debug data.
- Step 1 no longer emits direct candidate-self evidence for `Col_1..Col_4`.
- Step 1 introduced columns are justified by visible `IN` to support-row `OUT` observations, visible residual/subgoal observations, or visible target-explaining bundle observations.
- `visible_trace_delta` carries column justification cards linking each new `Col_N` to observations, operation introduction, operation-pattern validation, and root-output validation when applicable.
- Residuals/subgoals, if used, have public ids, structured derivation records, disclosure validation, serialization, and rendering order.
- Debug exports reflect the corrected artifact layout.
- Deterministic fallback rendering follows the corrected proof order.
- All seven required fixtures still return exact boxed answers.
- `uv run --frozen pytest reasoners/bit_manipulation/tests -q` passes.
- `uv run --frozen ruff format reasoners/bit_manipulation` has been run.
- `uv run --frozen ruff check reasoners/bit_manipulation` passes.

## Verification Commands

Run from:

```text
references/tonghuikang/
```

Required commands:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests -q
uv run --frozen ruff format reasoners/bit_manipulation
uv run --frozen ruff check reasoners/bit_manipulation
```

Before locking support thresholds or caps, run the full accepted-set calibration and inspect visible-observation coverage separately from final-answer correctness.
