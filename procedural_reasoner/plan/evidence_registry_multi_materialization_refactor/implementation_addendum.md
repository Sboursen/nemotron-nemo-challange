# Implementation Addendum

This addendum locks the remaining implementation details so a build agent can start from the active codebase without rediscovering plan decisions.

## Purpose

Use this file together with `README.md`. The README defines the target architecture. This file maps that target onto the current code seams and turns the remaining ambiguous areas into implementation rules.

## Resolved Policy Decisions

1. Candidate ids are flat step-qualified ids such as `Step_2_Cand_1`.
2. Sibling `Col_N` order has no semantic meaning, but runtime naming and artifacts must use one deterministic creation order.
3. The shown contrast candidate should be weaker than the eligible set when possible, otherwise use the best off-formula fallback.
4. The full immediate on-formula frontier is always shown. Do not cap it.
5. Finality uses post-step example-row zero diff only.
6. Materialization and final-candidate dedup use canonical raw-expression identity, not row-value equality.
7. Validators and LLM IO should use strict schemas with no extra fields.
8. Nemotron is rewrite-only and must have a deterministic fallback.
9. After the phase-09 cutover, run one hardening pass for contract cleanup and rewrite guardrails.
10. The dependency-clean implementation order is `05 -> 01 -> 02 -> 03 -> 04 -> 08 -> 06 -> 07 -> 09 -> 10`.
11. For `phase-10`, the build agent should execute directly from the file-by-file checklist in `phase-10-contract-hardening-and-rewrite-guardrails.md` rather than re-expanding that phase from this addendum.

## Current Code Anchors

These are the existing seams that still encode the old runtime and should be changed rather than rediscovered.

1. `step_state.py`
   - `_step_suffix()` still produces alphabetic suffixes.
   - `build_step_identity()` and `StepIdentity` still reflect `Step_A`-style behavior.
   - `CandidateRecord.evidence_bundle` is loosely typed and should become a real DTO-bound field.
   - `DeductionRecord` still carries singular `chosen_expression` semantics.
   - `CompactionRecord` and `parse_compaction_record()` still depend on free-form `Chosen Candidate` markdown.

2. `generator_v2.py`
   - `SCHEDULER_POOL_SIZE`, `LLM_CANDIDATE_LIMIT`, and `HARD_MAX_SHOWN` still encode shortlist behavior.
   - `_build_competitor_set()` still constructs the old preferred/positives/negatives packet.
   - `_build_deduction_record()` still parses singular `chosen` output.
   - The main step loop still selects one preferred candidate and updates state with only one materialized expression.
   - Finality is still inferred from the frontier after one preferred candidate rather than post-step zero-diff checks.

3. `validator.py`
   - `_validate_candidate_identities()` already enforces exact candidate identity using expression pairs and is the best starting point for explicit `candidate_id` support.
   - `validate_observation_response()`, `validate_candidate_response()`, and `validate_deduction_response()` are strict already, but still encode the old response shapes.
   - compaction validation still assumes markdown sections instead of grounded summary records.

4. `candidates.py`
   - `build_visible_frontier()` already provides deterministic frontier ordering and visible-expression dedup.
   - the current visible ordering should become the source of candidate-id assignment and same-step materialization order.
   - `build_negative_vocabulary()` is the starting point for the new contrast candidate rule.

5. `evidence.py`
   - `build_trace_snapshot()` still treats `previous_steps` as visible derived columns and still names diffs as `Diff_{step_token}_OUT`.
   - candidate relation evidence still uses `sorted(previous_steps)`, which must be replaced by explicit creation order.

6. `renderer.py`
   - rendered candidate and deduction packets still expose references without necessarily inlining all referenced records.
   - packet rendering should become a pure view over already-validated DTOs.

7. `cot_renderer.py`
   - final CoT still narrates singular chosen-candidate behavior.
   - it must be rewritten to consume grounded summaries and plural materialization.

8. tests
   - `tests/test_generator_v2.py`, `tests/test_validator.py`, `tests/test_step_state.py`, `tests/test_evidence.py`, `tests/test_candidates.py`, `tests/test_renderer.py`, `tests/test_prompts.py`, `tests/test_cot_renderer.py`, and related tests still lock old `Step_A`, `Diff_Step_A_OUT`, singular `chosen`, and free-form compaction contracts.

## Canonical Identity Rules

1. `Step_N` means one reasoning iteration only.
2. `Col_N` means one visible derived column only.
3. Expressions may reference `IN` and already-visible `Col_N`, never `Step_N`.
4. `Diff_Col_N_X_OUT` belongs to the visible column, not to the step.
5. Candidate ids are assigned after building the full shown candidate list.
6. Use shown order to assign `Step_2_Cand_1`, `Step_2_Cand_2`, and so on.
7. Persist creation order explicitly on visible columns and do not reconstruct it from string sorting.

## Canonical Dedup Rules

1. Runtime dedup is by canonical raw-expression identity.
2. Visible-expression dedup may still be useful for presentation, but it must not merge distinct canonical raw expressions unless the upstream canonicalizer already merged them.
3. If two different raw expressions produce identical row values, keep both distinct unless they were already canonicalized into one expression.
4. Finality ambiguity is checked after materialization: if more than one distinct canonical expression yields an example-row zero diff final column, fail the invariant.

## Contrast Candidate Algorithm

Use this exact non-final-step algorithm.

1. Build the full immediate on-formula frontier and mark every entry `eligible`.
2. Build the visible-source legal off-formula vocabulary.
3. Rank off-formula candidates with the same feature pipeline used for frontier ranking.
4. Let `eligible_floor` be the weakest score among eligible candidates.
5. Prefer the best off-formula candidate strictly weaker than `eligible_floor`.
6. If none exists, use the best overall off-formula candidate.
7. If no legal off-formula candidate exists, fail loudly instead of omitting the contrast.
8. Never show more than one contrast candidate.

## Finality Algorithm

Use this exact step boundary logic.

1. Before starting a new step, check whether the current visible trace is already final.
2. If already final, raise `trace_already_final_before_step`.
3. Build one pre-step snapshot.
4. Run observation, candidate evaluation, and deduction against that same snapshot.
5. Validate deduction output against the solver-owned eligible set.
6. Materialize all validated eligible candidates into new `Col_N` records in deterministic shown order.
7. Recompute diff columns on the post-step trace.
8. Identify all derived columns whose diff vs `OUT` is all zero on example rows only.
9. If zero such columns exist, continue to the next step.
10. If exactly one exists, terminate successfully.
11. If more than one exists, raise an invariant failure.

## Strict Schema Contract

Use strict models and validators across every phase.

1. All models reject unknown fields.
2. `Observation_Phase_Input`
   - required keys: `step_id`, `visible_columns`, `rows`, `pattern_definitions`, `relation_evidence`
3. `Observation_Phase_Output`
   - required keys: `pattern_claims`, `operation_hypotheses`
4. `Candidate_Phase_Input`
   - required keys: `step_id`, `observation_output`, `candidates`
5. `Candidate_Phase_Output`
   - required key: `candidates`
6. `Deduction_Phase_Input`
   - required keys: `step_id`, `is_final_step`, `observation_output`, `candidate_output`, `candidates`, `eligible_candidate_ids`, `non_eligible_contrast_candidate_id`
   - on final steps, allow `non_eligible_contrast_candidate_id` to be `null` and require no candidate with role `non_eligible_contrast`
7. `Deduction_Phase_Output`
   - required keys: `summary`, `matched_examples`, `excluded_examples`, `exception_analysis`, `implication_for_search`, `materialized_candidate_ids`
8. Id patterns
   - `step_id`: `Step_\\d+`
   - `column_id`: `IN|OUT|Col_\\d+|Diff_Col_\\d+_X_OUT`
   - `candidate_id`: `Step_\\d+_Cand_\\d+`
   - `row_id`: `Row_\\d+|Row_target`
9. Cell values
   - known cells: `[01]{8}`
   - only target `OUT` and target diff cells may be `?`
10. Remove obsolete fields from new schemas: `fit`, `limitations`, `chosen`, `preferred_expression`, `support`, `negatives`, `positives`.

## Reference Dereferencing Rule

1. Any id referenced in `evidence_refs`, `observation_refs`, or `candidate_refs` must resolve inside the same rendered prompt payload.
2. Candidate packets must include the referenced observation records and the concrete evidence records those observation entries cite.
3. Deduction packets must include the referenced observation records, candidate records, and all transitive evidence those records cite.
4. Prompt rendering should validate dereferencing before the request is sent.

## Nemotron Rewrite Contract

1. Deterministic code produces `Grounded_Step_Summary` and `Grounded_Problem_Summary`.
2. Nemotron input is generated only from those validated summaries.
3. Nemotron output is advisory style text, not authority over facts.
4. Validate that rewrite output preserves exact `step_id` coverage, exact identifier set, exact final answer, and no new factual claims.
5. If validation fails, ignore the rewrite and render deterministic grounded summaries directly.
6. Rewrite failure must never fail the solver result.

## Recommended Phase Execution Notes

1. `phase-05` first
   - cut over `Step_A` to `Step_1`
   - introduce `Col_N` and explicit creation order
   - replace `Diff_{step}_OUT` naming

2. `phase-01` next
   - keep frontier expressions and visible operands separate under the new `Col_N` namespace

3. `phase-02` to `phase-04`
   - keep the good evidence-registry direction, but bind it to explicit column identities and step snapshots

4. `phase-08` before `phase-06` and `phase-07`
   - lock DTOs, prompt shapes, dereferencing, and validator schema expectations first

5. `phase-06`
   - remove frontier caps
   - replace preferred-candidate semantics with eligible-set semantics
   - add contrast selection and batch materialization

6. `phase-07`
   - persist the new semantic state and validation artifacts after the DTO shapes and runtime semantics are real

7. `phase-09`
   - remove free-form compaction
   - add grounded summaries and rewrite-only Nemotron

8. `phase-10`
   - use `phase-10-contract-hardening-and-rewrite-guardrails.md` as the concrete implementation checklist

## Test Rewrite Guidance

Rewrite tests in the same phase that removes the old contract they currently enforce.

1. Identity tests
   - replace `Step_A` expectations with `Step_1`
   - replace visible operand expectations like `ROTL_1(Step_A)` with `ROTL_1(Col_1)`

2. Diff naming tests
   - replace `Diff_Step_A_OUT` with `Diff_Col_1_X_OUT`

3. Deduction tests
   - replace singular `chosen` assertions with exact `materialized_candidate_ids`

4. CoT and compaction tests
   - remove `Chosen Candidate` markdown assumptions
   - assert plural materialization per step when applicable
