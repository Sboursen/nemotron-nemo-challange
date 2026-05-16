# Phase 13: Grounded Compaction And Rewrite Budget

## Goal

Harden the grounded-summary and rewrite boundary so the final narrative path stays faithful to the multi-materialization runtime while remaining token-efficient.

## Why This Phase Exists

Phase 09 established the right direction:

1. grounded summaries first,
2. one problem-level Nemotron rewrite second,
3. no return to the old free-form compaction contract.

That direction is correct, but the compaction boundary still needs its own hardening phase so that:

1. grounded summaries stay minimal but sufficient,
2. rewrite input does not carry avoidable duplication from earlier phase outputs,
3. plural materialization semantics remain preserved,
4. explicit contrast and negative evidence remain preserved when present,
5. token savings come from removing duplication rather than dropping grounded facts.

## Locked Decisions

1. Do not reintroduce legacy free-form compaction.
2. Compaction remains grounded-summary-first.
3. The rewrite stage remains rewrite-only.
4. The compaction surface must preserve:
   - exact `Step_N` ids,
   - exact `Col_N` ids,
   - exact `Diff_Col_N_X_OUT` ids,
   - exact `Step_N_Cand_M` ids when referenced,
   - exact materialized candidate ids,
   - exact materialized column mappings,
   - explicit contrast and negative evidence when it is part of the grounded record,
   - plural materialization semantics.
5. Compaction must optimize for token budget by removing duplication, not by dropping facts.
6. Standardize all compaction-facing examples and wording to current runtime naming conventions.
7. Rewrite must not infer or add facts absent from the grounded payload.

## Scope

1. Grounded summary shape and rendering discipline.
2. Problem-level rewrite input compactness.
3. Rewrite prompt wording.
4. Compaction and rewrite tests.
5. Renderer or summary wording only where needed to remove duplication.

Out of scope:

1. evidence bundle redesign,
2. observation/candidate/deduction validator redesign,
3. any return to free-form reasoning outside grounded summaries.

## Compaction Contract

The compaction layer should produce the smallest grounded payload that still allows the rewrite step to produce a readable final trace without adding or changing facts.

The compaction payload must preserve, per problem:

1. target problem framing,
2. ordered step list,
3. per-step grounded observation summary,
4. per-step grounded candidate evaluation summary,
5. per-step grounded materialization decision,
6. exact final boxed answer.

The compaction payload should avoid:

1. repeating full row tables once the necessary grounded evidence has already been distilled,
2. repeating the same candidate facts across multiple textual sections,
3. restating eligibility facts already fixed by the grounded decision record,
4. carrying both verbose phase packet text and grounded summary text into the rewrite input.

## Grounded Summary Requirements

Grounded summaries must remain:

1. deterministic,
2. fact-preserving,
3. step-ordered,
4. explicit about plural materialization when it occurs,
5. explicit about contrast evidence when it exists,
6. free of unsupported operator claims,
7. free of winner-selection framing.

When summarizing a step, retain only the evidence needed to justify:

1. what was observed,
2. how candidates were evaluated,
3. which candidate ids were materialized,
4. why the step advanced the trace.

## Rewrite Prompt Hardening

The rewrite prompt should continue to enforce:

1. rewrite-only behavior,
2. no new facts,
3. no id changes,
4. no operator renaming,
5. no candidate-set distortion,
6. no change to materialized columns,
7. no change to final boxed answer.

Additional hardening for this phase:

1. explicitly treat grounded summary JSON as the only source of truth,
2. keep rewrite instructions compact and non-duplicative,
3. ensure wording does not imply singular materialization,
4. ensure wording preserves explicit contrast candidates when present in the grounded payload.

## Token-Budget Strategy

Compaction must save tokens by tightening payload shape and removing duplication, not by weakening groundedness.

1. Summarize repeated evidence once per step rather than once per subphase when the fact is identical.
2. Keep row references sparse and concrete.
3. Preserve only the rows needed to support grounded claims already retained in the summary.
4. Avoid copying phase-input JSON into rewrite-facing artifacts.
5. Keep rewrite instructions short because the grounded payload already carries the facts.

## Standardization Rules

All compaction and rewrite-facing examples must use:

1. `Step_N`
2. `Col_N`
3. `Diff_Col_N_X_OUT`
4. `Step_N_Cand_M`
5. `Row_0`, `Row_1`, ..., `Row_target`

Remove or normalize stale wording that suggests:

1. single-winner selection,
2. legacy free-form compaction,
3. renamed ids,
4. implicit candidate merging.

## File Targets

1. `generator_v2.py` grounded-summary builder and rewrite-contract assembly
2. `validator.py` rewrite-response validation surface if the grounded contract changes
3. `prompts/grounded_rewrite_prompt.md`
4. `prompts.py` if rewrite assembly needs compactness cleanup
5. `tests/test_prompts.py`
6. `tests/test_generator_v2.py`
7. `tests/test_validator.py`
8. rewrite or CoT rendering tests that enforce grounded behavior

## File-By-File Checklist

### Rewrite and rendering tests first

1. Add assertions that rewrite remains rewrite-only.
2. Add assertions that rewrite preserves ids, materializations, and final boxed answer.
3. Add assertions that plural materialization semantics are preserved.
4. Add assertions that contrast evidence is preserved when present.
5. Add assertions that rewrite-facing surfaces avoid stale single-choice language.
6. Add assertions that standardized runtime naming is used consistently.
7. Add generator-level assertions that invalid rewrites still fall back cleanly after any compaction changes.

### `generator_v2.py`

1. Remove duplicated facts that appear multiple times across grounded step sections.
2. Keep only grounded evidence needed to support the final rewrite.
3. Preserve deterministic step order and materialization order.
4. Preserve explicit contrast reasoning when present in the grounded record.

### `validator.py`

1. Update rewrite validation only if the grounded compaction contract changes what must be preserved textually.
2. Preserve the existing no-new-ids, exact step coverage, and exact final boxed answer guarantees.
3. Keep grounded candidate ids, expressions, and materialization references enforced when the contract requires them.

### `prompts/grounded_rewrite_prompt.md`

1. Keep the rewrite-only framing explicit.
2. Keep the grounded JSON as the only source-of-truth instruction explicit.
3. Preserve explicit forbidden actions against adding facts, changing ids, changing materializations, or changing the final answer.
4. Remove any duplicated wording that the grounded payload already makes obvious.
5. Ensure nothing in the wording implies singular materialization.

### `prompts.py`

1. Keep rewrite prompt assembly compact.
2. Avoid carrying duplicated grounded text into rewrite-facing input.
3. Preserve the deterministic grounded-summary-first pipeline.

## Ordered Build Sequence

1. Tighten rewrite, validator, and generator tests first.
2. Trim grounded summary duplication in `generator_v2.py`.
3. Update rewrite validation only if the compacted grounded contract requires it.
4. Tighten the rewrite prompt wording.
5. Refine prompt assembly only if it reduces duplication.
6. Re-run the targeted rewrite, validator, generator, and rendering tests after each step.

## Exit Criteria

1. Compaction is explicitly documented and implemented as a grounded, deterministic, token-budgeted stage.
2. The rewrite prompt is aligned to that compact grounded contract.
3. No rewrite-facing surface implies singular materialization or winner selection.
4. Tests enforce rewrite-only and fact-preserving guarantees.
5. The final narrative path remains readable without carrying unnecessary duplicated payload.

## Notes

This phase does not replace phase 09.
It hardens phase 09 for prompt-budget discipline and consistency with the implemented runtime.
