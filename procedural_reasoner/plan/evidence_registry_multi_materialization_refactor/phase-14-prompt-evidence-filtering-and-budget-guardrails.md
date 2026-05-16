# Phase 14: Prompt Evidence Filtering And Budget Guardrails

## Goal

Reduce prompt bloat by projecting a smaller prompt-facing evidence surface from the existing evidence bundles while preserving the evidence most useful for direct `OUT` fit, complementarity with already-materialized `Col_N`, and deterministic combine-operation hints.

## Why This Phase Exists

The current prompt surface exposes far more raw evidence than the LLM actually uses.

Observed in the inspected `Step_1` run:

1. observation prompt JSON was dominated by `pattern_definitions`, especially `excluded_examples`,
2. candidate prompt JSON repeated the same problem with candidate-local `pattern_definitions`,
3. nested `relation_evidence.analysis` added prompt weight but appears mostly diagnostic,
4. the rendered packet summaries were already much smaller than the raw JSON,
5. the model output cited only a tiny subset of the provided evidence refs.

This phase adds a smarter prompt-projection layer so prompt token savings come from better evidence selection rather than a broader runtime redesign.

## Locked Decisions

1. This is a prompt-surface reduction phase, not an evidence-generation redesign.
2. Full internal evidence bundles must remain available for semantic state, artifacts, and debugging.
3. This cheap first-pass phase must not change the underlying `select_patterns(...)` behavior.
4. Prompt-facing projection must prefer complementarity-aware evidence over raw bulk or redundant near-duplicates.
5. `constant_region` is excluded from prompt-facing pattern projection.
6. `duplicate_column` is excluded from prompt-facing pattern projection.
7. Observation prompt-facing pattern caps are:
   - `same_position_slice_equality`: up to 5 deterministically diversified entries,
   - `inverted_shifted_slice_equality`: up to 3 deterministically diversified entries.
8. Candidate prompt-facing pattern caps per candidate are:
   - `same_position_slice_equality`: up to 3,
   - `inverted_shifted_slice_equality`: up to 3.
9. Candidate prompt-facing relation caps per candidate are:
   - always keep `CR1`,
   - keep up to 4 `CR2+` entries selected by a deterministic complementarity rule.
10. The question of why eligible candidates belong together and why the contrast candidate does not is deduction-only and must not leak into observation or candidate prompt framing.
11. Prompt-facing pattern examples must be capped even for selected evidence.
12. Prompt-facing `relation_evidence` should keep compact decision-relevant fields and drop bulky diagnostic `analysis` payloads.
13. Validator contracts do not change in this phase.
14. `build_observation_phase_input(...)`, `build_candidate_phase_input(...)`, and `build_deduction_phase_input(...)` remain the canonical full-fidelity phase-input builders.
15. Validators, persisted step records, semantic state, and non-prompt artifacts continue to use the canonical full-fidelity DTOs unchanged.
16. Prompt compaction happens only in prompt-only projection helpers or prompt assembly, never by shrinking the canonical phase-input DTOs.
17. Prompt packet rendering may stay as-is unless minor wording updates are needed to reflect the smaller DTO surface.
18. The implementation should optimize for minimal code change and low regression risk.

## Scope

1. Prompt-facing selection for observation `pattern_definitions`.
2. Prompt-facing selection for candidate-local `pattern_definitions`.
3. Prompt-facing selection and trimming of candidate `relation_evidence`.
4. Tests that lock the compact prompt DTO shape and complementarity-aware selection behavior.
5. Optional prompt-budget telemetry if it is cheap to add.

Out of scope:

1. changing pattern extraction heuristics,
2. changing candidate generation,
3. changing validator schemas,
4. changing semantic-state storage to match the reduced prompt surface,
5. redesigning the rendered packet format.

## Required Projection Order

For prompt-facing `PatternDefinition` payloads the intended order is:

1. start from the already-built ordered `pattern_definitions`,
2. drop all `constant_region` entries,
3. drop all `duplicate_column` entries,
4. partition surviving entries by pattern type,
5. within each kept type bucket, run a deterministic greedy diversity pass,
6. cap `matched_examples` to at most 2,
7. cap `excluded_examples` to at most 2,
8. preserve original ids and original surviving order.

Rationale:

1. this preserves full-fidelity internal evidence while reducing only what the prompt sees,
2. this avoids changing semantic-state contents or debug artifacts in the first cheap pass,
3. preserving original ids avoids breaking evidence references,
4. type caps preserve evidence diversity better than one blunt exception cutoff,
5. complementarity-aware selection is more useful than similarity-heavy bulk,
6. explicit novelty keys and tie-breaks prevent prompt drift across runs and tests.

## Prompt-Facing Evidence Projection Rules

### Pattern Definitions

For prompt-facing `pattern_definitions` only:

1. drop `constant_region`,
2. drop `duplicate_column`,
3. keep up to 5 `same_position_slice_equality` entries in observation prompts,
4. keep up to 3 `inverted_shifted_slice_equality` entries in observation prompts,
5. keep up to 3 `same_position_slice_equality` entries per candidate in candidate prompts,
6. keep up to 3 `inverted_shifted_slice_equality` entries per candidate in candidate prompts,
7. cap `matched_examples` to at most 2 per pattern,
8. cap `excluded_examples` to at most 2 per pattern,
9. preserve original pattern ids from the full evidence bundle,
10. preserve existing surviving order.

Use a deterministic novelty key for pattern diversity:

1. `(source_column, target_column, source_bits, target_bits, operation_hint, supported_rows)`

Selection rule per kept pattern bucket:

1. first pass: iterate in original order and keep the first pattern for each unseen novelty key,
2. second pass: if the bucket is still under cap, iterate again over surviving entries not already kept in original order and fill remaining slots,
3. final tie-break is always original bundle order,
4. preserve original ids for all surviving entries.

The purpose of the example caps is token control, not semantic ranking.

### Relation Evidence

For prompt-facing `relation_evidence` only:

1. preserve compact fields that the LLM may directly use in reasoning,
2. in candidate prompts, always keep `CR1` because it is the candidate-vs-`OUT` relation,
3. define candidate relation row coverage as `exact_rows ∪ near_rows_1 ∪ near_rows_2`,
4. define candidate relation bit coverage as the union of bit labels appearing in `max_zero_blocks`,
5. define candidate relation zero-block signatures as the set of `(row_indices, bit_labels)` tuples appearing in `max_zero_blocks`,
6. define the anchor set as the union accumulated from `CR1` plus already-kept `CR2+`,
7. define a deterministic combine-hint proxy for `CR2+` as: the relation overlaps with the anchor set on rows or bits and also adds at least one new row, new bit, or new zero-block signature,
8. in candidate prompts, run `CR2+` selection in two passes over original relation order,
9. first pass: keep a `CR2+` not already kept if it satisfies the combine-hint proxy,
10. second pass: if still under cap, keep a `CR2+` not already kept only if it adds at least one new row, new bit, or new zero-block signature relative to the anchor set,
11. stop after keeping 4 `CR2+` entries,
12. do not keep `CR2+` merely because they show overlap or similarity without new coverage or a new zero-block signature,
13. this deterministic two-pass row/bit/zero-block rule is the concrete meaning of complementarity and combine-operation hints for the first implementation,
14. remove nested bulky `analysis` payloads from the JSON prompt DTO,
15. if any diagnostic relation summary is still needed in prompt JSON, keep only a compact derived summary field rather than the full analysis object.

At minimum, fields like row-level exact/near support and compact summary text should remain if they already exist outside `analysis`.

### Rows And Observation References

Do not reduce these first in this phase.

1. keep `rows` intact,
2. keep `observation_refs` intact,
3. keep candidate identity fields intact,
4. keep deduction inputs intact unless they inherit the smaller upstream prompt DTOs naturally,
5. do not duplicate full observation input into candidate input,
6. do not duplicate full candidate input into deduction input.

## Phase-Specific Reasoning Boundaries

Observation and candidate prompts may preserve evidence that later helps deduction reason about complementarity, but they must not ask the LLM to decide which shown candidates belong together.

1. observation remains candidate-blind,
2. candidate evaluation remains per-candidate and non-comparative,
3. only deduction may explicitly reason about why eligible candidates belong together and why the contrast candidate does not.

## Implementation Shape

The reduction should happen at the prompt-facing DTO assembly layer, not by mutating the underlying evidence bundles.

Projection boundary:

1. `build_observation_phase_input(...)`, `build_candidate_phase_input(...)`, and `build_deduction_phase_input(...)` remain the canonical full-fidelity DTO builders.
2. The canonical DTOs remain the inputs validated, persisted, and stored in step records.
3. Prompt-only projection helpers should derive compact JSON payloads from those canonical DTOs immediately before prompt assembly.
4. Only the JSON injected into `build_observations_prompt(...)`, `build_candidates_prompt(...)`, and `build_deduction_prompt(...)` should be compacted in this phase.
5. Packet renderers remain unchanged in this phase unless a later change is explicitly justified.

Preferred implementation direction:

1. keep `build_observation_evidence_bundle(...)` and `build_candidate_evidence_bundle(...)` semantically rich,
2. keep `build_observation_phase_input(...)`, `build_candidate_phase_input(...)`, and `build_deduction_phase_input(...)` as the canonical DTO builders,
3. introduce prompt-only projection helpers such as `project_observation_input_for_prompt(...)`, `project_candidate_input_for_prompt(...)`, and only if needed `project_deduction_input_for_prompt(...)`,
4. selection should happen on already-built canonical DTO payloads, not by mutating underlying bundle contents,
5. have prompt builders consume the compact projected DTOs while persistence and validation continue to use canonical DTOs,
6. candidate relation selection should use the deterministic two-pass row/bit/zero-block combine-hint rule for `CR2+`,
7. if useful, render a compact derived complementarity summary rather than full diagnostic relation analysis,
8. keep saved semantic records and non-prompt artifacts on the full-fidelity path unless a specific artifact is explicitly defined as prompt-facing.

## File Targets

1. `renderer.py`
2. `prompts.py` only if prompt assembly needs to select compact DTOs explicitly
3. `tests/test_renderer.py`
4. `tests/test_prompts.py`
5. `tests/test_evidence.py` only if prompt projection helpers are colocated with evidence DTO serialization

## File-By-File Checklist

### `tests/test_renderer.py`

1. Add assertions that prompt-facing observation `pattern_definitions` exclude `constant_region` and `duplicate_column`.
2. Add assertions that prompt-facing candidate `pattern_definitions` exclude `constant_region` and `duplicate_column`.
3. Add assertions that observation prompt-facing caps are `same_position <= 5` and `inverted <= 3`.
4. Add assertions that candidate prompt-facing caps per candidate are `same_position <= 3` and `inverted <= 3`.
5. Add assertions that prompt-facing pattern example lists are capped.
6. Add assertions that prompt-facing candidate `relation_evidence` always preserves `CR1` and keeps at most 4 `CR2+`.
7. Add assertions that prompt-facing `relation_evidence` omits bulky nested `analysis`.
8. Add assertions that surviving prompt-facing patterns preserve original ids and order.
9. Add assertions that non-pattern grounding surfaces like `rows` remain present.
10. Add assertions that canonical DTO builders remain full-fidelity and are not compacted by this phase.
11. Add assertions that when the `CR2+` cap binds, combine-hint-bearing relations are selected before pure novelty-only relations, using the locked two-pass rule.

### `tests/test_prompts.py`

1. Add assertions that observation prompts do not ask why eligible candidates belong together.
2. Add assertions that candidate prompts do not ask why eligible candidates belong together.
3. Add assertions that deduction is the only prompt that asks for joint eligible-set and contrast reasoning.

### `renderer.py`

1. Add compact prompt-projection helpers for observation and candidate input DTOs.
2. Leave canonical phase-input builders untouched.
3. Project observation `pattern_definitions` with the locked type caps and deterministic novelty-key rule.
4. Project candidate `pattern_definitions` with the locked per-candidate type caps and deterministic novelty-key rule.
5. Project candidate `relation_evidence` by always keeping `CR1` and selecting up to 4 `CR2+` with the deterministic two-pass row/bit/zero-block combine-hint rule.
6. Cap prompt-facing matched and excluded example lists.
7. Drop nested `relation_evidence.analysis` from prompt-facing DTOs.
8. Keep output ordering deterministic.
9. Avoid changing the compact packet renderer unless required by the smaller DTO shape.

### `prompts.py`

1. Update prompt assembly so prompt builders consume compact projected DTOs while canonical DTOs remain unchanged elsewhere.
2. Do not add duplicated prose here; this phase is primarily about payload size.
3. If prompt wording changes are needed, keep complementarity decision language deduction-only.

## Ordered Build Sequence

1. Add renderer and prompt tests for compact prompt-facing projection and deduction-only wording boundaries.
2. Implement prompt-only observation projection with the locked type caps and novelty-key rule.
3. Implement prompt-only candidate pattern and relation projection with the locked type caps and deterministic `CR2+` two-pass combine-hint rule.
4. Update `prompts.py` so prompt assembly uses the projected DTOs and the rest of the runtime keeps canonical DTOs.
5. Re-run targeted tests.
6. Measure prompt artifact size on the known example run to confirm meaningful reduction.

## Exit Criteria

1. Prompt-facing pattern lists are materially smaller than before.
2. Prompt-facing observation patterns exclude `constant_region` and `duplicate_column` and respect the locked type caps.
3. Prompt-facing candidate patterns exclude `constant_region` and `duplicate_column` and respect the locked per-candidate type caps.
4. Prompt-facing candidate `relation_evidence` always preserves `CR1`, keeps at most 4 selected `CR2+`, and no longer carries bulky nested `analysis` objects.
5. Pattern and `CR2+` selection are deterministic and specified tightly enough that a build agent does not need to invent scoring.
6. Example lists are capped in prompt-facing DTOs.
7. Canonical phase-input DTOs remain full-fidelity for validation, persistence, debugging, and semantic state.
8. The known huge prompt artifacts shrink substantially without changing validator contracts.

## Notes

This phase intentionally moves from a blunt cutoff to a small smarter projection policy.
The selection goal is not abstract strength alone. It is preserving the evidence that best supports direct `OUT` fit, complementarity with existing `Col_N`, and deterministic combine-operation hints while keeping cross-candidate compatibility reasoning deduction-only.
