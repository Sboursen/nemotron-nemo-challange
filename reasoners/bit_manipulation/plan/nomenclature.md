# Bit Reasoner Nomenclature

This document defines the vocabulary for the native bit-manipulation reasoner docs and DTOs.

The goal is to avoid overloaded names, especially `target`, and to keep the public proof artifact aligned with the later LLM rewrite layer. The solver may use the known formula privately as a prior, but the public DTO should expose only current visible evidence, current frontier candidates, computation, validation, and materialization.

Phase 13 is the authority for visible-state evidence semantics. Older Phase 1-12 wording that treats pattern evidence as candidate-self evidence is historical only and must not guide public CoT rendering.

## Core Row Terms

Support row:

An example row with known `IN` and known `OUT`. Support rows are the only rows that can provide observed output evidence.

Query row:

The additional row whose answer must be computed. It has known `IN` and unknown `OUT`. When referencing old code, this may be called `query_row` (old target row).

Query input:

The 8-bit `IN` value in the query row. Use `query_input` for this value in new public CoT/docs. When referencing old code, this may be called `target_input`.

Gold answer:

The hidden correct `OUT` value for the query row. It is not available to the public proof and must not be used as evidence.

Computed query value:

The value produced by a candidate or materialized column on the query row. This is not an observed value and must not be compared to `OUT` during public validation.

## Output Terms

Support output:

The visible `OUT` value on a support row.

Observed output value:

The concrete support-row output value used in visible pattern observations, validation, or explicit support-row `OUT` comparison evidence. Use field names such as `observed_out_value`, `observed_out_slice`, and `observed_out_bit` only when the compared value is support-row `OUT`.

Expected result value:

The value predicted by an operation, relation, or detector pattern on a support row. Use field names such as `expected_result_value`, `expected_result_slice`, and `expected_result_bit`.

Output reference:

The public right-side reference for support-row comparisons. Use `support_output_ref = "OUT"` or `comparison_ref = "OUT"` when the compared value is support-row `OUT`.

Checked OUT positions:

The exact support-row `OUT` bit positions being compared in one CoT evidence row. They come only from visible support-row `OUT`. For contiguous positions, write an inclusive position group such as `b6..b4`; for non-contiguous positions, normalize compactly such as `b7..b5,b3..b2,b0`. Checked OUT positions are evidence/check targets, not operation sources. In table headers, prefer `checked OUT positions` only when they differ from source positions; otherwise use the shared `checked bit positions` column.

Checked bit positions:

The exact bit positions shared by every bit-valued cell in one same-position evidence row. When a table has a `checked bit positions` column, computed-column bit cells and `OUT bits` are all read at those positions. For example, if `checked bit positions = b6..b4,b2..b0`, then `Col_3 bits`, `Col_2 bits`, `NOT Col_2 bits`, and `OUT bits` all use those same positions and must preserve group boundaries with `/`.

Source IN positions:

The `IN` bit positions used as the source side of a Step_1 unary movement check. Use this term when source and checked OUT positions differ, such as `source IN positions = b3..b1` and `checked OUT positions = b6..b4` for a rotate-left-by-3 alignment check.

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

The visible public value being compared against visible sources in a visible pattern observation. Valid pattern targets are support-row `OUT`, a prior-step visible `Col_N`, or an explicitly introduced visible public residual/subgoal. The introduced `Col_N`, current `candidate_M`, same-wave candidates, hidden candidate/result values, and `Target_Explaining_Bundle_*` placeholders are not valid public pattern targets.

Step_1 pattern observations compare visible `IN`-derived structure to support-row `OUT` structure or another Phase-13-legal visible target. Step_2+ observations compare already-visible sources such as prior `Col_N` columns against support-row `OUT`, a prior visible column, or an explicit visible public subgoal. Root observations should target support-row `OUT`.

Formula-internal pattern evidence:

Evidence that a computed candidate or column matches the operation expression used to materialize it, such as proving that a computed `SHL_3(IN)` column equals the expected `SHL_3` mapping of `IN`. This evidence is useful for mechanical validation and debug export, but it is not sufficient public CoT justification for introducing the column because it can be candidate-self evidence. In code, current `pattern_evidence` records often have this character.

Public OUT-facing evidence:

Evidence that operation-source-derived bits match visible support-row `OUT` bits at explicit checked positions. This is the evidence a natural public CoT should show before materializing an operation. It must name the operation sources, checked positions, precise bit columns such as `IN bits`, `expected OUT bits`, `forced OUT bits`, `majority OUT bits`, support-row `OUT bits`, and status. Step_1 public OUT-facing evidence compares `IN`-derived movement/fill bits to support-row `OUT`; Step_2+ public OUT-facing evidence compares already-visible `Col_N` source columns to support-row `OUT`.

Candidate-self evidence:

Evidence whose target is the candidate or a synthetic target derived from the same operation being introduced, such as `Target_Explaining_Bundle_*`. Candidate-self evidence can validate internal computation but must not be rendered as the visible reason for a public operation hypothesis.

Unary OUT-facing probe:

A single legal Step_1 comparison between one unary result bit position and support-row `OUT` at the same result position, with the expected bit derived from `IN`, `NOT IN`, or an operation-defined fill value. For example, for `SHL_3(IN)`, the probe `source IN positions = b2`, `checked OUT positions = b5` checks whether `OUT[b5]` follows `IN[b2]` across support rows. Probe records should carry match count, total comparable rows, polarity, mapping kind, and value-diversity metadata.

Unary evidence packet:

A selected group of one or more unary OUT-facing probes rendered as a movement or fixed-fill evidence table. A packet may cover contiguous or grouped checked positions. If the packet is partial, its status must be explicit; the CoT should not phrase partial evidence as a completed proof of the unary column.

Evidence-selection policy:

The deterministic rule for choosing which public OUT-facing evidence packet to show when many legal probes exist. For unary Step_1 evidence, prefer higher match count, more support-row coverage, clearer polarity, non-coincidental value diversity, and table readability. Do not choose a probe solely from the shift amount. For example, if `SHL_3(IN)` has a 7/7 visible probe at `OUT[b5] <= IN[b2]`, the renderer should not hard-code a weaker 6/7 probe at `OUT[b4] <= IN[b1]`.

Weak visible support:

Public OUT-facing evidence that is legal but incomplete, ambiguous, or polarity-weak, such as a best unary rotate probe with only 6/7 matching support rows. Weak visible support may justify a tentative operation hypothesis or an alignment-only statement, but it should be paired with later operation/root validation before the CoT claims the full formula is established.

Partial visible support:

Public OUT-facing evidence that shows a real visible clue for an operand but does not establish the whole operation by itself. Partial visible support must keep mismatch rows, support ratios, missing domains, and masked rows visible. It may justify introducing a materialized operand only as a structured operand for later or subsequent composition evidence, not as standalone proof of the Step_1 operation.

Materialize-for-later wording:

The approved CoT prose stance for weak, partial, alignment-only, polarity-inverted, or composition-masked Step_1 evidence. The prose states exactly what the visible facts show, avoids overclaiming, and then materializes the column because a later or subsequent composition step can test that operand's role. It should use phrases such as `materialized operand`, `partial visible support`, `visible clue`, `the table does not establish the whole operation by itself`, and `later composition evidence can test this operand's role`.

Composition-complementary evidence:

Later or subsequent composition evidence that makes an earlier materialized operand's role evident, for example an `AND` force-zero/follow table explaining why a Step_1 `SHR_7(IN)` movement check had mismatch rows. This evidence may explain complementarity or masked rows only from facts already shown in the evidence tables. It must not introduce extra calculations or retroactively turn partial Step_1 support into standalone proof.

Materialized operand:

A public `Col_N` introduced after visible evidence as a structured operand for later formula construction. When Step_1 support is partial, weak, or masked, calling the column a materialized operand clarifies that the renderer is preserving a useful operand for later composition testing rather than claiming support-row `OUT` independently proves the unary operation.

Operation source:

A value that may be used as an operand when computing a new `Col_N`. Valid operation sources are `IN` and previously materialized public `Col_N` columns visible before the current step. Support-row `OUT` is never an operation source; it is only evidence/check data.

Evidence target:

The visible value being compared against operation-source-derived bits in an evidence table. For most public CoT evidence this is support-row `OUT`. Evidence targets explain why an operation is useful; they are not formula operands.

Unary bit mapping:

A deterministic mapping from each result bit in a Step_1 unary candidate to either an `IN` source bit, an inverted `IN` source bit, a fixed fill value, or a wraparound source bit. This mapping drives `same_slice_equality`, `inverted_slice_equality`, `shifted_slice_equality`, `inverted_shifted_slice_equality`, and `constant_region` evidence.

Detector orientation:

The evidence-only assignment of condition/reference roles for symmetric binary operators such as `XOR`, `AND`, and `OR`. Orientation can affect branch coverage, but it must not rewrite the public expression or change public source order.

Coverage adequacy:

The support-level decision about whether a pattern record has enough applicable rows, applicable bits, and exact rows for its family or branch. Coverage adequacy is capped by operation geometry, so narrow unary fill regions are not forced to meet a 12-bit behavioral threshold.

Required branch coverage:

The set of operation-specific branches needed for direct primary support. For example, `XOR`, `AND`, and `OR` need both condition-zero and condition-one behavioral branches represented for a direct bundle.

Consensus pattern:

The `MAJ` composition evidence family. It checks that the visible result bit is the majority value of three source-column bit values at the same checked bit positions. In public CoT tables, render it with three expression-bearing source-column headers, `majority OUT bits`, `OUT bits`, and `status`.

Selector split pattern:

The `CHOICE` composition evidence family. It checks that a selector source chooses between true-operand and false-operand bit values at shared checked bit positions. In public CoT tables, render it with selector bits, true operand bits, false operand bits, selected operand bits, `OUT bits`, and `status`.

Coincidental constant:

A support-row slice that looks constant because of the available examples rather than because the operation defines a fill edge. This is especially risky for rotate wraparound slices. Mark it partial or diagnostic instead of treating it as direct `constant_region` evidence.

Replayable visible trace:

The full public trace reconstructed from initial rows plus ordered `VisibleTraceDelta` records. Prefer this over storing full repeated table snapshots in every public step.

Visible trace delta:

The public step-local record of a newly materialized column: added `Col_N`, expression, visible columns before/after, support-row values, and computed query-row value. It must not contain private formula ids or hidden query-row `OUT`.

Computation matrix:

The exhaustive per-row, per-bit mechanical calculation for a materialized candidate or column. In v1 every materialized column has full support-row and query-row `ComputedRowValue` records, and every row has `BitCalculation` records for bits `b7..b0`.

Pattern evidence view:

A compact public evidence view over Phase-13-visible observations and validation. It may use slices, selected row/bit records, support levels, and omission metadata instead of duplicating every covered row/bit calculation. It must be derived from the visible trace before the operation hypothesis is introduced, so it must not compare visible sources to hidden candidate/result values or same-wave `Col_N` values.

Rewrite evidence view:

The pruned structured payload sent to the later rewrite layer. It is derived from the public DTO and keeps the locked final answer, column plan, selected evidence, validation summaries, and CoT-facing evidence packets, but omits full computation matrices by default.

Rewrite input:

The concrete public structured payload produced by `rewrite_input.py` from a validated `BitProofDTO`. Use `BitRewriteInput` for the v1 DTO name. It is not the exhaustive proof DTO and not markdown. It contains selected public evidence, final-answer path, locked raw and boxed final answer, validation summaries, CoT-facing evidence packets, and a rewrite contract.

Rewrite renderer:

A downstream adapter that consumes `BitRewriteInput` and returns CoT markdown text. It may call an LLM or use deterministic fallback rendering. It is outside the proof DTO and evidence-generation core.

CoT:

The final markdown chain-of-thought style training target for SFT. It is rendered from `BitRewriteInput` and should mimic the public reasoning trace followed by the solver: initial truth table with only prompt-visible `IN` and `OUT`, step-local visible observations, operation hypotheses, evidence-based materialization decisions, materialized truth tables, operation-pattern validation, root validation, formula replay on `query_input`, and exactly one boxed answer. It is not a DTO, not a debug artifact, and not an audit transcript. It must not include problem ids, hidden answers, artifact metadata, private formula provenance, raw DTO/evidence ids, or private/debug-only identifiers. It may use local public reasoning names such as `Step 1`, `Candidate 1`, and `Col_1` when those names are introduced inside the CoT.

CoT evidence packet:

A CoT-facing structured evidence summary derived from public DTO evidence. It gives the rewrite layer enough plain data to turn a detector or validation record into rigorous prose: family, subject column/candidate, source refs, bit slices, branch coverage, support level, mismatch counts, selected row examples, omission metadata, and a prose intent such as explaining a unary shift, inverted shift, XOR branch behavior, selector split, majority consensus, or root match. It is still structured data, not prose.

CoT alias map:

The presentation mapping from DTO/internal refs to local CoT names. For example, a materialization may be shown as `Candidate 1 -> Col_1`, then later referenced as `Col_1`. The map may hide raw evidence ids and DTO-only references while preserving public step order, materialized expressions, source visibility, and final-answer path.

Deterministic fallback CoT:

Mechanical fallback CoT rendered from `BitRewriteInput` when optional LLM rewrite is disabled, unavailable, or invalid. It should list the initial prompt-visible truth table, step-local visible-observation evidence packets, operation hypotheses, materialization reasons, materialized truth tables, root final path, formula replay on `query_input`, and exactly one boxed answer. It must not introduce facts absent from `BitRewriteInput` and must not expose private/debug data.

Locked final answer:

The raw 8-bit binary `final_answer` computed by code from the public root column's query-row value before any rewrite. It must equal the root column `computed_query_value` and the `final_answer_path` value. Neither LLM rewrite nor fallback rendering may change it.

Boxed final answer:

The exact public answer rendering `\\boxed{final_answer}` derived from the locked raw final answer. `reasoning.py` extracts submissions from this syntax, so rendered markdown must contain exactly one authoritative boxed final answer.

Rewrite contract:

Structured public validation data carried by `BitRewriteInput` for checking rendered CoT. It can require step order, candidate/materialization coverage, required expression coverage, required evidence-family coverage, root-column validation coverage, target-evaluation coverage, and exact boxed answer preservation. It should not require raw DTO/evidence ids to appear in the CoT unless those ids are intentionally exposed as local CoT aliases. It must not contain private formula ids or old search/deduction ids.

Evidence cap:

A deterministic maximum on compact evidence records, such as `MAX_PATTERN_SLICES_PER_FAMILY = 6` or `MAX_LOCAL_STRUCTURAL_EVIDENCE_PER_CANDIDATE = 6`. Caps affect evidence presentation only; they do not remove mandatory computation or validation facts from the public DTO.

Local structural evidence:

Candidate-internal or post-materialization validation evidence derived from a computed candidate/column matrix. It describes facts such as constant slices, sparse slices, dense slices, stable low-cardinality slices, and concentrated one/zero support regions. It is not Phase-13 visible pattern evidence unless it is derived from an already visible public value before the next operation is introduced. It must not be rendered as the public reason for introducing the same candidate/column.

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

The public table available before a step. It includes support-row `IN`, support-row `OUT`, query-row `query_input`, and all previously materialized public `Col_N` columns. `IN` is always visible. Same-wave candidates are not visible public columns until materialization completes at the end of the step.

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

The later LLM rewrite layer should be able to describe the proof as step-by-step public solver reasoning from visible evidence. The CoT should show the solver-like progression from the prompt truth table through visible observations, operation hypotheses, materialization, updated truth tables, validation, and formula replay on `query_input`. The DTO must not force rewrite language that sounds like formula lookahead, private planning, hidden-answer checking, candidate-self evidence, or rejected off-formula search.

## CoT Table Presentation Terms

Evidence slice:

A normalized public bit-position label used in CoT evidence tables. Prefer the newer term `bit positions` in headers, but `slice` remains acceptable in prose when discussing contiguous or grouped positions. Prefer compact inclusive ranges whenever bits are contiguous: write `b7..b5,b3..b2,b0`, not `b7,b6,b5,b3,b2,b0`. A single bit is still a one-bit slice, such as `b1`.

Checked positions:

The exact positions checked in a single evidence table row. Prefer `checked bit positions` when all bit-valued cells share one position scheme. Use `checked OUT positions` only when a Step_1 movement table also has separate `source IN positions`. Do not use a bare `slice` header in CoT tables because it is ambiguous. For non-contiguous checked positions, each displayed bit cell must preserve the same group boundaries as the normalized position label using `/`, such as `b6..b4,b2..b0` with bits `001 / 011`. Do not call these positions a projection in CoT prose; explain the check source and OUT target instead.

Fixed-effect region:

A contiguous region that an operation defines mechanically, such as the `b6..b0` one-fill region created by `NOT_SHL_7(IN)`. A CoT table may check only a subset of positions from that region when the visible OUT evidence is partial. In that case, show both the fixed-effect region and `checked bit positions` so the reader can see where the expected fill bits came from.

Evidence bits:

The binary bits shown for an evidence row's positions. Use `bits`, not `value`, in CoT evidence table headers. Prefer precise headers such as `IN bits`, `NOT IN bits`, `expected OUT bits`, `forced OUT bits`, `NOT Col_2 bits`, and `OUT bits`. Avoid bare `derived bits`, `expected bits`, or `forced bits` because they hide what the bits are derived from or expected to match.

Canonical CoT evidence table order:

Same-position evidence tables should use this order:

```md
| row | checked bit positions | expression-bearing source / condition columns... | expected / forced / derived OUT bits | OUT bits | status |
```

Movement evidence tables should use this order:

```md
| row | source IN positions | checked OUT positions | IN bits | optional derived bit-value columns such as NOT IN bits | OUT bits | status |
```

Materialization and root-validation tables are full-value tables, not evidence-slice tables. They should use expression-bearing headers such as:

```md
| row | Col_4 = `XOR(Col_2,Col_3)` full value |
| row | Col_5 = `OR(Col_1,Col_4)` full value | OUT full value | status |
```

All support-output bit-value columns should appear immediately before `status`. Do not put `OUT bits` before source, condition, expected, forced, or derived bit columns.

Same-position evidence table:

A CoT evidence table where all bit-valued cells in a row are read at the same bit positions. It must have `checked bit positions` immediately after `row`. Step_2+ `XOR`/`AND`/`OR` composition tables and fixed-fill checks use this schema.

Movement evidence table:

A CoT evidence table where source positions differ from checked OUT positions. It must have both `source IN positions` and `checked OUT positions` immediately after `row`. Step_1 shift and rotate evidence uses this schema.

Full-value table:

A CoT table that shows complete 8-bit values, not selected evidence positions. Materialization tables and root validation tables use full-value headers. Formula replay also shows full query-row values via `column`, `expression`, `calculation`, and `value`.

Formula Search:

The public CoT section where visible observations, operation hypotheses, materializations, and validation evidence are shown. Use `## Formula Search`, not `## Reasoning`, so the section describes the solver's visible formula search rather than a generic report or hidden chain.

Evidence table legend:

A compact line immediately before every CoT evidence table that binds table columns to their public expressions and roles. For example: `source: Col_2 = ROTL_3(IN); condition: Col_3 = NOT_SHL_7(IN); evidence target: support-row OUT; OUT is not an operation source.` This avoids wide headers while keeping the proof self-contained.

Expression-bearing table:

Any CoT table that references a computed result column must expose the expression either in the table header, such as ``Col_4 = `XOR(Col_2,Col_3)` bits``, or in the immediately preceding legend. For the natural fallback CoT, prefer expression-bearing headers for Step_2+ composition evidence and always use expression-bearing headers for materialization/root full-value tables. Legends still name source and condition roles so the proof remains readable even with wide headers.

Step_2+ composition table headers:

Expression-bearing headers are preferred for public composition evidence. Examples:

```md
| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | NOT Col_2 bits | OUT bits | status |
| row | checked bit positions | Col_4 = `XOR(Col_2,Col_3)` bits | Col_1 = `SHR_4(IN)` bits | forced OUT bits | OUT bits | status |
| row | checked bit positions | Col_1 = `SHL_3(IN)` bits | Col_2 = `SHR_4(IN)` bits | Col_3 = `ROTL_5(IN)` bits | majority OUT bits | OUT bits | status |
```

Step_1 unary movement headers:

Before materialization, Step_1 movement evidence should use raw `IN` headers rather than naming the future `Col_N` in the table. Examples:

```md
| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
```

Polarity-aware alignment:

When support-row OUT follows `NOT IN` at a moved slice, that table proves the offset/alignment but not the non-inverted polarity of a planned `ROTL_n(IN)` source by itself. The CoT should state that the table fixes alignment only, then materialize the aligned source for the next visible operation check.

Renderer-ready visible observation:

A public evidence object with enough row/position/bit data to render one of the approved CoT table schemas without inventing extra arithmetic in the renderer. For Step_1 unary movement, it must include source `IN` positions, checked `OUT` positions, `IN bits`, optional derived bit-value columns such as `NOT IN bits`, `OUT bits`, and status. For Step_2+ composition, it must include checked bit positions, expression-bearing source/condition columns, expected/forced/majority/selected operand bit columns, `OUT bits`, and status.

Formula replay:

The final deterministic recomputation of the found formula on `query_input`, shown after `## Found formula` and before `## Boxed answer`. The table should use columns `column`, `expression`, `calculation`, and `value`.

## Preferred Field Names

Use these names in new DTO sketches:

- `query_row`, not `target_row`
- `query_input`, not `target_input` in new public CoT/docs; old code may still expose `target_input`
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
- `formula-internal pattern evidence`, not public visible evidence, when a record proves only that a candidate matches its own expression
- `public OUT-facing evidence`, not candidate-self evidence, for visible support-output justification before materialization
- `unary OUT-facing probe`, not hard-coded shift bit, for a single candidate movement/fill check against support-row `OUT`
- `evidence-selection policy`, not renderer regex choice, for choosing displayed checked positions
- `renderer-ready visible observation`, not summary-only observation id, for evidence objects that can become CoT tables
- `deterministic fallback CoT`, not fallback invented reasoning or generic audit markdown, for the non-LLM renderer output
- `formula replay`, not `target formula replay` or `target evaluation`, for the final query-row recomputation section
- `source IN positions` / `checked OUT positions` / `IN bits`, not `source slice` / `source bit` / `source value`, in Step_1 movement evidence table headers
- `checked bit positions`, not `checked OUT slice`, when all bit-valued cells in an evidence row share the same positions
- `OUT bits`, not `OUT slice`, `OUT bit`, or `OUT value`, in evidence table headers
- `expected OUT bits` and `forced OUT bits`, not bare `expected bits` or `forced bits`, in composition evidence table headers
- `majority OUT bits`, not bare `majority bits`, for `MAJ` composition evidence derived from source columns and checked against support-row `OUT`
- `selected operand bits`, not `selected source bits`, for `CHOICE` composition evidence when the selected value is a derived operand column in the table
- expression-bearing `Col_N = expression` headers for Step_2+ composition evidence and all materialization/root full-value tables
- `full value`, not `bits`, for complete 8-bit materialization/root-validation table headers
- `## Formula Search`, not `## Reasoning`, for the main evidence-and-materialization CoT section

## Forbidden Public DTO Language

Avoid these in new public DTO fields and rewrite-facing documentation:

- `target_column_id`
- `target_input` in new public CoT/docs; use `query_input`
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
visible_sources = {IN: 00101100}
pattern_target_ref = OUT
observed_out_bit = 1
expected_from_visible_source = 1
relation = shifted_bit_equality
```

Query-row computation:

```text
query_row.input = query_input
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
