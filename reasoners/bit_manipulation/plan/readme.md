# Bit Manipulation Reasoner Plan README

This directory contains the planning documents for the new native bit-manipulation proof reasoner.

The goal is to replace the old procedural reasoner architecture with a strict, structured, no-prose proof-data pipeline. The new reasoner receives a known-correct formula from the investigation artifact, reconstructs a public columnized proof trace, validates every materialized value over support rows and the query row, and packages structured data for a later rewrite layer.

## Current Session Progress

This session turned the earlier proof-design notes into a much more implementation-ready architecture. The work stayed in documentation and planning files; no implementation modules were created yet.

Main files updated during the session:

- `implementation.md`
- `research.md`
- `exploration.md`
- `nomenclature.md`
- `additional_checklist.md`
- `readme.md`

The research checklist now has these major design batches completed:

| Batch | Status | Main Outcome |
| --- | --- | --- |
| DTO schema finalization | Done | Canonical public DTO shape, row/value rules, ids, support levels, serialization, and `dto_kind` boundary. |
| Column-plan lowering | Done | Formula AST lowering, `Col_N` assignment, materialization waves, deduping, repeated operands, root edge cases, and public expression rendering. |
| Pattern-generation algorithms | Done | Formula-guided Step_1 and Step_2+ evidence algorithms, target discipline, branch evidence, fallback families, and no intermediate `OUT` target leakage. |
| Support-level policy | Done | `direct`, `partial`, `diagnostic`, and `fallback` semantics, threshold reuse, mismatch handling, missing branch handling, and coincidental-constant handling. |
| Evidence compactness and exhaustiveness | Done | Replayable visible-trace deltas, mandatory full computation matrices, compact evidence caps, and rewrite pruning boundaries. |
| Validation signal algorithms | Done | Local structural evidence families, provisional thresholds, real-artifact probes, variant C selection, and required detector calibration loop. |
| Candidate-frontier composition evidence | Done | Formula-adjacent anonymous composition evidence, `IN` source support, `CE_N` linking, cap policy, and artifact probe results. |
| Rewrite input contract | Done | `BitRewriteInput`, locked raw/boxed answer, rewrite boundary layering, deterministic fallback rendering, and public API compatibility. |
| CoT rewrite contract | Deferred | Final markdown is named CoT; high-level prompt-grounded solver-trace direction is settled, but the exact evidence packet shape and rewrite-dot prompt are intentionally skipped for now. |
| Artifact and debug policy | Done | Normal `reasoning.py` writes no DTO/debug artifacts; explicit debug/batch export uses a repo-local `.tmp/bit-manipulation-reasoner/` tree with separated public/private per-step artifacts and batch summaries. |
| Test matrix and implementation readiness | Done | Tiered test matrix, fixture rows, old-test reuse boundaries, explicit package-scoped pytest/ruff commands, and first build order are settled. |
| Old internals reuse audit | Done | Exhaustive per-file audit of `procedural_cot_reasoner` internals now maps what to copy, adapt, reference, or avoid for each new module. |

## Foundational Decisions

Canonical input source:

```text
references/tonghuikang/investigations/bit_manipulation/problems.jsonl
```

Settled input rules:

- Each accepted JSONL row is the entry input to the reasoner.
- `chosen_formula` is required for accepted rows.
- The artifact field `target` is normalized immediately to `target_input`.
- `target_input` means only the query-row `IN` value whose answer must be computed.
- Support rows have known public `IN` and known public `OUT`.
- The query row has known public `target_input` and no public `OUT`.
- `gold_answer`, `prediction`, `correct`, `validated_correct`, and `formula_replay_error` are private/debug metadata, not public proof evidence.

Settled package architecture:

- `input.py` loads and validates `problems.jsonl` into normalized `BitInvestigationProblem` objects.
- `solver.py` receives normalized problems and does not read JSONL directly.
- `formula.py` parses and canonicalizes `chosen_formula`.
- `column_plan.py` lowers private formula ASTs into public `ColumnPlanNode` schedules.
- `trace.py` owns public visible-trace state and replayable deltas.
- `patterns.py` generates structured public evidence for on-formula candidates.
- `calculation.py` mechanically computes every candidate over support rows and the query row.
- `validation.py` builds local structural evidence, comparisons, composition evidence, and root outcome records.
- `dto.py` owns public proof DTO structures and stable serialization.
- `disclosure.py` enforces public/private boundary and source-policy invariants.
- `rewrite_input.py` packages a validated public proof DTO into `BitRewriteInput` for rendering.
- `solver.py` returns boxed markdown text through the existing `reasoning_bit_manipulation(problem)` API when a proof can be built.

Settled hard-fail behavior:

- Unsupported operators hard-fail and skip the problem.
- Unsupported formula shapes hard-fail and skip the problem.
- Source-policy violations hard-fail and skip the problem.
- Formula replay mismatches hard-fail and skip the problem.
- Disclosure validator failures hard-fail and skip the problem.
- The reasoner emits no partial public proof for skipped problems.
- Opt-in debug/export mode may persist compact private `BitReasonerFailure` records; normal `reasoning.py` execution does not.
- Public API returns `None` for hard-failed/skipped problems.

Old reasoner reuse boundary:

- Reuse concepts from `references/tonghuikang/procedural_cot_reasoner/`, not the architecture.
- Reuse exact 8-bit bit operations, parser/canonicalization ideas, formula traversal ideas, source-policy validation ideas, detector-family semantics, candidate calculation concepts, XOR-diff metrics, local structural evidence concepts, final-answer invariants, and rewrite guardrail ideas.
- Do not port old solver architecture, old public DTO classes, public search/deduction layers, old search ids, rejected-candidate framing, or prose fields.
- Do not use old fields such as `relationship_text`, `mechanism_hint`, `transformation_note`, `search_hint`, `claim_summary`, `why_it_matches`, `fit_explanation`, `materialization_value`, or `symbolic_relation` in new public DTOs.
- See `exploration.md` for the exhaustive reuse audit. The safest near-direct ports are `core/bit_ops.py` and `core/bit_labels.py`; parser/evaluator/replay/detector code should be adapted; old DTO, claim, candidate-planner, deduction, pipeline, and normal runner architecture should be avoided.

## Batch 1 DTO Schema

Settled DTO rules:

- Use frozen dataclasses internally and explicit stable dict/list serialization at output boundaries.
- Do not add DTO versioning for v1.
- Every major DTO object has `dto_kind`.
- Public proof records use `dto_kind="public"`.
- Private/debug records use `dto_kind="private"` and must never enter public proof or rewrite payloads.
- Public row values are always 8-bit binary strings, never decimal or hexadecimal.
- Query row `output_value` is always `None`.

Canonical public root:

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

Key DTO decisions:

- `column_plan` is the public materialization schedule derived from the private formula DAG.
- `column_plan` is not formula provenance and must not expose private formula node ids.
- `ColumnPlanNode.source_refs` may include `IN` because `IN` is always visible.
- Same-wave candidates are not visible to one another until the next step.
- `OUT`, diff columns, private aliases, inline nested expressions, and private formula ids are never legal materialization sources.
- Candidate ids are step-local and reset each step.
- Stable public identity is the materialized `Col_N`.
- Evidence ids are globally unique within a proof DTO and use non-legacy prefixes such as `PE_N`, `PB_N`, `VE_N`, `CE_N`, and `CMP_N`.

Pattern family split:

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
```

## Batch 2 Column-Plan Lowering

Settled lowering rules:

- Lowering starts from a parsed and normalized formula AST, not ad hoc string matching.
- Parser may accept top-level infix ` XOR ` at depth `0`, but lowering converts it into normal `XOR(left,right)` AST form.
- Public DTO expressions always render flat functional form, never infix form.
- `CH` normalizes to `CHOICE`.
- `ROTR_k` normalizes to `ROTL_(8-k)%8`.
- Compact suffixes render with underscores, such as `SHL_1` and `ROTL_2`.
- Fused negated shift/rotate leaves render as `NOT_SHL_k(IN)`, `NOT_SHR_k(IN)`, and `NOT_ROTL_k(IN)`.
- Traverse with deterministic post-order DFS while preserving artifact argument order for first public occurrence.
- Use private canonical structural keys for equivalence and deduping only.
- Assign `Col_N` only to operation nodes, never to `IN`.
- `Step_1` materializes all required unary leaves.
- `Step_2+` materializes composition waves whose sources are visible before the step.
- A visible source is `IN` or an already materialized prior-step `Col_N`.
- Multiple independent composition nodes can materialize in one step.
- Same canonical subexpression reuses the first materialized `Col_N`.
- Repeated operands such as `XOR(Col_1,Col_1)` remain explicit and are not algebraically simplified.
- Bare root formula `IN` hard-fails in v1.
- Single-unary root formulas are supported.
- Formula constants hard-fail in v1.
- `MAJ` and `CHOICE` remain single ternary materializations in v1.

Important stress case documented:

```text
problem_id: 0ec17d2e
formula: AND(NOT(SHL4(IN)),OR(ROTL2(IN),NOT(SHR1(IN)))) XOR XOR(SHR1(IN),ROTL2(IN))
root_column_id: Col_8
computed query value: 00111111
```

The new wave plan reuses `ROTL_2(IN)`, materializes `NOT_SHR_1(IN)` and `SHR_1(IN)` separately because both appear, and groups independent ready compositions in the same step.

## Batch 3 Pattern Generation

Settled pattern rules:

- Pattern generation is formula-guided evidence reconstruction, not operation discovery.
- `patterns.py` explains the current on-formula candidate/result column.
- `patterns.py` must not search arbitrary source combinations or invent off-formula candidates.
- Ordinary pattern evidence targets the candidate/result value, not support-row `OUT`.
- Step_1 evidence compares `IN` with the unary candidate/result value.
- Step_2+ evidence compares visible operation sources with the composition candidate/result value.
- Support-row `OUT` comparison belongs to validation, root outcome, diagnostic comparison records, and candidate-frontier composition evidence.
- Query rows may appear in calculation/final-answer paths but never provide observed-output pattern evidence.

Step_1 decisions:

- Build a deterministic `UnaryBitMapping` from public operator semantics.
- Merge adjacent compatible bits into maximal contiguous public slices.
- `same_slice_equality` supports same-position `IN` bits.
- `inverted_slice_equality` supports `NOT(IN)` and same-position inversions.
- `shifted_slice_equality` supports `SHL_k`, `SHR_k`, and `ROTL_k` body/wrap mappings.
- `inverted_shifted_slice_equality` supports `NOT_SHL_k`, `NOT_SHR_k`, and `NOT_ROTL_k` body/wrap mappings.
- `constant_region` is evidence-only and only for fixed shift fill-edge bits in Step_1.
- Rotates need wraparound shifted evidence, not fill-edge constants.

Step_2+ decisions:

- `XOR(a,b)` emits follow evidence for condition `b=0` and invert evidence for condition `b=1`.
- `AND(a,b)` emits force-zero evidence for condition `b=0` and follow evidence for condition `b=1`.
- `OR(a,b)` emits follow evidence for condition `b=0` and force-one evidence for condition `b=1`.
- Symmetric binary operators compute both detector orientations internally, emit the best orientation by default, and emit reverse orientation only as diagnostic coverage when useful.
- `CHOICE` preserves selector, true-source, false-source roles exactly.
- `MAJ` emits one consensus pattern over the three hypothesis source refs.
- Fallback families are optional, capped, and used only when primary behavioral evidence is weak or absent.

## Batch 4 Support-Level Policy

Settled support levels:

```python
SupportLevel = Literal["direct", "partial", "diagnostic", "fallback"]
```

Threshold defaults reused as evidence-quality thresholds, not materialization gates:

```python
MIN_APPLICABLE_BITS = 12
MIN_APPLICABLE_ROWS = 3
MIN_EXACT_ROWS = 1
```

Policy decisions:

- `direct` requires required evidence/branches, adequate capped coverage, at least one exact applicable row, and zero mismatched bits.
- `partial` means contradiction-free but incomplete coverage.
- `diagnostic` means inspection-useful, insufficient, ambiguous, or contradictory.
- Any mismatched bit caps pattern support at `diagnostic`.
- `fallback` means fallback-family evidence is mechanically consistent but lower-preference than primary behavior evidence.
- Old `MAX_EXCLUDED_ROWS = 1` is not reused as an acceptance threshold.
- `XOR`, `AND`, and `OR` require both operation branches represented for direct bundle support.
- Missing condition-zero or condition-one branch coverage lowers otherwise exact primary evidence to `partial`.
- Shift fill-edge `constant_region` can be direct only when it matches operation-defined shift fill.
- Rotate slices that look constant across support rows are marked partial/diagnostic with `coincidental_constant_possible` rather than treated as shift evidence.

## Batch 5 Evidence Compactness And Exhaustiveness

Settled compactness rules:

- Public proof DTO uses replayable visible-trace deltas, not full repeated visible table snapshots at every step.
- Public trace is reconstructable from rows, column plan, and `VisibleTraceDelta` records.
- Every materialized candidate emits a full `ComputedColumn` matrix.
- Every support row and query row has `ComputedRowValue` for every materialized column.
- Every computed row value includes `BitCalculation` for each bit `b7..b0`.
- Root support-row comparison to `OUT` is full-row and full-bit.
- Final-answer path records root column id, root expression, root computed query value, and final answer.
- Pattern evidence is a compact evidence view over full computation, not a duplicate full matrix.

Evidence caps:

```python
MAX_PATTERN_SLICES_PER_FAMILY = 6
MAX_LOCAL_STRUCTURAL_EVIDENCE_PER_CANDIDATE = 6
```

Compactness decisions:

- Step_1 body/fill/wrap slices are semantically required and emitted completely.
- Step_2+ pattern slice summaries are capped per family.
- `PatternBitEvidence` is not emitted for every row/bit when slice evidence covers the bit.
- `PatternBitEvidence` is reserved for exceptions, boundary bits, mismatches, non-applicable bits, fallback tuple details, or facts not cleanly represented by slices.
- Cap omissions must be recorded with counts and reasons, such as `omitted_slice_count` and `omitted_reason="slice_cap"`.
- Private/debug artifacts may contain fuller matrices or snapshots, but must remain isolated with `dto_kind="private"`.
- `rewrite_input.py` receives a pruned structured view derived from the public DTO and does not mutate the public DTO.

## Batch 6 Validation Signal Algorithms

Settled validation domains:

- `LocalStructuralEvidence` describes candidate-internal structure only and must not compare to support-row `OUT`.
- `ColumnComparison` compares a candidate/column against support-row `OUT`, a prior visible column, or a same-frontier candidate.
- `CompositionEvidence` computes anonymous formula-scoped compositions over current candidates and visible public sources and compares to support-row `OUT` without naming future result columns.

Local structural families for v1:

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

Provisional local structural thresholds:

- `constant_region`: all support-row bits in the slice are `0`, or all are `1`; any width allowed.
- `sparse_region`: `one_count / total_bits <= 0.25`; any width allowed.
- `dense_region`: `one_count / total_bits >= 0.75`; any width allowed.
- `stable_slice_value`: `width >= 2`, `distinct_value_count <= 2`, and `most_common_value_row_count >= min(3, support_row_count)`.
- `one_support_region`: `width >= 2` and `0 < one_count <= max(2, total_bits // 8)`.
- `zero_support_region`: `width >= 2` and `0 < zero_count <= max(2, total_bits // 8)`.

Selection policy:

- Use variant C from the artifact probes as the provisional default.
- `constant_region` takes precedence over `stable_slice_value` for the same slice.
- Selection priority is `constant_region`, then `sparse_region`/`dense_region`, then `stable_slice_value`, then `one_support_region`/`zero_support_region`.
- Prefer wider slices first within a priority group.
- Suppress exact-same-slice duplicates across local evidence families.
- Suppress strict sub-slices within the same family unless calibration proves the narrower slice is materially better.
- Preserve one-bit sparse/dense evidence, but suppress one-bit `stable_slice_value` and one-bit support-region noise.

Real-artifact validation probes documented:

- First probe used `00066667`, `000b53cf`, and `0ec17d2e`.
- Second probe used `0031df9c`, `004ef7c7`, and `00754598`.
- Full accepted-set probe parsed `1579` accepted formulas with `0` parse failures and evaluated `5348` operation-like materialized columns.
- Variant C selected `15983` public records, averaged `2.989` selected records per column, had `467` empty columns, and removed single-bit support-region records.
- Variant D was rejected as too sparse because empty local-evidence columns rose to `1294`.

Implementation-time calibration loop required:

- Run detector definitions over the full accepted artifact set before locking thresholds.
- Report records per family, selected records per column, empty local-evidence columns, cap omissions, overlap-suppression omissions, single-bit record counts, support-level distributions, root/non-root splits, examples per family, and rewrite payload size impact.
- Calibrate Batch 3 pattern detectors as well as Batch 6 validation-signal detectors.

## Batch 7 Candidate-Frontier Composition Evidence

Settled composition-evidence rules:

- Candidate-frontier composition evidence is optional public validation context for the current materialization wave.
- It computes anonymous formula-adjacent compositions over current `candidate_N` ids and already-visible public sources.
- It compares anonymous composed values to visible support-row `OUT` only.
- It is not formula search, not a materialization rule, and not a final-answer path.
- It must not expose future result `Col_N`, future `Step_N`, private formula parent ids, private formula node ids, formula provenance, rejected/off-formula alternatives, query-row `OUT`, or anonymous query-row answer paths.

Formula-adjacent v1 selection:

- Inspect only immediate formula parent nodes of current-wave candidates.
- Emit `CompositionEvidence` only when all operands are current step-local `candidate_N`, visible `IN`, or prior-step visible `Col_N`.
- Do not enumerate all candidate pairs.
- Do not enumerate all operators.
- Do not choose best-looking anonymous compositions by `OUT`.
- Do not emit rejected/contrast anonymous compositions.

Source and scope decisions:

```python
CompositionSourceKind = Literal[
    "candidate",
    "visible_column",
    "input",
]

CompositionScope = Literal[
    "candidate_frontier",
    "candidate_with_visible_source",
]
```

Cap and probe decision:

```python
MAX_COMPOSITION_EVIDENCE_PER_STEP = 4
```

Read-only artifact probe results:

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
IN + candidate groups: 11
```

## Batch 8 Rewrite Input Contract

Settled rewrite boundary:

```text
BitProofDTO
  -> disclosure validation
  -> BitRewriteInput
  -> optional LLM CoT renderer
      -> if valid: return CoT markdown
      -> if unavailable/invalid: return deterministic fallback CoT
```

Three distinct objects:

- `BitProofDTO`: exhaustive public proof and replay/audit source of truth.
- `BitRewriteInput`: pruned public structured payload derived from `BitProofDTO`.
- Rewrite renderer/adapter: downstream component that turns `BitRewriteInput` into markdown text, optionally using an LLM.

Canonical rewrite input shape:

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

Rewrite decisions:

- `rewrite_input.py` owns structured packaging only.
- `rewrite_input.py` does not generate proof prose, call an LLM, or decide the answer.
- `BitRewriteInput` intentionally omits `problem_id`; debug/export paths may carry ids outside the payload, but the rewrite renderer and final CoT do not need the problem id.
- `final_answer` is the locked raw 8-bit binary answer.
- `boxed_final_answer` is exactly `f"\\boxed{{{final_answer}}}"`.
- Rewrite input includes rows, target input, ordered column plan, ordered steps, materialization summaries, selected evidence summaries, validation summaries, final-answer path, cap/omission metadata, and rewrite contract.
- Rewrite input excludes private formula ids, canonical structural keys, hidden/gold answers, query-row `OUT`, debug metadata, full bit matrices by default, full repeated visible snapshots, rejected/off-formula framing, old search/deduction fields, and natural-language proof prose.
- Rewrite pruning never mutates `BitProofDTO`.
- Rewrite pruning must preserve final-answer path, root equality, validation failures, support levels, evidence ids, omission counts, and omitted reasons.
- `references/tonghuikang/reasoning.py` expects `reasoning_bit_manipulation(problem)` to return `str | None` and extracts from `\boxed{...}`.
- The v1 public API should return markdown text with exactly one boxed answer when solved.
- Deterministic fallback CoT belongs in the rewrite boundary as fallback, not in the proof DTO or evidence-generation core.
- Proof construction, disclosure validation, or rewrite-input packaging failure returns `None`.
- Optional LLM failures fall back to deterministic fallback CoT from valid `BitRewriteInput`.
- Never ask an LLM to repair a failed proof.
- Never let rewrite alter the locked answer.

The exact CoT template, evidence-packet shape, and rewrite-dot prompt were intentionally left open and deferred. The artifact/debug policy batch settled the export layout and strict public/private isolation rules.

## Cleanup And Verification Done

Verification and cleanup performed during this session:

- Removed a stale `summary.md` reference from this README after confirming no plan summary file exists.
- Corrected stale guidance that local structural evidence selection should prioritize root-relevant comparison structure; local structural evidence now follows Batch 6 local selection rules.
- Removed or corrected stale `IN is not a legal Step_2+ source` guidance.
- Removed or corrected stale `Step_2+ uses visible Col_N only` guidance.
- Removed or corrected stale ordinary pattern-evidence fields such as `support_output_ref` and `observed_out_*` where the target is candidate/result value.
- Moved `stable_matching_slice_to_out` and `stable_differing_slice_to_out` out of local structural evidence and into comparison evidence.
- Replaced stale `candidate_with_visible_column` wording with `candidate_with_visible_source` because `IN` is visible.
- Corrected active DTO sketches to use `source_refs` instead of old `source_column_ids` fields.
- Removed stale `SliceValidationSummary` references in favor of `SliceComparison` with `ComparisonSliceRelation`.
- Verified Batch 1-8 decision anchors across `implementation.md`, `research.md`, `exploration.md`, `nomenclature.md`, and `additional_checklist.md`.

## Current Status

The planning layer now has:

- a canonical input source and normalized row vocabulary.
- a hard-fail unsupported-problem policy.
- a module-level implementation plan.
- a zero-legacy-code reuse boundary.
- canonical public DTO and rewrite-input contracts.
- deterministic column-plan lowering decisions.
- formula-guided pattern-generation rules.
- support-level semantics and threshold defaults.
- evidence compactness/exhaustiveness rules.
- validation-signal detector defaults and calibration requirements.
- candidate-frontier composition evidence rules.
- public API/rewrite boundary decisions.
- a current checklist with completed research batches and remaining open work.

Current open work:

```text
Implementation scaffold and actual code buildout
```

Implementation should follow the test-driven phase plan in:

```text
references/tonghuikang/reasoners/bit_manipulation/plan/phased_implementation/README.md
```

Recently settled: artifact/debug export is opt-in, normal `reasoning.py` writes no DTO/debug artifacts, public/private artifacts are separated under `references/tonghuikang/.tmp/bit-manipulation-reasoner/`, public per-step artifacts are derived from the authoritative `bit_proof_dto.json`, private per-step artifacts may contain formula/debug internals, skipped problems write records only in explicit debug/batch mode, and rewrite input must never read private debug artifacts.

Also recently settled: the test matrix is tiered. Tier 0 covers scaffold/API smoke, Tier 1 deterministic core units, Tier 2 artifact-backed integration fixtures (`0031df9c`, `00066667`, `000b53cf`, `01d894fb`, `004ef7c7`, `01e395d0`, `0ec17d2e`), Tier 3 DTO/disclosure/final-answer invariants, Tier 4 evidence/calibration, and Tier 5 rewrite-input plus deterministic fallback guardrails. Exact CoT template tests stay deferred until the CoT contract resumes.

Also recently settled: old internals have been audited exhaustively. Implementation should start by copying/adapting pure `bit_ops` and bit-label helpers, then parser/evaluator/formula replay pieces, then formula-guided detector math. It should not port old public DTOs, old ids, old claim/hypothesis objects, candidate ranking, deduction planner, pipeline, or normal artifact-writing runner behavior. The native `OperationHypothesis` name is retained as a fresh structured descriptor, not as a port of the old hypothesis object.

Verification must use explicit package targets from `references/tonghuikang/` because default pytest discovery points at `.claude`:

```text
uv run --frozen pytest reasoners/bit_manipulation/tests -q
uv run --frozen ruff format reasoners/bit_manipulation
uv run --frozen ruff check reasoners/bit_manipulation
```

Remaining open design areas after that:

- implementation scaffold and actual code buildout.
- deferred exact CoT template/evidence packet/rewrite-dot prompt work.

## File Guide

### `research.md`

Main design document.

It defines the intended public proof architecture:

- central objective and non-goals.
- canonical input source and accepted-row schema.
- public/private boundaries.
- column plan and source legality.
- supported public operation surface.
- Step_1 and Step_2+ pattern evidence policy.
- support-level policy.
- evidence compactness policy.
- validation layers and detector calibration.
- candidate-frontier composition evidence.
- materialization and visible trace deltas.
- final-answer path.
- rewrite input and rewrite-layer boundaries.
- high-level package shape and implementation sequence.

Read this first when deciding what the new reasoner is supposed to do.

### `implementation.md`

Concrete module and build-plan document.

It turns the research plan into module responsibilities for:

- `input.py`
- `errors.py`
- `bit_ops.py`
- `formula.py`
- `column_plan.py`
- `trace.py`
- `patterns.py`
- `calculation.py`
- `validation.py`
- `disclosure.py`
- `dto.py`
- `rewrite_input.py`
- `solver.py`

It also contains the Batch 1-8 implementation decisions, constants, invariants, first implementation sequence, and seed test plan.

Use this when starting actual code implementation.

### `exploration.md`

Old-reasoner exploration notes.

It records what was learned from `procedural_cot_reasoner/` and which concepts are worth reusing. It is not the implementation spec. It exists to prevent rediscovering old decisions while preserving the new architecture boundary.

Use it when checking old source modules for reusable parser ideas, detector semantics, thresholds, rewrite guardrails, integration expectations, or test cases. It now includes an exhaustive per-file reuse audit with copy/adapt/reference/avoid classifications and target new modules.

### `nomenclature.md`

Canonical vocabulary document.

It defines naming for public rows, proof DTOs, column plans, candidates, evidence, validation, composition evidence, rewrite input, locked answers, and public/private boundaries.

Use this when naming fields or updating docs.

### `additional_checklist.md`

Open-work checklist.

Completed research batches are checked off through artifact/debug policy, test matrix readiness, and old-internals reuse audit. The active open work is implementation scaffold and code buildout; exact CoT template work remains deferred.

Use this to drive the next design or implementation sessions.

### `readme.md`

This file.

It summarizes what changed in the current planning session and explains how to navigate the plan directory.
