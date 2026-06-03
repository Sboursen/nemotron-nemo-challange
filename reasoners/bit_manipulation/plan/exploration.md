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

## Exhaustive Old Internals Reuse Audit

This audit classifies old internals by implementation value for the native bit-manipulation reasoner. `copy` means the code is small and clean enough to port almost directly. `adapt` means the algorithm is useful but the object model, naming, ids, or public/private boundaries must change. `reference` means keep the idea/test semantics only. `avoid` means do not port the component into the native reasoner.

Summary prediction:

- `core/bit_ops.py` and `core/bit_labels.py` are the safest near-direct reuse.
- `core/expressions.py`, `core/formula.py`, `core/evaluator.py`, and `private_solver/formula_replay.py` are useful implementation starting points but need formula-guided corrections.
- `observation/slice_patterns.py`, `observation/detectors.py`, and parts of `candidates/evaluator.py` contain reusable evidence math, not reusable public DTOs.
- `contracts/schemas.py`, `observation/analyzer.py`, `observation/claim_builder.py`, `candidates/planner.py`, `deduction/planner.py`, `pipeline.py`, and the old normal runner architecture should not be ported.

Target-module map:

| New module | Old internals to use | Reuse level | Required changes |
| --- | --- | --- | --- |
| `input.py` | `investigation_loader.py`, `runtime/models.py` | adapt | Keep canonical path, accepted-row filtering, deterministic id/limit selection, and object-shape ideas. Rename artifact `target` to `target_input`; keep `gold_answer`, `prediction`, `correct`, `validated_correct`, and `formula_replay_error` private/debug-only. |
| `errors.py` | scattered old exceptions | fresh | Old code raises `ValueError`/`RuntimeError` across layers. Implement typed `BitReasonerFailure` and hard-fail codes fresh. |
| `bit_ops.py` | `core/bit_ops.py`, `core/bit_labels.py` | copy/adapt | Port exact 8-bit operations and MSB bit labels. Add public `CHOICE` alias if dispatch accepts public operator names; keep `ROTR` normalized before execution or implement internal alias as `ROTL_(8-k)%8`. |
| `formula.py` | `core/expressions.py`, `core/formula.py`, `core/dag.py`, `core/evaluator.py` | adapt | Keep compact suffix parsing, `CH -> CHOICE`, `ROTR -> ROTL`, recursive AST parsing, canonical keys, topological traversal, and evaluator dispatch. Fix fused negated unary representation because old `FormulaNode` loses `negated`; avoid exposing private DAG ids. |
| `column_plan.py` | `private_solver/formula_replay.py`, `core/step_rules.py`, `core/dag.py` | adapt heavily | Use old replay as a sketch for `Step_1` unary materialization, `Col_N` labels, fused unary rendering, and source labels. Replace one-composition-per-step replay with wave grouping; dedupe equivalent subexpressions by private canonical key; allow `IN` as Step_2+ source; reject `OUT`, diff columns, inline nested expressions, private aliases, unknown/future columns, and same-wave sources. |
| `trace.py` | `private_solver/trace_updater.py`, `deduction/trace_value.py` | adapt | Keep `next_column_name` and visible-trace/distinct-value ideas. Keep diff values only as diagnostic comparison data; never make diff columns legal materialization sources. |
| `patterns.py` | `observation/slice_patterns.py`, `observation/detectors.py`, `observation/unary_grouping.py`, selected `claim_builder.py` helpers | adapt algorithms only | Extract slice support, rotate/wrap evidence, contained-record suppression, conditional follow/invert/force, selector split, consensus, row aggregation, and complementary-pair concepts. Do not port `PatternClaim`, `DetectorRecord`, old ids, `relationship_text`, `mechanism_hint`, `operation_hint`, claim summaries, or exhaustive off-formula detector search. |
| `calculation.py` | `core/evaluator.py`, `candidates/evaluator.py::_evaluate_candidate_values` | adapt | Reuse batch evaluation and row-count checks. New calculation must emit every support row, query row, bit label, source bits, computed bit, and computed 8-bit value. Query row is computed but never compared to `OUT`. |
| `validation.py` | `candidates/evaluator.py`, `candidates/local_evidence.py`, `grounding/final_answer.py`, `deduction/trace_value.py` | adapt | Reuse Hamming/XOR diff, stable matching slices, residual/redundancy/complementarity, exact support-row root match, and visible-trace distinctness as validation signals. Split local structural evidence from comparisons to support-row `OUT`; do not use old fit labels or materialization decision prose. |
| `dto.py` | `contracts/schemas.py`, `candidates/plan.py` | reference/fresh | Use old schema categories as a checklist only. Build fresh frozen dataclasses with `dto_kind`, public row/step/column/evidence/validation/final-answer objects, stable serialization, and new ids. |
| `disclosure.py` | `contracts/validator.py`, `contracts/ids.py` helper style | adapt/fresh | Reuse uniqueness/reference-integrity/source-policy validation patterns. Use new id families only: `Row_N`, `Query_Row`, `Step_N`, `Col_N`, `PE_N`, `PB_N`, `VE_N`, `CE_N`, `CMP_N`; reject every nested `dto_kind="private"` and private/provenance field. |
| `rewrite_input.py` | `grounding/builder.py`, `rewrite/adapter.py` | reference/adapt later | Keep public-only projection and final-answer-path requirement. Do not copy `GroundedProblemSummary`, old audit markdown, problem-id requirements, raw old ids, rejected candidates, or `Answer:` line behavior. |
| `solver.py` | `pipeline.py`, `private_solver/solver.py`, `runtime/adapter.py` | avoid architecture | Implement fresh orchestration: normalize input, parse formula, replay/validate formula, lower column plan, compute, generate evidence, validate, disclose, package rewrite input, render/fallback. Do not use old search/deduction/private-solver pipeline. |
| `debug_export.py` / `batch.py` | `runner.py`, `runtime/executor.py`, `runtime/models.py` | adapt later | Keep path-safety, batch-summary, private/public split, JSON-ready helpers, and status concepts only for explicit debug/export. Normal `reasoning.py` must write no DTO/debug/skip artifacts. |

Core internals details:

| Old component | Reuse level | Target | Notes |
| --- | --- | --- | --- |
| `core/bit_ops.py::parse_bits` | copy | `bit_ops.py` | Keep strict plain 8-bit binary validation. |
| `core/bit_ops.py::parse_shift` | copy/adapt | `bit_ops.py` | Keep `0..7`; make error wording fit typed failures if wrapped by caller. |
| `not_bits`, `shl`, `shr`, `rotl`, `and_bits`, `or_bits`, `xor_bits`, `maj_bits`, `ch_bits` | copy | `bit_ops.py` | Exact semantics are already correct. |
| `execute_scalar_bit_op`, `execute_bit_op` | adapt | `bit_ops.py` | Useful dispatch, but old valid ops include lowercase `ch` and omit public `choice`; expose canonical public dispatch carefully. |
| `core/bit_labels.py::bit_label`, `bit_range_label`, `slice_bits` | copy | `bit_ops.py` or `calculation.py` | Keep `index 0 -> b7`, inclusive public labels such as `b7..b4`, and half-open machine ranges only in machine fields. |
| `core/expressions.py::parse_operator_token` | adapt | `formula.py` | Strong support for compact suffixes, fused `NOT_`, `ROTR -> ROTL`, and `CH -> CHOICE`. |
| `core/expressions.py::parse_expression` | adapt | `formula.py` | Good flat public expression parser. Keep as source-policy helper, not as nested formula parser. |
| `core/expressions.py::normalize_expression` | adapt | `formula.py` | Useful canonical key behavior. Public rendering must still preserve formula-role order for `CHOICE` and stable planned source order for display. |
| `core/expressions.py::lower_expression` | adapt | `calculation.py` | Useful runtime-steps model for fused negated unary: base unary then `NOT`. |
| `core/formula.py::FormulaNode` | adapt | `formula.py` | Add enough structure to preserve fused negation or normalize `NOT(SHL_k(IN))` into a supported unary materialization without losing public rendering. |
| `core/formula.py::parse_formula` | adapt | `formula.py` | Keep nested functional parse and top-level ` XOR ` support for current artifacts. Reject bare `IN` root and constants in v1. |
| `core/formula.py::canonicalize` | adapt | `formula.py` | Use as private structural key only; never expose canonical keys in DTOs or rewrite input. |
| `core/formula.py::iter_nodes` | adapt | `column_plan.py` | Useful post-order traversal; new lowering must preserve first public occurrence order. |
| `core/dag.py::DagNode`, `build_dag` | reference/adapt | `formula.py` / `column_plan.py` | Topological idea is useful, but old builder only dedupes leaves. New plan needs equivalent subexpression dedup. |
| `core/evaluator.py::_execute_op`, `Evaluator` | adapt | `calculation.py` | Good exact batch evaluator and unknown-row propagation. Align with fixed formula parser and public operator names. |
| `core/step_rules.py::StepIdentity`, `parse_step_id` | copy/adapt | `column_plan.py` or `trace.py` | Useful step identity convention. |
| `core/step_rules.py::validate_expression_for_step` | adapt | `column_plan.py` / `disclosure.py` | Keep unary-vs-composition legality and no inline nested composition sources. |
| `core/step_rules.py::validate_expression_sources_for_step` | adapt with correction | `column_plan.py` / `disclosure.py` | Old code rejects `IN` in Step_2+ by requiring `Col_N`. New source-policy must explicitly allow visible `IN`. |

Private solver and replay details:

| Old component | Reuse level | Target | Notes |
| --- | --- | --- | --- |
| `private_solver/formula_replay.py::build_visible_trace` | adapt heavily | `column_plan.py` / `trace.py` | Closest existing sketch: parse formula, evaluate support+query rows, materialize unary leaves, render public columns. Replace old one-composition-per-step with wave grouping and DTO-first outputs. |
| `_render_supported_unary_expression` | adapt | `formula.py` / `column_plan.py` | Good fused rendering for `NOT(SHL_k(IN)) -> NOT_SHL_k(IN)`. Extend with normalized `ROTR` and strict unsupported-shape failures. |
| `_render_composition_expression`, `_source_label`, `_next_public_column_label` | adapt | `column_plan.py` | Keep source-label mapping, but enforce same-wave invisibility and repeated operand preservation. |
| `_coverage_requirement` | avoid/reference | `patterns.py` | Old seed/coverage object is obsolete; expression/operator/source extraction idea is enough. |
| `private_solver/trace_updater.py::next_column_name` | copy/adapt | `trace.py` | Small deterministic helper. |
| `diff_column_name`, `diff_values` | reference/adapt | `validation.py` | Useful diagnostics. Do not expose diff columns as materialization sources. |
| `materialized_candidate_values`, `apply_materialized_candidates` | avoid/adapt concept | `trace.py` | Old `CandidateRecord`/`DeductionOutput` dependencies conflict with new formula-guided materialization. |
| `private_solver/public_input_builder.py` | avoid | none | Old bridge to observation/candidate/deduction pipeline. |
| `private_solver/stop_conditions.py` | avoid/reference | `solver.py` | Old loop-control concept only; native solver should have deterministic formula-plan completion. |
| `private_solver/frontier_audit.py` | reference only | private calibration tooling | Possible private audit ideas, but avoid public coverage-fallback lineage. |

Observation and pattern details:

| Old component | Reuse level | Target | Notes |
| --- | --- | --- | --- |
| `observation/slice_patterns.py::_slice_support` | adapt | `patterns.py` | Strong utility for Step_1 candidate/result slice evidence. Change target from support `OUT` to computed unary candidate/result. |
| `_plain_and_inverted_candidates` | reference/adapt | `patterns.py` | Search loop is unnecessary. Rebuild formula-guided slice mappings from known unary operator instead of discovering arbitrary IN-to-OUT slices. |
| `_constant_candidates` | adapt carefully | `patterns.py` | Use for shift fill-edge evidence only. Coincidental constants should be partial/diagnostic; rotates should use wrap evidence, not fill constants. |
| `_annotate_rotate_like_hints`, `_has_complementary_wraparound_evidence` equivalent | adapt | `patterns.py` | Keep wraparound evidence logic but store structured records, not prose hints. |
| `_rank_key`, `_suppress_contained_weaker_records` | adapt | `patterns.py` | Good compactness tools. Re-rank under new support levels and evidence caps. |
| `_range_payload`, `_range_text` | adapt | `patterns.py` / `dto.py` | Keep machine range metadata; public text should prefer bit labels. |
| `observation/detectors.py::DetectorStats` | adapt | `patterns.py` | Good compact branch stats. Add support level, mismatch count, branch coverage, and formula-guided orientation. |
| `_detect_conditional_follow` | adapt | `patterns.py` | Direct evidence for `XOR` condition-zero follow, `AND` condition-one follow, `OR` condition-zero follow. |
| `_detect_conditional_invert` | adapt | `patterns.py` | Direct evidence for `XOR` condition-one invert. |
| `_detect_conditional_force` | adapt | `patterns.py` | Direct evidence for `AND` force-zero and `OR` force-one. |
| `_detect_selector_split` | adapt | `patterns.py` | Direct evidence for `CHOICE(selector,true_source,false_source)`. Preserve formula roles; do not search all permutations publicly. |
| `_detect_consensus` | adapt | `patterns.py` | Direct evidence for `MAJ`. |
| `_passes_threshold` and constants | adapt | `patterns.py` | Keep `MIN_APPLICABLE_BITS = 12`, `MIN_APPLICABLE_ROWS = 3`, `MIN_EXACT_ROWS = 1` as evidence-quality thresholds, not materialization gates. |
| `run_detectors` | avoid as architecture | private calibration only | Old exhaustive visible-column search leaks discovery framing. Native `patterns.py` emits evidence for planned on-formula operation only. |
| `observation/analyzer.py::analyze_observation` | avoid | none | Old orchestration creates claims, hypotheses, seeds, and search candidates. |
| `_attach_observation_examples`, `_attach_detector_examples` | adapt concept | `rewrite_input.py` / `patterns.py` | Deterministic example selection is useful; remove old notes/prose and claim/hypothesis attachment. |
| `_composition_source_columns` | reference | `column_plan.py` / `disclosure.py` | Source visibility concept is useful, but native source policy differs by allowing `IN` in Step_2+. |
| `_build_relation_records` | avoid | none | Old `RelationRecord`, `R*` refs, and mechanism sharpening are not part of new DTO. |
| `observation/analysis.py::SeedDraft`, `ObservationAnalysis` | avoid | none | Old seed/hypothesis model conflicts with formula-guided column plan. |
| `observation/claim_builder.py::_find_complementary_pair` | adapt concept | `patterns.py` | Useful bundling of follow/invert and force/follow evidence by known operator. |
| `_recompute_grouped_rows` | adapt | `patterns.py` | Useful row aggregation; convert old `Row_0` style to new row ids if needed. |
| `_direct_binary_seed_columns` | reference | `patterns.py` | Directness/orientation checks are useful privately; do not emit seeds. |
| `build_step2_claims` | avoid | none | Emits `PatternClaim`, `OperationHypothesis`, `SeedDraft`, `search_hint`, and `claim_summary` in old terms. |
| `observation/unary_grouping.py::UnaryEvidence` | adapt | `patterns.py` private helper | Shape is useful; remove `P*` ids and operation-hint prose. |
| `classify_unary_evidence` | reference/adapt | `patterns.py` | New classification should come from parsed formula operator, not inferred prose hints. |
| `build_unary_cluster_key`, `group_unary_evidence` | reference | `patterns.py` | Useful grouping idea; avoid public claim clusters. |
| `_infer_operator_and_family`, `_constant_interpretations` | reference | `patterns.py` | Formula already knows operator; use only to validate evidence-family mapping. |
| `build_unary_claims_and_hypotheses` | avoid | none | Leaks `C*`, `H*`, search hints, and transformation notes. |
| `example_selection.py::build_observation_examples` | adapt | `rewrite_input.py` / `patterns.py` | Deterministic selected rows are useful; remove free-prose `note` and old matched/excluded DTO classes. |

Candidate, validation, and deduction details:

| Old component | Reuse level | Target | Notes |
| --- | --- | --- | --- |
| `candidates/evaluator.py::_evaluate_candidate_values` | adapt | `calculation.py` | Good row-count and evaluation failure handling. |
| `_hamming_distance`, `_equal_run_lengths` | copy/adapt | `validation.py` | Useful primitive comparison metrics. |
| `_stable_matching_slices` | adapt | `validation.py` | Useful support-row `OUT` comparison evidence for root and diagnostic non-root columns. Not local structural evidence. |
| `_candidate_xor_diff_rows` | adapt | `validation.py` | Useful `ColumnComparison` details. Do not expose diff columns as sources. |
| `_residual_summary` | adapt | `validation.py` | Useful diagnostic signal; remove dependency on materialized diff columns as visible sources. |
| `_redundancy_summary` | adapt | `validation.py` | Useful distinct-visible-trace signal. Not a materialization gate in v1. |
| `_complementarity_summary` | adapt cautiously | `validation.py` | Useful evidence that a candidate covers bits/rows visible columns do not. Avoid future-column leakage and off-formula framing. |
| `_public_evidence_features` | adapt | `validation.py` | Good bundle of comparison metrics. Split into local structural evidence, column comparisons, and composition evidence. |
| `evaluate_candidates` | avoid as pipeline | `calculation.py` / `validation.py` | Old pipeline scores search candidates against `OUT`, emits fit labels/prose, and compares query target naming incorrectly. |
| `CandidateRecord` construction | avoid | `dto.py` | Old fields `symbolic_relation`, `fit_explanation`, `materialization_value`, and prose examples are banned. |
| `candidates/local_evidence.py::build_candidate_local_records` | avoid/adapt concept | `validation.py` | Old local records are candidate-vs-`OUT` prose; new local structural evidence must be candidate-internal and structured. |
| `candidates/attachment.py` | avoid | none | Old ref attachment uses `P/C/H/S` lineage and shared claims. |
| `candidates/planner.py::plan_candidates` | avoid | `column_plan.py` fresh | Old ranks search-derived seeds. Native candidates are formula-plan frontier nodes. |
| `candidates/plan.py::CandidatePlan` | adapt concept | `column_plan.py` / `dto.py` | Step-local candidate id/expression/source refs are useful; drop seed refs and inclusion bases. |
| `candidates/plan.py::CandidateFitAssessment` | adapt concept | `validation.py` | Compact validation metrics are useful; rename around planned materialization validation. |
| `deduction/trace_value.py::VisibleTraceValue` | adapt concept | `trace.py` / `validation.py` | Useful visible-trace distinctness concept; do not use for search candidate selection. |
| `find_redundant_groups`, `has_distinct_visible_trace` | reference/adapt | `validation.py` | Useful diagnostics only. |
| `deduction/ambiguity.py::DominanceComparator` | avoid/reference | private calibration only | Off-formula ambiguity handling is out of v1 public proof. |
| `deduction/planner.py::PublicCandidateEvidence` | adapt concept | `validation.py` | Reuse fit-metric categories only. |
| `plan_deduction` | avoid | none | Major conflict: materialize/reject search decisions, ambiguity slots, `D*`/`G*` ids, and prose justifications. |

Grounding, DTO, runtime, and rewrite details:

| Old component | Reuse level | Target | Notes |
| --- | --- | --- | --- |
| `contracts/schemas.py` DTO classes | avoid | `dto.py` fresh | Old classes encode public search/deduction/prose. Use categories only. |
| `contracts/validator.py::_check_unique` | copy/adapt | `disclosure.py` | Generic uniqueness helper is safe. |
| `validate_observation`, `validate_candidates`, `validate_deduction` | reference | `disclosure.py` / `validation.py` | Reimplement lineage/order/reference checks against new DTOs. |
| `contracts/ids.py` old id constructors | avoid | `ids.py` if added | Do not reuse old prefixes. Reuse helper pattern only. |
| `grounding/final_answer.py::materialized_column_bindings` | reference | `calculation.py` / `dto.py` | Public materialized columns carrying support+query values is essential; old candidate binding format is obsolete. |
| `derive_public_final_answer_path` | adapt | `validation.py` / `rewrite_input.py` | Strong invariant: final answer comes from public materialized root column. New root is known from column plan, so no ambiguity selection. |
| `_exact_observed_out_match` | adapt | `validation.py` | Root column must match every support-row `OUT`. |
| `grounding/builder.py` | reference/avoid | `rewrite_input.py` | Old grounded summaries prove rewrite-facing projection is useful; do not reuse old summary classes or JSON dumps. |
| `runtime/models.py::InvestigationExample`, `InvestigationProblem` | adapt | `input.py` | Shape is close. New object should expose `target_input` and isolate private metadata. |
| `runtime/models.py::RuntimeProblemRequest` | avoid | none | Old `StepInput` pipeline object is not needed. |
| `runtime/models.py::BatchRunSummary` | adapt later | `debug_export.py` / `batch.py` | Useful only for opt-in debug/batch summaries. |
| `runtime/adapter.py::build_runtime_problem_request` | avoid/reference | `solver.py` / `input.py` | Old adapter invokes old private solver. Reference only for compatibility concerns and row-object shape. |
| `runtime/visible_trace.py::build_visible_trace` | avoid | `trace.py` fresh | It is a retired stub. |
| `runtime/executor.py` | adapt later | `debug_export.py` / `batch.py` | Keep `_sanitize_path_component`, `_json_ready`, `_relative_to`, `_read_json`, and batch-loop ideas for explicit export only. |
| `runtime/cli.py` | avoid/reference | later tooling | CLI is old runner-specific. |
| `rewrite/adapter.py::RewriteConfig`, `RewriteResult`, `RewriteAdapter` | adapt later | `rewrite_input.py` / `renderer.py` | Architecture of optional client plus fallback is useful. Switch from `GroundedProblemSummary` to `BitRewriteInput`. |
| `_validate_markdown_output` | adapt later | `renderer.py` | Keep empty/JSON-like rejection and coverage/order guardrail shape. New validator must enforce exactly one boxed answer and no separate strict `Answer:` line. |
| `_validate_final_answer_rendering`, `_rendered_final_answers` | adapt later | `renderer.py` | Very relevant. Remove `Answer:` line acceptance; require exactly one `\boxed{final_answer}`. |
| `_required_public_tokens`, `_candidate_order_is_preserved` | reference/adapt later | `renderer.py` | Use new CoT aliases and `Col_N` order, not old problem ids/candidate decisions/rejected ids. |
| `rewrite/prompts.py` | reference only | deferred CoT prompt | Do not copy old prompt; retain instruction ideas: do not invent, repair, change answer, or use hidden state. |
| `rewrite/client.py::RewriteClient`, `OllamaRewriteClient` | copy/adapt later | `client.py` | Clean client protocol and HTTP implementation are reusable once CoT contract resumes. |
| `runner.py::ArtifactWritingRunner`, `runtime/executor.py::run_investigation_batch` | reference/adapt later | `debug_export.py` / `batch.py` | Use explicit public/private artifact separation ideas only. Normal API writes no artifacts. |
| `pipeline.py` | avoid | `solver.py` fresh | Old `StepInput`, `StepResult`, `PipelineResult`, and `Pipeline.run` call search/deduction architecture. |

Old internals that are implementation blockers if copied blindly:

- `core/formula.py` does not retain `ParsedOperator.negated`; fused negated unary must be represented or normalized deliberately.
- `core/dag.py` dedupes leaves only; new equivalent-subexpression dedup must be stronger.
- `private_solver/formula_replay.py` serializes each composition node as a separate step; new `column_plan.py` must group independent ready compositions in the same wave.
- `core/step_rules.py` rejects `IN` as a Step_2+ source; new policy allows visible `IN`, including `XOR(Col_1,IN)`.
- `observation/slice_patterns.py` and `observation/detectors.py` target `OUT` and search over visible columns; new ordinary pattern evidence targets formula-guided computed candidates/results.
- `candidates/evaluator.py` names query-row value `candidate_target_value`; new names should be `computed_query_value` or `query_computed_value` to avoid confusing query input with output.
- `grounding/final_answer.py` chooses among materialized candidates; new root column is known from the public column plan and must be validated strictly.
- `rewrite/adapter.py` accepts `Answer:` lines and requires problem ids/old candidate ids; new v1 should have exactly one boxed answer and no problem id in final CoT.
- `runtime/executor.py` and `runner.py` write artifacts as normal runner behavior; new normal `reasoning.py` must remain text-first and clean.

Implementation extraction order from the audit:

1. Copy/adapt `bit_ops.py` and bit-label helpers first.
2. Adapt expression/operator parsing next, with explicit tests for compact suffixes, `ROTR`, `CH`, and fused negated unary.
3. Implement formula AST/canonical keys and evaluator together so formula replay can be verified early.
4. Implement `input.py` from loader concepts and wire `reasoning_bit_manipulation` smoke import early.
5. Implement `column_plan.py` fresh using old replay only as a sketch, especially for `Step_1` and expression rendering.
6. Implement `calculation.py` around exact evaluator outputs and full row/bit matrices.
7. Implement fresh DTOs and disclosure validation before adding rich evidence.
8. Extract Step_1 and Step_2+ detector math into formula-guided `patterns.py`.
9. Adapt validation metrics and final-answer invariants.
10. Defer rewrite client/prompt and debug-export code until the core public proof path is stable.

## Old Test Reuse For New Test Matrix

The old `procedural_cot_reasoner/tests/` suite is a source of low-level semantics and regression ideas, not a suite to copy wholesale. New tests should port behavior that matches the native proof-reconstructor model and reject old search/deduction/artifact defaults that conflict with the new public/private boundary.

Old tests worth porting directly as semantics:

- `test_investigation_loader.py`: default canonical artifact load, deterministic selection by id/limit, missing file failure, malformed accepted-row failure.
- `test_step_rules.py`: fused negated unary parsing, `ROTR -> ROTL`, commutative canonicalization, `CHOICE` operand-order preservation, non-canonical expression rejection, bit-label conventions.
- `test_observation.py`: Step_1 slice families, rotate wraparound evidence, negated-shift evidence, Step_2 XOR follow/invert behavior, AND/OR force/follow behavior, `CHOICE` selector split, `MAJ` consensus, no negated binary/ternary public operators.
- `test_candidates.py`: deterministic candidate-local records, candidate source rejection, support-row comparison summaries, query-row candidate value computed without scoring it against `OUT`, row/bit comparison payloads, redundancy/complementarity raw measurements as validation-data inspiration.
- `test_contracts.py`: public/private field boundary, reference-integrity validation, operator/expression mismatch rejection, candidate-local reference checks.
- `test_grounding.py`: final answer path must come from a public materialized column and must not trust private formula/gold-answer metadata.
- `test_rewrite.py`: rewrite guardrails for non-JSON markdown, exact boxed answer, missing answer, substring-only answer mention, conflicting answer, and answer immutability.
- `test_runner.py`: artifact separation concepts, failure metadata, and private-diagnostics isolation for explicit debug/export mode only.

Old tests that need reinterpretation instead of direct porting:

- Old `test_step_rules.py` rejects `XOR(Col_1,IN)` in `Step_2`. The native reasoner explicitly allows `IN` as a visible Step_2+ source, so the new source-policy suite must include `XOR(Col_1,IN)` as a positive regression test.
- Old `test_observation.py` and `test_candidates.py` use search objects such as `PatternClaim`, `CandidateSeed`, legacy ids, fit labels, and prose fields. Port detector semantics and computed values, not those public classes or field names.
- Old `test_grounding.py` and `test_rewrite.py` expose problem ids, `Answer:` lines, grounded-summary JSON dumps, seed ids, claim ids, candidate-decision prose, and audit-style markdown. New rewrite/fallback tests should keep only answer-locking and markdown guardrails until the CoT template contract resumes.
- Old `test_runner.py` writes artifact trees for normal runner calls. New normal `reasoning.py` execution must not write DTO/debug artifacts; artifact tests belong only to explicit debug/export tooling.

Artifact-backed fixture rows selected for new integration tests:

| Problem id | Reused reason |
| --- | --- |
| `0031df9c` | unary root `ROTL6(IN)` with one public step and final answer `00110100` |
| `00066667` | binary root with fused negated unary leaf and final answer `10010111` |
| `000b53cf` | `CHOICE` ternary role-preservation case with final answer `01000011` |
| `01d894fb` | `AND` binary behavior with final answer `11000000` |
| `004ef7c7` | nested multi-wave binary composition with final answer `11111111` |
| `01e395d0` | three-wave public trace with `SHR_4(IN)`, `ROTL_3(IN)`, `NOT_SHL_7(IN)`, `XOR(Col_2,Col_3)`, `OR(Col_1,Col_4)`, final answer `01011101` |
| `0ec17d2e` | stress formula with reused subexpressions and expected root `Col_8`, final answer `00111111` |

Use explicit package-scoped verification commands from `references/tonghuikang/` because default pytest discovery is configured for `.claude`:

```text
uv run --frozen pytest reasoners/bit_manipulation/tests -q
uv run --frozen ruff format reasoners/bit_manipulation
uv run --frozen ruff check reasoners/bit_manipulation
```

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
- `OperationHypothesis`: operation-level grouped evidence, exact operator, expression, public sources, result column, source visibility, row/bit/slice evidence coverage. Keep this as a fresh native structured descriptor, not the old claim/hypothesis object. Do not carry forward `transformation_note`, `search_hint`, or prose labels.
- `CandidateSeed`: operator, arity, source columns, expression, supporting evidence refs.
- `CandidateRecord`: computed expression, row values, matching/excluded rows, bit totals, contiguous slice evidence, XOR deltas, residual/redundancy/complementarity summaries, materialization value summary.
- `GroundedStepSummary`: useful only as old evidence that rewrite-facing payloads need ordered step summaries, computed columns, materialized columns, and visible columns before/after step. Do not reuse the class or old observation/candidate/deduction fields.
- `GroundedProblemSummary`: useful only as old evidence that rewrite-facing payloads need `target_input`, steps, final answer, and final answer path. Do not reuse the class as the new schema; Batch 8 defines `BitRewriteInput` instead.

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
```

`XOR(Col_1,IN)` is legal in the new reasoner when `IN` is visible before the composition step; the public expression is flat and source-legal.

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
- `Step_2+` expressions may use `IN` and already-visible public `Col_N` sources.
- `OUT` is not a legal expression source.
- `Diff_Col_N_X_OUT` is diagnostic and not a legal expression source by default.
- unknown columns are not legal sources.
- stale columns are not legal sources.
- private aliases such as `U1` are not legal sources.
- inline nested arguments are not legal sources in composition steps.
- same-wave candidates are not legal materialization sources until the next step.

Old tests already cover invalid expressions like:

```text
SHR_1(U1)
XOR(Col_1,OUT)
XOR(Col_1,Diff_Col_1_X_OUT)
XOR(Col_1,Col_9)
XOR(Col_1,SHR_1(IN))
```

Do not preserve the old invalidity of `XOR(Col_1,IN)`. Batch 1 and Batch 2 settled that `IN` is always visible and may be a Step_2+ source.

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

Batch 2 decision:

- keep accepting top-level infix ` XOR ` when parsing current artifacts.
- lower infix input into a normal `XOR(left,right)` AST before column planning.
- never emit infix expressions in public DTOs.
- use canonical structural keys for private deduping only; public column order follows first occurrence in artifact traversal.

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
- commutative public expression arguments render in public source order: `IN`, then ascending `Col_N`.
- `CHOICE` preserves selector, true-source, false-source argument order.
- repeated equivalent subexpressions reuse the first materialized `Col_N`.
- repeated operands such as `XOR(Col_1,Col_1)` remain explicit and are not algebraically simplified.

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

```text
Formula: AND(NOT(SHL4(IN)),OR(ROTL2(IN),NOT(SHR1(IN)))) XOR XOR(SHR1(IN),ROTL2(IN))
Problem id: 0ec17d2e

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

Final query value: 00111111
```

This stress case shows the intended differences from old replay. The old one-composition-per-step trace serializes the two independent Step_2 compositions. The new column plan groups both ready compositions into `Step_2`. It also reuses `ROTL_2(IN)` as one public column and separately materializes `SHR_1(IN)` because it appears independently outside the fused `NOT_SHR_1(IN)` leaf.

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

- `same_slice_equality`: same-position candidate/result slice equals the same-position `IN` slice.
- `inverted_slice_equality`: same-position candidate/result slice equals the bitwise inverse of the same-position `IN` slice.
- `shifted_slice_equality`: candidate/result slice equals a shifted or wrapped `IN` slice.
- `inverted_shifted_slice_equality`: candidate/result slice equals the bitwise inverse of a shifted or wrapped `IN` slice.
- `constant_region`: candidate/result fill-edge slice is consistently all `0`s or all `1`s.

`inverted_slice_equality` is a new public evidence family for the new reasoner. It makes `NOT(IN)` first-class instead of treating it as an offset-zero case of `inverted_shifted_slice_equality`.

Important boundary:

- Step_1 pattern generation compares visible `IN` and the current unary candidate/result value.
- They do not need private formula node ids.
- They do not use query-row answers.
- They should emit public pattern evidence, not materialization decisions.
- Support-row `OUT` comparison belongs to validation, root outcome checks, diagnostic comparison records, and candidate-frontier composition evidence.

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

- truth-table signature: compactly states that the candidate/result bits match the truth table for the hypothesis operator
- XOR difference: for `XOR`, records that `result XOR source_a == source_b` and/or `result XOR source_b == source_a`
- one-support intersection: for `AND`, states that result `1` bits are exactly where both sources are `1`
- zero-support intersection: for `OR`, states that result `0` bits are exactly where both sources are `0`

`truth_table_signature_pattern` should be summarized. Do not emit a long per-bit table unless no shorter evidence can make the current operation hypothesis publicly explainable.

Old detector thresholds:

```text
MIN_APPLICABLE_BITS = 12
MIN_APPLICABLE_ROWS = 3
MIN_EXACT_ROWS = 1
MAX_EXCLUDED_ROWS = 1
```

New reasoner decision:

These thresholds are reused as default coverage adequacy thresholds, not materialization gates. The private formula prior scopes which on-formula frontier operation is being reconstructed. Pattern evidence should honestly report whether the visible support is `direct`, `partial`, `diagnostic`, or `fallback`.

Batch 4 mapping:

- Keep `MIN_APPLICABLE_BITS = 12` as the default adequacy threshold for behavioral Step_2+ branch evidence, capped by the maximum applicable bit count for the current family or branch.
- Keep `MIN_APPLICABLE_ROWS = 3` as the default row-coverage threshold, capped by available support-row count.
- Keep `MIN_EXACT_ROWS = 1` as a sanity floor. Evidence with zero exact applicable rows is diagnostic.
- Do not reuse old `MAX_EXCLUDED_ROWS = 1` as an acceptance threshold. In the new DTO, any mismatched bit prevents `direct` and `partial` support.
- Use `direct` only when required families/branches are present, capped coverage thresholds are met, at least one exact row exists, and there are zero mismatches.
- Use `partial` for non-contradictory but incomplete support, including missing branch coverage, weak row/bit coverage, and ambiguous rotate-wrap evidence.
- Use `diagnostic` for useful-but-insufficient evidence, mismatched evidence, or coincidental constants that do not conclusively support the operation.
- Use `fallback` when fallback families carry the explanation because primary behavioral evidence is weak or absent.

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
  row_id = Row_1
  bit_slice = b7..b5
  source_values = {Col_1: 101, Col_2: 000}
  expected_result_value = 101
  matches = true

PatternEvidence:
  family = conditional_invert_pattern
  operator_supported = XOR
  relation = conditional_invert
  row_id = Row_2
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
  composition evidence records deterministic immediate formula-adjacent operator results over candidate ids when all operands are available and the compactness cap does not prune them
  root OUT agreement is required only for the root column
```

Concrete validation example for current `XOR(Col_1,Col_2)` hypothesis:

```text
RowComparison:
  row_id = Row_1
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
  candidate_N was computed exactly from legal visible source refs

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

Do not put `stable_matching_slice_to_out` or `stable_differing_slice_to_out` in local structural evidence. They compare to support-row `OUT`, so they are comparison-slice relations in `ColumnComparison` or composition-evidence summaries. Local structural evidence should describe candidate-internal facts only.

Example local evidence for an intermediate column:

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

Batch 7 candidate-frontier composition evidence findings:

Old residual and complementarity measurements in `candidates/evaluator.py` are useful raw concepts for structured `CompositionEvidence`, but the old planner's search/rejection framing is not reusable. Do not port `fit_explanation`, `materialization_value`, `symbolic_relation`, candidate rejection bases, slot ambiguity control, or prose justifications. The new reasoner has already scoped current-wave candidates from the formula-derived column plan.

Reusable old-code concepts:

- support-row anonymous composed values compared to visible `OUT`.
- XOR deltas between composed values and `OUT`.
- matching and differing bit lists.
- stable matching/differing slices.
- residual bit counts as structured comparison data.
- complementarity rows/slices where a candidate or anonymous composed value matches `OUT` and prior visible columns do not.

New v1 rule: composition evidence is formula-adjacent only. After current-wave candidates are computed, inspect immediate formula parent nodes of current candidates. Emit `CompositionEvidence` only when all operands are available as current `candidate_N`, visible `IN`, or prior-step visible `Col_N`. Do not try every operator over every candidate pair, do not rank anonymous compositions by `OUT` fit, and do not emit rejected/off-formula alternatives.

Public composition source kinds must include `IN` explicitly:

```python
CompositionSourceKind = Literal[
    "candidate",
    "visible_column",
    "input",
]
```

Use `ref_kind="input"` and `ref_id="IN"`; do not model `IN` as a public `Col_N`.

Public composition scopes:

```python
CompositionScope = Literal[
    "candidate_frontier",
    "candidate_with_visible_source",
]
```

`candidate_with_visible_source` includes candidate plus prior-step `Col_N`, and candidate plus `IN`. `candidate_frontier` covers same-wave candidate groups.

Ternary rules:

- `CHOICE` preserves `selector`, `true_source`, and `false_source` roles exactly.
- `MAJ` uses symmetric `majority_source` roles. Public source ordering for symmetric roles is `IN`, then ascending visible `Col_N`, then ascending `candidate_N`.

Composition evidence must not name future result columns, future steps, private formula parent ids, private formula node ids, formula provenance, or anonymous query-row answer paths. It also does not change source legality: same-wave candidates remain illegal materialization sources for one another.

Read-only artifact probe for Batch 7:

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

Use `MAX_COMPOSITION_EVIDENCE_PER_STEP = 4`. Current artifacts had at most two formula-adjacent groups per step, so four gives slack while keeping rewrite payloads bounded. If future formulas exceed the cap, select root-adjacent parent groups first when privately knowable without leakage, then groups with more current candidates, then ternary before binary, then Batch 2 first-seen parent traversal order. Record omission counts and `omitted_reason="composition_evidence_cap"` without naming omitted future columns or private nodes.

Reusable behavior:

- evaluate a hypothesis flat expression from visible public sources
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

Evidence compactness findings from old code:

- `candidates/evaluator.py` capped old `stable_matching_slices` at six records and used `[:6]` for some complementarity slice summaries.
- The cap is useful as a v1 presentation limit, but the old records were search-fit summaries and often prose-adjacent.
- Reuse the idea of deterministic compact slice summaries; do not reuse old `fit_explanation`, `materialization_value`, `symbolic_relation`, or prose local-evidence fields.
- New v1 caps are `MAX_PATTERN_SLICES_PER_FAMILY = 6` and `MAX_LOCAL_STRUCTURAL_EVIDENCE_PER_CANDIDATE = 6`.
- Caps apply to compact evidence views, not to mechanical computation. Every materialized candidate still needs full row values and full `BitCalculation` records for every support row, query row, and bit.
- Public DTO steps should store replayable visible-trace deltas rather than full repeated visible table snapshots. Private debug artifacts may store full snapshots if isolated from public proof and rewrite input.
- `rewrite_input.py` should receive selected evidence and summaries, not the full computation matrix by default. The public DTO remains the replay/audit source of truth.

Preliminary validation-signal detector experiments:

The old `candidates/evaluator.py` data was useful for identifying raw signal categories, but its fit classes, prose fields, and materialization-value wording should not be reused. To test whether candidate-local structural signals are useful in the new formula-guided setting, ad hoc read-only probes were run over the current accepted artifact rows. These probes parsed formulas, evaluated operation-like materialized columns in memory, and counted candidate-internal local structural signals. They did not write files.

First probe, three accepted problems:

- `00066667`: `XOR(SHL1(IN),NOT(SHL7(IN)))`.
- `000b53cf`: `CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))`.
- `0ec17d2e`: `AND(NOT(SHL4(IN)),OR(ROTL2(IN),NOT(SHR1(IN)))) XOR XOR(SHR1(IN),ROTL2(IN))`.

Useful examples from that probe:

- `00066667`, `SHL_1(IN)`: `constant_region b0 = 0` across 8 support rows.
- `00066667`, `NOT(SHL_7(IN))`: dense full-width structure with `one_count=57`, `total_bits=64`, `density=0.891`; also `constant_region b6..b0 = 1111111`.
- `000b53cf`, `SHR_1(IN)`: `sparse_region b7..b4` with `one_count=9`, `total_bits=36`, `density=0.25`.
- `0ec17d2e`, `NOT(SHL_4(IN))`: `constant_region b3..b0 = 1111` across 7 support rows.
- `0ec17d2e`, `OR(ROTL_2(IN),NOT(SHR_1(IN)))`: `dense_region b7..b0` with `one_count=44`, `total_bits=56`, `density=0.786`.

The first probe exposed a bad rule: `stable_slice_value` cannot mean only `distinct_value_count <= 2`. A one-bit slice always has at most two values, so this emitted many trivial `stable_slice_value bN distinct=["0", "1"]` records. The new rule requires `width >= 2` and `most_common_value_row_count >= min(3, support_row_count)`.

Second probe, three new accepted problems:

- `0031df9c`: `ROTL6(IN)`.
- `004ef7c7`: `OR(SHR3(IN),XOR(ROTL1(IN),NOT(SHL3(IN))))`.
- `00754598`: `XOR(SHL3(IN),SHR2(IN))`.

The refined rules reduced noise while preserving useful records:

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

Representative retained records:

- `004ef7c7`, `SHR_3(IN)`: `constant_region b7..b5 = 000`, `sparse_region b7..b1 density=0.232`, and `stable_slice_value b7..b4 distinct=["0000", "0001"]`.
- `004ef7c7`, `NOT(SHL_3(IN))`: `constant_region b2..b0 = 111`, `dense_region b7..b0 density=0.750`, and `stable_slice_value b3..b0 distinct=["0111", "1111"]`.
- `00754598`, `SHL_3(IN)`: `constant_region b2..b0 = 000`, `sparse_region b4..b0 density=0.244`, and `stable_slice_value b3..b0 distinct=["0000", "1000"]`.
- `00754598`, `SHR_2(IN)`: `constant_region b7..b6 = 00`, `sparse_region b7..b4 density=0.167`, and `stable_slice_value b7..b5 distinct=["000", "001"]`.

That run showed exact-same-slice redundancy between density and support-region families, for example `dense_region b4` plus `zero_support_region b4`. This led to two refinements: `one_support_region` and `zero_support_region` require `width >= 2`, and selection suppresses exact-same-slice duplicates across all local evidence families.

Full accepted-set probe:

```text
accepted problems parsed: 1579
operation-like materialized columns evaluated: 5348
parse failures: 0
```

Variants tested:

```text
A: support regions allow width >= 1; suppress only density/support exact duplicates
B: support regions require width >= 2; suppress only density/support exact duplicates
C: support regions require width >= 2; suppress exact-same-slice duplicates across all families
D: support regions require width >= 2; density also requires width >= 2; exact-same-slice unique
```

Results:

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

Use variant C as the provisional implementation default. Variant D was too aggressive because removing single-bit density increased empty local-evidence columns from `467` to `1294`. Some columns having no local structural evidence is acceptable because local evidence is optional and full computation/root validation still carry the proof, but the detector should not be made sparse without a strong reason.

Implementation must turn these probes into a repeatable calibration loop. The loop should run across all accepted rows, report family counts, selected records per candidate, empty columns, cap omissions, overlap suppressions, single-bit records, root/non-root splits, support-level distributions, and representative examples. It must be easy to run repeatedly while detector definitions and thresholds are refined.

The calibration loop should also cover the earlier pattern detectors, not only Batch 6 validation signals. Re-run aggregate checks for Step_1 unary body/fill/wrap grouping, Step_1 shift-vs-rotate `constant_region` behavior, Step_2 `XOR`/`AND`/`OR` branch coverage and orientation choices, `CHOICE` selector-split evidence, `MAJ` consensus evidence, fallback family use, support-level assignments, pattern slice caps, and rewrite-pruned payload size.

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
- final answer must appear exactly once in an authoritative rendering
- final answer must not be altered
- required public tokens must appear
- step/candidate order must be preserved

New reasoner adjustment:

Keep final-answer immutability and ordered-step constraints for the later rewrite layer. Remove old candidate-decision token requirements because the new DTO has no public decision/search layer. The procedural solver should still emit only structured data.

Batch 8 rewrite-input findings:

- `rewrite/adapter.py` is useful for downstream guardrail ideas, not for the new proof DTO shape.
- Reuse the idea that optional LLM output must be non-empty markdown and must not be JSON-shaped.
- Reuse the idea that final answer rendering is validated after rewrite.
- Reuse the idea that substring-only answer mentions are insufficient; the answer must appear in an authoritative final-answer rendering such as `\\boxed{...}`.
- Reuse the idea that conflicting answer renderings are invalid.
- Reuse the idea that required order and coverage can be validated after rewrite, but map DTO ids into CoT aliases such as `Step N`, `Candidate N`, and `Col_N` when those aliases are intentionally exposed. Do not require raw old claim/candidate-decision/search ids in final CoT.
- Reuse disabled/missing-client fallback as a concept, but the fallback should now consume `BitRewriteInput` and mechanically render minimal markdown from locked public facts.

Do not reuse these old rewrite payload concepts:

- `GroundedProblemSummary` as the new schema.
- `GroundedObservation`, `GroundedCandidateSummary`, or `GroundedDeductionSummary` as public DTO types.
- old candidate decisions such as `materialize/reject` in rewrite contracts.
- old decision bases such as `strong_fit`, `weak_fit`, `row_failures`, or `redundant`.
- old claim summaries, hypothesis summaries, seed ids, group justifications, or search/deduction prose.
- old candidate order validation over rejected/off-formula candidates.
- prompt language that asks the model to rewrite “chain-of-thought” from search traces.

New rewrite-input boundary:

```text
BitProofDTO
  -> disclosure validation
  -> BitRewriteInput
  -> optional LLM CoT renderer
      -> if valid: return CoT markdown
      -> if unavailable/invalid: return deterministic fallback CoT
```

`rewrite_input.py` packages `BitRewriteInput`; it does not generate prose. A separate rewrite renderer/adapter may produce CoT text. The deterministic fallback CoT renderer is part of the rewrite boundary because `references/tonghuikang/reasoning.py` expects `reasoning_bit_manipulation(problem)` to return text with `\\boxed{...}`. It is not part of the proof DTO or evidence-generation core.

The old `procedural_reasoner/validator.py` JSON rewrite response validator is also only a concept source. It validates a JSON rewrite object with fixed fields, but the new rewrite boundary keeps the preferred LLM output as prompt-grounded CoT markdown, not JSON. Useful ideas to carry forward are exact boxed-answer preservation, step order checks, forbidden-private-data checks, required evidence coverage checks, and rewrite contract validation. Do not copy the old JSON response shape.

The exact CoT template remains intentionally open and deferred. The current direction is constrained public solver-trace CoT with exactly one boxed answer, no problem id, and no artifact/private metadata.

## Artifact Runner Decisions To Reuse Carefully

The old `procedural_cot_reasoner/runner.py` and `runtime/executor.py` are useful concept sources for explicit artifact export, but not for the default new bit reasoner API.

Reusable ideas:

- separate public run artifacts, private diagnostics, status files, and batch summaries
- use a repo-local `.tmp` artifact root rather than `/tmp` or legacy `procedural_reasoner/.tmp` paths
- write one compact status record per problem in explicit debug/batch runs
- write batch-level `run_summary.jsonl` and aggregate failure summaries
- keep private solver diagnostics under a `private/` subtree

New reasoner adjustments:

- normal `references/tonghuikang/reasoning.py` execution should not write DTO/debug artifacts or skip records
- explicit bit reasoner debug/batch export should use `references/tonghuikang/.tmp/bit-manipulation-reasoner/`
- `public/{problem_id}/bit_proof_dto.json` is the authoritative complete public proof artifact
- `public/{problem_id}/steps/Step_N/` contains per-step derived DTO views for inspection, including `step_dto.json`, `visible_trace_before.json`, `materializations.json`, `pattern_evidence.json`, `calculations.json`, `validation.json`, and `visible_trace_delta.json`
- Step_2+ public step folders may include `frontier_composition_evidence.json` when emitted
- `private/{problem_id}/steps/Step_N/` may contain formula-node, lowering, raw detector, raw composition, and raw calculation debug data
- private per-step artifacts must never feed `rewrite_input.py`, optional LLM rewrite, deterministic fallback CoT, public DTO construction, or final reasoning text

Old runner behaviors not to reuse as defaults:

- writing full artifact trees for every normal reasoning call
- putting rewrite prompts/responses into normal SFT generation output
- treating old grounded summaries as the public proof schema
- allowing debug/private artifacts to become rewrite-layer inputs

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
    column_plan: list[ColumnPlanNode]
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
    source_refs: list[str]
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

`PatternEvidence` must enumerate every row/slice/bit fact that supports the hypothesis. It is not enough to say that `conditional_follow_pattern` supports `XOR`; the DTO must show the rows, bit slices, source values, candidate/result target values, expected result values, relation kind, applicability, coverage, and match flags.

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
- public materialized and anonymous compositions may use `IN` and already-visible `Col_N` sources; same-wave candidates are legal only inside candidate-frontier composition evidence, never as materialization sources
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
