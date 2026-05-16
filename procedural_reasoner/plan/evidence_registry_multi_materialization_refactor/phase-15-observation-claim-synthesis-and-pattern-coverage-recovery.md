# Phase 15: Observation Claim Synthesis And Pattern Coverage Recovery

## Goal

Fix the observation prompt projection bug that drops concrete pattern examples, then widen and reframe the observation prompt so the LLM can synthesize higher-level grouped claims from multiple related patterns while still surfacing singleton high-signal clues.

## Why This Phase Exists

The current observation prompt surface has two quality problems.

1. The prompt-facing projection can drop `matched_examples` and `excluded_examples` entirely when the canonical DTO stores them as tuples instead of lists.
2. The observation prompt framing still reads too much like one-claim-per-pattern summarization, which makes it easier for the LLM to emit fragmented claims and miss plausible grouped transformation hypotheses.

Observed in the inspected `06248efa` run:

1. prompt-facing `pattern_definitions` contained empty example arrays even though canonical semantic state retained full examples,
2. the compact observation caps hid useful evidence,
3. grouped hints like "many patterns suggest shift or rotation by 2 or 3" were not strongly encouraged,
4. a singleton but meaningful rotation-by-6 signal was available in the evidence but not surfaced in the observation output.

Phase 14 correctly reduced prompt bloat, but Phase 15 needs to recover the evidence and guidance quality that the observation phase actually depends on.

## Locked Decisions

1. Fix the prompt projection bug first.
2. `duplicate_column` remains excluded from prompt-facing pattern projection.
3. Observation prompt-facing pattern caps become:
   - `same_position_slice_equality`: up to 10 deterministically diversified entries,
   - `inverted_shifted_slice_equality`: up to 10 deterministically diversified entries,
   - `constant_region`: up to 5 deterministically diversified entries.
4. `constant_region` is reintroduced for observation prompt-facing projection only.
5. Candidate prompt-facing caps and relation filtering from phase 14 remain unchanged in this phase unless a later issue proves otherwise.
6. Observation claims may combine one or many related patterns when those patterns share transformation characteristics or appear to be parts of the same underlying operation.
7. The observation prompt should explicitly allow grounded ambiguity such as "shift or rotation by 2 or 3" when the evidence supports multiple nearby explanations.
8. A singleton pattern that materially supports a plausible transformation family, such as a rotation-by-6 clue, should still be surfaced even if it does not belong to the largest grouped cluster.
9. This is still an observation-phase synthesis improvement, not a pattern-extraction redesign.
10. Canonical phase-input DTOs remain full-fidelity and unchanged except for bug fixes that restore already-existing evidence to the prompt surface.
11. Validator contracts should remain as stable as possible in this phase unless a prompt-contract wording change requires a small targeted test update.

## Scope

1. Fix prompt-facing observation pattern example projection.
2. Widen observation prompt-facing pattern selection caps.
3. Reintroduce prompt-facing observation `constant_region` evidence with a small cap.
4. Update observation prompt wording so claims can group multiple related patterns and surface singleton high-signal clues.
5. Lock the new behavior with renderer and prompt tests.

Out of scope:

1. changing canonical evidence generation semantics,
2. changing candidate prompt caps,
3. changing candidate relation filtering,
4. changing deduction contracts,
5. redesigning pattern extraction heuristics,
6. enforcing exhaustive claim coverage in validators.

## Prompt Contract Changes

The observation prompt should stop implying that each claim is just a restatement of one pattern id.

Required observation prompt guidance changes:

1. clarify that `pattern_claims` are higher-level grounded claims built from one or many related `pattern_definitions` and/or `relation_evidence` refs,
2. explicitly tell the LLM to merge related patterns when they share a visible transformation characteristic,
3. explicitly allow claims and hypotheses to express grounded ambiguity when the evidence supports multiple nearby transformations,
4. explicitly tell the LLM not to drop singleton clues that materially support a plausible family even when they are not part of the largest cluster,
5. preserve the existing candidate-blind restriction,
6. preserve the rule that every explanation-bearing entry must still be grounded in explicit rows and evidence refs.

Desired prompt intent:

1. if many patterns suggest shifts by 2 and others suggest shifts by 3, the LLM may emit a grouped grounded claim and a hypothesis that the step may involve a shift or rotation by 2 or 3,
2. if one pattern strongly suggests rotation by 6, the LLM should still mention that clue rather than ignoring it because it is isolated,
3. the prompt should bias toward grounded synthesis rather than one-pattern-at-a-time paraphrase.

## Prompt-Facing Pattern Projection Changes

### Observation Patterns

For prompt-facing observation `pattern_definitions` only:

1. keep `same_position_slice_equality` up to 10,
2. keep `inverted_shifted_slice_equality` up to 10,
3. keep `constant_region` up to 5,
4. continue excluding `duplicate_column`,
5. preserve deterministic novelty-key selection behavior,
6. preserve original ids and surviving order,
7. preserve capped prompt-facing examples.

### Example Projection Bug Fix

The prompt-facing projector must accept the canonical example container shape that already exists in runtime DTOs.

Required behavior:

1. if `matched_examples` or `excluded_examples` is a list, project it normally,
2. if it is a tuple, project it normally,
3. cap the surviving examples using the shared example cap constant,
4. never silently erase otherwise-valid examples merely because the container type is tuple-backed.

This is a correctness fix, not an optional prompt optimization.

## File Targets

1. `renderer.py`
2. `prompts/observations_prompt_template.md`
3. `tests/test_renderer.py`
4. `tests/test_prompts.py`
5. `README.md` in this plan directory only for plan status tracking

## File-By-File Checklist

### `renderer.py`

1. Fix `_project_pattern_examples_for_prompt(...)` so tuple-backed examples survive prompt projection.
2. Keep example capping through the shared prompt example cap constant.
3. Update `_OBSERVATION_PATTERN_TYPE_CAPS` to:
   - `same_position_slice_equality: 10`
   - `inverted_shifted_slice_equality: 10`
   - `constant_region: 5`
4. Adjust observation prompt projection so `constant_region` is no longer excluded there.
5. Continue excluding `duplicate_column` from observation prompt projection.
6. Leave candidate prompt projection behavior unchanged unless tests show an unintended shared side effect.

### `prompts/observations_prompt_template.md`

1. Change the `pattern_claims` guidance so a claim may combine one or many related patterns.
2. Explicitly instruct the LLM to group patterns with shared transformation characteristics.
3. Explicitly instruct the LLM to preserve singleton but high-signal clues.
4. Explicitly allow grounded ambiguity such as shift-or-rotation and nearby parameter guesses.
5. Keep the phase candidate-blind.
6. Do not loosen grounding requirements.

### `tests/test_renderer.py`

1. Add a regression test proving tuple-backed prompt examples are preserved instead of dropped.
2. Update observation projection cap assertions to the new limits.
3. Add assertions that observation prompt projection may now keep `constant_region` entries.
4. Add assertions that `duplicate_column` remains excluded.
5. Keep assertions that canonical DTOs are not mutated by prompt projection.

### `tests/test_prompts.py`

1. Add assertions for grouped-claim wording.
2. Add assertions for singleton high-signal clue wording.
3. Add assertions that grounded ambiguity across nearby shifts/rotations is allowed.
4. Preserve assertions that observation remains candidate-blind.

## Ordered Build Sequence

1. Add or update tests that lock the tuple-backed example regression and the new observation prompt wording.
2. Fix observation prompt example projection so canonical examples survive prompt projection.
3. Widen observation pattern caps and reintroduce prompt-facing `constant_region` evidence.
4. Update the observation prompt template wording for grouped claims and singleton clue preservation.
5. Re-run targeted prompt and renderer tests.
6. Re-run the broader `procedural_reasoner` suite to catch unintended prompt-surface regressions.

## Exit Criteria

1. Observation prompt JSON retains concrete `matched_examples` and `excluded_examples` when the canonical DTO stores them as tuples.
2. Observation prompt-facing caps are `same_position <= 10`, `inverted <= 10`, and `constant_region <= 5`.
3. `duplicate_column` remains excluded from prompt-facing observation projection.
4. Observation prompt wording clearly allows grouped claims built from multiple related patterns.
5. Observation prompt wording clearly tells the LLM to preserve singleton but meaningful clues such as a rotation-by-6 signal.
6. Existing phase-12, phase-13, and phase-14 behavior outside this observation-specific widening remains intact.
7. Targeted prompt and renderer tests pass, and the full `procedural_reasoner` suite still passes.

## Notes

This phase intentionally corrects part of phase 14 without discarding the phase-14 architecture.

1. The compact prompt projection layer stays in place.
2. The canonical DTO path stays in place.
3. The main change is that observation prompts now receive more of the already-existing evidence and clearer synthesis instructions.
4. If later runs still produce fragmented claims, a future phase may harden observation-response validation around coverage or consolidation, but that is not required to complete phase 15.
