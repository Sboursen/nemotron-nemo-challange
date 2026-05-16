# Phase 12: Prompt Contract Standardization And Token Budget

## Goal

Harden the observation, candidate, and deduction prompt templates so they explain solver-provided input fields, explain how each required output entry should be constructed, and do so with minimal prompt-token growth.

## Why This Phase Exists

The runtime contracts are now much stricter than the prompt wording in a few important places:

1. the prompts describe output shape more clearly than input meaning,
2. the prompts do not consistently explain what each input field means or how it may be used,
3. the prompts do not consistently explain how the model should derive each output entry,
4. deduction still carries too much implicit logic even though validator behavior is now exact and ordered,
5. some examples and wording still risk drift from the current `Step_N` / `Col_N` / `Diff_Col_N_X_OUT` runtime.

This phase hardens the prompt surface against those gaps without reopening the implemented runtime architecture.

## Locked Decisions

1. Optimize for token budget, not maximal prose coverage.
2. Standardize all examples and naming to current runtime conventions:
   - `Step_N`
   - `Col_N`
   - `Diff_Col_N_X_OUT`
   - `Step_N_Cand_M`
   - `Row_0`, `Row_1`, ..., `Row_target`
3. Structured input JSON is solver-owned source of truth.
4. Rendered packet text is secondary presentation, not an independent fact source.
5. Each phase prompt must separate solver-owned facts from model-owned synthesis.
6. Each phase prompt must include a compact field-meaning section.
7. Each phase prompt must include a compact output-construction section.
8. Deduction must explicitly instruct exact ordered equality between `eligible_candidate_ids` and `materialized_candidate_ids`.
9. No prompt may drift back toward single-winner language.
10. No prompt may use stale naming, stale row ids, or stale semantic framing.

## Scope

1. Observation prompt template and builder wording.
2. Candidate prompt template and builder wording.
3. Deduction prompt template and builder wording.
4. Shared prompt glue if a compact reusable fragment reduces duplication.
5. Prompt contract tests.

Out of scope:

1. validator behavior changes unless a prompt/runtime mismatch is already live,
2. evidence bundle redesign,
3. candidate generation redesign,
4. renderer DTO redesign,
5. compaction or rewrite behavior beyond phase-local references.

## Required Prompt Shape

Each phase prompt should converge on one compact structure:

1. phase purpose,
2. what the provided input fields mean,
3. what the model is allowed to use,
4. what the model must not do,
5. how to build the output fields,
6. exact output JSON shape,
7. minimal canonical naming examples.

Use short checklists instead of long prose wherever contract clarity is preserved.

## Observation Prompt Requirements

The observation prompt must explain the meaning of:

1. `step_id`
2. `visible_columns`
3. `rows`
4. `pattern_definitions`
5. `relation_evidence`

It must explain how those fields may be used:

1. `visible_columns` defines the currently visible trace frontier.
2. `rows` are the only row-level binary facts available for examples and exceptions.
3. `pattern_definitions` names reusable solver-defined pattern concepts already surfaced in the packet.
4. `relation_evidence` is explicit solver-produced evidence that may be cited but not expanded into unsupported claims.

It must explain how to construct:

1. `pattern_claims`
2. `operation_hypotheses`

It must explicitly instruct:

1. stay candidate-blind,
2. do not infer hidden candidates,
3. do not choose a winning operation,
4. ground every explanation-bearing entry in concrete row evidence and explicit evidence refs already present in the packet.

## Candidate Prompt Requirements

The candidate prompt must explain the meaning of:

1. `observation_output`
2. `candidates`
3. `candidate_id`
4. `label`
5. `expression`
6. `source_column_ids`
7. `rows`
8. `observation_refs`
9. `pattern_definitions`
10. `relation_evidence`

It must explain how those fields may be used:

1. `observation_output` provides reusable grounded observations but does not authorize candidate comparison.
2. Each candidate entry is evaluated independently.
3. Candidate `rows` are the only row-level facts for that candidate's behavior.
4. `observation_refs` link the candidate back to specific prior grounded observations.

It must explain how to construct:

1. `summary`
2. `matched_examples`
3. `excluded_examples`
4. `exception_analysis`
5. `implication_for_search`

It must explicitly instruct:

1. preserve exact shown candidate order,
2. preserve exact shown `(candidate_id, label, expression)` triples,
3. do not compare candidates,
4. do not rank candidates,
5. do not select a winner,
6. do not rewrite labels or expressions.

## Deduction Prompt Requirements

The deduction prompt must explain the meaning of:

1. `is_final_step`
2. `candidate_output`
3. role-labeled `candidates`
4. `eligible_candidate_ids`
5. `non_eligible_contrast_candidate_id`

It must explain how those fields may be used:

1. role labels are the only source of truth for eligibility in this phase,
2. eligible candidates are audited jointly,
3. the contrast candidate is included only as a visible non-eligible comparator on non-final steps,
4. final steps should have no explicit contrast candidate.

It must explain how to construct:

1. `summary`
2. `matched_examples`
3. `excluded_examples`
4. `exception_analysis`
5. `implication_for_search`
6. `materialized_candidate_ids`

It must explicitly instruct:

1. this is the only phase where candidate-to-candidate comparison is allowed,
2. `materialized_candidate_ids` must exactly equal the shown eligible ids in the exact shown order,
3. deduction is not winner selection,
4. deduction validates the shown eligible set and returns that same materialization set.

## Token-Budget Strategy

Prompt hardening must remain compact.

1. Prefer short field glossaries over long prose paragraphs.
2. Prefer compact "build the output this way" checklists over narrative instructions.
3. Move repeated cross-phase wording into shared injected fragments only if that reduces total prompt size.
4. Avoid re-explaining universal binary reasoning rules already enforced by the shared system prompt unless phase-local precision requires it.
5. Keep examples minimal and canonical.

## Standardization Rules

All prompt examples and naming references must use the live runtime vocabulary only.

1. `Step_1`
2. `Col_1`
3. `Diff_Col_1_X_OUT`
4. `Step_1_Cand_1`
5. `Row_0`
6. `Row_target`

Remove or normalize any stale wording that implies:

1. winner selection,
2. singular materialization assumptions,
3. legacy prose buckets,
4. outdated row-id or diff-column naming.

## File Targets

1. `prompts/observations_prompt_template.md`
2. `prompts/candidates_prompt_template.md`
3. `prompts/deduction_prompt_template.md`
4. `prompts.py`
5. `tests/test_prompts.py`

## File-By-File Checklist

### `tests/test_prompts.py` first

1. Add assertions that each prompt explains the meaning of the main input fields it exposes.
2. Add assertions that each prompt explains how to build the required output entries.
3. Add assertions that observation stays candidate-blind.
4. Add assertions that candidate evaluation is per-candidate and non-comparative.
5. Add assertions that deduction requires exact ordered equality between eligible ids and `materialized_candidate_ids`.
6. Add assertions that examples and ids use the standardized runtime vocabulary.

### `prompts/observations_prompt_template.md`

1. Add a compact field glossary for `visible_columns`, `rows`, `pattern_definitions`, and `relation_evidence`.
2. Add a compact construction checklist for `pattern_claims` and `operation_hypotheses`.
3. Remove any wording that leaves candidate-blindness implicit.
4. Standardize examples to current row and id naming.

### `prompts/candidates_prompt_template.md`

1. Add a compact field glossary for candidate-local inputs.
2. Add a compact construction checklist for the five reasoning fields.
3. Make independent per-candidate evaluation explicit.
4. Make order preservation and exact candidate identity preservation explicit.
5. Standardize examples to current row and id naming.

### `prompts/deduction_prompt_template.md`

1. Add a compact field glossary for `is_final_step`, role-labeled candidates, eligible ids, and contrast ids.
2. Add a compact construction checklist for deduction output fields.
3. State exact ordered equality for `materialized_candidate_ids` explicitly, not inferentially.
4. Remove any wording that suggests deduction is choosing a single winner.
5. Standardize examples to current row and id naming.

### `prompts.py`

1. Keep prompt assembly minimal and avoid duplicated injected prose.
2. Introduce shared prompt fragments only if they reduce total token count across all three phase prompts.
3. Keep structured JSON and rendered packet clearly separated in wording.
4. Preserve the current DTO-driven injection model.

## Ordered Build Sequence

1. Tighten `tests/test_prompts.py` first.
2. Rewrite the observation prompt template.
3. Rewrite the candidate prompt template.
4. Rewrite the deduction prompt template.
5. Refactor `prompts.py` only if shared compact fragments reduce total prompt size.
6. Re-run the targeted prompt tests after each prompt change.
7. Do one final wording pass to remove stale naming and duplicated prose.

## Exit Criteria

1. All three phase prompts explain the meaning of the solver input fields they expose.
2. All three phase prompts explain how to construct each required output section.
3. All examples and naming are standardized to the live runtime conventions.
4. Deduction explicitly instructs exact eligible-order preservation for `materialized_candidate_ids`.
5. Prompt tests enforce the new hard requirements.
6. Prompt-token growth remains controlled and avoids unnecessary duplicated prose.

## Notes

This phase hardens prompt clarity against the already-implemented runtime.
It does not reopen the phase-05-plus architectural decisions.
It does not permit drift back to single-choice deduction semantics.
