# Phase 10: Contract Hardening And Rewrite Guardrails

## Goal

Close the remaining contract gaps after the grounded-summary cutover so the runtime, validators, artifacts, and Nemotron rewrite prompt all agree on one exact post-phase-09 behavior.

## Why This Phase Exists

The phase-09 direction is correct, but a few implementation gaps are still dangerous:

1. `family_tags` are documented as a closed vocabulary, but validators and runtime attachment logic do not enforce or consume that vocabulary consistently.
2. Target-row cell validation still allows illegal `?` values outside `OUT` and target diff cells.
3. Deduction validation enforces eligible-set equality but not eligible-set order, even though `Col_N` creation order is solver-owned and deterministic.
4. Rewrite validation only checks coarse shape plus unknown ids, so it is too weak to protect grounded facts and too narrow to allow all grounded ids.
5. Legacy free-form compaction code still exists even though the runtime is supposed to be grounded-summary-first plus rewrite-only Nemotron.

## Scope

1. Rewrite or add targeted tests first.
2. Harden schema and validator contracts where the plan already made an exact rule.
3. Align runtime helper logic with the documented `family_tags` vocabulary.
4. Strengthen rewrite prompt guardrails without making Nemotron a decision-maker.
5. Remove dead free-form compaction surfaces that no longer belong to the active design.

## Family Tag Contract

Use the README vocabulary as the only allowed `family_tags` surface.

1. Validators must reject unknown tags.
2. Prompt examples must use the documented tags only.
3. Runtime candidate-to-hypothesis attachment must reason over the same normalized vocabulary.
4. Do not keep parallel tag systems such as `shift` vs `shift_left` or `invert` vs `bitwise_not`.

Minimum normalization direction:

1. operator-family tags:
   - `SHL` -> `shift_left`
   - `SHR` -> `shift_right`
   - `ROTL` -> `rotate_left`
   - `ROTR` -> `rotate_right`
   - fused negation adds `bitwise_not`
2. behavior tags remain hypothesis-level descriptors such as `partial_preservation`, `residual_alignment`, `localized_exception`, and similar README-approved values.

## Strict Row-Cell Contract

The strict-schema rule is already decided and must be enforced exactly.

1. Known cells must match `[01]{8}`.
2. Only target `OUT` and target diff cells may be `?`.
3. Target candidate-expression cells must stay fully known binary strings.
4. Any DTO validator path that treats arbitrary non-visible keys as unknown-allowed is incorrect and should be removed.

## Materialization Order Contract

Deduction is not allowed to reshuffle the solver-owned eligible order.

1. `eligible_candidate_ids` already has a deterministic shown order.
2. `materialized_candidate_ids` must preserve that exact sequence, not just the same set.
3. `DeductionRecord`, grounded summaries, diagnostics, and `Col_N` creation must all reflect the same order.
4. Validator failures should explicitly report the first position mismatch.

## Rewrite Guardrail Direction

Nemotron prose cannot be perfectly proved safe, so this phase should combine a stronger prompt with tighter deterministic checks.

### Prompt Direction

The rewrite prompt should be framed as a constrained editorial task, not a summarization task.

Required prompt rules:

1. State that the grounded JSON is the only source of truth.
2. State that the model is rewriting style only and must not add, remove, merge, infer, or rename facts.
3. Require exact `step_id` coverage and exact final boxed answer preservation.
4. Require every mentioned `Step_*`, `Col_*`, `Diff_*`, `Row_*`, and `Step_*_Cand_*` id to come from the provided payload only.
5. Tell the model that if a fact is not explicitly present in the grounded payload, it must omit it rather than guess.
6. Tell the model not to introduce new operator explanations, bit claims, row claims, or causal language beyond the grounded summaries.
7. Tell the model to keep contrast candidates and negative evidence when they appear in the grounded payload.
8. Tell the model to preserve plural materialization semantics and never collapse a step into one chosen winner unless the grounded payload already does so.

Recommended prompt pattern:

1. system-style instruction: "You are a rewrite-only editor. The JSON payload is solver-owned ground truth. Do not add or change facts."
2. explicit forbidden actions list: "Do not invent ids. Do not infer missing row evidence. Do not rename operators. Do not compress multiple candidates into one."
3. explicit fallback instruction: "If a requested sentence would require a new fact, omit that sentence."
4. output schema reminder with the exact fields expected by `validate_rewrite_response()`.

### Validation Direction

Validation should become stricter and more complete, but still deterministic.

1. Keep exact step coverage and exact boxed answer validation.
2. Expand allowed-id collection to include grounded ids and row ids surfaced anywhere in grounded observations, grounded candidate summaries, and grounded deduction summaries.
3. Reject rewrites that mention ids outside that full grounded set.
4. Prefer exact identifier coverage checks over best-effort heuristics where feasible.
5. Treat rewrite validation as a safety filter only. Failure still falls back to deterministic grounded rendering.

## Legacy Compaction Removal

The active runtime should no longer preserve the old compaction contract.

1. Remove `CompactionRecord` from active step state.
2. Remove `parse_compaction_record()` and `validate_compacted_response()` from the active validator surface.
3. Remove compaction prompt/response artifact slots.
4. Rewrite tests that still lock markdown compaction headings.
5. Keep grounded summaries and rewrite artifacts only.

## File Targets

1. `generator_v2.py`
2. `validator.py`
3. `step_state.py`
4. `prompts.py`
5. rewrite prompt template or equivalent prompt builder
6. `tests/test_generator_v2.py`
7. `tests/test_validator.py`
8. `tests/test_step_state.py`
9. `tests/test_prompts.py`

## File-By-File Implementation Checklist

### `tests/test_validator.py` first

1. Add a failing test that rejects any `operation_hypotheses[*].family_tags` entry outside the README vocabulary.
2. Add a failing test that accepts README vocabulary tags such as `shift_left`, `rotate_right`, `bitwise_not`, `partial_preservation`, and `residual_alignment`.
3. Add a failing test that rejects `materialized_candidate_ids` when they contain the right ids in the wrong order.
4. Add a failing test that accepts rewrite text mentioning a row id grounded only in candidate-summary or deduction-summary text.
5. Remove compaction-validation tests once the active validator surface no longer includes that API.

### `tests/test_generator_v2.py`

1. Add a failing test where a candidate-phase target row uses `?` for the candidate expression cell and assert strict validation rejects it.
2. Add a failing test where an observation hypothesis uses README vocabulary tags and assert candidate-to-hypothesis attachment still succeeds.
3. Add a failing test where deduction returns eligible ids out of order and assert generation rejects the payload rather than silently reordering semantics.
4. Add a test that validates rewrite fallback still works after stricter allowed-id coverage is added.
5. Remove any remaining assertions or fixtures that depend on compaction prompt/response or compaction records.

### `tests/test_step_state.py`

1. Remove tests for `parse_compaction_record()`.
2. Replace them with tests covering only active grounded-summary and reasoning-step state if additional coverage is needed.

### `tests/test_prompts.py`

1. Add assertions that rewrite prompt wording frames Nemotron as rewrite-only.
2. Add assertions for explicit forbidden actions such as inventing ids, inferring missing evidence, renaming operators, or collapsing multiple candidates into one winner.
3. Add assertions that the prompt instructs the model to omit unsupported facts rather than guess.
4. Remove tests that still reference compaction prompt wording if those prompts are deleted.

### `validator.py`

1. Introduce one shared allowed `family_tags` set derived from the README-approved vocabulary and use it in observation validation.
2. Change `validate_deduction_response()` so `materialized_candidate_ids` must match `eligible_candidate_ids` in exact order, not merely as a set.
3. Improve the deduction-order failure message so it reports the expected ordered sequence and the returned ordered sequence.
4. Keep rewrite validation strict on exact step coverage and exact final boxed answer.
5. Keep unknown-id rejection, but make it operate over the full grounded allowed-id set passed in by the generator.
6. Remove `validate_compacted_response()` from the active validator surface once callers and tests are gone.

### `generator_v2.py`

1. Tighten `PhaseInputRow` validation so only target `OUT` and target diff cells may be `?`.
2. Update `_candidate_family_tags()` so it emits README vocabulary tags rather than the old ad hoc tags.
3. Update `_attach_observation_refs_to_candidate()` so hypothesis matching reasons over the normalized README vocabulary and still respects parameter matching.
4. Ensure no runtime path records a deduction order that can diverge from actual `Col_N` creation order.
5. Expand `_allowed_rewrite_ids()` so it harvests ids and row references from grounded observations, grounded candidate summaries, and grounded deduction summaries.
6. Remove compaction-related fields, helpers, artifact slots, and serialization plumbing that no longer participate in the runtime.
7. Keep rewrite failure non-fatal and preserve deterministic grounded fallback behavior.

### `step_state.py`

1. Delete `CompactionRecord`.
2. Delete `parse_compaction_record()`.
3. Remove any imports or dataclass fields that existed only to support free-form compaction.
4. Keep grounded summary records and reasoning-step records unchanged except for any cleanup required by compaction removal.

### `prompts.py` and rewrite prompt template/builder

1. Rewrite the Nemotron prompt so it explicitly says the grounded payload is solver-owned source of truth.
2. Add an explicit “rewrite style only” instruction.
3. Add an explicit forbidden-actions block:
   - do not invent ids
   - do not infer unsupported row evidence
   - do not rename operators or expressions
   - do not merge multiple candidates into one chosen winner
   - do not add causal or bit-level claims absent from the payload
4. Add an explicit omission rule: if a sentence would require a new fact, omit it.
5. Keep the output-shape instructions aligned with `validate_rewrite_response()`.
6. Remove any surviving compaction-prompt builders or templates from the active path.

## Ordered Build Sequence

1. Rewrite the tests first in `tests/test_validator.py`, `tests/test_generator_v2.py`, `tests/test_step_state.py`, and `tests/test_prompts.py`.
2. Implement validator changes in `validator.py`.
3. Implement runtime and DTO changes in `generator_v2.py`.
4. Remove dead state surfaces in `step_state.py`.
5. Tighten the rewrite prompt in `prompts.py` and its template or builder.
6. Re-run the targeted test set for phase 10 only after each file group is complete.
7. After all checks pass, verify that no active code path or test still references compaction artifacts.

## Tests To Add Or Rewrite

1. Observation validation rejects `family_tags` outside the README vocabulary.
2. Candidate-to-hypothesis attachment still works when hypotheses use README vocabulary such as `shift_left` and `bitwise_not`.
3. Candidate-phase target rows reject `?` in candidate-expression cells.
4. Deduction validation rejects eligible ids returned in the wrong order.
5. Grounded summaries and materialized `Col_N` ordering remain identical to shown eligible order.
6. Rewrite validation accepts row ids that come from grounded candidate or deduction summaries.
7. Rewrite validation still rejects unknown ids and boxed-answer changes.
8. No active tests depend on free-form compaction markdown sections.

## Exit Criteria

1. `family_tags` are documented, validated, and consumed through one shared vocabulary.
2. Target-row cell validation matches the strict-schema contract exactly.
3. Deduction output order, persisted order, and `Col_N` creation order cannot diverge.
4. Rewrite prompt clearly constrains Nemotron to editorial rewrite behavior.
5. Rewrite validation uses the full grounded semantic surface for allowed ids.
6. Legacy free-form compaction code is gone from the active runtime path.
