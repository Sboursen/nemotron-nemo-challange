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
  -> operation hypothesis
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

The dependency graph of the formula. V1 operation leaves are unary transformations of `IN`; future constants are not supported yet. Internal nodes are binary or ternary compositions. The DAG guides reconstruction order, but DAG internals are not dumped into the proof DTO.

Private formula prior:

The solver may privately use the known formula to restrict attention to on-formula frontier operations. The public DTO must not expose this as lookahead, private planning, rejected alternatives, or formula provenance.

Public column plan:

The formula DAG lowered into ordered `Col_N` assignments. Every operation result that will be used by another operation must become a visible public column first. `IN` itself is always visible and is not assigned a `Col_N`.

Visible trace:

The public table available before a step. It includes support rows with known `IN` and known `OUT`, previously materialized `Col_N` columns, and the query row with known `target_input` and unknown `OUT`.

Support row:

An example row with known `IN` and known `OUT`. Support rows are the only rows that can provide observed output evidence.

Query row:

The additional row whose answer must be computed. It has known `target_input` and unknown `OUT`. When referencing old code, call it `query_row` (old target row).

Support output:

The visible `OUT` value on a support row.

Column discipline:

The invariant that a composition may use only sources already available in the visible trace at the start of that step. Legal v1 composition sources are `IN` and previously materialized `Col_N` columns. No inline hidden expression may be used inside a composition.

Step:

A materialization wave. A step may materialize one or more columns when every materialization in that step depends only on columns visible before the step starts.

Step_1:

The unary materialization wave. It materializes all unary leaves of the formula that are needed by later formula reconstruction.

Step_2+:

Composition materialization waves. Each wave materializes all binary/ternary formula nodes whose sources are already present in the visible trace before that wave starts.

Batch 2 column-plan lowering decision:

Lowering uses the parsed and normalized formula AST. The parser may accept top-level infix ` XOR ` at depth `0`, but the public column plan always renders flat functional expressions. Traverse the normalized tree by deterministic post-order DFS while preserving artifact argument order for first occurrence. Use private canonical structural keys for deduping only; do not expose those keys in the public DTO.

`Col_N` ids are assigned only to operation nodes. `Step_1` assigns columns to all unique required unary leaves in first-seen traversal order. `Step_2+` assigns columns wave by wave to every composition node whose sources are visible before the wave starts. Ties inside a wave use first-seen traversal order. Repeated equivalent subexpressions reuse the first materialized `Col_N`.

Do not algebraically simplify repeated operands. Expressions such as `XOR(Col_1,Col_1)`, `AND(Col_1,Col_1)`, `OR(Col_1,Col_1)`, `MAJ(Col_1,Col_1,Col_2)`, and `CHOICE(Col_1,Col_2,Col_2)` stay explicit when the formula produces them. `source_refs` may contain duplicates.

Root edge cases are strict in v1. A single unary-root formula is supported and materializes in `Step_1`. A bare root formula `IN` hard-fails because the public DTO requires a `root_column_id` and identity materialization needs a separate evidence decision. Formula constants hard-fail in v1; shift and rotate amounts are operator parameters, not formula constants.

`MAJ` and `CHOICE` remain single ternary materializations. `MAJ` uses symmetric canonical keys. `CHOICE` preserves selector, true-source, false-source order and is not lowered into smaller gates.

Canonical public expressions use no spaces, use only `IN` and `Col_N` source refs, normalize suffix operators to underscore form, normalize `ROTR` to `ROTL`, and use fused negated unary forms such as `NOT_SHL_7(IN)`. For commutative public expressions, render args in public source order: `IN`, then ascending `Col_N`. Preserve `CHOICE` argument order.

Pattern:

A public row/bit/slice relationship visible in the current trace. Patterns are concrete data, not prose labels.

Operation hypothesis:

The public operation proposed by the visible patterns. It is the operation-level grouping of supporting patterns and carries the exact expression, source columns, result column id, and evidence needed for materialization. Do not introduce a separate public grouping object unless an implementation needs one privately.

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

## Canonical Entry Input

The first native implementation has one canonical problem source:

```text
/home/enai/Projects/kaggle/nemotron-mrc/references/tonghuikang/investigations/bit_manipulation/problems.jsonl
```

Within the repository, refer to it as:

```text
references/tonghuikang/investigations/bit_manipulation/problems.jsonl
```

Each JSONL row is the entry input to the reasoner. The formula is not optional. It comes from the row's `chosen_formula` field and must always exist for rows accepted by the native reasoner.

Canonical row schema for accepted rows:

```python
@dataclass(frozen=True)
class BitInvestigationExample:
    row_id: str
    input_value: str  # 8-bit binary support-row IN
    output_value: str  # 8-bit binary support-row OUT


@dataclass(frozen=True)
class BitInvestigationProblem:
    id: str
    examples: tuple[BitInvestigationExample, ...]
    target_input: str  # parsed from artifact field "target"
    chosen_formula: str
    phase_label: str
    solved_phase: int | None
    original_prompt: str | None
    artifact_metadata: BitInvestigationMetadata


@dataclass(frozen=True)
class BitInvestigationMetadata:
    source_path: str
    line_number: int

    # Evaluation-only fields from the artifact. These must not enter public proof evidence.
    gold_answer: str | None
    prediction: str | None
    correct: bool | None
    validated_correct: bool | None
    formula_replay_error: str | None
```

Artifact field mapping:

- `id` -> problem id
- `examples[*].input_value` -> support-row `IN`
- `examples[*].output_value` -> support-row `OUT`
- `target` -> `target_input`
- `chosen_formula` -> known-correct formula input
- `phase_label` -> metadata for logs/debugging
- `solved_phase` -> metadata for logs/debugging
- `gold_answer` -> hidden evaluation-only answer; never public evidence
- `prediction` -> evaluation-only existing prediction; never public evidence
- `correct` -> acceptance/debug metadata
- `validated_correct` -> acceptance/debug metadata
- `formula_replay_error` -> acceptance/debug metadata

Accepted-row requirements:

- `id` is a non-empty string.
- `chosen_formula` is a non-empty string.
- `examples` is a non-empty list.
- every `input_value`, `output_value`, and `target_input` is exactly 8 binary characters.
- `formula_replay_error is None`.
- `validated_correct is True`.
- if present, `correct` must be `True`.
- if present, `prediction` and `gold_answer` must be 8-bit binary strings, but they remain evaluation-only fields.

The old artifact field is named `target`; the native reasoner must normalize it immediately to `target_input`. After input normalization, new DTO-facing code should not use `target` except when documenting this artifact-field mapping.

The public proof DTO must not expose `gold_answer`, `prediction`, `correct`, `validated_correct`, `formula_replay_error`, `source_path`, or `line_number`. These fields are loader/debug metadata only. Public support evidence comes from support rows, and the query-row answer comes from executing the root materialized column on `target_input`.

## Input Architecture

The input layer should be decoupled from proof construction.

Recommended responsibilities:

- `input.py` owns JSONL reading, row validation, artifact-field normalization, and deterministic problem selection.
- `formula.py` owns formula parsing and canonicalization after `chosen_formula` is loaded.
- `solver.py` receives a normalized `BitInvestigationProblem` and never reads JSONL directly.
- `dto.py` receives only normalized public/problem data plus structured proof artifacts.
- `rewrite_input.py` receives only the public proof DTO.

Recommended call graph:

```text
load_problem_rows(problems.jsonl)
  -> normalize row into BitInvestigationProblem
  -> build_bit_manipulation_proof_dto(problem)
  -> package_rewrite_input(dto)
```

The structured builder should not accept a separate formula argument in the first implementation. It should read `problem.chosen_formula` from the normalized input object:

```python
def build_bit_manipulation_proof_dto(problem: BitInvestigationProblem) -> BitProofDTO:
    ...
```

This keeps formula acquisition canonical while still decoupling file loading from proof construction.

The existing public integration path is slightly different from the internal builder path: `references/tonghuikang/reasoning.py` passes a `reasoners.store_types.Problem` object. The public `reasoning_bit_manipulation(problem)` API should accept that object, use `problem.id` to select and normalize the matching canonical investigation row from `problems.jsonl`, and then call the normalized internal builder. Internal tests may pass a `BitInvestigationProblem` directly.

## Logging And Error Handling

Unsupported or malformed input means hard fail for that problem. The reasoner should skip the problem entirely rather than emit a partial or weak public proof.

Hard fail means:

- no public proof DTO is emitted for the problem.
- no rewrite input is emitted for the problem.
- `reasoning_bit_manipulation(problem)` returns `None` for that problem-level API.
- the failure is represented as structured private/debug metadata in memory, and is persisted only when explicit debug/export mode is enabled.

The implementation should use typed internal failures rather than ad-hoc strings. Suggested shape:

```python
@dataclass(frozen=True)
class BitReasonerFailure:
    problem_id: str
    code: BitReasonerFailureCode
    stage: BitReasonerStage
    message: str
    details: dict[str, object]


BitReasonerFailureCode = Literal[
    "input_file_missing",
    "input_json_invalid",
    "input_schema_invalid",
    "input_not_validated_correct",
    "formula_missing",
    "formula_parse_error",
    "unsupported_operator",
    "unsupported_formula_shape",
    "formula_replay_mismatch",
    "column_plan_error",
    "source_policy_violation",
    "pattern_generation_error",
    "candidate_calculation_error",
    "validation_invariant_failed",
    "disclosure_validator_failed",
    "rewrite_input_packaging_failed",
]


BitReasonerStage = Literal[
    "input_load",
    "input_normalize",
    "formula_parse",
    "formula_replay",
    "column_plan",
    "pattern_generation",
    "candidate_calculation",
    "validation",
    "dto_build",
    "disclosure_validation",
    "rewrite_input",
]
```

Logging rules:

- Log `problem_id`, `stage`, `code`, and compact structured details.
- Do not log public-proof prose from the solver.
- Do not put private formula DAG node ids in public DTOs.
- Private debug/export records may include chosen formula and parser/debug details.
- Public skip behavior is all-or-nothing: a skipped problem has no public proof artifact.
- Batch runners may aggregate failures by code and stage.

Unsupported formula policy:

- unsupported operator -> hard fail / skip problem
- unsupported formula shape -> hard fail / skip problem
- source-policy violation -> hard fail / skip problem
- support-row replay mismatch -> hard fail / skip problem
- disclosure validator failure -> hard fail / skip problem

This policy replaces the earlier open question about returning weak partial proofs. The reasoner should prefer no proof over a proof that violates the new public-evidence philosophy.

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

Composition sources must be visible public sources from the trace at the start of the step. Legal public source refs are `IN` and already-visible `Col_N` columns, not inline formulas.

## Canonical Public Expressions

Every expression emitted in the proof DTO must use canonical public expression format.

Rules:

- shift and rotation amounts use underscore form: `SHL_1(IN)`, `SHR_4(IN)`, `ROTL_3(IN)`
- fused negated unary operations use `NOT_<OP>_<k>` form: `NOT_SHL_7(IN)`, `NOT_SHR_2(IN)`, `NOT_ROTL_5(IN)`
- `NOT(IN)` remains a direct unary form because there is no shifted or rotated child to fuse
- compositions use public source refs only: `XOR(Col_1,Col_2)`, `AND(IN,Col_1)`, `OR(Col_1,Col_4)`, `CHOICE(Col_1,IN,Col_3)`
- no public materialized expression should use nested unary spelling such as `NOT(SHL_7(IN))`
- no composition expression should contain an inline formula argument such as `XOR(SHL_1(IN),Col_2)`

Known formula input and public expression output are separate surfaces. The known formula may be parsed as a DAG using nested `NOT(...)` syntax, but the public column plan and proof DTO must emit the normalized fused expression for materialized unary columns.

## Public Step Flow

Every public materialization step follows the same conceptual flow:

```text
visible trace before step
  -> public pattern detection
  -> operation hypothesis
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

They operate over the visible trace and current frontier candidate/result values. They produce concrete facts that support the current hypothesis. They do not need to discover the entire formula globally, and they should not treat support-row `OUT` as the default target for intermediate columns.

Batch 3 target discipline:

- Step_1 pattern evidence compares `IN` with the current unary candidate/result value.
- Step_2+ pattern evidence compares visible operation sources with the current composition candidate/result value.
- Support-row `OUT` comparison belongs to validation, root outcome checks, diagnostic comparison records, and candidate-frontier composition evidence.
- Query rows may appear in calculation and final-answer paths, but they never contribute observed-output pattern evidence.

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

- `same_slice_equality`: same-position candidate/result slice equals the same-position `IN` slice
- `inverted_slice_equality`: same-position candidate/result slice equals the bitwise inverse of the same-position `IN` slice
- `shifted_slice_equality`: candidate/result slice equals a shifted or wrapped `IN` slice
- `inverted_shifted_slice_equality`: candidate/result slice equals the bitwise inverse of a shifted or wrapped `IN` slice
- `constant_region`: candidate/result fill-edge slice is consistently all `0`s or all `1`s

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

Exact Step_1 generation rules:

- Build a deterministic `UnaryBitMapping` from the public operator semantics before grouping evidence.
- Emit row/slice evidence by applying the mapping to every support row and comparing the expected candidate bit with the computed candidate bit.
- Merge adjacent compatible result bits into maximal contiguous public bit slices in descending public bit order.
- `SHL_k(IN)`: body `result b7..bk = source b(7-k)..b0`; right-edge fill `result b(k-1)..b0 = 0`.
- `SHR_k(IN)`: left-edge fill `result b7..b(8-k) = 0`; body `result b(7-k)..b0 = source b7..bk`.
- `NOT_SHL_k(IN)`: inverted body plus right-edge fill `1`.
- `NOT_SHR_k(IN)`: inverted body plus left-edge fill `1`.
- `ROTL_k(IN)`: shifted body plus wraparound shifted evidence; no fill-edge constant evidence.
- `NOT_ROTL_k(IN)`: inverted shifted body plus inverted wraparound evidence; no fill-edge constant evidence.

Step_2+ composition detectors should support operations over visible public sources:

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

- `truth_table_signature_pattern`: compactly states that the candidate/result bits match the truth table for the hypothesis operator
- `xor_difference_pattern`: for `XOR`, states that `result XOR source_a == source_b` and/or `result XOR source_b == source_a`
- `one_support_intersection_pattern`: for `AND`, states that result `1` bits are exactly where both sources are `1`
- `zero_support_intersection_pattern`: for `OR`, states that result `0` bits are exactly where both sources are `0`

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
  compute both orientations internally; emit the best orientation by default
  emit the reverse orientation only as diagnostic evidence when it adds missing branch coverage

AND(Col_a,Col_b):
  conditional_force_zero_pattern with condition=Col_b, condition_value=0
  conditional_follow_pattern with condition=Col_b, reference=Col_a, condition_value=1
  use the same symmetric-orientation policy as XOR

OR(Col_a,Col_b):
  conditional_follow_pattern with condition=Col_b, reference=Col_a, condition_value=0
  conditional_force_one_pattern with condition=Col_b, condition_value=1
  use the same symmetric-orientation policy as XOR

CHOICE(Col_selector,Col_true,Col_false):
  selector_split_pattern with the hypothesis selector, true-source, and false-source roles

MAJ(Col_a,Col_b,Col_c):
  consensus_pattern over the hypothesis source columns
```

Detector orientation is evidence metadata. It must not rewrite the public expression or change the Batch 2 public source ordering. For symmetric operators, tie-break equivalent evidence quality by public source order. `CHOICE` is not symmetric: preserve selector, true-source, false-source roles exactly and do not search swapped branches. `MAJ` emits one consensus record over the hypothesis source refs; each bit expects `1` when at least two sources are `1`, otherwise `0`.

Fallback generation rules:

- `truth_table_signature_pattern` is compact counts by observed source-bit tuple. For each tuple, record expected result bit, applicable count, match count, mismatch count, and affected rows/slices. Sort tuples lexicographically.
- `xor_difference_pattern` records `result XOR source_a == source_b` and/or `result XOR source_b == source_a` over support rows/bits.
- `one_support_intersection_pattern` records result-one, intersection-one, missing, and excess counts for `AND`.
- `zero_support_intersection_pattern` records result-zero, intersection-zero, missing, and excess counts for `OR`.
- Fallback evidence targets the candidate/result value. It should refer to support-row `OUT` only when validation or candidate-frontier composition evidence explicitly scopes an `OUT` comparison.

Batch 4 support-level policy:

Support levels are evidence-quality labels, not materialization gates. The old detector thresholds are reused as default coverage adequacy thresholds, but the formula-guided reasoner does not skip an on-formula materialization merely because pattern coverage is weak. Calculation and validation decide correctness; pattern support levels disclose how much public behavioral evidence the examples provide.

```python
MIN_APPLICABLE_BITS = 12
MIN_APPLICABLE_ROWS = 3
MIN_EXACT_ROWS = 1
```

- `MIN_APPLICABLE_BITS = 12` remains the default for behavioral Step_2+ branch evidence, capped by the maximum applicable bits for the current family or branch.
- `MIN_APPLICABLE_ROWS = 3` remains the default row-coverage threshold, capped by available support-row count.
- `MIN_EXACT_ROWS = 1` remains the minimum exact-row sanity floor.
- Old `MAX_EXCLUDED_ROWS = 1` is not a new support threshold. Mismatches are disclosed and cap pattern support at `diagnostic`.
- `direct` means required families/branches are present, capped coverage thresholds are met, at least one exact applicable row exists, and no mismatched bits are present.
- `partial` means the evidence is non-contradictory but incomplete, such as missing branch coverage, weak row/bit coverage, or ambiguous but visible rotate wrap evidence.
- `diagnostic` means the evidence is useful but insufficient or contradictory; any mismatched bit makes the record diagnostic.
- `fallback` means a fallback composition family is carrying the explanation. If a bundle relies on fallback because primary families are weak or absent, the bundle level is `fallback`, not `direct`.

For `XOR`, `AND`, and `OR`, both operation-required branches must be represented for `direct` bundle support. Missing condition-zero or condition-one coverage records the appropriate limitation code and lowers otherwise exact evidence to `partial`. For shifts, operation-defined fill-edge `constant_region` evidence can be direct. For rotates, constant-looking wraparound evidence is coincidental until proven by wrap mapping and should be marked `partial` or `diagnostic` with `coincidental_constant_possible`.

Batch 5 evidence compactness and exhaustiveness decision:

The public proof DTO uses replayable visible-trace deltas instead of full repeated table snapshots at every step. The initial table is reconstructed from public rows and the implicit `IN`/support-row `OUT` values. Each step records ordered `visible_columns_before` and `visible_columns_after`, and each materialization records a `VisibleTraceDelta` with the newly added `Col_N`, expression, support-row values, and computed query-row value.

The public DTO is still exhaustive where mechanical replay needs exhaustiveness. Every materialized candidate emits a full `ComputedColumn`; every support row and the query row emit `ComputedRowValue`; every computed row emits one `BitCalculation` for each public bit `b7..b0`; root comparison to support-row `OUT` is full-row and full-bit; and the final-answer path records the root column id, root expression, root computed query value, and final answer.

Pattern evidence is a compact evidence view over that full computation, not a second full computation matrix. Pattern records include complete coverage counts, supported rows, mismatched rows, non-applicable rows, and limitation codes, but they do not emit a `PatternBitEvidence` record for every row/bit when slice evidence already covers the bit. Emit `PatternBitEvidence` only for exceptions, boundary bits, mismatches, non-applicable bits, fallback tuple details, or facts not cleanly represented by slice summaries.

Caps for v1:

```python
MAX_PATTERN_SLICES_PER_FAMILY = 6
MAX_LOCAL_STRUCTURAL_EVIDENCE_PER_CANDIDATE = 6
```

Step_1 operation-defined body/fill/wrap slices are semantically required and should be emitted completely. Step_2+ pattern slice summaries are capped at `MAX_PATTERN_SLICES_PER_FAMILY` per evidence family. Select capped slices deterministically: direct/supporting slices first, wider slices first, stronger support level first, then row order, then descending public bit order. If slices are omitted because of the cap, record `omitted_slice_count` and `omitted_reason="slice_cap"` in coverage metadata.

Local structural evidence is optional and compact. Emit at most `MAX_LOCAL_STRUCTURAL_EVIDENCE_PER_CANDIDATE` local structural records per candidate, with the same deterministic ordering policy. Omitted local evidence is allowed when the computation and validation matrices remain complete, but omission due to caps must be counted.

`rewrite_input.py` receives a pruned structured view derived from the public DTO. It should include the locked final answer, final-answer path, column plan, materialization summaries, selected pattern bundles, selected slice summaries, support-level summaries, and validation summaries. It should not include full `BitCalculation` matrices by default. Full matrices remain in the public DTO for audit, replay, and disclosure validation. Private/debug artifacts may contain fuller visible snapshots, parser details, formula DAG details, canonical structural keys, raw unpruned evidence candidates, and pruning diagnostics, but they must stay `dto_kind="private"` and isolated from public proof DTOs and rewrite input.

Batch 6 validation-signal algorithm decision:

Validation signals are public summaries over public computation matrices. They are not formula-discovery evidence and they are not materialization gates. The solver computes every support-row and query-row value mechanically first; validation then summarizes public row/bit/slice facts about that computed candidate. A validation record may be weak, sparse, dense, redundant, or diagnostic while the candidate is still mechanically correct and materialized because it is on the formula-derived column plan.

Keep three validation domains separate:

- `LocalStructuralEvidence`: candidate-internal structure only. It reads the candidate/result values over support rows and does not compare against `OUT`.
- `ColumnComparison`: candidate/column comparisons against support-row `OUT`, prior visible columns, or same-frontier candidates.
- `CompositionEvidence`: anonymous formula-scoped composition over current candidate ids and/or visible public sources (`IN` or prior-step `Col_N`), with support-row `OUT` comparisons, but no future result column, future step, private formula node, or query-row `OUT` comparison.

The local structural families for v1 are:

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

`stable_matching_slice_to_out` and `stable_differing_slice_to_out` are not local structural families. They are comparison-slice relations because their meaning depends on support-row `OUT`. Put them under `ColumnComparison.slice_summary` or composition-evidence slice summaries, not under `LocalStructuralEvidence`.

Provisional v1 generation thresholds from preliminary real-artifact probes:

```text
constant_region:
  all support-row bits in the slice are 0, or all are 1
  any width allowed

sparse_region:
  one_count / total_bits <= 0.25
  any width allowed

dense_region:
  one_count / total_bits >= 0.75
  any width allowed

stable_slice_value:
  width >= 2
  distinct_value_count <= 2
  most_common_value_row_count >= min(3, support_row_count)

one_support_region:
  width >= 2
  0 < one_count <= max(2, total_bits // 8)

zero_support_region:
  width >= 2
  0 < zero_count <= max(2, total_bits // 8)
```

Selection policy:

- `constant_region` takes precedence over `stable_slice_value` for the same slice.
- Priority order is `constant_region`, then `sparse_region`/`dense_region`, then `stable_slice_value`, then `one_support_region`/`zero_support_region`.
- Within a priority tier, prefer wider slices first, then deterministic public bit-slice order.
- Suppress exact-same-slice duplicates across all local evidence families.
- Suppress strict sub-slices of an already selected slice within the same family unless later calibration proves the narrower slice adds materially useful rewrite or validation detail.
- Cap selected local structural records at `MAX_LOCAL_STRUCTURAL_EVIDENCE_PER_CANDIDATE = 6`.
- Count cap and suppression omissions in metadata; do not hide the fact that compact evidence was pruned.

Preliminary local-signal probes:

The first probe ran the broad thresholds on three accepted real problems: `00066667`, `000b53cf`, and `0ec17d2e`. It showed useful evidence like `SHL_1(IN)` having `constant_region b0 = 0`, `NOT(SHL_4(IN))` having `constant_region b3..b0 = 1111`, and `OR(ROTL_2(IN),NOT(SHR_1(IN)))` having `dense_region b7..b0` with density `0.786`. It also exposed a bad broad rule: `stable_slice_value` with only `distinct_value_count <= 2` emits almost every one-bit slice because one bit has at most two values. That rule is too noisy and must not be used unqualified.

The second probe ran refined rules on three new accepted problems: `0031df9c`, `004ef7c7`, and `00754598`. The refinement reduced noise while preserving useful records:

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

Concrete retained examples included `004ef7c7` `SHR_3(IN)` with `constant_region b7..b5 = 000`, `sparse_region b7..b1 density=0.232`, and `stable_slice_value b7..b4 distinct=["0000", "0001"]`; `004ef7c7` `NOT(SHL_3(IN))` with `constant_region b2..b0 = 111`, `dense_region b7..b0 density=0.750`, and `stable_slice_value b3..b0 distinct=["0111", "1111"]`; and `00754598` `SHR_2(IN)` with `constant_region b7..b6 = 00`, `sparse_region b7..b4 density=0.167`, and `stable_slice_value b7..b5 distinct=["000", "001"]`.

The third probe ran over all current accepted rows and parsed all formulas with zero parse failures:

```text
accepted problems parsed: 1579
operation-like materialized columns evaluated: 5348
parse failures: 0
```

Variant comparison:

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

Use variant C as the provisional default. It keeps useful single-bit density evidence while removing noisy one-bit support regions and exact-same-slice duplicates. Do not use variant D by default because suppressing single-bit density made local evidence too sparse.

Calibration loop required during implementation:

Convert the ad hoc probes into a repeatable calibration script or test harness. It should run over the full accepted artifact set, record aggregate detector outputs, and make threshold changes evidence-driven. The calibration loop must cover both this Batch 6 validation-signal detector set and the earlier Batch 3/4 pattern detectors.

For validation signals, report: total problems, parse failures, operation-like columns evaluated, records emitted per family, average selected records per column, empty local-evidence columns, cap omissions, overlap-suppression omissions, single-bit records by family, support-level distributions, root/non-root splits, representative examples, and formula/operator distributions for columns with no local evidence.

For pattern detectors, re-run comparable aggregate studies for Step_1 unary body/fill/wrap evidence, Step_1 shift-vs-rotate `constant_region` behavior, `XOR`/`AND`/`OR` branch coverage and detector orientation, `CHOICE` selector balance, `MAJ` consensus cases, fallback-family use, support-level assignments, `MAX_PATTERN_SLICES_PER_FAMILY = 6` omissions, and rewrite-pruned evidence size. The goal is not to tune pattern detectors until they always look strong; the goal is to understand whether they are honest, compact, representative, and useful for rewrite while preserving all public/private boundaries.

Batch 7 candidate-frontier composition evidence decision:

Candidate-frontier composition evidence is optional validation context for the current materialization wave. It is the structured replacement for the useful parts of old residual and complementarity summaries, but without search framing, prose justifications, future result ids, or private formula provenance. It computes an anonymous formula-adjacent composition over current `candidate_N` ids and already-visible public sources, then compares the anonymous composed support-row values to visible support-row `OUT`.

The private formula prior may scope which composition group is worth evidencing, but the public DTO must expose only the resulting row/bit/slice facts. V1 group selection is formula-adjacent only:

- after current-wave candidates are mechanically computed, inspect immediate formula parent nodes of those current candidates.
- emit `CompositionEvidence` only when every parent operand is available as current step-local `candidate_N`, visible `IN`, or prior-step visible `Col_N`.
- never try every operation over every candidate pair.
- never search all candidate pairs against `OUT` and emit the best-looking one.
- never emit off-formula contrast compositions or rejected alternatives.
- never expose private formula parent node ids, future result columns, or future steps.

Composition source kinds must include `IN` explicitly because `IN` is always visible and accepted artifacts contain formula-adjacent `IN + candidate` groups:

```python
CompositionSourceKind = Literal[
    "candidate",
    "visible_column",
    "input",
]
```

Use `ref_kind="input"` and `ref_id="IN"`. Do not model `IN` as a `Col_N`.

Composition scopes:

```python
CompositionScope = Literal[
    "candidate_frontier",
    "candidate_with_visible_source",
]
```

- `candidate_frontier`: all operands are current same-wave candidates, or the important evidence is the same-wave candidate group.
- `candidate_with_visible_source`: at least one operand is a current candidate and at least one operand is visible before the step, either `IN` or prior-step `Col_N`.

Binary grouping rules:

- `XOR`, `AND`, and `OR` candidate-candidate groups emit one anonymous record for the immediate parent operation.
- `XOR`, `AND`, and `OR` candidate-visible-source groups emit one anonymous record for the immediate parent operation, with visible sources allowed to be `IN` or prior-step `Col_N`.
- Same-wave candidate ids in `CompositionEvidence` never become legal materialization sources for one another.

Composition evidence emission is deterministic in v1. If an immediate formula-adjacent parent group has all operands available as current candidates or visible sources, emit its `CompositionEvidence` unless the `MAX_COMPOSITION_EVIDENCE_PER_STEP` cap prunes it. Do not use a subjective "useful enough" gate based on how well the anonymous composed value matches `OUT`; weak or mismatching evidence should be emitted with the appropriate support level when selected.

Ternary grouping rules:

- `CHOICE` preserves formula roles exactly: `selector`, `true_source`, `false_source`. Do not permute roles or search branch swaps.
- `MAJ` treats all operands as symmetric `majority_source` roles. Public source ordering for symmetric roles is `IN`, then ascending visible `Col_N`, then ascending `candidate_N`.
- Emit one ternary `CompositionEvidence` record when at least one operand is a current candidate and every operand is either current candidate, `IN`, or prior-step visible `Col_N`, unless the deterministic composition-evidence cap prunes it.

Composition evidence row/bit/slice records may include source values, composed values, support-row `OUT` values, XOR deltas, matching bits, differing bits, effect kinds, and compact slice summaries. They must not include query-row `OUT`, anonymous query-row values as a final-answer path, future result columns, future steps, private formula nodes, private parent ids, or formula provenance.

Composition evidence can be absent without weakening materialization. Materialization correctness is decided by source legality, computation, validation, pattern evidence, and root outcome. A missing composition record is at most a rewrite-context limitation.

Linking policy:

- `CompositionEvidence.evidence_id` uses global `CE_N` ids.
- `StepCandidateFrontierValidation.composition_evidence` owns the records for the current step.
- `ColumnValidation.composition_evidence_refs` lists the `CE_N` ids where that candidate appears in `source_refs`.
- If a later materialized column corresponds to the anonymous parent composition, the older `CE_N` remains prior frontier context only. It is not a source and not proof that the later column was already public.

V1 compactness cap:

```python
MAX_COMPOSITION_EVIDENCE_PER_STEP = 4
```

A read-only artifact probe over accepted formulas found:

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

If a future step has more than four formula-adjacent groups, select deterministically: root-adjacent parent groups first if privately knowable without public leakage, groups with more current candidates first, ternary groups before binary groups, then Batch 2 first-seen parent traversal order. Record `omitted_composition_evidence_count` and `omitted_reason="composition_evidence_cap"` without naming omitted future columns or private formula nodes.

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
  row_id = Row_1
  bit_slice = b7..b5
  source_values = {Col_1: 101, Col_2: 000}
  expected_result_value = 101
  matches = true

ColumnValidation row record:
  row_id = Row_1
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

## Operation Hypothesis

The new reasoner should collapse the old abstraction chain.

Old shape to avoid:

```text
detector_record -> pattern_claim -> operation_hypothesis -> candidate_seed -> candidate
```

New shape:

```text
patterns -> operation_hypothesis -> candidate_validation -> materialization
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
    source_refs: list[str]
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

`PatternEvidence` must enumerate the visible facts supporting the hypothesis. It should not merely name a family. It should record support-row source values, candidate/result target values, expected result values, relation enums, applicability, match flags, and missing/mismatched coverage. It should use `subject_ref` for the frontier candidate or materialized column that the evidence is about.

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
    source_refs: list[str]
    pattern_target_ref: str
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
    target_result_value: str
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
    target_result_slice: str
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
    target_result_bit: int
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
    target_result_bits_by_row: dict[str, int]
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
    target_result_slices_by_row: dict[str, str]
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

If a rotate wraparound slice happens to look constant on the support rows, do not emit it as `constant_region`. Emit the normal wraparound `shifted_slice_equality` or `inverted_shifted_slice_equality` record. When the wrap mapping is contradiction-free but has insufficient value diversity to disambiguate it from a fill edge, mark the support level `partial` and add `coincidental_constant_possible`; if any wrap bit mismatches or no valid wrap evidence is emitted, mark it `diagnostic`.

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
Rows/slices where Col_2 bit is 0: candidate/result follows Col_1.
Rows/slices where Col_2 bit is 1: candidate/result inverts Col_1.
```

For `SHL_1(IN)`, evidence should enumerate facts such as:

```text
candidate/result b7..b1 equals IN b6..b0 for each support row.
candidate/result b0 is constant 0 for each support row.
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
    source_refs=["Col_1", "Col_2"],
    pattern_bundles=[PatternEvidenceBundle(...)],
    pattern_evidence=[
        PatternEvidence(
                evidence_id="PE_1",
            step_id="Step_2",
            subject_ref="candidate_1",
            family="conditional_follow_pattern",
            operator_supported="XOR",
            expression="XOR(Col_1,Col_2)",
            source_refs=["Col_1", "Col_2"],
            pattern_target_ref="candidate_1",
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
                    target_result_value="10110000",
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
                            target_result_slice="10110000",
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
                evidence_id="PE_2",
            step_id="Step_2",
            subject_ref="candidate_1",
            family="conditional_invert_pattern",
            operator_supported="XOR",
            expression="XOR(Col_1,Col_2)",
            source_refs=["Col_1", "Col_2"],
            pattern_target_ref="candidate_1",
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
                    target_result_value="01001111",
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
    evidence_id="PE_1",
    step_id="Step_1",
    subject_ref="candidate_1",
    family="shifted_slice_equality",
    operator_supported="SHL_1",
    expression="SHL_1(IN)",
    source_refs=["IN"],
    pattern_target_ref="candidate_1",
    role_binding=PatternRoleBinding(...),
    coverage=PatternCoverage(...),
    branch_coverage=[PatternBranchCoverage(...)],
    row_evidence=[
        PatternRowEvidence(
            row_id="Row_1",
            source_values={"IN": "10110010"},
            target_result_value="01100100",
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
                    target_result_slice="0110010",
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
    evidence_id="PE_2",
    step_id="Step_1",
    subject_ref="candidate_1",
    family="constant_region",
    operator_supported="SHL_1",
    expression="SHL_1(IN)",
    source_refs=["IN"],
    pattern_target_ref="candidate_1",
    role_binding=PatternRoleBinding(...),
    coverage=PatternCoverage(...),
    branch_coverage=[PatternBranchCoverage(...)],
    row_evidence=[
        PatternRowEvidence(
            row_id="Row_1",
            source_values={"IN": "10110010"},
            target_result_value="01100100",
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
                    target_result_slice="0",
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
    source_refs: list[str]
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
  Row_1 = 00100000
  Row_2 = 00000000
  Row_3 = 00100000
  Row_4 = 00000000

LocalStructuralEvidence:
  family = constant_region
  subject_ref = candidate_1
  bit_slice = b7..b6
  observed_values_by_row = {Row_1: 00, Row_2: 00, Row_3: 00, Row_4: 00}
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

These families are candidate-internal. Do not include support-row `OUT` in `LocalStructuralEvidence`. Stable matching or stable differing slices against `OUT` are comparison evidence, not local structural evidence.

Constants remain evidence only. A constant slice inside `candidate_1` does not create a standalone `ZERO`, `ONES`, or `CONST_*` public materialized formula leaf in v1.

Comparison evidence is separate from computation validation. It can compare the computed candidate against:

- visible support-row `OUT`
- a prior visible public column
- another candidate in the same candidate frontier

For non-root candidates, comparison to `OUT` is diagnostic only. Mismatch with `OUT` does not invalidate the candidate. For the root candidate, comparison to `OUT` is required and must match every support row and bit.

Useful comparison-slice relations include:

- `full_row_match`: left and right values match for all bits in a support row.
- `full_row_differs`: left and right values differ in at least one bit.
- `stable_matching_slice_to_out`: a candidate/column slice matches support-row `OUT` consistently even when the full candidate does not.
- `stable_differing_slice_to_out`: a candidate/column slice differs from support-row `OUT` consistently and can support diagnostic rewrite context.
- `stable_matching_slice_to_visible_column`: a candidate/column slice matches a prior visible `Col_N` slice.
- `stable_differing_slice_to_visible_column`: a candidate/column slice differs from a prior visible `Col_N` slice.
- `same_frontier_exact_match`: two same-frontier candidates match on a full row or selected slice.
- `same_frontier_inverse_match`: two same-frontier candidates are bitwise inverses on a full row or selected slice.
- `same_frontier_low_xor_distance`: two same-frontier candidates have low XOR distance on selected rows or slices.

Same-frontier comparisons are useful only when they are compact and expose a stable relationship such as exact equality, bitwise inverse, low XOR distance, or repeated matching/differing slices. They must not make one same-wave candidate a legal materialization source for another same-wave candidate.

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
    slice_summary: list[SliceComparison]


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
    "candidate_with_visible_source",
]


CompositionSourceKind = Literal[
    "candidate",
    "visible_column",
    "input",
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
    relation: ComparisonSliceRelation


ComparisonSliceRelation = Literal[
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

Composition evidence is the operation-based version of this relationship data. It may combine candidate ids and visible public sources (`IN` or prior-step `Col_N`) with a formula-scoped private prior, but the public DTO must not name the future result column or future step that motivated the composition. This evidence should remain public and concrete. It should not introduce a private relationship ontology or formula-provenance fields.

## Materialization

Materialization records that a validated candidate has become a public column.

Materialization should record:

- step id
- step-local candidate id
- new public column id
- public expression
- operation kind
- source refs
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
    source_refs: list[str]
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
- operation hypothesis objects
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

Batch 8 rewrite input contract decision:

The rewrite boundary is split into three artifacts:

- `BitProofDTO`: exhaustive public proof DTO and replay/audit source of truth.
- `BitRewriteInput`: pruned public structured payload derived only from `BitProofDTO`.
- rewrite renderer/adapter: downstream text renderer that may use an LLM or a deterministic fallback.

`rewrite_input.py` owns only `BitRewriteInput` packaging. It does not call an LLM, does not generate natural-language proof prose, and does not decide the answer.

Canonical v1 rewrite input shape:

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

`final_answer` is the raw 8-bit binary string. `boxed_final_answer` is exactly `f"\\boxed{{{final_answer}}}"`. Both are locked before any rewrite/rendering.

`BitRewriteInput` intentionally omits `problem_id`. Public proof/debug artifacts may carry ids outside the payload, but the rewrite renderer and final CoT do not need the problem id.

The rewrite input includes support rows, query row, target input, ordered column plan, ordered step/materialization summaries, selected pattern bundles/slices, selected local structural/comparison/composition summaries, support-level summaries, validation summaries, cap/omission metadata, final-answer path, CoT-facing evidence packets, and a rewrite-validation contract.

The rewrite input excludes private formula DAG ids, private canonical structural keys, hidden/gold answers, problem id, query-row `OUT`, query-row comparison to `OUT`, raw debug metadata, full `BitCalculation` matrices by default, repeated full visible snapshots, rejected/off-formula candidate framing, old search/deduction fields, and natural-language proof prose.

Evidence ordering in rewrite input is deterministic: support rows in artifact order, column plan by ascending `Col_N`, steps by ascending `Step_N`, candidate-frontier composition summaries before materializations for their step, materializations by ascending `Col_N`, pattern bundles by deterministic evidence id/family order, compact slices by Batch 5 ordering, validation summaries by local/comparison/composition/root outcome, and final-answer path at the end as locked result context.

Rewrite pruning may reduce prompt size but must not mutate the proof DTO. It must preserve final-answer path, root equality status, validation failures, support levels, selected evidence ids, cap omission counts, and omitted reasons. Full public DTO remains the audit/replay/disclosure source of truth.

Final-answer immutability before packaging:

- `final_answer` is an 8-bit binary string.
- `final_answer == final_answer_path.computed_query_value`.
- `final_answer == root_column.computed_query_value`.
- `boxed_final_answer == f"\\boxed{{{final_answer}}}"`.
- root column matches every support-row `OUT`.
- no anonymous composition evidence is used as a final-answer path.

Batch 9 provisional CoT direction:

The final rendered markdown is called the CoT. It is the SFT training target, not an audit artifact. The CoT should mimic the public reasoning the solver followed from prompt-visible facts: initial truth table with only `IN` and support-row `OUT`, Step 1 pattern observations, candidates, evidence-based materialization decisions, materialized truth tables, Step 2+ composition observations, updated visible truth tables, root validation against support-row `OUT`, target evaluation, and exactly one boxed answer.

The CoT must not expose the problem id, artifact paths, `chosen_formula`, hidden/gold answers, predictions, validation metadata such as `validated_correct`, private formula DAG ids, private canonical keys, raw debug records, or formula provenance. It also should not expose raw DTO/evidence ids unless the rewrite contract explicitly maps them to local CoT aliases. The CoT may introduce public local names such as `Step 1`, `Candidate 1`, and `Col_1` when they are part of the displayed materialization trace.

The LLM rewrite should not invent why a column is materialized. `BitRewriteInput` should provide CoT-facing evidence packets derived from the public DTO: pattern family, source refs, subject refs, selected slices, branch coverage, support level, mismatch counts, selected row examples, omission metadata, root comparison status, and a prose intent. The LLM turns those packets into coherent prose. The detailed shape of these CoT evidence packets, the rewrite-dot prompt, and the exact template remain intentionally open for later refinement.

After optional LLM rewrite, rendered CoT must be non-empty markdown, must not be JSON-shaped, must contain exactly one authoritative `\boxed{...}` answer, and the boxed value must equal `BitRewriteInput.boxed_final_answer`. Substring-only answer mentions do not count, and conflicting answer renderings fail validation. V1 should avoid a separate strict `Answer:` line because `references/tonghuikang/reasoning.py` extracts from boxed answers.

The deterministic fallback CoT renderer belongs in the rewrite boundary, not in the proof DTO or procedural evidence core. It consumes `BitRewriteInput` and mechanically emits a fallback CoT with exactly one `\\boxed{answer}`. It should still follow the public solver-trace shape: initial truth table, evidence packets, candidates, materializations, visible computed tables, root validation, and target evaluation. It is a compatibility fallback because `references/tonghuikang/reasoning.py` expects `reasoning_bit_manipulation(problem)` to return text and extracts the answer from `\\boxed{...}`.

Public API decision for v1:

- `build_bit_manipulation_proof_dto(problem)` returns `BitProofDTO` for tests/debug/internal use.
- `build_bit_rewrite_input(dto)` returns `BitRewriteInput` for rewrite/rendering.
- `reasoning_bit_manipulation(problem)` returns markdown text with exactly one `\\boxed{answer}` when solved.
- `reasoning_bit_manipulation(problem)` returns `None` when proof construction, disclosure validation, or rewrite input packaging hard-fails.

Rewrite failure fallback policy:

- invalid proof, failed root validation, failed disclosure validation, or failed rewrite-input packaging returns `None`.
- optional LLM rewrite failures fall back to deterministic fallback CoT from `BitRewriteInput`.
- LLM rewrite failures include unavailable client, timeout, JSON-shaped output, missing required CoT step/materialization/evidence coverage, forbidden private/artifact language, omitted boxed answer, duplicate boxed answers, or changed answer.
- fallback never alters `final_answer` or `boxed_final_answer`.
- the LLM is never asked to repair a failed proof.

The exact CoT template is not settled. The preferred direction is constrained prompt-grounded public solver-trace markdown, not JSON and not an internal audit report. Section ordering, required section names, evidence density, CoT evidence-packet shape, and rewrite-dot prompt rules need a separate refinement pass before implementation.

The later LLM rewrite may say things like:

```text
Start from the visible IN/OUT truth table.
In Step 1, the slice evidence supports Candidate 1 -> Col_1 = SHL_1(IN), so materialize Col_1 and show its computed table.
In Step 2, the XOR branch evidence over visible columns supports Candidate 1 -> Col_3 = XOR(Col_1,Col_2), and the root column matches every support-row OUT.
Applying the materialized root path to the target input gives ...
```

The procedural reasoner should instead produce the structured data needed to support those sentences.

The final answer must be computed by code before rewrite. The LLM rewrite can explain the answer, but it must not choose or invent it.

## Artifact Policy

Keep artifact roles separate.

Normal `references/tonghuikang/reasoning.py` execution should not write proof/debug artifacts. It should write only final reasoning text for solved problems and update status/submission metadata. If `reasoning_bit_manipulation(problem)` returns `None`, normal execution skips the problem without writing public DTOs, rewrite inputs, private failures, or skip records.

Artifact export is explicit debug/batch tooling. The default is debug artifacts off. When enabled, use a repo-local root:

```text
references/tonghuikang/.tmp/bit-manipulation-reasoner/
```

The export layout separates public proof data, private debug data, status, and batch summaries:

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
          Step_N/
            step_dto.json
            visible_trace_before.json
            materializations.json
            pattern_evidence.json
            calculations.json
            validation.json
            visible_trace_delta.json
            frontier_composition_evidence.json  # Step_2+ only when emitted
    private/
      {problem_id}/
        failure.json
        formula_debug.json
        formula_dag.json
        solver_debug.json
        calibration_debug.json
        steps/
          Step_N/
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

`bit_proof_dto.json` is the authoritative complete public proof artifact. Public per-step files are derived views for inspection and calibration; they must not become a second source of truth.

Public proof artifacts may include visible trace state, public column plan, patterns, operation hypotheses, candidate validations, materialization steps, row/bit/slice evidence, query-row calculation, final-answer path, rewrite input, rendered CoT/fallback text, and render status. Public artifacts must not include `chosen_formula`, hidden/gold answers, prediction metadata, formula replay metadata, private formula DAG ids, canonical structural keys, query-row `OUT`, query-row comparison to `OUT`, or `dto_kind="private"` objects.

Private/debug artifacts may include the chosen formula, formula DAG, parser debug data, canonical structural keys, raw detector candidates, cap losers, raw calibration matrices, validation failures, hard-fail details, and stack traces. These artifacts are for development only.

The rewrite boundary must consume only validated public proof data. `rewrite_input.py`, optional LLM rewrite, deterministic fallback CoT rendering, and final `reasoning.py` output must never read or depend on private debug artifacts.

Explicit debug/batch skipped records belong in `skipped.jsonl`; they should include problem id, stage, code, compact message, and optional source line. A skipped problem must not get a public proof DTO or rewrite input. Batch failure summaries aggregate counts by failure code and stage.

## Old Internals Reuse Audit

The old `procedural_cot_reasoner` internals have been inspected as implementation research. The conclusion is surgical reuse: keep low-level semantics and detector math, but do not port old public architecture.

Primary reuse decisions:

- `core/bit_ops.py` and `core/bit_labels.py` can be copied or adapted closely into `bit_ops.py` because they are small, pure, and already encode exact 8-bit semantics and public bit-label conventions.
- `core/expressions.py`, `core/formula.py`, `core/dag.py`, and `core/evaluator.py` should be adapted into `formula.py` and `calculation.py`; they provide compact operator parsing, `ROTR -> ROTL`, `CH -> CHOICE`, recursive formula parsing, canonical keys, topological ideas, and exact batch evaluation.
- `private_solver/formula_replay.py` should be used only as a sketch for `column_plan.py`; it already materializes unary leaves and renders public `Col_N` expressions, but old one-composition-per-step replay must be replaced by materialization waves.
- `observation/slice_patterns.py` and `observation/detectors.py` contain reusable Step_1 slice mechanics and Step_2+ branch-family mechanics, but new `patterns.py` must run them formula-guided against on-formula candidate/result values rather than searching arbitrary visible columns against `OUT`.
- `candidates/evaluator.py` contains reusable comparison metrics for `validation.py`: Hamming distance, stable matching slices, XOR diff rows, residual summaries, redundancy summaries, and complementarity summaries. These must be split into local structural evidence, column comparisons, and composition evidence.
- `grounding/final_answer.py` provides the important invariant that the answer comes from a public materialized column. In the new reasoner the root column is known from the column plan, so final-answer validation is strict root-column support equality plus query-row computation.
- `contracts/validator.py` provides reusable validator style: uniqueness checks, reference integrity, and expression/source validation. The new `disclosure.py` must enforce the new DTO schema, `dto_kind` boundary, no query-row `OUT`, no private formula ids/canonical keys, no hidden/evaluation metadata, and no old prose fields.
- `rewrite/adapter.py` provides useful guardrail structure: reject empty or JSON-shaped output, preserve exact final answer, preserve required public coverage/order. New rewrite validation must use `BitRewriteInput`, require exactly one boxed answer, and avoid old problem-id/`Answer:`/candidate-decision requirements.
- `runner.py` and `runtime/executor.py` are useful only for explicit debug/export concepts such as path safety, JSON serialization, public/private artifact split, and batch summaries. Normal `reasoning.py` execution must not write artifacts.

Internals to avoid porting:

- old public DTO classes in `contracts/schemas.py`.
- old id families from `contracts/ids.py`, including `P*`, `C*`, `H*`, `S*`, `CP*`, `CR*`, `D*`, and `G*`.
- old claim/hypothesis/search orchestration in `observation/analyzer.py`, `observation/claim_builder.py`, `observation/unary_grouping.py` public outputs, and `candidates/planner.py`.
- old deduction architecture in `deduction/planner.py`, including materialize/reject decisions, ambiguity slots, rejected-candidate framing, and prose justifications.
- old pipeline and private-solver orchestration in `pipeline.py`, `runtime/adapter.py`, and `private_solver/solver.py`.
- old normal artifact-writing runner behavior.

Known corrections before adapting code:

- old `core/formula.py` loses fused negation because `FormulaNode` has no `negated` field; native parsing must preserve or deliberately normalize fused negated unary forms.
- old `core/dag.py` dedupes only leaves; native lowering needs private canonical structural-key dedup for equivalent operation subexpressions.
- old `core/step_rules.py` rejects `IN` as a Step_2+ source; native source policy explicitly allows visible `IN`, including expressions such as `XOR(Col_1,IN)`.
- old pattern detectors often compare against `OUT`; ordinary native pattern evidence compares public sources to the computed candidate/result, while `OUT` comparisons belong to validation/root/comparison evidence.
- old candidate code uses query-row names like `candidate_target_value`; native code should call this `computed_query_value` or `query_computed_value` because `target_input` is the query-row input, not the output.
- old rewrite code accepts `Answer:` lines and requires old public ids/problem id; v1 output should contain exactly one authoritative `\boxed{...}` and no problem id in final CoT.

The exhaustive per-file copy/adapt/reference/avoid table lives in `exploration.md`. Implementation should consult it before copying any old code.

## Test Matrix And Implementation Readiness

The first implementation should follow a tiered test matrix. The exact CoT section template and rewrite-dot prompt are intentionally deferred; they should not block scaffold, input, formula, column-plan, calculation, validation, disclosure, or fallback-answer work.

Tier 0 is scaffold/API smoke. It must create `reasoners/bit_manipulation/__init__.py` early because `references/tonghuikang/reasoning.py` already imports `reasoning_bit_manipulation`. API tests should verify that hard failures return `None`, normal `reasoning.py` compatibility maps `None` to `rule_unknown`, solved output contains exactly one `\boxed{...}`, and normal execution writes no DTO/debug artifacts.

Tier 1 is deterministic core unit coverage: canonical JSONL loading, `target -> target_input` normalization, deterministic id/limit selection, invalid-row hard fails, exact 8-bit operations, formula parsing/canonicalization, `ROTR -> ROTL`, `CH -> CHOICE`, top-level infix ` XOR ` normalization, fused negated unary forms, v1 hard-fails for bare `IN` and constants, stable `Col_N` numbering, wave grouping, deduping, repeated operands, and source-policy validation. New source-policy tests must explicitly allow Step_2+ expressions such as `XOR(Col_1,IN)` because `IN` is always visible; this intentionally differs from the old `procedural_cot_reasoner` test that rejected `XOR(Col_1,IN)`.

Tier 2 is artifact-backed integration coverage using canonical rows from `problems.jsonl`:

| Problem id | Purpose | Expected public path |
| --- | --- | --- |
| `0031df9c` | unary root `ROTL6(IN)` | `Step_1`, answer `00110100` |
| `00066667` | binary root `XOR(SHL1(IN),NOT(SHL7(IN)))` | `Step_1`, `Step_2`, answer `10010111` |
| `000b53cf` | ternary `CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))` | `CHOICE`, answer `01000011` |
| `01d894fb` | binary `AND(SHL2(IN),ROTL3(IN))` | `AND`, answer `11000000` |
| `004ef7c7` | nested multi-wave `OR(SHR3(IN),XOR(...))` | multiple waves, answer `11111111` |
| `01e395d0` | three-wave public trace | `SHR_4(IN)`, `ROTL_3(IN)`, `NOT_SHL_7(IN)`, `XOR(Col_2,Col_3)`, `OR(Col_1,Col_4)`, answer `01011101` |
| `0ec17d2e` | stress formula with reused subexpressions | root `Col_8`, answer `00111111` |

Tier 3 is DTO/disclosure/final-answer coverage: stable serialization, `dto_kind="public"`, rejection of nested `dto_kind="private"`, no query-row `OUT`, no future-column leakage, no private formula ids/canonical keys, no formula provenance or hidden-answer metadata, no prose fields, root equality on all support rows, and final answer derived from the public root column's query-row value.

Tier 4 is evidence and calibration coverage: Step_1 evidence families, Step_2+ behavioral families, fallback caps, candidate calculation matrices, local structural evidence suppression rules, candidate-frontier composition evidence including candidate-`IN` groups, `CHOICE`/`MAJ` role preservation, `MAX_COMPOSITION_EVIDENCE_PER_STEP = 4` cap accounting, and repeatable detector calibration reports over small and full accepted-problem samples.

Tier 5 is rewrite-input and fallback-rendering coverage only. Test `BitRewriteInput` ordering, rewrite pruning, locked final-answer preservation, deterministic fallback CoT with exactly one `\boxed{answer}`, and optional LLM rejection for JSON-shaped output, missing/duplicate/conflicting boxed answers, unknown aliases/raw ids, and forbidden private/artifact language. Full CoT template rendering remains deferred until the CoT contract batch resumes.

Because `references/tonghuikang/pyproject.toml` points default pytest discovery at `.claude`, verification must use explicit package-scoped commands from `references/tonghuikang/`:

```text
uv run --frozen pytest reasoners/bit_manipulation/tests -q
uv run --frozen ruff format reasoners/bit_manipulation
uv run --frozen ruff check reasoners/bit_manipulation
```

## Expected Public API

The package should eventually provide:

```python
def reasoning_bit_manipulation(problem: Problem) -> str | None:
    ...
```

This function is already expected by `references/tonghuikang/reasoning.py`.

Internally, the package should also expose a structured builder, for example:

```python
def build_bit_manipulation_proof_dto(problem: BitInvestigationProblem) -> BitProofDTO:
    ...
```

Expected behavior for the existing public API:

- build the proof DTO
- build `BitRewriteInput` from the validated proof DTO
- optionally render LLM CoT from `BitRewriteInput`, then validate it
- fall back to deterministic fallback CoT from `BitRewriteInput` if optional LLM rewrite is unavailable or invalid
- return reasoning text with `\boxed{answer}` when solved
- return `None` when the problem hard-fails and is skipped
- keep final answer strict as an 8-bit binary string

The proof builder gets the formula from `problem.chosen_formula`, which is loaded from the canonical `problems.jsonl` artifact. Formula discovery is outside this reasoner's responsibility.

## Validation Rules

A public proof should be accepted only when:

- the known formula reproduces every support example exactly
- the formula can be lowered into a strict public column plan
- Step_1 materializes every unary leaf needed by later reconstruction
- every Step_2+ materialized composition uses only public sources visible before that step starts: `IN` or prior-step `Col_N`
- every materialized public column is evaluated correctly on every support row
- every materialized public column is evaluated correctly on the query row
- every hypothesis is directly calculable from visible public source refs
- every materialization has public patterns and candidate validation
- every emitted composition-evidence record uses only support-row `OUT`, current candidate ids, and visible public sources (`IN` or prior-step `Col_N`); it does not name future result columns or future steps
- the final root column matches every visible `OUT` row
- the final boxed answer equals the root column computed query value
- the proof DTO contains no private formula-node ids
- the proof DTO contains no formula provenance details

A build-time validator should check these invariants before rewrite input packaging.

## Package Shape

The preferred package shape is intentionally small. The implementation plan is detailed in `implementation.md`; this section records the package shape at the research level.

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
  validation.py
  disclosure.py
  dto.py
  rewrite_input.py
  solver.py
  tests/
  plan/implementation.md
  plan/research.md
```

`__init__.py`:

Exports `reasoning_bit_manipulation(problem)` for `references/tonghuikang/reasoning.py`.

`input.py`:

Loads and validates `references/tonghuikang/investigations/bit_manipulation/problems.jsonl`, maps artifact field `target` to `target_input`, and returns normalized `BitInvestigationProblem` objects.

`errors.py`:

Defines typed hard-fail/skip errors, failure codes, stages, and structured failure payloads.

`bit_ops.py`:

Contains 8-bit helpers for unary transforms, binary ops, ternary ops, bit slices, XOR strings, and expression evaluation.

`formula.py`:

Parses and represents the known formula and formula DAG. These structures guide reconstruction but should not be dumped directly into the proof DTO.

`column_plan.py`:

Lowers the formula DAG into strict materialized columns and groups materializations into Step_1 and Step_2+ waves.

`trace.py`:

Owns public visible-trace state, source visibility, materialized-column updates, and replayable visible-trace deltas.

`patterns.py`:

Builds public pattern evidence for each current-step materialization using only the visible trace for that step.

`validation.py`:

Computes candidate values, row evidence, bit summaries, slice analysis, candidate-frontier composition evidence, query-row replay, and invariant checks.

`disclosure.py`:

Validates public/private boundaries before any rewrite input is packaged: no query-row `OUT`, no private formula-node ids, no future result ids in candidate-frontier composition evidence, canonical public expressions only, and final answer equals root computed query value.

`dto.py`:

Builds the proof DTO from public trace artifacts and validates disclosure rules.

`rewrite_input.py`:

Packages the validated proof DTO into `BitRewriteInput` for the later rewrite/rendering boundary. It should not generate natural-language proof prose itself and should not call an LLM. It locks both raw `final_answer` and `boxed_final_answer`, prunes selected evidence without mutating the proof DTO, and carries a `rewrite_contract` for downstream markdown validation.

`solver.py`:

Coordinates formula input, formula lowering, visible-trace reconstruction, pattern evidence generation, validation, and DTO construction.

## Dataflow

The intended end-to-end flow is:

```text
Problem
  -> parse support examples and query row
  -> load known-correct formula from problem.chosen_formula
  -> parse formula DAG
  -> lower formula DAG into public column plan
  -> initialize visible trace with support rows, OUT, and query row
  -> Step_1 unary materialization wave
  -> Step_2+ composition materialization waves
  -> root column query-row calculation
  -> proof DTO validation
  -> BitRewriteInput packaging
  -> optional validated LLM CoT or deterministic fallback CoT
  -> reasoning text with boxed answer
```

The per-step flow is:

```text
take visible trace before step
  -> identify all current-step materializations whose sources are visible
  -> run public pattern detectors for each operation
  -> build operation hypothesis
  -> calculate every candidate in the wave on every support row and query row
  -> build exhaustive validation for each candidate
  -> build candidate-frontier composition evidence across scoped same-step candidate groups when useful
  -> materialize candidates as Col_N columns
  -> append step data to proof DTO
  -> make all step columns visible together
```

The rewrite input receives only the public proof DTO. It does not receive formula provenance or raw debug output.

## Settled Implementation Decisions

Settled before the first implementation:

- The canonical formula source is `references/tonghuikang/investigations/bit_manipulation/problems.jsonl`.
- The formula field is `chosen_formula`; it is required for every accepted row.
- The artifact field `target` is normalized to `target_input` at input load time.
- Unsupported operators and unsupported formula shapes hard-fail and skip the problem entirely.
- `MAJ` and `CHOICE` remain single ternary materializations in v1 unless later evidence shows readability or rewrite quality requires decomposition.

Remaining research/exploration/implementation questions are tracked in `additional_checklist.md`.

## Initial Implementation Sequence

Recommended first build sequence:

1. Add the package surface with `reasoning_bit_manipulation(problem)`.
2. Add `input.py` for canonical `problems.jsonl` loading and `target` -> `target_input` normalization.
3. Parse the known formula into a small formula DAG.
4. Lower the formula DAG into a strict public column plan.
5. Group the plan into Step_1 unary wave and Step_2+ composition waves.
6. Build the visible trace from support rows and the query row.
7. Implement unary pattern evidence for Step_1 leaves.
8. Implement binary pattern evidence for `XOR`, `AND`, and `OR` composition waves.
9. Add ternary pattern evidence for `MAJ` and `CHOICE` once binary traces are stable.
10. Generate candidate validation for every materialized column over all support rows and the query row.
11. Generate slice analysis and per-bit summaries for every materialized column.
12. Build a proof DTO and validate disclosure/invariant rules.
13. Package deterministic rewrite input with the final `\boxed{...}` answer locked to the root computed query value.

The first implementation should prefer a narrow exact subset over a broad but noisy trace. Add operator families only when they can produce clean public patterns, exhaustive validation data, and reliable materialization evidence.
