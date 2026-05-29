# Bit Manipulation Reasoner Research

## Goal

Build a new native bit-manipulation reasoner under:

```text
references/tonghuikang/reasoners/bit_manipulation/
```

This reasoner is not a port of `procedural_cot_reasoner`, and it should not copy the old solver architecture.

The new reasoner is a formula-guided public proof reconstructor:

```text
known-correct formula
  -> strict public column plan
  -> exhaustive public pattern evidence
  -> hypothesis / candidate_seed
  -> candidate validation
  -> materialization
  -> proof DTO for natural rewrite
```

The reasoner does not find the formula. It receives an already-known correct formula and reconstructs that formula as a public, columnized proof.

The central objective is to produce exhaustive structured data for a later natural-language rewrite. The procedural reasoner should not write prose anywhere in its proof artifact. It should produce a proof DTO that the later LLM rewrite layer can turn into natural reasoning text.

Vocabulary for this plan is defined in `nomenclature.md`. In particular, reserve `target_input` for the query row `IN` value whose final answer is needed. Do not use `target` as a generic name for result columns, support-row `OUT`, or expected values.

## Core Philosophy

We start from a known-correct formula.

The formula is assumed to be composed from unary transformations and binary/ternary compositions. The task is to reconstruct that formula step by step using public, human-checkable evidence.

The important boundary is not private calculation versus public calculation. The solver owns all calculation.

The boundary is:

```text
solver-owned calculation
DTO-owned disclosure
```

Solver-owned calculation:

- may use the known formula
- may use the formula DAG
- may use reconstruction order derived from the formula DAG
- computes every column value
- computes every query-row value
- computes every row, bit, and slice comparison
- validates every invariant before DTO emission

DTO-owned disclosure:

- exposes only public columnized proof data
- exposes only human-readable operations and public column names
- contains exhaustive row/bit/slice evidence for materialized columns
- treats formula provenance as out of scope for the proof
- does not expose private formula-node identifiers
- does not write free-form proof prose in any procedural-solver output field

The DTO hides provenance, not computed evidence.

## Non-Goals

The new reasoner should not do these things:

- copy `procedural_cot_reasoner`
- copy old detector/candidate/deduction class hierarchies
- write the primary reasoning artifact as prose
- write explanatory prose in any DTO field
- find or select the formula
- emit a formula-discovery transcript
- expose formula provenance in the proof DTO
- expose private formula DAG node ids
- expose legacy internal ids such as `P*`, `R*`, `C*`, `H*`, `S*`, `CP*`, `CR*`, or `Step_N_Cand_*`
- use `pattern_claims` as a public abstraction
- add a standalone deduction layer
- ask the rewrite LLM to invent the final calculation

The new public language should also avoid search-centered jargon. The proof is about reconstructing a known-correct formula through visible patterns, not about presenting alternatives.

## Core Definitions

Formula:

The already-known correct symbolic rule provided to the proof reconstructor. It is allowed to be known internally, but it is not itself the public proof.

Formula DAG:

The dependency graph of the formula. Leaves are unary transformations of `IN` or constants. Internal nodes are binary or ternary compositions. The DAG guides reconstruction order, but DAG internals are not dumped into the proof DTO.

Private formula prior:

The solver may privately use the known formula to restrict attention to on-formula frontier operations. The public DTO must not expose this as lookahead, private planning, rejected alternatives, or formula provenance.

Public column plan:

The formula DAG lowered into ordered `Col_N` assignments. Every formula leaf or intermediate that will be used by another operation must become a visible public column first.

Visible trace:

The public table available before a step. It includes support rows with known `IN` and known `OUT`, previously materialized `Col_N` columns, and the query row with known `target_input` and unknown `OUT`.

Support row:

An example row with known `IN` and known `OUT`. Support rows are the only rows that can provide observed output evidence.

Query row:

The additional row whose answer must be computed. It has known `target_input` and unknown `OUT`. When referencing old code, call it `query_row` (old target row).

Support output:

The visible `OUT` value on a support row.

Column discipline:

The invariant that a composition may use only columns already available in the visible trace at the start of that step. No inline hidden expression may be used inside a composition.

Step:

A materialization wave. A step may materialize one or more columns when every materialization in that step depends only on columns visible before the step starts.

Step_1:

The unary materialization wave. It materializes all unary leaves of the formula that are needed by later formula reconstruction.

Step_2+:

Composition materialization waves. Each wave materializes all binary/ternary formula nodes whose sources are already present in the visible trace before that wave starts.

Pattern:

A public row/bit/slice relationship visible in the current trace. Patterns are concrete data, not prose labels.

Hypothesis / candidate_seed:

The public operation proposed by the visible patterns. In this reasoner, the hypothesis is the candidate seed. It is also the operation-level grouping of supporting patterns. Do not introduce a separate public grouping object unless an implementation needs one privately.

Candidate:

The calculated values produced by applying the hypothesis to all support rows and the query row.

Candidate frontier:

The set of not-yet-materialized candidates being validated in the current step. Before materialization assigns public `Col_N` ids, these values should be referenced as step-local candidate ids such as `candidate_1` and `candidate_2`, not as future column names.

Candidate validation:

The exhaustive public evidence for the candidate or candidate frontier: source values, computed candidate values, local structure, comparisons to `OUT` when meaningful, composition evidence over candidate ids, bit summaries, and slice analysis.

Materialization:

Promoting a validated candidate into one or more new visible `Col_N` columns.

Proof DTO:

The exhaustive structured object consumed by the later LLM rewrite layer. It contains the public column plan, patterns, hypotheses, candidate validations, materializations, and query-row calculation. It is not a prose trace and not a search transcript.

## Step Model

The reasoner uses strict materialized-only reconstruction.

Step_1 materializes all unary leaves needed by the formula.

Step_2+ materializes composition waves. A composition wave may contain multiple independent binary/ternary operations when all of those operations use only columns visible before the wave starts.

Important wording:

```text
Step_2+ means all steps after Step_1 are composition waves.
It does not mean each composition step materializes exactly one node.
```

Within a single step, newly created columns are not inputs to other materializations in the same step. They become available to the next step.

### Example: Phase-2 Binary Formula

Known formula DAG spelling:

```text
XOR(SHL_1(IN), NOT(SHL_7(IN)))
```

Public reconstruction with canonical public expressions:

```text
Step_1:
  Col_1 = SHL_1(IN)
  Col_2 = NOT_SHL_7(IN)

Step_2:
  Col_3 = XOR(Col_1, Col_2)

Final:
  query answer = Col_3 computed_query_value
```

### Example: Nested Binary Formula

Known formula DAG spelling:

```text
OR(SHR_4(IN), XOR(ROTL_3(IN), NOT(SHL_7(IN))))
```

Public reconstruction with canonical public expressions:

```text
Step_1:
  Col_1 = SHR_4(IN)
  Col_2 = ROTL_3(IN)
  Col_3 = NOT_SHL_7(IN)

Step_2:
  Col_4 = XOR(Col_2, Col_3)

Step_3:
  Col_5 = OR(Col_1, Col_4)

Final:
  query answer = Col_5 computed_query_value
```

### Example: Multiple Compositions In One Wave

Known formula DAG spelling:

```text
XOR(AND(SHR_3(IN), OR(SHL_2(IN), SHR_1(IN))), XOR(SHL_2(IN), NOT(ROTL_7(IN))))
```

Public reconstruction with canonical public expressions:

```text
Step_1:
  Col_1 = SHR_3(IN)
  Col_2 = SHL_2(IN)
  Col_3 = SHR_1(IN)
  Col_4 = NOT_ROTL_7(IN)

Step_2:
  Col_5 = OR(Col_2, Col_3)
  Col_6 = XOR(Col_2, Col_4)

Step_3:
  Col_7 = AND(Col_1, Col_5)

Step_4:
  Col_8 = XOR(Col_7, Col_6)

Final:
  query answer = Col_8 computed_query_value
```

`Col_5` and `Col_6` can be materialized in the same wave because both use only columns already visible after Step_1. `Col_7` must wait until Step_3 because it depends on `Col_5`.

## Unary Leaves

Step_1 should materialize only unary leaves used by the formula. `IN` is already visible in the trace, so it is a source column rather than a Step_1 materialization.

The public column plan must use canonical normalized expression strings. The known formula may arrive in nested formula spelling such as `NOT(SHL_7(IN))`, but the public materialized expression should be fused as `NOT_SHL_7(IN)`.

Supported Step_1 unary materializations for the first implementation:

- `SHL_k(IN)`
- `SHR_k(IN)`
- `ROTL_k(IN)`
- `NOT(IN)`
- `NOT_SHL_k(IN)`
- `NOT_SHR_k(IN)`
- `NOT_ROTL_k(IN)`

Examples:

- `SHL_1(IN)`
- `SHR_4(IN)`
- `ROTL_3(IN)`
- `NOT_SHL_7(IN)`
- `NOT_ROTL_5(IN)`

Unsupported in the first implementation:

- `ZERO`
- `ONES`
- `REV(IN)`
- `NOT_REV(IN)`
- `ROTR_k(IN)` as a distinct public operation
- `NOT_ROTR_k(IN)` as a distinct public operation

If `ROTR_k(IN)` appears in an input formula, normalize it internally to the equivalent left rotation before building the public column plan. For example, `ROTR_3(IN)` becomes `ROTL_5(IN)` under 8-bit semantics. Likewise, normalize `NOT(ROTR_3(IN))` to `NOT_ROTL_5(IN)` for public materialization.

`NOT_SHL_7(IN)` is treated as one unary leaf for Step_1. It should not require a separate `SHL_7(IN)` column unless the formula also uses `SHL_7(IN)` directly.

This keeps Step_1 focused on direct public transformations from `IN` that are supported by the reused bit-ops/evaluator stack.

## Composition Nodes

Step_2+ materializes waves of binary and ternary composition nodes.

Initial supported binary forms:

- `XOR(A, B)`
- `AND(A, B)`
- `OR(A, B)`

Initial supported ternary forms:

- `MAJ(A, B, C)`
- `CHOICE(S, T, F)`

Composition sources must be visible columns from the trace at the start of the step. Source expressions should be public names such as `Col_1`, `Col_2`, and `Col_3`, not inline formulas.

## Canonical Public Expressions

Every expression emitted in the proof DTO must use canonical public expression format.

Rules:

- shift and rotation amounts use underscore form: `SHL_1(IN)`, `SHR_4(IN)`, `ROTL_3(IN)`
- fused negated unary operations use `NOT_<OP>_<k>` form: `NOT_SHL_7(IN)`, `NOT_SHR_2(IN)`, `NOT_ROTL_5(IN)`
- `NOT(IN)` remains a direct unary form because there is no shifted or rotated child to fuse
- compositions use public column names only: `XOR(Col_1,Col_2)`, `OR(Col_1,Col_4)`, `CHOICE(Col_1,Col_2,Col_3)`
- no public materialized expression should use nested unary spelling such as `NOT(SHL_7(IN))`
- no composition expression should contain an inline formula argument such as `XOR(SHL_1(IN),Col_2)`

Known formula input and public expression output are separate surfaces. The known formula may be parsed as a DAG using nested `NOT(...)` syntax, but the public column plan and proof DTO must emit the normalized fused expression for materialized unary columns.

## Public Step Flow

Every public materialization step follows the same conceptual flow:

```text
visible trace before step
  -> public pattern detection
  -> hypothesis / candidate_seed
  -> candidate calculation
  -> candidate validation
  -> materialization
  -> visible trace after step
```

The formula guides which operation the solver is reconstructing, but the DTO should show the step as public evidence:

```text
patterns support this operation
the operation gives this candidate
the candidate has these row/bit/slice values
therefore the candidate is materialized as Col_N
```

Do not write:

```text
This column is materialized because the private formula says so.
```

The known formula is the route. The patterns and validation are the public proof.

## Pattern Detectors

Pattern detectors are public-data explainers.

They operate over the visible trace and produce concrete facts that support the current hypothesis. They do not need to discover the entire formula globally.

Step_1 unary detectors should support direct transformations from `IN`:

- identity as the already-visible `IN` source
- shifts
- rotates
- NOT over direct transforms
- slice equality
- inverted slice equality
- shifted slice equality
- inverted shifted slice equality
- masks and stable bit regions when they explain supported materializations

Settled Step_1 pattern families:

- `same_slice_equality`: same-position `OUT` slice equals the same-position `IN` slice
- `inverted_slice_equality`: same-position `OUT` slice equals the bitwise inverse of the same-position `IN` slice
- `shifted_slice_equality`: `OUT` slice equals a shifted or wrapped `IN` slice
- `inverted_shifted_slice_equality`: `OUT` slice equals the bitwise inverse of a shifted or wrapped `IN` slice
- `constant_region`: `OUT` slice is consistently all `0`s or all `1`s

`inverted_slice_equality` is the direct public evidence family for `NOT(IN)`. Do not explain `NOT(IN)` as an offset-zero shifted pattern in the proof DTO.

Unary coverage by family:

- `NOT(IN)` uses `inverted_slice_equality` over the relevant same-position slices, ideally `b7..b0`
- `SHL_k(IN)` uses `shifted_slice_equality` plus right-edge `constant_region = 0`
- `SHR_k(IN)` uses `shifted_slice_equality` plus left-edge `constant_region = 0`
- `ROTL_k(IN)` uses shifted and wraparound `shifted_slice_equality`
- `NOT_SHL_k(IN)` uses `inverted_shifted_slice_equality` plus right-edge `constant_region = 1`
- `NOT_SHR_k(IN)` uses `inverted_shifted_slice_equality` plus left-edge `constant_region = 1`
- `NOT_ROTL_k(IN)` uses shifted and wraparound `inverted_shifted_slice_equality`

`constant_region` remains evidence only. It does not imply standalone public materializations such as `ZERO` or `ONES`.

Its Step_1 role is to identify fill-edge behavior and help distinguish shift-like unary leaves from rotate-like unary leaves:

- `SHL_k(IN)` has a right-edge fill region supported by `constant_region = 0`.
- `SHR_k(IN)` has a left-edge fill region supported by `constant_region = 0`.
- `NOT_SHL_k(IN)` has a right-edge fill region supported by `constant_region = 1`.
- `NOT_SHR_k(IN)` has a left-edge fill region supported by `constant_region = 1`.
- `ROTL_k(IN)` and `NOT_ROTL_k(IN)` require wraparound slice evidence instead of fill-edge constant evidence.

This is disambiguating evidence, not a private formula shortcut. If a wrapped source slice happens to look constant on the support rows, the DTO should record the row/bit/slice coverage as partial or diagnostic rather than treating the constant-looking edge as conclusive proof of a shift.

Step_2+ composition detectors should support operations over visible columns:

- `XOR`
- `AND`
- `OR`
- `MAJ`
- `CHOICE`

Primary Step_2+ pattern families:

- `conditional_follow_pattern`
- `conditional_invert_pattern`
- `conditional_force_zero_pattern`
- `conditional_force_one_pattern`
- `selector_split_pattern`
- `consensus_pattern`

These behavioral families are the default public evidence layer. Prefer them whenever they can support the current frontier operation because they are compact and natural for the later LLM rewrite layer to explain from structured data.

Optional fallback Step_2+ pattern families:

- `truth_table_signature_pattern`
- `xor_difference_pattern`
- `one_support_intersection_pattern`
- `zero_support_intersection_pattern`

Use fallback families only when the primary behavioral families do not adequately support the current on-formula frontier operation being materialized. They can be noisy and token-heavy, especially `truth_table_signature_pattern`, so they should not be emitted by default.

Fallback family meanings:

- `truth_table_signature_pattern`: compactly states that the observed support bits match the truth table for the hypothesis operator
- `xor_difference_pattern`: for `XOR`, states that the differing bits between one source and support-row `OUT` are explained by the other source
- `one_support_intersection_pattern`: for `AND`, states that output `1` bits are exactly where both sources are `1`
- `zero_support_intersection_pattern`: for `OR`, states that output `0` bits are exactly where both sources are `0`

`truth_table_signature_pattern` must be summarized as structured coverage data, not expanded into a full per-bit truth-table dump unless no shorter structured evidence is sufficient.

Step_2+ detectors are observation and pattern-evidence generators. They are not candidate validation.

For a current-step materialization, the private formula prior scopes which on-formula frontier operation is inspected. The public DTO should expose only the visible evidence for that frontier operation:

```text
Step_2 frontier operation:
  candidate_id = candidate_1
  result_column_id = Col_3
  expression = XOR(Col_1,Col_2)
  operator = XOR
  required_source_columns = [Col_1, Col_2]
```

The detector stage should use that private scope to avoid broad formula search or unrelated source combinations. For the current `XOR(Col_1,Col_2)` frontier operation, the detector stage should inspect the hypothesis source columns `Col_1` and `Col_2` and produce row/bit/slice evidence for the XOR-compatible behavioral families. It should not scan unrelated pairs such as `XOR(Col_4,Col_7)`.

Operator-specific primary detector shaping:

```text
XOR(Col_a,Col_b):
  conditional_follow_pattern with condition=Col_b, reference=Col_a, condition_value=0
  conditional_invert_pattern with condition=Col_b, reference=Col_a, condition_value=1
  optionally also inspect the symmetric orientation with condition=Col_a, reference=Col_b

AND(Col_a,Col_b):
  conditional_force_zero_pattern with condition=Col_b, condition_value=0
  conditional_follow_pattern with condition=Col_b, reference=Col_a, condition_value=1
  optionally also inspect the symmetric orientation with condition=Col_a, reference=Col_b

OR(Col_a,Col_b):
  conditional_follow_pattern with condition=Col_b, reference=Col_a, condition_value=0
  conditional_force_one_pattern with condition=Col_b, condition_value=1
  optionally also inspect the symmetric orientation with condition=Col_a, reference=Col_b

CHOICE(Col_selector,Col_true,Col_false):
  selector_split_pattern with the hypothesis selector, true-source, and false-source roles

MAJ(Col_a,Col_b,Col_c):
  consensus_pattern over the hypothesis source columns
```

Detector output supports `PatternEvidence` and `OperationHypothesis`. It answers:

```text
Which public row/bit/slice patterns support this current operation hypothesis from these visible sources?
```

Candidate validation answers a different question:

```text
After mechanically computing the hypothesis expression, what row/bit/slice facts validate the candidate, its local structure, its diagnostic comparisons, and any scoped candidate-frontier composition evidence?
```

Do not treat a passing detector family as validation. Do not write or imply:

```text
The candidate is valid because conditional_follow_pattern passed.
```

The correct structured split is:

```text
PatternEvidence:
  conditional_follow_pattern and conditional_invert_pattern provide public support for XOR(Col_1,Col_2)

ComputedColumn:
  each bit of Col_3 is mechanically computed as Col_1 bit XOR Col_2 bit

ColumnValidation:
  computed Col_3 is checked row by row and bit by bit
  direct OUT comparison is root-required only if Col_3 is the root
  non-root comparisons and composition evidence are diagnostic public data
```

Example for `Col_3 = XOR(Col_1,Col_2)`:

```text
PatternEvidence row/slice record:
  family = conditional_follow_pattern
  operator_supported = XOR
  relation = conditional_follow
  row_id = Row_0
  bit_slice = b7..b5
  source_values = {Col_1: 101, Col_2: 000}
  expected_result_value = 101
  matches = true

ColumnValidation row record:
  row_id = Row_0
  source_values = {Col_1: 10101100, Col_2: 00110011}
  computed_value = 10011111
  observed_out = 10011111
  xor_diff = 00000000
  matching_bits = [7,6,5,4,3,2,1,0]
  differing_bits = []
```

Detector coverage and validation can disagree in strength. For example, a current `XOR(Col_1,Col_2)` hypothesis may match every support-row `OUT` bit in validation while the detector evidence has weak branch coverage because few support bits have `Col_2 = 1`. In that case the DTO should record:

```text
PatternEvidence:
  conditional_follow_pattern support_level = direct
  conditional_invert_pattern support_level = partial or diagnostic

ColumnValidation:
  all_support_rows_match = true
```

The reverse can also happen: a detector can report a behavioral pattern over some rows or slices while full candidate validation still exposes differing bits. Detector evidence is not a substitute for computed-column validation.

Detector output must be public and concrete:

- operation kind
- public source column names
- result public column name after materialization
- source bit ranges such as `b7..b0`
- result bit ranges such as `b7..b0`
- support row indexes
- source row values
- candidate row values
- output row values for support rows
- query-row source values
- computed query value
- row-level slice values when relevant
- bit-level summaries

Detector output should not contain private formula node ids, formula provenance, or legacy internal evidence ids.

## Hypothesis / Candidate Seed

The new reasoner should collapse the old abstraction chain.

Old shape to avoid:

```text
detector_record -> pattern_claim -> operation_hypothesis -> candidate_seed -> candidate
```

New shape:

```text
patterns -> hypothesis == candidate_seed -> candidate_validation -> materialization
```

The hypothesis itself is the grouped operation-level pattern. There is no separate public grouping object.

Critical rule: `OperationHypothesis` is not a prose explanation object. It is a structured public evidence bundle for one directly evaluable operation. The procedural reasoner should not store prose such as `transformation_note`, `search_hint`, or `claim_summary` in the proof DTO. Natural-language explanation is produced later by the LLM rewrite layer from enums and structured fields.

Old idea to avoid:

```text
OperationHypothesis says: this looks XOR-like controlled flip
```

New idea:

```text
OperationHypothesis says:
  operation = XOR
  expression = XOR(Col_1,Col_2)
  sources = Col_1, Col_2
  result = Col_3
  support = exact row/bit/slice evidence from the visible trace
```

A hypothesis should contain:

- step id
- operation kind
- public expression
- public source columns
- result column name
- supporting public patterns
- row coverage
- query-row evaluability
- source visibility data
- evidence coverage data

A hypothesis must be directly calculable. If the expression cannot be evaluated from visible public source columns, it is not a valid hypothesis for the current step.

Suggested data shape:

```python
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
```

`PatternEvidence` must enumerate the visible facts supporting the hypothesis. It should not merely name a family. It should record support-row source values, observed `OUT`, expected result values, relation enums, applicability, match flags, and missing/mismatched coverage. It should use `subject_ref` for the frontier candidate or materialized column that the evidence is about.

Pattern evidence is support-row evidence. The query row can be computed later, but it cannot provide observed `OUT` evidence because query-row `OUT` is unknown.

Suggested pattern-evidence shape:

```python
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
```

Public bit-slice labels are inclusive on both ends. `b5..b3` means `b5`, `b4`, and `b3` are all included. It is a width-3 slice. Public labels count from most significant bit `b7` to least significant bit `b0`; machine slices may still use half-open string indices internally, but DTO labels should not use half-open notation.

`PatternEvidenceBundle` prevents overclaiming. For example, an `XOR` operation usually needs both follow-branch and invert-branch evidence. If only the follow branch is visible on support rows, the bundle should report the invert family as missing or weak and lower the bundle support level to `partial` or `diagnostic`, even if the emitted follow evidence is direct.

`PatternCoverage` and `PatternBranchCoverage` should distinguish applicable bits from non-applicable bits. In a conditional follow branch, only bits where the condition has the selected value are applicable. In a unary fill-edge branch, only the fill-edge bits are applicable. Missing branch coverage is evidence data, not prose.

`UnaryBitMapping` should be used for Step_1 evidence. For `SHL_1(IN)`, result `b7..b1` maps to source `IN b6..b0`, and result `b0` is `fill_zero`. For `ROTL_1(IN)`, result `b0` maps to source `IN b7` as `wraparound`. This is how `constant_region` stays evidence-only while still distinguishing shifts from rotations.

Supported evidence relations should be enum-like data, not prose. Initial relation values:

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

For `XOR(Col_1,Col_2)`, the preferred evidence is not a prose note. It is row/slice data showing facts such as:

```text
Rows/slices where Col_2 bit is 0: OUT follows Col_1.
Rows/slices where Col_2 bit is 1: OUT inverts Col_1.
```

For `SHL_1(IN)`, evidence should enumerate facts such as:

```text
OUT b7..b1 equals IN b6..b0 for each support row.
OUT b0 is constant 0 for each support row.
```

Those statements describe the required data. The DTO itself should store the row/slice records, not the sentences.

Concrete `XOR` hypothesis example shape:

```python
OperationHypothesis(
    step_id="Step_2",
    candidate_id="candidate_1",
    result_column_id="Col_3",
    expression="XOR(Col_1,Col_2)",
    operator="XOR",
    source_column_ids=["Col_1", "Col_2"],
    support_output_ref="OUT",
    pattern_bundles=[PatternEvidenceBundle(...)],
    pattern_evidence=[
        PatternEvidence(
            evidence_id="E1",
            step_id="Step_2",
            subject_ref="candidate_1",
            family="conditional_follow_pattern",
            operator_supported="XOR",
            expression="XOR(Col_1,Col_2)",
            source_column_ids=["Col_1", "Col_2"],
            support_output_ref="OUT",
            role_binding=PatternRoleBinding(
                operator="XOR",
                family="conditional_follow_pattern",
                source_roles=[
                    PatternSourceRole("Col_2", "condition"),
                    PatternSourceRole("Col_1", "reference"),
                ],
                orientation="hypothesis",
                condition_value=0,
                force_value=None,
            ),
            coverage=PatternCoverage(...),
            branch_coverage=[PatternBranchCoverage(...)],
            row_evidence=[
                PatternRowEvidence(
                    row_id="Row_1",
                    source_values={"Col_1": "10110000", "Col_2": "00000000"},
                    observed_out_value="10110000",
                    expected_result_value="10110000",
                    applicable_bits=[7, 6, 5, 4, 3, 2, 1, 0],
                    matching_bits=[7, 6, 5, 4, 3, 2, 1, 0],
                    differing_bits=[],
                    non_applicable_bits=[],
                    slice_evidence=[
                        PatternRowSliceEvidence(
                            row_id="Row_1",
                            bit_slice=BitSlice(7, 0, "b7..b0"),
                            source_slice_values={
                                "Col_1": "10110000",
                                "Col_2": "00000000",
                            },
                            observed_out_slice="10110000",
                            expected_result_slice="10110000",
                            relation="conditional_follow",
                            applicable_bits=[7, 6, 5, 4, 3, 2, 1, 0],
                            matching_bits=[7, 6, 5, 4, 3, 2, 1, 0],
                            differing_bits=[],
                            non_applicable_bits=[],
                            matches=True,
                        ),
                    ],
                    bit_evidence=[],
                ),
            ],
            bit_summary=[PatternBitSummary(...)],
            slice_summary=[PatternSliceSummary(...)],
            unary_mapping=[],
            fallback_signature=None,
        ),
        PatternEvidence(
            evidence_id="E2",
            step_id="Step_2",
            subject_ref="candidate_1",
            family="conditional_invert_pattern",
            operator_supported="XOR",
            expression="XOR(Col_1,Col_2)",
            source_column_ids=["Col_1", "Col_2"],
            support_output_ref="OUT",
            role_binding=PatternRoleBinding(
                operator="XOR",
                family="conditional_invert_pattern",
                source_roles=[
                    PatternSourceRole("Col_2", "condition"),
                    PatternSourceRole("Col_1", "reference"),
                ],
                orientation="hypothesis",
                condition_value=1,
                force_value=None,
            ),
            coverage=PatternCoverage(...),
            branch_coverage=[PatternBranchCoverage(...)],
            row_evidence=[
                PatternRowEvidence(
                    row_id="Row_2",
                    source_values={"Col_1": "10110000", "Col_2": "11111111"},
                    observed_out_value="01001111",
                    expected_result_value="01001111",
                    applicable_bits=[7, 6, 5, 4, 3, 2, 1, 0],
                    matching_bits=[7, 6, 5, 4, 3, 2, 1, 0],
                    differing_bits=[],
                    non_applicable_bits=[],
                    slice_evidence=[],
                    bit_evidence=[],
                ),
            ],
            bit_summary=[PatternBitSummary(...)],
            slice_summary=[PatternSliceSummary(...)],
            unary_mapping=[],
            fallback_signature=None,
        ),
    ],
    source_visibility=SourceVisibility(
        visible_columns_before=["IN", "Col_1", "Col_2"],
        required_source_columns=["Col_1", "Col_2"],
        all_sources_visible=True,
        illegal_sources=[],
    ),
    coverage=EvidenceCoverage(...),
)
```

Concrete `SHL_1(IN)` evidence example shape:

```python
PatternEvidence(
    evidence_id="E1",
    step_id="Step_1",
    subject_ref="candidate_1",
    family="shifted_slice_equality",
    operator_supported="SHL_1",
    expression="SHL_1(IN)",
    source_column_ids=["IN"],
    support_output_ref="OUT",
    role_binding=PatternRoleBinding(...),
    coverage=PatternCoverage(...),
    branch_coverage=[PatternBranchCoverage(...)],
    row_evidence=[
        PatternRowEvidence(
            row_id="Row_1",
            source_values={"IN": "10110010"},
            observed_out_value="01100100",
            expected_result_value="01100100",
            applicable_bits=[7, 6, 5, 4, 3, 2, 1],
            matching_bits=[7, 6, 5, 4, 3, 2, 1],
            differing_bits=[],
            non_applicable_bits=[0],
            slice_evidence=[
                PatternRowSliceEvidence(
                    row_id="Row_1",
                    bit_slice=BitSlice(7, 1, "b7..b1"),
                    source_slice_values={"IN": "1011001"},
                    observed_out_slice="0110010",
                    expected_result_slice="0110010",
                    relation="shifted_slice",
                    applicable_bits=[7, 6, 5, 4, 3, 2, 1],
                    matching_bits=[7, 6, 5, 4, 3, 2, 1],
                    differing_bits=[],
                    non_applicable_bits=[],
                    matches=True,
                ),
            ],
            bit_evidence=[],
        ),
    ],
    bit_summary=[PatternBitSummary(...)],
    slice_summary=[PatternSliceSummary(...)],
    unary_mapping=[UnaryBitMapping(...)],
    fallback_signature=None,
)

PatternEvidence(
    evidence_id="E2",
    step_id="Step_1",
    subject_ref="candidate_1",
    family="constant_region",
    operator_supported="SHL_1",
    expression="SHL_1(IN)",
    source_column_ids=["IN"],
    support_output_ref="OUT",
    role_binding=PatternRoleBinding(...),
    coverage=PatternCoverage(...),
    branch_coverage=[PatternBranchCoverage(...)],
    row_evidence=[
        PatternRowEvidence(
            row_id="Row_1",
            source_values={"IN": "10110010"},
            observed_out_value="01100100",
            expected_result_value="01100100",
            applicable_bits=[0],
            matching_bits=[0],
            differing_bits=[],
            non_applicable_bits=[7, 6, 5, 4, 3, 2, 1],
            slice_evidence=[
                PatternRowSliceEvidence(
                    row_id="Row_1",
                    bit_slice=BitSlice(0, 0, "b0"),
                    source_slice_values={"IN": "10110010"},
                    observed_out_slice="0",
                    expected_result_slice="0",
                    relation="constant_zero",
                    applicable_bits=[0],
                    matching_bits=[0],
                    differing_bits=[],
                    non_applicable_bits=[],
                    matches=True,
                ),
            ],
            bit_evidence=[],
        ),
    ],
    bit_summary=[PatternBitSummary(...)],
    slice_summary=[PatternSliceSummary(...)],
    unary_mapping=[UnaryBitMapping(result_bit=0, source_bit=None, mapping_kind="fill_zero", expected_transform="constant_zero")],
    fallback_signature=None,
)
```

## Candidate Calculation

Candidate calculation is the mechanical evaluation of the hypothesis expression. It should enumerate every support row and the query row. It should not contain prose explanations.

Suggested data shape:

```python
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
```

For `XOR(Col_1,Col_2)`, each bit calculation records the two source bits and the computed XOR bit. For `CHOICE(Col_selector,Col_true,Col_false)`, each bit calculation records selector, true-source, false-source, and computed bit. For unary operations, each bit calculation records the input bit or constant edge value used to produce the output bit.

## Candidate Validation

Every candidate should include exhaustive public validation, but validation is not just direct comparison with `OUT`.

For deeply nested formulas, most intermediate candidates are not supposed to match `OUT`. Direct `candidate_N XOR OUT` can be useful diagnostic evidence, but it is only a required all-zero comparison for the root candidate.

Validation has five layers:

- computation validation: mandatory mechanical proof that the candidate was computed from legal visible sources
- local structural evidence: optional row/bit/slice structure inside the computed candidate itself
- comparison evidence: optional comparisons to `OUT`, prior visible columns, or other current-step candidates
- composition evidence: optional candidate-frontier evidence that computes a privately scoped binary/ternary composition over candidate ids and compares the anonymous composed value to support-row `OUT`
- root outcome: mandatory only for the final root candidate, which must match visible support-row `OUT`

Computation validation is mandatory for every candidate:

- source columns were visible before the step
- source columns were legal public sources
- operator and expression match the materialization being reconstructed
- every support row value was computed
- query row value was computed
- every bit calculation records source bits and computed bit

Before materialization, a candidate does not yet have its final public `Col_N` id. In candidate validation and frontier evidence, use step-local ids such as `candidate_1` and `candidate_2`. Use `Col_N` only for columns that were visible before the step or after materialization assigns the new public column ids.

Local structural evidence is especially important for non-root intermediate candidates. A candidate may fail to match `OUT` while still exposing stable public structure:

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

Useful v1 local evidence families:

- `constant_region`: a bit or slice is consistently all `0`s or all `1`s across support rows
- `stable_slice_value`: a slice takes the same value or a small repeated value set across support rows
- `sparse_region`: most bits in the slice are `0` across support rows
- `dense_region`: most bits in the slice are `1` across support rows
- `one_support_region`: `1` bits are concentrated in specific rows/slices
- `zero_support_region`: `0` bits are concentrated in specific rows/slices
- `stable_matching_slice_to_out`: a slice matches `OUT` consistently even when the full candidate does not
- `stable_differing_slice_to_out`: a slice differs from `OUT` consistently and can support later rewrite explanations

Constants remain evidence only. A constant slice inside `candidate_1` does not create a standalone `ZERO`, `ONES`, or `CONST_*` public materialized formula leaf in v1.

Comparison evidence is separate from computation validation. It can compare the computed candidate against:

- visible support-row `OUT`
- a prior visible public column
- another candidate in the same candidate frontier

For non-root candidates, comparison to `OUT` is diagnostic only. Mismatch with `OUT` does not invalidate the candidate. For the root candidate, comparison to `OUT` is required and must match every support row and bit.

Composition evidence is the candidate-frontier form of the complementary evidence we want. The private solver may use the known formula as a prior to choose an operator and a bounded set of candidate/visible sources to compose. The public DTO must not expose the future result column, future step, private DAG node, or formula provenance for that choice. It only exposes the anonymous composition data:

```text
CompositionEvidence:
  scope = candidate_frontier
  operator = AND
  source_refs = [candidate_1, candidate_2]
  comparison_ref = OUT
  row/bit/slice evidence = plain computed facts
```

This is not formula search. The reasoner must not try every operation over every candidate pair and report the best-looking one. The solver may privately know that the relevant operator for this candidate frontier is `AND`, but the DTO should only show what `AND(candidate_1,candidate_2)` does on support rows.

Composition evidence must not emit:

- future result column ids
- future step ids
- private parent formula node ids
- private formula-node ids
- anonymous composed values as materialized `Col_N` columns
- query-row `OUT` comparisons

Composition evidence may emit:

- step-local candidate ids such as `candidate_1` and `candidate_2`
- already-visible companion columns such as `Col_1` when they are visible before the step
- the operator used for the anonymous composition
- source values, composed values, `OUT` values, XOR deltas, matching bits, differing bits, and slice summaries for support rows

Same-step candidate composition evidence does not change source legality. `candidate_1` and `candidate_2` can be composed for diagnostic validation after they are computed, but they are not visible public sources for each other's materialization inside the same wave.

Example candidate-frontier composition evidence:

```text
Current step candidate frontier:
  candidate_1 = computed value that may later become a public column
  candidate_2 = computed value that may later become a public column

CompositionEvidence:
  scope = candidate_frontier
  operator = AND
  source_refs = [candidate_1, candidate_2]
  comparison_ref = OUT

Row_1:
  candidate_1 = 10111001
  candidate_2 = 00111100
  composed_value = AND(candidate_1,candidate_2) = 00111000
  OUT = 00111011
  composed_xor_diff = 00000011
  matching_bits = [7,6,5,4,3,2]
  differing_bits = [1,0]

Slice b5..b3:
  candidate_1 slice = 111
  candidate_2 slice = 111
  composed slice = 111
  OUT slice = 111
  xor_diff_slice = 000
  relation = composed_slice_matches_out

Slice b1..b0:
  composed slice = 00
  OUT slice = 11
  xor_diff_slice = 11
  relation = composed_slice_differs_from_out
```

Example constant-region composition evidence:

```text
CompositionSliceSummary:
  bit_slice = b5..b3
  support_rows = [Row_1, Row_4, Row_7, Row_8]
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

In this notation, `b5..b3` includes `b5`, `b4`, and `b3`. It is a three-bit slice. If the evidence is only about two bits, use `b5..b4` or another explicit two-bit label.

Query-row calculation rules remain strict:

- include `target_input`
- include source values for the query row
- include computed candidate query value
- do not invent query-row `OUT`
- do not compare query rows to `OUT`
- do not expose anonymous composition query values as a final-answer path

The validation is exhaustive over the materialized formula trace and the emitted candidate-frontier evidence:

- all support examples
- all candidate computations
- all materialized columns
- all bits
- all local evidence slices
- all comparison slices that are emitted
- all composition-evidence rows/bits/slices that are emitted
- full query-row replay for legal materialized candidate values

It is not a search artifact.

Suggested validation shape:

```python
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
```

## Slice Analysis

Slice analysis should be explicit and data-shaped.

Public bit-slice labels are inclusive. `b5..b3` includes `b5`, `b4`, and `b3`. It is not a half-open range. If an implementation stores machine slices such as `value[2:5]`, that half-open machine detail can appear in private/debug data or explicit machine fields, but the public label remains inclusive.

For every emitted comparison on a support row, include:

- matching contiguous slices, for example `b7..b5`, `b2`, or `b1..b0`
- non-matching contiguous slices
- left-side slice values
- right-side slice values when available
- XOR slice values when useful

For candidate-vs-`OUT` comparisons, the right-side value is visible support-row `OUT`. For visible-column comparisons, the right-side value is the compared public column. For candidate-frontier comparisons, both sides are step-local candidate ids until materialization assigns public column names. For composition evidence, slice analysis records source candidate/column slices, anonymous composed slices, support-row `OUT` slices, and XOR-diff slices. For query rows, include source and candidate slices for materialized computations, but do not invent query-row `OUT` comparisons and do not expose anonymous composition query values as an answer path.

Slice analysis exists to make later LLM rewrite possible. The procedural reasoner emits the underlying data only: matching regions, differing regions, computed values, observed values, XOR deltas, and row/bit/slice indexes. It does not emit prose conclusions.

## Column Relationships

Column and candidate-frontier relationship evidence is optional.

It may be included when it helps expose useful row/bit/slice facts for intermediate candidates, especially for nested formulas where a candidate does not yet match `OUT` well.

Relationship evidence can compare:

- a computed candidate
- prior visible column
- another candidate in the same current-step frontier
- source row values
- candidate row values
- compared column values
- visible `OUT`
- candidate XOR `OUT`
- compared-column XOR `OUT`
- matching slices for both columns
- improved slices
- regressed slices

Composition evidence is the operation-based version of this relationship data. It may combine candidate ids and visible columns with a formula-scoped private prior, but the public DTO must not name the future result column or future step that motivated the composition. This evidence should remain public and concrete. It should not introduce a private relationship ontology or formula-provenance fields.

## Materialization

Materialization records that a validated candidate has become a public column.

Materialization should record:

- step id
- step-local candidate id
- new public column id
- public expression
- operation kind
- source columns
- support row values
- query row value
- hypothesis data
- candidate validation data
- optional column relationship data
- visible trace delta

The materialized column becomes part of the visible trace only after the current step is complete.

For a step with multiple independent materializations, all new columns become visible together at the end of the step.

Materialization should be mechanical and data-shaped:

```python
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
class VisibleTraceDelta:
    added_column_id: str
    added_expression: str
    visible_columns_before: list[str]
    visible_columns_after: list[str]
    values_by_row: dict[str, str]
    computed_query_value: str
```

The DTO should make these facts checkable without prose:

```text
Col_3 did not exist before Step_2.
Col_3 = XOR(Col_1,Col_2).
Col_1 and Col_2 were visible before Step_2.
Col_3 values were computed for every row.
Col_3 is visible after Step_2.
```

## Proof DTO Rules

The proof DTO should be exhaustive, structured, public, and formula-safe.

It should include:

- problem id
- original support examples as parsed `IN -> OUT` rows
- `target_input`
- step-local candidate ids for pre-materialization validation, such as `candidate_1`, when needed to describe current-step candidate-frontier evidence
- ordered public column plan
- visible trace before and after each step, or enough delta data to reconstruct it
- Step_1 unary materializations
- Step_2+ composition materializations
- public patterns for each hypothesis
- hypothesis / candidate_seed objects
- candidate validation for every materialized column
- candidate-frontier composition evidence for multi-candidate steps when emitted
- row evidence for every support example
- bit summaries for every materialized column
- slice analysis for every support row comparison
- query-row calculation for every materialized column
- final root column
- final computed answer
- validation summary

It should not include:

- formula provenance
- private formula DAG node ids
- hidden oracle fields
- legacy `pattern_claims`
- standalone deduction objects
- private ids
- future result ids inside candidate-frontier composition evidence
- uncapped debug artifacts
- prose-only labels such as `strong_fit`, `weak_fit`, `near_match`, or `good_candidate`
- prose fields such as `transformation_note`, `search_hint`, `claim_summary`, `relationship_text`, `mechanism_hint`, `explanatory_note`, or `why_it_matches`

The proof DTO may contain the public column plan because the column plan is the formula after strict public materialization. It should not contain private provenance explaining how the formula was found.

## Rewrite Layer Boundary

The LLM rewrite layer is downstream from the procedural reasoner.

The procedural reasoner should produce structured proof data only. It should not add natural-language proof prose in any place.

The later LLM rewrite may say things like:

```text
First, materialize the direct transformations of the input.
Then combine the visible columns with XOR.
The computed column matches the output rows, and applying it to the query row gives ...
```

The procedural reasoner should instead produce the data needed to support those sentences.

The final answer must be computed by code before rewrite. The LLM rewrite can explain the answer, but it must not choose or invent it.

## Artifact Policy

Keep artifact roles separate.

Private/debug artifacts may include:

- chosen formula
- formula DAG
- parser debug data
- validation failures

Public proof artifacts may include:

- visible trace
- public column plan
- patterns
- hypotheses / candidate_seeds
- candidate validations
- materialization steps
- row/bit/slice evidence
- query-row calculation
- final answer

Private/debug artifacts are useful for development. The LLM rewrite input should consume only the public proof artifact.

## Expected Public API

The package should eventually provide:

```python
def reasoning_bit_manipulation(problem: Problem) -> str | None:
    ...
```

This function is already expected by `references/tonghuikang/reasoning.py`.

Internally, the package should also expose a structured builder, for example:

```python
def build_bit_manipulation_proof_dto(problem: Problem, formula: str) -> BitProofDTO | None:
    ...
```

Expected behavior for the existing public API:

- build the proof DTO
- rewrite natural reasoning text from the DTO
- return reasoning text with `\boxed{answer}` when solved
- return `None` when no validated formula/path is available
- keep final answer strict as an 8-bit binary string

The proof builder expects the formula to be supplied by the caller or loaded from an existing investigation artifact. Formula discovery is outside this reasoner's responsibility.

## Validation Rules

A public proof should be accepted only when:

- the known formula reproduces every support example exactly
- the formula can be lowered into a strict public column plan
- Step_1 materializes every unary leaf needed by later reconstruction
- every Step_2+ composition uses only columns visible before that step starts
- every materialized public column is evaluated correctly on every support row
- every materialized public column is evaluated correctly on the query row
- every hypothesis is directly calculable from visible public source columns
- every materialization has public patterns and candidate validation
- every emitted composition-evidence record uses only support-row `OUT`, candidate ids, and visible columns; it does not name future result columns or future steps
- the final root column matches every visible `OUT` row
- the final boxed answer equals the root column computed query value
- the proof DTO contains no private formula-node ids
- the proof DTO contains no formula provenance details

A build-time validator should check these invariants before rewrite input packaging.

## Package Shape

The preferred package shape is intentionally small.

```text
references/tonghuikang/reasoners/bit_manipulation/
  __init__.py
  bit_ops.py
  formula.py
  column_plan.py
  patterns.py
  validation.py
  dto.py
  rewrite_input.py
  solver.py
  plan/research.md
```

`__init__.py`:

Exports `reasoning_bit_manipulation(problem)` for `references/tonghuikang/reasoning.py`.

`bit_ops.py`:

Contains 8-bit helpers for unary transforms, binary ops, ternary ops, bit slices, XOR strings, and expression evaluation.

`formula.py`:

Parses and represents the known formula and formula DAG. These structures guide reconstruction but should not be dumped directly into the proof DTO.

`column_plan.py`:

Lowers the formula DAG into strict materialized columns and groups materializations into Step_1 and Step_2+ waves.

`patterns.py`:

Builds public pattern evidence for each current-step materialization using only the visible trace for that step.

`validation.py`:

Computes candidate values, row evidence, bit summaries, slice analysis, candidate-frontier composition evidence, query-row replay, and invariant checks.

`dto.py`:

Builds the proof DTO from public trace artifacts and validates disclosure rules.

`rewrite_input.py`:

Packages the proof DTO for the later LLM rewrite layer. It should not generate natural-language proof prose itself.

`solver.py`:

Coordinates formula input, formula lowering, visible-trace reconstruction, pattern evidence generation, validation, and DTO construction.

## Dataflow

The intended end-to-end flow is:

```text
Problem
  -> parse support examples and query row
  -> receive known-correct formula
  -> parse formula DAG
  -> lower formula DAG into public column plan
  -> initialize visible trace with support rows, OUT, and query row
  -> Step_1 unary materialization wave
  -> Step_2+ composition materialization waves
  -> root column query-row calculation
  -> proof DTO validation
  -> rewrite input packaging
  -> reasoning text with boxed answer
```

The per-step flow is:

```text
take visible trace before step
  -> identify all current-step materializations whose sources are visible
  -> run public pattern detectors for each operation
  -> build hypothesis == candidate_seed
  -> calculate every candidate in the wave on every support row and query row
  -> build exhaustive validation for each candidate
  -> build candidate-frontier composition evidence across scoped same-step candidate groups when useful
  -> materialize candidates as Col_N columns
  -> append step data to proof DTO
  -> make all step columns visible together
```

The rewrite input receives only the public proof DTO. It does not receive formula provenance or raw debug output.

## Open Decisions

Open decisions to settle before implementation:

- where the first implementation should load the already-known formula from
- whether formula parsing should support every v7 expression immediately or start with the most common operators
- whether unsupported formula operators should fail hard or return `None` with a structured skip reason
- whether `MAJ` and `CHOICE` should be materialized as single ternary steps or decomposed for proof readability
- how much private debug data should be written by default
- whether the proof DTO should include full visible table snapshots or deltas plus replay instructions
- how compact slice analysis should be while still being exhaustive enough for natural proof generation

## Initial Implementation Sequence

Recommended first build sequence:

1. Add the package surface with `reasoning_bit_manipulation(problem)`.
2. Load or receive the already-known formula for the problem.
3. Parse the known formula into a small formula DAG.
4. Lower the formula DAG into a strict public column plan.
5. Group the plan into Step_1 unary wave and Step_2+ composition waves.
6. Build the visible trace from `Problem.examples` and `Problem.question`.
7. Implement unary pattern evidence for Step_1 leaves.
8. Implement binary pattern evidence for `XOR`, `AND`, and `OR` composition waves.
9. Add ternary pattern evidence for `MAJ` and `CHOICE` once binary traces are stable.
10. Generate candidate validation for every materialized column over all support rows and the query row.
11. Generate slice analysis and per-bit summaries for every materialized column.
12. Build a proof DTO and validate disclosure/invariant rules.
13. Render deterministic reasoning text with a final `\boxed{...}` answer.

The first implementation should prefer a narrow exact subset over a broad but noisy trace. Add operator families only when they can produce clean public patterns, exhaustive validation data, and reliable materialization evidence.
