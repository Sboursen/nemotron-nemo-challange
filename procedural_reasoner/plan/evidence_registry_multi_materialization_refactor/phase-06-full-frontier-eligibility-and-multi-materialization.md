# Phase 06: Full Frontier Eligibility And Multi Materialization

## Goal

Replace shortlist-and-single-choice runtime semantics with full-frontier eligibility and batch materialization semantics.

## Scope

1. Rewrite or add targeted tests first.
2. Show all immediate on-formula frontier candidates as eligible.
3. Show exactly one explicit `non_eligible_contrast` candidate on non-final steps.
4. Materialize the full eligible set after validated deduction.
5. Keep the evidence layer step-scoped and pre-materialization.
6. Remove all shortlist assumptions and single-winner state updates.

## Required Runtime Shift

The runtime should follow this sequence:

1. build the pre-step visible snapshot,
2. compute the full immediate on-formula frontier,
3. compute the one shown `non_eligible_contrast` candidate on non-final steps,
4. build step-scoped observation evidence,
5. build candidate-local evidence for all shown candidates,
6. run observation,
7. run candidate evaluation,
8. run deduction with explicit eligibility roles,
9. validate that deduction returns the exact eligible set,
10. materialize the batch into new `Col_N` records,
11. check finality on the post-step trace.

## Terminology Cutover

Delete or stop using these runtime semantics:

1. `preferred`
2. `positives`
3. `negatives`

Replace them with:

1. `eligible_candidates`
2. `non_eligible_contrast_candidate`
3. `materialized_candidate_ids`

## Contrast Selection Algorithm

Use this exact algorithm on non-final steps.

1. Build the visible-source legal off-formula vocabulary.
2. Rank those candidates with the same feature pipeline already used for frontier ranking.
3. Let the weakest eligible candidate define the `eligible_floor`.
4. Prefer the highest-ranked off-formula candidate strictly weaker than `eligible_floor`.
5. If none exists, use the best overall off-formula fallback.
6. If no legal off-formula candidate exists, fail the invariant rather than silently omitting the contrast.

## Deterministic Ordering Rule

1. Candidate ids are assigned in full shown order as `Step_N_Cand_M`.
2. The same deterministic shown order drives batch materialization order.
3. Sibling `Col_N` order does not carry semantic meaning, but the runtime must persist the deterministic order it used.

## Evidence And Runtime Boundary

Within one `Step_N`:

1. all candidate evidence is computed from the same incoming visible table,
2. no newly created `Col_N` may appear in sibling evidence inside the same step,
3. all newly created `Col_N` become visible only in the next step.

This invariant is mandatory.

## Final-Step Rule

1. The final step shows no explicit `non_eligible_contrast` candidate.
2. Finality is checked after materializing the eligible set.
3. The run ends when the post-step trace contains exactly one derived `Col_N` whose `Diff_Col_N_X_OUT` is all zero on all example rows.
4. The target-row diff cell for that final column remains `?` at this stage and is not part of the finality predicate.
5. More than one surviving distinct final candidate is an invariant failure unless already deduplicated.
6. Distinctness is based on canonical raw-expression identity, not coincidental row-value equality.
7. Entering a step with an already-final trace is an invariant failure.

## File Targets

1. `candidates.py`
2. `generator_v2.py`
3. `validator.py`
4. `step_state.py`
5. `tests/test_generator_v2.py`
6. `tests/test_validator.py`

## Implementation Tasks

1. Add tests first for full-frontier eligibility and contrast behavior.
2. Remove shortlist caps and single-anchor competitor construction.
3. Ensure the shown eligible set equals the full immediate on-formula frontier.
4. Ensure exactly one shown contrast candidate is added only on non-final steps.
5. Batch-materialize all eligible candidates after deduction validation.
6. Compute finality after batch materialization rather than from one preselected candidate.
7. Delete `preferred`, `positives`, and `negatives` semantics from runtime state and packets.
8. Replace old caps such as `SCHEDULER_POOL_SIZE`, `LLM_CANDIDATE_LIMIT`, and `HARD_MAX_SHOWN` in the eligible frontier path.

## Tests To Add Or Rewrite

1. All immediate on-formula candidates are shown as eligible.
2. Exactly one shown contrast candidate is present on non-final steps.
3. No contrast candidate is present on final steps.
4. Deduction output must equal the eligible set exactly.
5. One step may create multiple `Col_N` records.
6. Newly created sibling columns are not visible to each other within the same step.
7. Final-step detection uses example-row zero diff only, not the target row.
8. A non-final step chooses a weaker-than-eligible contrast when available, otherwise the best off-formula fallback.
9. If the post-step trace has more than one zero-diff final column, runtime raises an invariant failure.

## Exit Criteria

1. The old single-winner runtime is gone.
2. The runtime can batch-materialize multiple columns in one step.
3. Eligibility semantics match the new plan exactly.
