# Bit Reasoner Nomenclature

This document defines the vocabulary for the native bit-manipulation reasoner docs and DTOs.

The goal is to avoid overloaded names, especially `target`, and to keep the public proof artifact aligned with the later LLM rewrite layer. The solver may use the known formula privately as a prior, but the public DTO should expose only current visible evidence, current frontier candidates, computation, validation, and materialization.

## Core Row Terms

Support row:

An example row with known `IN` and known `OUT`. Support rows are the only rows that can provide observed output evidence.

Query row:

The additional row whose answer must be computed. It has known `IN` and unknown `OUT`. When referencing old code, this may be called `query_row` (old target row).

Target input:

The 8-bit `IN` value in the query row. Reserve `target_input` for this value only.

Gold answer:

The hidden correct `OUT` value for the query row. It is not available to the public proof and must not be used as evidence.

Computed query value:

The value produced by a candidate or materialized column on the query row. This is not an observed value and must not be compared to `OUT` during public validation.

## Output Terms

Support output:

The visible `OUT` value on a support row.

Observed output value:

The concrete support-row output value used in validation or explicit support-row `OUT` comparison evidence. Use field names such as `observed_out_value`, `observed_out_slice`, and `observed_out_bit` only when the compared value is support-row `OUT`; ordinary pattern evidence targets the candidate/result value.

Expected result value:

The value predicted by an operation, relation, or detector pattern on a support row. Use field names such as `expected_result_value`, `expected_result_slice`, and `expected_result_bit`.

Output reference:

The public right-side reference for support-row comparisons. Use `support_output_ref = "OUT"` or `comparison_ref = "OUT"` when the compared value is support-row `OUT`.

## Candidate And Materialization Terms

Column plan:

The public materialization schedule derived from the private formula DAG. It lists the `Col_N` columns to create, their `Step_N`, public expression, public operator, public source refs, and root-column marker. It is allowed in the public proof DTO because it is a visible columnized proof schedule, not formula provenance. It must not include private formula DAG node ids or explain how the formula was found.

Column plan node:

One public column materialization entry in the column plan. Use `ColumnPlanNode`, not `PlannedColumn`, because public DTO-facing docs should avoid `planned_*` language. A column plan node may source from `IN` because `IN` is always part of the visible trace. It may also source from already-visible `Col_N` columns. It must not source from `OUT`, same-wave candidates, private aliases, diff columns, or inline nested expressions.

Materialization wave:

A set of `ColumnPlanNode` entries whose sources are all visible before the step starts. Multiple independent columns can materialize in one wave. Columns created inside the wave become visible only after the wave completes.

Canonical structural key:

A private formula-equivalence key used for deterministic deduping of repeated subexpressions. It may normalize operator names, suffixes, `ROTR`, `CH`, and commutative argument order. It must not appear in public proof DTOs or rewrite input.

Public source order:

The deterministic source-ref order used when rendering commutative public expressions: `IN` first, then public columns by numeric `Col_N`. `CHOICE` does not use public source sorting because selector, true-source, and false-source positions are semantic.

Fused negated unary leaf:

A public Step_1 unary expression that combines `NOT` with a direct shift or rotate from `IN`, such as `NOT_SHL_4(IN)` or `NOT_SHR_1(IN)`. The inner shift/rotate is not automatically materialized as a separate column unless it appears independently elsewhere in the formula.

Pattern target:

The candidate/result value being explained by pattern evidence. For Step_1, the pattern target is the unary candidate/result value derived from `IN`. For Step_2+, the pattern target is the composition candidate/result value derived from visible sources. Do not use support-row `OUT` as the default pattern target for intermediate columns.

Unary bit mapping:

A deterministic mapping from each result bit in a Step_1 unary candidate to either an `IN` source bit, an inverted `IN` source bit, a fixed fill value, or a wraparound source bit. This mapping drives `same_slice_equality`, `inverted_slice_equality`, `shifted_slice_equality`, `inverted_shifted_slice_equality`, and `constant_region` evidence.

Detector orientation:

The evidence-only assignment of condition/reference roles for symmetric binary operators such as `XOR`, `AND`, and `OR`. Orientation can affect branch coverage, but it must not rewrite the public expression or change public source order.

Coverage adequacy:

The support-level decision about whether a pattern record has enough applicable rows, applicable bits, and exact rows for its family or branch. Coverage adequacy is capped by operation geometry, so narrow unary fill regions are not forced to meet a 12-bit behavioral threshold.

Required branch coverage:

The set of operation-specific branches needed for direct primary support. For example, `XOR`, `AND`, and `OR` need both condition-zero and condition-one behavioral branches represented for a direct bundle.

Coincidental constant:

A support-row slice that looks constant because of the available examples rather than because the operation defines a fill edge. This is especially risky for rotate wraparound slices. Mark it partial or diagnostic instead of treating it as direct `constant_region` evidence.

Replayable visible trace:

The full public trace reconstructed from initial rows plus ordered `VisibleTraceDelta` records. Prefer this over storing full repeated table snapshots in every public step.

Visible trace delta:

The public step-local record of a newly materialized column: added `Col_N`, expression, visible columns before/after, support-row values, and computed query-row value. It must not contain private formula ids or hidden query-row `OUT`.

Computation matrix:

The exhaustive per-row, per-bit mechanical calculation for a materialized candidate or column. In v1 every materialized column has full support-row and query-row `ComputedRowValue` records, and every row has `BitCalculation` records for bits `b7..b0`.

Pattern evidence view:

A compact public evidence view over the computation matrix. It may use slices, summaries, coverage counts, and exception bit records instead of duplicating every covered row/bit calculation.

Rewrite evidence view:

The pruned structured payload sent to the later rewrite layer. It is derived from the public DTO and keeps the locked final answer, column plan, selected evidence, validation summaries, and CoT-facing evidence packets, but omits full computation matrices by default.

Rewrite input:

The concrete public structured payload produced by `rewrite_input.py` from a validated `BitProofDTO`. Use `BitRewriteInput` for the v1 DTO name. It is not the exhaustive proof DTO and not markdown. It contains selected public evidence, final-answer path, locked raw and boxed final answer, validation summaries, CoT-facing evidence packets, and a rewrite contract.

Rewrite renderer:

A downstream adapter that consumes `BitRewriteInput` and returns CoT markdown text. It may call an LLM or use deterministic fallback rendering. It is outside the proof DTO and evidence-generation core.

CoT:

The final markdown chain-of-thought style training target for SFT. It is rendered from `BitRewriteInput` and should mimic the public reasoning trace followed by the solver: initial truth table with only prompt-visible `IN` and `OUT`, step-local pattern observations, candidate introduction, evidence-based materialization decisions, materialized truth tables, root validation, target evaluation, and exactly one boxed answer. It is not a DTO, not a debug artifact, and not an audit transcript. It must not include problem ids, hidden answers, artifact metadata, private formula provenance, raw DTO/evidence ids, or private/debug-only identifiers. It may use local public reasoning names such as `Step 1`, `Candidate 1`, and `Col_1` when those names are introduced inside the CoT.

CoT evidence packet:

A CoT-facing structured evidence summary derived from public DTO evidence. It gives the rewrite layer enough plain data to turn a detector or validation record into rigorous prose: family, subject column/candidate, source refs, bit slices, branch coverage, support level, mismatch counts, selected row examples, omission metadata, and a prose intent such as explaining a unary shift, inverted shift, XOR branch behavior, selector split, majority consensus, or root match. It is still structured data, not prose.

CoT alias map:

The presentation mapping from DTO/internal refs to local CoT names. For example, a materialization may be shown as `Candidate 1 -> Col_1`, then later referenced as `Col_1`. The map may hide raw evidence ids and DTO-only references while preserving public step order, materialized expressions, source visibility, and final-answer path.

Deterministic fallback CoT:

Mechanical fallback CoT rendered from `BitRewriteInput` when optional LLM rewrite is disabled, unavailable, or invalid. It should list the initial prompt-visible truth table, step-local evidence packets, candidates, materialization reasons, materialized truth tables, root final path, target evaluation, and exactly one boxed answer. It must not introduce facts absent from `BitRewriteInput` and must not expose private/debug data.

Locked final answer:

The raw 8-bit binary `final_answer` computed by code from the public root column's query-row value before any rewrite. It must equal the root column `computed_query_value` and the `final_answer_path` value. Neither LLM rewrite nor fallback rendering may change it.

Boxed final answer:

The exact public answer rendering `\\boxed{final_answer}` derived from the locked raw final answer. `reasoning.py` extracts submissions from this syntax, so rendered markdown must contain exactly one authoritative boxed final answer.

Rewrite contract:

Structured public validation data carried by `BitRewriteInput` for checking rendered CoT. It can require step order, candidate/materialization coverage, required expression coverage, required evidence-family coverage, root-column validation coverage, target-evaluation coverage, and exact boxed answer preservation. It should not require raw DTO/evidence ids to appear in the CoT unless those ids are intentionally exposed as local CoT aliases. It must not contain private formula ids or old search/deduction ids.

Evidence cap:

A deterministic maximum on compact evidence records, such as `MAX_PATTERN_SLICES_PER_FAMILY = 6` or `MAX_LOCAL_STRUCTURAL_EVIDENCE_PER_CANDIDATE = 6`. Caps affect evidence presentation only; they do not remove mandatory computation or validation facts from the public DTO.

Local structural evidence:

Public candidate-internal validation evidence derived from a computed candidate/column matrix. It describes facts such as constant slices, sparse slices, dense slices, stable low-cardinality slices, and concentrated one/zero support regions. It must not compare the candidate to support-row `OUT`; any `OUT` relationship belongs to comparison evidence.

Column comparison:

Public validation evidence comparing a computed candidate or materialized column against support-row `OUT`, a prior visible `Col_N`, or another same-frontier candidate. Non-root comparison to support-row `OUT` is diagnostic-only. Root comparison to support-row `OUT` is mandatory and must match every support row and bit.

Same-frontier comparison:

A diagnostic comparison between two candidates in the same current materialization wave, before either candidate becomes a public `Col_N`. It may expose exact matches, inverse matches, low XOR distance, or stable matching/differing slices. It never makes one same-wave candidate a legal source for another same-wave materialization.

Residual signal:

Structured comparison evidence derived from XOR differences between a candidate/composed value and a comparison target such as support-row `OUT`. It may record XOR diff rows, matching bits, differing bits, residual bit counts, and residual-reduction facts. It must not expose diff columns as legal formula sources.

Redundancy signal:

Structured validation evidence that a candidate's support-row values duplicate a prior visible public column, or that the candidate adds a distinct visible-trace value. It is diagnostic validation data, not a reason to reject or materialize by itself in the formula-guided v1 solver.

Complementarity signal:

Structured validation or candidate-frontier evidence showing rows/slices where a candidate or anonymous composed value matches support-row `OUT` and prior visible columns do not. It is useful rewrite context for nested formulas, but it must not become search framing or future-column leakage.

Detector calibration loop:

A repeatable implementation-time script or test harness that runs detector definitions over the accepted artifact set and reports aggregate behavior. It should cover both validation-signal detectors and pattern detectors: family counts, selected records per candidate, empty evidence cases, cap omissions, overlap suppression, single-bit records, support-level distributions, root/non-root splits, representative examples, and rewrite payload size. Calibration may adjust thresholds, but it must preserve deterministic public DTO semantics.

Exact-same-slice duplicate:

Two compact evidence records for the same subject and identical public bit slice where one record does not add materially different information. For v1 local structural evidence, suppress exact-same-slice duplicates across families during compact selection, such as emitting both `dense_region b4` and `zero_support_region b4` for the same candidate.

Formula-adjacent frontier group:

A candidate-frontier composition group selected from an immediate formula parent of one or more current-wave candidates. Every operand must already be available as a current `candidate_N`, visible `IN`, or prior-step visible `Col_N`. The public DTO may show the anonymous composed facts, but it must not expose the private formula parent id, future result column, future step, or off-formula alternatives.

Anonymous composed value:

The temporary value produced inside `CompositionEvidence` by applying an operator to current candidates and/or visible sources. It can be compared to support-row `OUT` for diagnostic frontier context, but it is not a public `Col_N`, not a legal materialization source, and not a final-answer path.

Candidate-with-visible-source evidence:

Composition evidence where at least one source is a current step-local candidate and at least one source is already visible before the step, either `IN` or a prior-step public `Col_N`. Prefer this term over candidate-with-visible-column because `IN` is always visible and can participate in v1 composition evidence.

Composition evidence cap:

The deterministic maximum number of `CompositionEvidence` records emitted for a step. V1 uses `MAX_COMPOSITION_EVIDENCE_PER_STEP = 4`. Cap omissions must be counted with public omission metadata such as `omitted_composition_evidence_count`, but omitted private parent ids or future result columns must not be named.

Visible trace:

The public table available before a step. It includes support-row `IN`, support-row `OUT`, query-row `target_input`, and all previously materialized public `Col_N` columns. `IN` is always visible. Same-wave candidates are not visible public columns until materialization completes at the end of the step.

Frontier candidate:

A step-local value being evidenced, computed, validated, and then materialized in the current step. Use ids such as `candidate_1` and `candidate_2` before public `Col_N` ids are assigned.

Candidate frontier:

The set of frontier candidates in the current step. The public DTO should not include rejected, off-formula, or contrast candidates in v1.

Operation hypothesis:

The current operation supported by visible pattern evidence. It carries the exact expression, source columns, result column id, source visibility, pattern evidence, computation, and validation data needed for one materialization.

Result column:

The public `Col_N` assigned during materialization. Use `result_column_id`, not `target_column_id`.

Subject ref:

The object an evidence record is about. Before materialization this is usually a frontier candidate id such as `candidate_1`; after materialization it can be a public column id such as `Col_3`.

Materialization:

The moment a frontier candidate becomes a public result column and is appended to the visible trace.

## DTO Boundary Terms

DTO kind:

A required classification field on major DTO objects. Use `dto_kind="public"` for public proof DTO records and `dto_kind="private"` for private/debug records. Public proof DTOs and rewrite inputs must contain only public DTO records. The disclosure validator should reject any `dto_kind="private"` record inside public proof data.

Public DTO:

A structured, prose-free proof record that can be passed to the rewrite layer. Public DTOs may contain visible rows, public column plans, pattern evidence, validation records, materializations, query-row computations, and the locked final answer. Public DTOs must not contain private formula DAG ids, hidden answers, formula provenance, or debug-only metadata.

Private DTO:

A structured record for opt-in debug/export mode or development artifacts. Private DTOs may contain formula strings, formula DAG details, parser debug data, failure metadata, or artifact metadata. Private DTOs must stay isolated from public proof DTOs and rewrite input.

Public proof artifact:

An optional debug/export file derived from validated public proof data. The authoritative complete public proof artifact is `bit_proof_dto.json`; per-step public artifacts under `steps/Step_N/` are derived inspection views such as `step_dto.json`, `pattern_evidence.json`, `calculations.json`, `validation.json`, and `visible_trace_delta.json`. Public proof artifacts may feed rewrite packaging only through validated public DTO objects. They must not contain private DTOs, formula provenance, hidden answers, private formula ids, canonical structural keys, or query-row `OUT`.

Private debug artifact:

An optional debug/export file for solver internals. Private debug artifacts may include chosen formula, formula DAG, canonical structural keys, raw detector candidates, cap losers, calibration matrices, stack traces, and hard-fail details. They are never inputs to `rewrite_input.py`, optional LLM rewrite, deterministic fallback CoT rendering, public DTO construction, or final `reasoning.py` output.

Per-step public artifact:

A derived public view for one materialization wave, stored under `public/{problem_id}/steps/Step_N/` when artifact export is enabled. It exists for inspection and calibration, not as a separate source of truth. Valid per-step public artifacts include visible trace before the step, materializations, selected pattern evidence, public calculations, validation, visible trace delta, and Step_2+ frontier composition evidence when emitted.

Batch failure summary:

An explicit debug/batch artifact that aggregates failed or skipped problems by failure code and stage. It may include counts, problem ids, compact messages, and relative artifact paths. Detailed formula/debug data belongs in private per-problem artifacts, not in public proof artifacts or rewrite input.

Skip record:

An explicit debug/batch record for a problem that hard-failed and produced no public proof. It may include `problem_id`, failure stage, failure code, compact message, and source line. Normal `reasoning.py` execution does not write skip records; it only treats `None` from `reasoning_bit_manipulation(problem)` as `rule_unknown`.

Debug artifact root:

The repo-local root for opt-in bit reasoner artifacts: `references/tonghuikang/.tmp/bit-manipulation-reasoner/`. Debug artifacts are off by default, and normal SFT reasoning generation should not write into this tree unless explicit debug/batch export is enabled.

Binary value:

An 8-character string over `0` and `1`. Public proof row values, source values, computed values, observed output values, expected result values, and final answers remain binary strings. Do not convert these values to decimal or hexadecimal in public DTOs.

Public bit slice:

An inclusive bit range label using public bit positions `b7` through `b0`. For example, `b7..b6` includes both `b7` and `b6`; `b5..b3` includes `b5`, `b4`, and `b3`. DTO labels should never use half-open slice notation.

## Private Prior And Public DTO Boundary

Private formula prior:

The solver may privately use the known correct formula to restrict attention to on-formula frontier operations. This is an implementation prior, not public proof content.

Public DTO boundary:

The DTO must expose only current-step visible trace facts, frontier candidates, source columns visible before the step, support-row `OUT`, computed values, validation, and materialization deltas.

Public rewrite stance:

The later LLM rewrite layer should be able to describe the proof as step-by-step public solver reasoning from visible evidence. The CoT should show the solver-like progression from the prompt truth table through observations, candidates, materialization, updated truth tables, validation, and target evaluation. The DTO must not force rewrite language that sounds like formula lookahead, private planning, hidden-answer checking, or rejected off-formula search.

## Preferred Field Names

Use these names in new DTO sketches:

- `query_row`, not `target_row`
- `target_input`, only for the query row `IN` value
- `computed_query_value`, not `target_value`
- `query_row_computed`, not `target_row_computed`
- `query_row_index`, not `target_row_index`
- `result_column_id`, not `target_column_id`
- `support_output_ref`, not `target_column_id="OUT"`
- `observed_out_value`, not `observed_target_value`
- `expected_result_value`, not `expected_target_value`
- `subject_ref`, not `target_ref`
- `comparison_ref`, not `comparison_target`
- `frontier_candidate`, not `planned candidate`
- `hypothesis expression`, not `planned expression` in public DTO-facing sections
- `hypothesis source columns`, not `planned source columns` in public DTO-facing sections
- `current-step materialization`, not `planned materialization` in public DTO-facing sections
- `dto_kind`, not ambiguous `genre` or `type` when classifying public/private DTO records
- `materialization wave`, not one-composition-per-step replay, for Step_2+ column-plan grouping
- `BitRewriteInput`, not `GroundedProblemSummary`, for the new rewrite-facing structured payload
- `CoT`, not generic markdown output, for the final SFT training target
- `CoT evidence packet`, not prose explanation field, for rewrite-facing evidence semantics
- `deterministic fallback CoT`, not fallback invented reasoning or generic audit markdown, for the non-LLM renderer output

## Forbidden Public DTO Language

Avoid these in new public DTO fields and rewrite-facing documentation:

- `target_column_id`
- `observed_target_value`
- `expected_target_value`
- `target_value` when it means a computed query-row value
- `target_row` when it means the query row
- `planned candidate`
- `future column`
- `future step`
- `planned parent node`
- private formula DAG node ids
- private canonical structural keys
- rejected/off-formula candidate language
- negative contrast sets
- decimal or hexadecimal value conversions for public proof row/computed values
- `GroundedProblemSummary` as a new public DTO name
- `GroundedCandidateSummary` or `GroundedDeductionSummary` as new public DTO names
- LLM rewrite template fields that require old search decisions or rejected candidates
- problem ids in final CoT markdown
- hidden-answer or artifact-metadata language in final CoT markdown
- raw private/debug ids in final CoT markdown

Old names may appear sparingly only when referencing old reasoner code, using the new term first and the old name in parentheses.

## Examples

Pattern evidence:

```text
row_id = Row_2
subject_ref = candidate_1
source_values = {Col_1: 10110000, Col_2: 00110011}
pattern_target_ref = candidate_1
target_result_value = 10011111
expected_result_value = 10011111
```

Query-row computation:

```text
query_row.input = target_input
subject_ref = candidate_1
source_values = {Col_1: 01000000, Col_2: 11110000}
computed_query_value = 10110000
query-row OUT comparison = unavailable
```

Materialization:

```text
candidate_1 -> Col_3
result_column_id = Col_3
expression = XOR(Col_1,Col_2)
computed_query_value = 10110000
```
