# Technical Implementation Checklist

## Purpose

This checklist turns `implementation_plan.md` into concrete build tasks. It assumes
the architecture, invariants, and detector policies in `implementation_plan.md` are
accepted. The goal is to remove implementation ambiguity, not to reopen design.

Use this checklist with these source documents, in this order:

1. `plan/alignment_with_old_reasoner/implementation_plan.md`
2. `plan/alignment_with_old_reasoner/diagnosis.md`
3. `plan/procedural_formula_blind_trace/research.md`
4. `plan/procedural_formula_blind_trace/companion_spec.md`

## Global Contract Checklist

- [x] Public `OUT` is always `examples[*].output_value + ["?"]` in every public phase input.
- [x] Public target row uses `IN = target` and `OUT = "?"`.
- [x] Public layers never receive `gold_answer`, `chosen_formula`, private replay node ids, hidden intermediate targets, `on_formula`, or private formula-role labels.
  - Audit note: unchecked because `runtime/adapter.py` still constructs public/runtime requests with `final_formula=problem.chosen_formula`, `target_value=problem.gold_answer`, and `final_answer=problem.gold_answer`. Those fields can then flow into `Pipeline.run(...)`/`build_grounded_problem_summary(...)` as public fallback inputs. The intended ownership rule is that `gold_answer` comes from the labeled problem only for private validation, scoring, regression tests, and diagnostics; it must never be used to derive or justify the public final answer. Likewise, `chosen_formula` may be used privately by formula replay or coverage validation, but the public explanation formula must be derived from the final materialized public proof path produced by the end of the private-solver step loop. Public grounding should use `final_answer_path["final_answer"]` and `final_answer_path["expression"]`/public `Col_N` lineage from the last valid materialized column, equivalent to `final_materialized_col[target_row_index]`, and should fail or mark the run unresolved when no public final-answer path exists instead of falling back to gold/formula inputs. Before rechecking, remove these fields from public-facing request construction or keep them in private diagnostics only, make `final_answer_path` mandatory for public grounding/rewrite, add diagnostics that compare the derived public answer to `gold_answer` only after public derivation, and add a guardrail test that public grounding/rewrite cannot receive or fallback to chosen-formula or gold-answer values.
  - Implementation fix: remove `final_formula`, `target_value`, and `final_answer` from public/runtime request construction or assert they are empty; change `build_grounded_problem_summary(...)` to require a validated `final_answer_path` with `source="materialized_public_column"`; write any `gold_answer` comparison only to `private/solver_diagnostics.json` after public derivation; update runner/runtime tests to prove public artifacts, grounding, and rewrite cannot receive gold/formula fallback values.
- [x] Private formula replay lives only inside the private solver.
  - Audit note: unchecked because `runtime/adapter.py` imports `private_solver.formula_replay.build_visible_trace(...)` and invokes formula replay outside `PrivateSolver`. Before rechecking, move this adapter behavior behind `PrivateSolver.solve(...)` or delete/quarantine the adapter as an explicitly private/test-only helper that cannot be used as a runtime public request builder.
  - Implementation fix: make `PrivateSolver.solve(problem)` the only production caller of `build_visible_trace(...)`; delete `runtime/adapter.py` if no longer needed or replace it with a compatibility wrapper that calls `PrivateSolver.solve(problem)` and returns only solver-produced public step inputs; mark `runtime/visible_trace.py` private/test-only or remove its public re-export; update adapter/private-solver tests so runtime never imports formula replay directly.
- [x] Runtime owns job lifecycle only: loading, parsing, configuring, artifact writing, and calling `private_solver.solve(...)`.
  - Audit note: unchecked because runtime-facing code still owns more than lifecycle. `runtime/adapter.py` imports `private_solver.formula_replay.build_visible_trace(...)`, replays `problem.chosen_formula`, and writes `final_formula`, `target_value`, and `final_answer` from investigation/gold fields into `RuntimeProblemRequest`. `pipeline.Pipeline` also remains a direct phase sequencer. The main `ArtifactWritingRunner.run_problem(...)` path is closer to the target boundary because it calls `PrivateSolver.solve(problem)` and passes empty public final-answer fallbacks, but the implementation as a whole is not yet runtime-lifecycle-only. Before rechecking, retire/quarantine the legacy adapter/pipeline paths or make them thin wrappers around the private solver, and prevent runtime DTOs from carrying formula/gold-derived public fallback fields.
  - Implementation fix: narrow runtime entry points to `load/select problem -> ArtifactWritingRunner.run_problem(problem) -> PrivateSolver.solve(problem) -> write artifacts`; remove formula/gold fields from `RuntimeProblemRequest` or retire that DTO; make `Pipeline` delegate to `PrivateSolver` or keep it only as a test helper that requires an already-derived public final path; keep `chosen_formula` and `gold_answer` inside `InvestigationProblem` and private diagnostics only.
- [x] Private solver owns the only step loop: observation, seed finalization, candidates, deduction, trace update, next step.
  - Audit note: unchecked because `private_solver/solver.py` owns the active artifact-runner loop, but `pipeline.Pipeline.run(...)` and `Pipeline.run_step(...)` still directly sequence observation, seed finalization, candidate planning/evaluation, deduction, and grounding. This violates the architecture's one-owner-per-decision-boundary rule even if the current runner mostly bypasses `Pipeline.run_step`. Before rechecking, remove the direct public-phase loop from `Pipeline` or convert it into a compatibility wrapper that delegates step execution to `PrivateSolver`.
  - Implementation fix: remove `Pipeline.run_step(...)` as a public phase sequencer or rewrite it to call `PrivateSolver.solve_steps(...)`; if a `PipelineResult` compatibility API is required, build it from `PrivateSolverResult` plus post-loop grounding/rewrite rather than re-running phases; update `test_e2e.py` and any direct `Pipeline(...)` tests to use `ArtifactWritingRunner` or the wrapper path.
- [x] Public observation, candidates, and deduction are DTO-in/DTO-out layers and never call runtime, private solver, formula replay, grounding, rewrite, or each other.
  - Audit note: unchecked because the deduction layer is not actually DTO-in. `private_solver/public_input_builder.py` builds `DeductionInputPublic`, but `PrivateSolver.run_step(...)` ignores it for planning and calls `plan_deduction(candidate_plans, candidate_output)`. `deduction/planner.py` therefore receives private `CandidatePlan` records rather than the public deduction DTO boundary described by the checklist. Before rechecking, make deduction consume `DeductionInputPublic` or an equivalent explicit boundary object containing the public candidate output, visible trace, seed lineage, and policy, with any private materialization inputs separated and documented.
  - Implementation fix: change `deduction/planner.py::plan_deduction(...)` to accept `DeductionInputPublic` as its required input and pass any still-private planning metadata through an explicit keyword-only internal bundle, for example `candidate_plans=...`; call it from `PrivateSolver.run_step(...)` as `plan_deduction(deduction_input, candidate_plans=candidate_plans)`; keep grounding/rewrite imports out of public layers and add a boundary test for the deduction API.
- [x] Public visible intermediates use only `Col_N` names.
- [x] Public formula-replay aliases such as `U1`, `U2`, private `C1`, or private `C2` never appear in public input, candidate expressions, deductions, grounding, or rewrite.
- [x] Public observation claim ids may use the public claim namespace, but that namespace must not be confused with private formula-node names.
- [x] Every visible `Col_N` has a visible `Diff_Col_N_X_OUT = XOR(Col_N, OUT)` column.
- [x] Grounding runs once per problem after the private solver finishes all public reasoning steps.
  - Audit note: unchecked because `PrivateSolver.run_step(...)` calls `build_grounded_step_summary(...)` inside every step. The runner also builds a problem-level grounded summary after the loop, so there is a problem-level pass, but grounding is not exclusively once-per-problem after public reasoning completes. Before rechecking, either move all grounding construction after the private-solver loop or rename/split the in-loop object as a non-grounded public step snapshot so the single grounding owner remains post-loop.
  - Implementation fix: remove `build_grounded_step_summary(...)` from `PrivateSolver.run_step(...)`; let the solver return only public phase DTOs, validation errors, and materialized-column bindings; in `ArtifactWritingRunner.run(...)`, after `PrivateSolverResult` is complete, build every `GroundedStepSummary`, derive and validate `final_answer_path`, then build the single `GroundedProblemSummary` and call rewrite.
- [x] Rewrite runs once per problem after grounding.
- [x] No new code imports or writes through legacy `procedural_reasoner` modules.

## Schema And DTO Checklist

- [x] Define or adapt `ObservationInputPublic` so it contains only current visible trace columns, row metadata, optional public probe tasks, and public step metadata.
- [x] Define or adapt `CandidateInputPublic` so it contains current visible trace, finalized seeds, `ObservationOutput`, public `P*/R*` evidence, claims, hypotheses, and seed lineage.
- [x] Define or adapt `DeductionInputPublic` so it contains current visible trace, `CandidateOutput`, candidate evidence assessments, seed lineage, and materialization policy.
- [x] Keep `StepInput.columns["OUT"]` as observed problem output plus `?`, not a private replay result.
- [x] Keep candidate expressions restricted to public columns and allowed public operators.
  - Audit note: unchecked because operator/step legality is validated, but expression arguments are not validated against the current public visible-column set. `core/step_rules.validate_expression_for_step(...)` checks canonical form and operator family only, `candidates/planner.py` normalizes seed expressions without checking source column names, and `candidates/evaluator.py` loads any non-`IN` column present in the supplied `columns`. A malformed or stale public seed such as one using `U1`, private `C1`, or another non-visible alias would not be rejected at the expression-boundary level. Before rechecking, add a StepRuleSet/public-column validator that rejects arguments outside `IN`/visible `Col_N` as appropriate for the step, rejects diff columns unless explicitly enabled, and is exercised by observation/candidate validation tests.
  - Implementation fix: add a single source-policy helper in `core/step_rules.py`, for example `validate_expression_sources_for_step(expression, step, columns, allow_diff_sources=False)`, that parses flat expression args and permits only `IN` for `Step_1` and materialized `Col_N` columns for `Step_2+` unless an explicit policy says otherwise; call it from `validate_observation(...)`, `validate_candidates(...)`, `plan_candidates(...)` or immediately before planning, and `evaluate_candidates(...)` before evaluator execution; reuse it in `private_solver/frontier_audit.py`; add tests rejecting `U1`, private `C1`, `OUT`, `Diff_Col_N_X_OUT`, stale columns, and nested arguments.
- [x] Store `candidate_target_value` as the candidate value on the public target input row.
- [x] Do not compare `candidate_target_value` to `gold_answer` inside public observation, candidates, deduction, grounding, or rewrite.
- [x] Rename any public-field semantics that imply hidden target comparison, such as `target_value`, to an observed marker or candidate target-row value where practical.
- [x] Preserve candidate evidence as public output, either inside `CandidateOutput` or in a public `CandidateEvidenceOutput` consumed by deduction and grounding.
- [x] Keep `CandidateFitAssessment` internal only if every deduction-relevant fact is projected into public candidate output fields.
- [x] Do not add private fields to public DTOs to simplify implementation.

## Decision Enum Checklist

- [x] Keep the v1 `DecisionBasis` enum frozen unless a schema migration is explicitly chosen.
- [x] Use existing decision values: `strong_fit`, `distinct_intermediate`, `useful_ambiguity`, `row_failures`, `redundant`, `weaker_than_alternatives`.
- [x] Represent sparse coverage fallback through `seed_kind="coverage"`, seed lineage, inclusion basis, and justification text.
- [x] Do not add `sparse_coverage_fallback` to `DecisionBasis` in v1 unless validators, grounding, rewrite, and tests are updated together.

## Bit Convention Checklist

- [x] Use one fixed bit convention everywhere: string index `0` is `b7`, the MSB and leftmost bit.
- [x] Use string index `7` as `b0`, the LSB and rightmost bit.
- [x] Treat public label `b7..b4` as `value[0:4]`.
- [x] Treat public label `b3..b0` as `value[4:8]`.
- [x] Store machine indices in internal records where useful.
- [x] Render public bit labels in artifacts and explanations.
- [x] Add tests for index-to-label conversion before implementing slice pattern extraction.

## Private Solver Checklist

- [x] Create or establish `private_solver/solver.py` as the sole step-loop owner.
- [x] Create or establish `private_solver/formula_replay.py` for private formula parsing and replay.
- [x] Create or establish `private_solver/frontier_audit.py` for required frontier audit and coverage fallback requests.
- [x] Create or establish `private_solver/public_input_builder.py` for public DTO construction.
- [x] Create or establish `private_solver/trace_updater.py` for applying deduction materializations to visible trace.
- [x] Create or establish `private_solver/stop_conditions.py` for proof-loop termination.
- [x] Make runtime call `private_solver.solve(problem, config, public_layers)` instead of directly sequencing observation, candidates, and deduction.
  - Audit note: unchecked because the active solver API is `PrivateSolver.solve(problem)` / `PrivateSolver.solve_steps(steps)` and the public phase implementations are hard-wired imports inside `private_solver/solver.py`; there is no `config, public_layers` injection boundary. In addition, `pipeline.Pipeline` still directly sequences the phases outside the solver. Before rechecking, either implement the documented `private_solver.solve(problem, config, public_layers)` style boundary or update this checklist/design contract intentionally, and remove direct runtime/pipeline phase sequencing.
  - Implementation fix: introduce small `PrivateSolverConfig` and `PublicLayerBundle` dataclasses with defaults pointing to `analyze_observation`, `finalize_observation_output`, `plan_candidates`, `evaluate_candidates`, and `plan_deduction`; update `PrivateSolver.__init__` or `solve(problem, config=None, public_layers=None)` to use the bundle internally; make runtime call only this solver API; if injection is intentionally rejected, amend the architecture/checklist and still remove `Pipeline` direct phase sequencing.
- [x] Initialize visible trace with only `IN = examples[*].input_value + [target]` and `OUT = examples[*].output_value + ["?"]`.
- [x] Privately replay `chosen_formula` to identify current frontier candidates and root completion.
- [x] Use private replay as teacher, auditor, and fringe-pattern prober only.
- [x] Convert private probe discoveries into public observable search tasks before they influence public evidence.
- [x] Drop private probe discoveries from public evidence if they cannot be expressed as recomputable public `P*/R*` records.
- [x] Use coverage fallback only after public evidence search and probe translation fail.
- [x] Ensure public artifacts never mention private probe status.

## Private Solver Loop Checklist

- [x] Build `ObservationInputPublic` from current visible trace.
- [x] Run public observation and receive `ObservationOutput`.
- [x] Run seed finalization with observation output and honest private-solver coverage fallback requests.
- [x] Build `CandidateInputPublic` from visible trace, finalized seeds, observation output, claims, hypotheses, and seed lineage.
- [x] Run public candidate evaluation and receive `CandidateOutput` plus public evidence assessments.
- [x] Build `DeductionInputPublic` from visible trace, candidate output, public evidence, and seed lineage.
  - Audit note: unchecked because `DeductionInputPublic` is constructed, but it is not the boundary used by deduction. `PrivateSolver.run_step(...)` builds `deduction_input` and then calls `plan_deduction(candidate_plans, candidate_output)`, while `deduction/planner.py` accepts private `CandidatePlan` records. The DTO also carries seed lineage only indirectly through `observation`, and its `materialization_policy` remains an empty default. Before rechecking, make the built deduction DTO the actual deduction input or replace it with a deliberately named boundary that contains the visible trace, public candidate evidence, seed lineage, and policy that deduction consumes.
  - Implementation fix: extend `DeductionInputPublic` only as needed with explicit public seed-lineage and `materialization_policy` fields, populate them in `build_deduction_input(...)`, and make `plan_deduction(...)` consume that DTO as the source of `columns`, `observation`, `candidate_output`, and policy; pass private `CandidatePlan` metadata only as an internal keyword argument until it can be projected into public candidate output; add a test that the built DTO is the object passed to deduction, not just validation.
- [x] Run public deduction and receive `DeductionOutput`.
- [x] Apply materialized candidates as new `Col_N` columns.
- [x] Add `Diff_Col_N_X_OUT` for every new `Col_N`.
- [x] Persist public step input and phase output artifacts for every step.
- [x] Persist private diagnostics separately from public artifacts.
- [x] Continue until stop condition fires.
- [x] Build one problem-level grounded summary after the loop.
- [x] Run rewrite once after grounding if enabled.

## Stop Condition Checklist

- [x] Stop when the private formula root has been materialized as a public `Col_N`.
- [x] Stop when a public candidate exactly matching observed `OUT` is materialized and no private frontier remains.
- [x] Stop when maximum planned formula-depth steps are exhausted.
- [x] Stop when no candidates are materialized and no honest coverage fallback can advance the trace.
- [x] For `01e395d0`, expect a public root equivalent to be materialized, such as `Col_4 = XOR(Col_3,Col_2)` then `Col_5 = OR(Col_1,Col_4)`, with numbering allowed to differ if lineage is explicit.

## Step 1 Unary Recognizer Checklist

- [x] Implement Step 1 unary recognizer in `observation/slice_patterns.py`.
- [x] Invoke the Step 1 unary recognizer from `observation/analyzer.py` only for the initial unary public step.
- [x] Use only public `IN` as source column.
- [x] Use only observed public `OUT` as target column.
- [x] Ignore the target row because public target `OUT` is `?`.
- [x] Do not read private replay values, private node aliases, materialized `Col_N`, diff columns, candidate expressions, or `gold_answer`.
- [x] Scan slice widths from `5` down to `1` unless tests prove a different cap is needed.
- [x] For each width, scan all contiguous source ranges in `IN` and target ranges in `OUT`.
- [x] Test same-slice equality: `IN[source_range] == OUT[target_range]`.
- [x] Test inverted-slice equality: `NOT(IN[source_range]) == OUT[target_range]`.
- [x] Record support rows and excluded rows for every transform candidate.
- [x] Classify same-position evidence when source and target bit labels match.
- [x] Classify shifted evidence when source and target bit labels differ by a stable offset.
- [x] Classify inverted shifted evidence when inverted source bits match shifted target bits.
- [x] Classify constant-region evidence when target bits are stably `0` or `1`.
- [x] Emit public `P*/R*` only when support and usefulness thresholds pass.
- [x] Use `support_rows >= 2` as the minimum public support threshold.
- [x] Rank records by `support_count * width`, fewer exclusions, wider slice, clearer operation hint, and deterministic range order.
- [x] Suppress contained weaker records when a wider selected record has the same source/target direction, polarity, and support core.
- [x] Include `pattern_id`, `pattern_type`, `source_column_ids=["IN"]`, `target_column_id="OUT"`, source range, target range, support rows, excluded rows, matched examples, excluded examples, relationship text, and operation hint.

## Step 1 Detector Types Checklist

- [x] Add or support `same_slice_equality` for public Step 1 direct slice evidence.
- [x] Add or support `shifted_slice_equality` for public Step 1 shifted direct evidence.
- [x] Add or support `inverted_shifted_slice_equality` for public Step 1 inverted shifted evidence.
- [x] Add or support `constant_region` for public Step 1 stable target-region evidence.
- [x] Do not overload Step 2+ mechanism detector names for Step 1 slice evidence.
  - Audit note: unchecked because the raw Step 1 `pattern_records` path in `observation/analyzer.py` still maps every non-constant unary raw pattern to `pattern_type="conditional_follow_pattern"`, which is a Step 2+ mechanism detector name. The generated `detect_step1_slice_patterns(...)` path emits the intended slice detector names, but the raw-pattern compatibility path still violates this bullet and the formula-blind architecture's detector-family separation. Before rechecking, remove/retire raw Step 1 pattern ingestion or map raw Step 1 records to `same_slice_equality`, `shifted_slice_equality`, `inverted_shifted_slice_equality`, or `constant_region`, with tests covering that path.
  - Implementation fix: add `_raw_step1_pattern_type(...)` in `observation/analyzer.py` and use it when converting raw Step 1 records: constants map to `constant_region`, inverted/polarity-negated records map to `inverted_shifted_slice_equality`, equal source/target ranges map to `same_slice_equality`, and all other non-constant raw unary slice records map to `shifted_slice_equality`; update `test_observation.py` raw-pattern tests for same, shifted, inverted, and constant cases.

## Step 1 Operation Hint Checklist

- [x] Infer right-shift-like hints when high `IN` bits appear in low `OUT` bits.
- [x] Infer left-shift-like hints when low `IN` bits appear in high `OUT` bits.
- [x] Infer rotate-like hints when multiple shifted slices suggest wraparound.
- [x] Infer invert-like hints when `NOT(IN slice)` matches an `OUT` slice.
- [x] Infer constant-like hints when `OUT` regions are stably `0` or `1`.
- [x] Treat operation hints as public hypotheses, not private formula assertions.

## Step 1 Claim And Hypothesis Checklist

- [x] Group unary `P*` records by source columns, target column, movement direction family, offset bucket, and polarity family.
- [x] Avoid one claim per raw slice unless the slice is a strong singleton.
- [x] Build public claims that summarize coherent visible evidence.
- [x] Convert rightward plain movement claims into `shift_right` hypotheses and rotate ambiguity when public evidence supports it.
- [x] Convert leftward plain movement claims into `shift_left` hypotheses and rotate ambiguity when public evidence supports it.
- [x] Convert inverted rightward movement into `NOT_SHR_k` or `NOT_ROTL_k` hypotheses when supported.
- [x] Convert inverted leftward movement into `NOT_SHL_k` or `NOT_ROTL_k` hypotheses when supported.
- [x] Convert stable constant regions into constant or fused-negated-shift support hypotheses.
- [x] Convert wraparound evidence into rotate hypotheses only when public slices support wraparound.
- [x] Generate hypothesis-derived seeds only from public claims and hypotheses.
- [x] For `01e395d0`, try to produce public evidence-backed seeds for `SHR_4(IN)`, `ROTL_3(IN)`, and `NOT_SHL_7(IN)` before coverage fallback.
- [x] Emit supported contrast seeds such as `NOT_ROTL_3(IN)` only when real public evidence supports them.

## Step 2+ Composition Recognizer Checklist

- [x] Implement Step 2+ recognizer through `observation/detectors.py`, `observation/claim_builder.py`, and `observation/analyzer.py`.
- [x] Use expanded public visible trace as input: `IN`, observed `OUT`, materialized `Col_N`, and `Diff_Col_N_X_OUT` columns.
- [x] For v1, use only materialized `Col_N` columns as detector source columns.
- [x] Do not use `IN` as a Step 2+ detector source by default.
- [x] Do not use `Diff_Col_N_X_OUT` as a Step 2+ detector source by default.
- [x] Allow diff-source detectors only later behind an explicit residual-aware detector config.
- [x] Target only observed public `OUT`.
- [x] Ignore the target row because public target `OUT` is `?`.
- [x] For each visible row and bit position, compare public source bits with observed `OUT` bits.
- [x] Accumulate support rows, excluded rows, applicable bit counts, exact rows, and witness examples.
- [x] Emit public detector records only when thresholds pass.
- [x] Do not emit exact candidate-fit scorecards from observation.

## Step 2+ Detector Family Checklist

- [x] Keep `conditional_follow_pattern` as a public mechanism detector.
- [x] Keep `conditional_invert_pattern` as a public mechanism detector.
- [x] Keep `conditional_force_zero_pattern` as a public mechanism detector.
- [x] Keep `conditional_force_one_pattern` as a public mechanism detector.
- [x] Keep `selector_split_pattern` as a public mechanism detector.
- [x] Keep `consensus_pattern` as a public mechanism detector.
- [x] Do not add public `xor_match_pattern`.
- [x] Do not add public `and_match_pattern`.
- [x] Do not add public `or_match_pattern`.

## Step 2+ Detector Threshold Checklist

- [x] Use `MIN_APPLICABLE_BITS = 12`.
- [x] Use `MIN_APPLICABLE_ROWS = 3`.
- [x] Use `MIN_EXACT_ROWS = 1`.
- [x] Use `MAX_EXCLUDED_ROWS = 1`.
- [x] Treat rows with fewer than two applicable bit positions as neutral.
- [x] Pass a detector only when applicable bit count is at least `12`.
- [x] Pass a detector only when applicable rows are at least `3`.
- [x] Pass a detector only when exact rows are at least `1`.
- [x] Pass a detector only when supported rows are at least `max(3, applicable_row_count - 1)`.
- [x] Pass a detector only when excluded rows are no more than `1`.

## Step 2+ Detector Record Checklist

- [x] Include `pattern_id`.
- [x] Include `pattern_type`.
- [x] Include `source_column_ids`.
- [x] Include `target_column_id="OUT"`.
- [x] Include condition column id when applicable.
- [x] Include condition bit value when applicable.
- [x] Include selector id when applicable.
- [x] Include reference id or branch ids when applicable.
- [x] Include support rows.
- [x] Include excluded rows.
- [x] Include matched examples.
- [x] Include excluded examples.
- [x] Include relationship text.
- [x] Include mechanism hint.

## Step 2+ Detector Meaning Checklist

- [x] `conditional_follow_pattern` means when condition column bit has the configured value, `OUT` tends to equal the reference column bit.
- [x] `conditional_invert_pattern` means when condition column bit has the configured value, `OUT` tends to equal `NOT(reference bit)`.
- [x] `conditional_force_zero_pattern` means when condition holds, `OUT` tends to be `0`.
- [x] `conditional_force_one_pattern` means when condition holds, `OUT` tends to be `1`.
- [x] `selector_split_pattern` means selector bit chooses which visible source column `OUT` follows.
  - Audit note: unchecked because `observation/detectors.py` only tests one branch assignment for each unordered pair from `combinations(remaining, 2)`. If the valid public behavior is the swapped assignment, where selector `1` follows the second source and selector `0` follows the first source, no `selector_split_pattern` is emitted even though the detector meaning should cover selector-controlled choice between the two visible sources. Before rechecking, evaluate both `(true_source,false_source)` permutations for each selector/source pair and add a regression where only the swapped branch ordering passes.
  - Implementation fix: in `observation/detectors.py::run_detectors(...)`, replace the selector loop over `combinations(remaining, 2)` with ordered branch testing via `itertools.permutations(remaining, 2)` or equivalent nested loops; preserve the emitted `true_source_column_id` and `false_source_column_id` according to the tested orientation; add de-duplication only if correlated sources produce duplicate records; add a swapped-order regression asserting the true/false source ids are recorded correctly.
- [x] `consensus_pattern` means when two or three visible source columns agree or form a majority, `OUT` follows the agreed bit.

## Step 2+ Hypothesis And Seed Checklist

- [x] Map paired follow/invert bundles over the same two columns to xor-like hypotheses.
- [x] Map xor-like hypotheses to `XOR(Col_i,Col_j)` seeds.
- [x] Map force-zero plus follow bundles to and-like hypotheses.
- [x] Map and-like hypotheses to direct `AND(Col_i,Col_j)` seeds only when the direct public expression fits the detector direction.
- [x] Map follow plus force-one bundles to or-like hypotheses.
- [x] Map or-like hypotheses to direct `OR(Col_i,Col_j)` seeds only when the direct public expression fits the detector direction.
- [x] Map selector split records to `CHOICE(selector,true_source,false_source)` seeds.
- [x] Map consensus records to `MAJ(A,B,C)` seeds.
- [x] Do not emit unary wrappers to force Boolean duals in v1.
- [x] Use coverage fallback when the private exact candidate cannot be honestly represented by a direct public composition seed.
- [x] For `01e395d0`, after Step 1 materialization, prefer public detector evidence supporting `XOR(Col_3,Col_2)` over a bare coverage seed.

## Seed Finalization Checklist

- [x] Treat `seeds/*` as finalization, not pattern discovery.
- [x] Input is observation draft plus private-solver coverage fallback requests.
- [x] Assign stable seed ids.
- [x] Canonicalize seed expressions.
- [x] Deduplicate equivalent expressions.
- [x] Preserve hypothesis-derived seeds and all public refs.
- [x] Preserve ambiguous public contrast seeds when observation proposed them.
- [x] Append coverage fallback seeds only when required frontier candidates are still missing.
- [x] Mark coverage fallback seeds with `seed_kind="coverage"`.
- [x] Use empty or minimal honest `observation_refs` for coverage fallback seeds.
- [x] Do not fabricate public observation support for coverage seeds.
- [x] Do not discover new patterns in seed finalization.
- [x] Do not evaluate candidates in seed finalization.
- [x] Do not decide materialization in seed finalization.

## Candidate Planning Checklist

- [x] Candidate planning starts only from finalized public seeds.
- [x] Normalize expressions.
- [x] Merge duplicate normalized expressions.
- [x] Assign stable candidate ids.
- [x] Preserve all seed refs.
- [x] Preserve all public observation lineage.
- [x] Sort deterministically by hypothesis-derived seeds, evidence strength, coverage seeds, contrast seeds, and expression tie-break.
- [x] Do not invent candidates.
- [x] Do not add contrast candidates unless they are already seeds.
- [x] Do not inspect `chosen_formula`.
- [x] Do not inspect `gold_answer`.
- [x] Do not mark candidates as `on_formula`.

## Candidate Evaluation Checklist

- [x] Candidate evaluation receives visible trace, finalized seeds, and full public observation context.
- [x] Candidate expressions reference only public columns and allowed public operators.
  - Audit note: unchecked because candidate planning and validation do not enforce that expression arguments are drawn from the current public visible trace. The planner normalizes seed expressions, and the validator checks operator legality/canonical form, but neither rejects private aliases or non-visible source columns. Before rechecking, validate every candidate expression argument against the step's allowed public sources (`IN` for Step 1, materialized `Col_N` sources for Step 2+ unless an explicit policy says otherwise) before evaluation and persist tests for invalid aliases.
  - Implementation fix: enforce the shared source-policy helper before candidate evaluation and in candidate validation, not only in tests; fail fast with a clear validation/evaluation error when a candidate expression references `U*`, private `C*`, `OUT`, diff columns, missing columns, or nested expressions; add tests in `test_candidates.py` and `test_contracts.py` for invalid aliases and for valid `IN` Step 1 / `Col_N` Step 2+ expressions.
- [x] Evaluate candidate values for every row, including the target input row.
- [x] Compare candidate values to observed public `OUT` only on visible example rows.
- [x] Compute exact rows against observed `OUT`.
- [x] Compute excluded rows against observed `OUT`.
- [x] Compute near rows with Hamming distance at most `1`.
- [x] Compute near rows with Hamming distance at most `2`.
- [x] Compute total matching bit count.
- [x] Compute total comparable bit count.
- [x] Compute best contiguous equal-bit block.
- [x] Compute summed contiguous equal-bit blocks.
- [x] Compute stable matching slices.
- [x] Compute candidate xor diff against observed `OUT` on visible rows.
- [x] Store candidate target-row value without comparing it to `gold_answer`.
- [x] Compare candidate values to visible `Col_N` columns for redundancy.
- [x] Compare candidate values to visible `Col_N` columns for complementarity.
- [x] Compare candidate values to visible diff columns for residual reduction.
- [x] Identify rows solved by the candidate where existing visible columns fail.
- [x] Identify bit slices solved by the candidate where existing visible columns fail.
- [x] Identify whether the candidate adds a distinct visible-trace value.
- [x] Attach seed refs, hypothesis refs, claim refs, `P*` refs, and `R*` refs.
- [x] Add candidate-local `CP*` and `CR*` records for evidence generated by candidate evaluation.
- [x] Do not mutate observation output.
- [x] Do not invent new observation `P*`, `R*`, claims, or hypotheses.
- [x] Do not decide materialization.

## Candidate Evidence Output Checklist

- [x] Persist exact row matches.
- [x] Persist excluded rows.
- [x] Persist near rows.
- [x] Persist stable slice evidence.
- [x] Persist residual summaries.
- [x] Persist redundancy summaries.
- [x] Persist complementarity summaries.
- [x] Persist candidate-local evidence refs.
- [x] Persist materialization value summaries.
- [x] Persist fit explanation text that is grounded in computed public evidence.
- [x] Ensure every fact deduction uses is visible to grounding.

## Deduction Checklist

- [x] Deduction input contains visible trace, candidate output, public candidate evidence, seed lineage, and policy.
  - Audit note: unchecked because the DTO exists but is not what deduction consumes. `DeductionInputPublic` contains columns, observation, candidate output, and an optional policy dict, but `plan_deduction(...)` is called with private `CandidatePlan` records plus `CandidateOutput`; the built DTO is used only to feed validation back with `deduction_input.candidate_output` and `deduction_input.observation`. Before rechecking, route deduction through the DTO or an explicit materialization-planning boundary that carries all public evidence/lineage/policy used for decisions.
  - Implementation fix: make `DeductionInputPublic` the first positional parameter of `plan_deduction(...)`; derive public evidence from `deduction_input.candidate_output`, seed lineage from `deduction_input.observation.candidate_seeds` and candidate `seed_refs`, visible trace from `deduction_input.columns`, and thresholds/coverage behavior from `deduction_input.materialization_policy`; update all deduction tests to build and pass the DTO so this boundary is exercised directly.
- [x] Deduction never reads `chosen_formula`.
- [x] Deduction never reads `gold_answer`.
- [x] Deduction never reads private frontier state.
- [x] Deduction never reads private node ids.
- [x] Deduction never compares against hidden intermediate targets.
- [x] Materialize candidates that exactly match observed `OUT`.
- [x] Materialize candidates with strong stable partial evidence against observed `OUT`.
- [x] Materialize candidates that reduce residual complexity against visible diff columns.
- [x] Materialize candidates that add distinct useful visible-trace values.
- [x] Materialize candidates that preserve bounded useful ambiguity.
- [x] Materialize candidates with honest coverage fallback lineage only when needed for bounded trace progress.
  - Audit note: unchecked because `deduction/planner.py` materializes any `plan.coverage_required` candidate directly, including cases with excluded rows, before proving that no stronger public-evidence candidate can advance the trace or that the coverage candidate is still necessary for bounded progress. Existing tests currently lock in this permissive behavior. Before rechecking, add an explicit coverage-needed gate after public-evidence alternatives are considered, reject or defer unneeded coverage-only candidates, and add tests for both needed and not-needed coverage fallback cases.
  - Implementation fix: add a private `MaterializationPolicy` helper inside deduction that handles all coverage fallback branches in one place; first choose exact/strong/residual/distinct public-evidence materializations, then allow a coverage candidate only when it has public visible-trace values, is still required for remaining bounded frontier progress, and is not superseded by a stronger materialized alternative; reject or defer coverage candidates with excluded rows unless an explicit policy permits them; replace the existing tests that expect excluded-row coverage materialization with needed/not-needed coverage tests.
- [x] Reject contradiction-heavy candidates.
- [x] Reject candidates redundant with stronger materialized candidates.
- [x] Reject weaker same-slot alternatives when ambiguity cap is exceeded.
- [x] Reject candidates with no public evidence and no honest coverage fallback.
- [x] Use `MAX_AMBIGUITY_PER_SLOT = 2`.
- [x] Do not say a candidate was chosen because it is on the hidden formula.
- [x] If coverage-only materializes, explain it as sparse bounded coverage lineage, not as observed evidence.

## Trace Update Checklist

- [x] Convert every materialized candidate into the next public `Col_N` value column.
- [x] Preserve deterministic public column numbering.
- [x] Compute `Diff_Col_N_X_OUT` for each new `Col_N`.
- [x] Compute diff only on visible rows where `OUT` is known.
- [x] Keep target-row diff as `?` when public `OUT` is `?`.
- [x] Keep private-node-to-public-column mapping private.
- [x] Expose only public `Col_N` names in next-step inputs and artifacts.

## Final Answer Checklist

- [x] Derive the public final answer from the final materialized public proof path.
  - Audit note: unchecked because the active `ArtifactWritingRunner.run_problem(...)` path derives `final_answer_path` from materialized public columns, but `build_grounded_problem_summary(...)` still falls back to caller-supplied `final_answer` when no public path answer exists, and the legacy runtime adapter/pipeline paths can provide that fallback. Before rechecking, make absence of a public final-answer path an error or an explicit unresolved state, not a fallback to external answer fields.
  - Implementation fix: add `require_public_final_answer_path(...)` in `grounding/final_answer.py` or `grounding/builder.py`, call it before constructing completed `GroundedProblemSummary`, and remove `or final_answer` fallback from `build_grounded_problem_summary(...)`; if no path exists, raise a clear unresolved-final-answer error or return an explicit unresolved result before rewrite; update grounding/runner tests to assert private fallback strings never win.
- [x] Use `final_answer = final_materialized_col[target_row_index]`.
  - Audit note: unchecked for the same reason: `grounding/final_answer.py` correctly extracts the target-row value when a public materialized binding exists, but `grounding/builder.py` can still set `public_answer = final_answer` when `final_answer_path` is missing. Before rechecking, require `final_answer_path["final_answer"]` to be the only source of grounded final answers.
  - Implementation fix: make `build_grounded_problem_summary(...)` assign `final_answer` only from the validated `final_answer_path["final_answer"]`; delete or ignore the `final_answer` parameter for completed runs; keep `derive_public_final_answer_path(...)` as the only code that reads `candidate_target_value` from materialized-column bindings.
- [x] Use `gold_answer` only for private validation.
  - Audit note: unchecked because `runtime/adapter.py` still copies `problem.gold_answer` into `target_value` and `final_answer` on a runtime request, making it available to public grounding/rewrite fallback paths rather than private validation only. Before rechecking, remove gold-answer propagation from runtime/public request DTOs and keep any gold comparison in a private diagnostics-only validation path.
  - Implementation fix: remove `target_value=problem.gold_answer` and `final_answer=problem.gold_answer` from `build_runtime_problem_request(...)`; in `ArtifactWritingRunner.run_problem(...)`, after deriving the public path, compute private diagnostics such as `gold_answer_match` and `expected_gold_answer` under `private/` only; update batch outputs so public CoT artifacts do not include labels unless an explicitly private eval file is written.
- [x] Do not use `gold_answer` as public derivation source.
  - Audit note: unchecked because the legacy adapter sets `final_answer=problem.gold_answer`, and `build_grounded_problem_summary(...)` can use the supplied `final_answer` as `public_answer` if no public path is present. Before rechecking, delete this fallback or guard it so public outputs cannot be derived from gold-answer fields.
  - Implementation fix: remove the `public_answer = _path_answer(public_path) or final_answer` pattern entirely; make missing public path invalid/unresolved; add a regression that passes `final_answer="PRIVATE_GOLD_SHOULD_NOT_WIN"` and verifies construction raises or ignores it rather than emitting it.
- [x] In grounding, explain that the target answer follows from the materialized public columns.
  - Audit note: unchecked because `_target_evaluation_summary(...)` does this only when `final_answer_path` contains a public `column_id` and `step_id`; otherwise it emits `Evaluating {final_formula} on {target_input} gives {target_value}`, which can be formula/gold-derived. Before rechecking, make the no-public-column case explicit as unresolved or invalid, and keep grounded final-answer wording tied to materialized `Col_N` bindings.
  - Implementation fix: rewrite `_target_evaluation_summary(...)` to require `column_id`, `step_id`, `candidate_id`, `expression`, and `final_answer` from the validated public path; delete the fallback `Evaluating {final_formula}...` branch; render wording like `Public column Col_N from Step_M evaluates public expression ... on target input ... to ...`; add tests for missing path and for no `PRIVATE`/gold/formula fallback in the summary.
- [x] Do not say the answer was obtained by hidden formula replay.

## Grounding Checklist

- [x] Run grounding once per problem after the private solver completes the step loop.
  - Audit note: unchecked because step grounding is still built inside `PrivateSolver.run_step(...)` via `build_grounded_step_summary(...)` before the loop finishes. A problem-level summary is built afterward, but the implementation does not keep grounding exclusively as a post-loop problem-level pass as required by this checklist and the architecture's grounding boundary. Before rechecking, move grounded step/problem summary construction after loop completion or rename the in-loop object so it is not a grounding pass.
  - Implementation fix: move `build_grounded_step_summary(...)` calls from `PrivateSolver.run_step(...)` to `ArtifactWritingRunner.run(...)` after all step results and materialized bindings are known; adjust `StepResult` so `grounded_summary` is optional/removed or populated only post-loop; keep per-step `grounded_step_summary.json` as an artifact written after the solver completes.
- [x] Input all public visible-trace snapshots.
- [x] Input all public `ObservationOutput` objects.
- [x] Input all public `CandidateOutput` objects.
- [x] Input all public `DeductionOutput` objects.
- [x] Input public run metadata.
- [x] Input public final answer path.
  - Audit note: unchecked because `build_grounded_problem_summary(...)` accepts `final_answer_path` as optional and silently falls back to `final_answer`/`final_formula` when the path is absent. Before rechecking, require a public final-answer path for completed grounded answers, validate its source as `materialized_public_column`, and make missing path behavior explicit.
  - Implementation fix: change `build_grounded_problem_summary(...)` so `final_answer_path` is a required argument for successful grounding; validate `source`, `step_id`, `column_id`, `candidate_id`, `expression`, `target_row_index`, and `final_answer`; make callers decide between raising unresolved or writing an explicit failure artifact before rewrite when validation fails.
- [x] Preserve `P*/R*` evidence.
- [x] Preserve claims.
- [x] Preserve hypotheses.
- [x] Preserve seed lineage.
- [x] Preserve candidate-local refs.
- [x] Preserve matched and excluded rows.
- [x] Preserve stable slice and residual evidence.
- [x] Preserve complementarity and redundancy summaries.
- [x] Preserve coverage fallback lineage honestly.
- [x] Preserve materialized `Col_N` mapping.
- [x] Do not consume `gold_answer` comparisons.
  - Audit note: unchecked because public grounding can still receive `target_value` and `final_answer` from `problem.gold_answer` through `runtime/adapter.py` and through legacy `Pipeline.run(...)` callers. Even if the active runner path passes empty values, the builder contract does not prevent gold-derived values from being consumed. Before rechecking, remove gold-derived fields from public grounding inputs or assert they are empty when a public final path is expected.
  - Implementation fix: remove `target_value` and fallback `final_answer` parameters from grounding or assert they are empty and unused; relocate all public-vs-gold comparison to a private diagnostics writer invoked by `run_problem(...)`; add a test that `build_grounded_problem_summary(...)` cannot be called with a gold-derived answer and no public path.
- [x] Do not consume private formula-node ids.
- [x] Do not consume private probe failures.
- [x] Do not consume hidden intermediate targets.
- [x] Do not use `chosen_formula` as justification.
  - Audit note: unchecked because `runtime/adapter.py` sets `final_formula=problem.chosen_formula`, and `build_grounded_problem_summary(...)` uses `final_formula` as `public_formula` when no public path expression exists. Before rechecking, prevent `chosen_formula` from reaching public grounding/rewrite inputs and require formula summaries to come from materialized public `Col_N` expressions.
  - Implementation fix: delete the `public_formula = _path_expression(public_path) or final_formula` fallback; make `final_formula_summary` equal the validated public path expression or an expansion over public `Col_N` lineage only; remove `final_formula` from runtime/runner public request APIs or keep it private-only with guardrail tests proving `problem.chosen_formula` never appears in public grounding/rewrite artifacts.

## Rewrite Checklist

- [x] Run rewrite once per problem after grounding.
- [x] Input exactly one `GroundedProblemSummary`.
- [x] Preserve final answer exactly.
  - Audit note: unchecked because rewrite validation only checks that `summary.final_answer` appears somewhere in the client output. It does not reject conflicting or altered final-answer statements, and it does not enforce a single exact final-answer rendering. Before rechecking, add strict validation or deterministic final-answer rendering that rejects outputs containing another final answer or changing the final answer text.
  - Implementation fix: update `_validate_markdown_output(...)` to require an exact final-answer rendering such as `Answer: <summary.final_answer>` or `\boxed{<summary.final_answer>}` using regex boundaries, not substring search; reject outputs containing another binary-looking final answer line or conflicting boxed answer; update the rewrite prompt to require the exact final answer line and add tests for substring-only, conflicting answer, and boxed exact answer cases.
- [x] Preserve public ids and decision ordering.
- [x] Explain components as components, not as step-local targets.
- [x] Mention exceptions and residuals honestly.
- [x] Mention sparse coverage fallback honestly when present.
- [x] Do not add evidence.
- [x] Do not change decisions.
- [x] Do not hide caveats.
- [x] Do not claim private formula knowledge.
- [x] Do not recompute candidates.
- [x] Do not alter the answer.
  - Audit note: unchecked because `_validate_markdown_output(...)` permits any markdown that contains the grounded answer as a substring, even if it also states a different answer elsewhere. Before rechecking, add a conflict detector or append/lock an authoritative final-answer block after rewrite so the client cannot alter the public answer.
  - Implementation fix: either append a deterministic locked final block after client rewrite, for example `## Final Answer\nAnswer: <summary.final_answer>`, or validate that the client output contains exactly one authoritative final-answer statement matching the summary and no conflicting final-answer statements; keep disabled/skip rendering on the same locked format so rewrite and non-rewrite paths share the invariant.

## Artifact Checklist For `01e395d0`

- [x] `steps/Step_1/input.json` has `OUT = examples[*].output_value + ["?"]`.
- [x] `steps/Step_2/input.json` has `OUT = examples[*].output_value + ["?"]`.
- [x] `steps/Step_3/input.json` has `OUT = examples[*].output_value + ["?"]` if Step 3 exists.
- [x] No public artifact contains private `U*` formula aliases.
- [x] No public artifact contains private formula-node `C*` aliases.
- [x] Step 1 observation contains public unary slice evidence from `IN -> OUT`.
- [x] Step 1 observation includes evidence like inverted or shifted slice relations for the observed problem output.
- [x] Step 1 seeds include `SHR_4(IN)`, preferably as hypothesis-derived.
- [x] Step 1 seeds include `ROTL_3(IN)`, preferably as hypothesis-derived and otherwise honest coverage fallback.
- [x] Step 1 seeds include `NOT_SHL_7(IN)`, preferably as hypothesis-derived and otherwise honest coverage fallback.
- [x] Step 1 candidate output contains partial evidence and contrast, not only row failures.
- [x] Step 1 deduction materializes useful unary components honestly.
- [x] Step 2 input exposes public `Col_N` and `Diff_Col_N_X_OUT`, not `U2`, `U3`, or private composition aliases.
- [x] Step 2 observation contains mechanism-first detector evidence.
- [x] Step 2 observation does not say `XOR(Col_3,Col_2)` exact-matches particular rows.
- [x] Step 2 candidate output evaluates `XOR(Col_3,Col_2)` with exact-row, partial, residual, and complementarity evidence.
- [x] Final public proof path materializes an equivalent of `OR(SHR4(IN),XOR(ROTL3(IN),NOT(SHL7(IN))))` using public `Col_N` names.
- [x] Public final answer is `01011101` derived from the final materialized public column on target row.
- [x] Grounded summary preserves examples, exceptions, residuals, and component-use explanations.

## Test Checklist

- [x] Add unit tests for public `OUT` construction.
- [x] Add unit tests forbidding private formula aliases in public DTOs and artifacts.
- [x] Add unit tests for bit index to public label conversion.
- [x] Add unit tests for Step 1 slice detector support and exclusion rows.
- [x] Add unit tests for Step 1 contained-pattern suppression.
- [x] Add unit tests for Step 1 claim and hypothesis grouping.
- [x] Add unit tests for Step 1 hypothesis-derived seed generation.
- [x] Add unit tests for Step 2+ detector thresholds.
- [x] Add unit tests for each Step 2+ detector family.
- [x] Add unit tests for Step 2+ detector bundle to seed mapping.
- [x] Add unit tests that Step 2+ observation does not emit candidate-fit scorecards.
- [x] Add unit tests for seed finalization and coverage fallback honesty.
- [x] Add unit tests for candidate planning deduplication and no candidate invention.
- [x] Add unit tests for candidate observed-OUT evidence features.
- [x] Add unit tests for candidate visible-column redundancy, complementarity, and residual features.
- [x] Add unit tests for deduction materialization and rejection policies.
- [x] Add unit tests for trace update `Col_N` and `Diff_Col_N_X_OUT` creation.
- [x] Add unit tests for grounding as one problem-level pass.
- [x] Add unit tests for rewrite as one problem-level pass.
- [x] Add an artifact regression test for `01e395d0`.
- [x] Add broader regression tests for pure unary, multi-unary composition, composition-only, repeated equivalent subexpressions, no useful slice evidence, coverage-only fallback, ambiguity cap, rewrite disabled, and rewrite fake-client enabled.

## Suggested Verification Commands

Run focused tests first:

```text
uv run --frozen pytest references/tonghuikang/procedural_cot_reasoner/tests/test_runtime_adapter.py
uv run --frozen pytest references/tonghuikang/procedural_cot_reasoner/tests/test_observation.py
uv run --frozen pytest references/tonghuikang/procedural_cot_reasoner/tests/test_candidates.py
uv run --frozen pytest references/tonghuikang/procedural_cot_reasoner/tests/test_deduction.py
uv run --frozen pytest references/tonghuikang/procedural_cot_reasoner/tests/test_grounding.py
uv run --frozen pytest references/tonghuikang/procedural_cot_reasoner/tests/test_e2e.py
```

Run package tests after focused tests pass:

```text
uv run --frozen pytest references/tonghuikang/procedural_cot_reasoner/tests
```

Run formatting and linting only on touched Python files:

```text
uv run --frozen ruff format <touched files>
uv run --frozen ruff check <touched files>
```

## Build Sequencing Checklist

- [x] First build guardrail tests for public `OUT`, no private aliases, and diff columns.
- [x] Then establish the private-solver loop boundary with minimal behavior changes.
- [x] Then fix public visible trace construction.
- [x] Then implement Step 1 public unary recognizer.
- [x] Then wire Step 1 claims, hypotheses, and seeds.
- [x] Then ensure Step 2+ detectors run on observed `OUT` with public `Col_N` sources.
- [x] Then implement seed finalization and honest coverage fallback.
- [x] Then implement candidate visible-trace evidence features.
- [x] Then update deduction policy.
- [x] Then update trace updater and stop conditions.
- [x] Then update problem-level grounding.
  - Audit note: unchecked because the current grounding update is only partial: the runner builds a problem-level summary after solver execution, but step grounding still happens inside the private solver loop, and the problem summary can fall back to non-public `final_answer`/`final_formula` values when no public final path exists. Before rechecking, complete the grounding boundary by moving grounding after the loop and making public final-answer path input mandatory for completed answers.
  - Implementation fix: perform the grounding refactor as one coordinated build step: make solver outputs grounding-free, compute materialized bindings and `final_answer_path` after the loop, validate that path, build all step summaries and the problem summary in the runner, remove formula/gold fallbacks from the builder, then run focused `test_grounding.py`, `test_runner.py`, `test_rewrite.py`, and the `01e395d0` artifact regression.
- [x] Then update problem-level rewrite.
- [x] Then run `01e395d0` artifact regression.
- [x] Then add broader regression coverage.
