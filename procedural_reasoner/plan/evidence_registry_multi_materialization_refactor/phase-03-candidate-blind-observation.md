# Phase 03: Candidate Blind Observation

## Goal

Keep observation fully candidate-blind while upgrading it to the richer structured explanation contract required by the new plan.

## Scope

1. Rewrite or add targeted tests first.
2. Observation input may contain only solver-produced visible-trace facts.
3. Observation output must contain grounded claims and hypotheses with concrete examples.
4. Remove stale target-expression or preferred-candidate plumbing.

## Observation Ownership Split

Observation input contains solver-owned facts:

1. `visible_columns`
2. `rows`
3. `pattern_definitions`
4. `relation_evidence`

Observation output contains LLM-owned synthesis:

1. `pattern_claims`
2. `operation_hypotheses`

`observation_evidence` is not the right output name and should not be used.

## Explanation Requirements

1. Every `pattern_claim` must include `evidence_refs`.
2. Every `pattern_claim` must use the full explanation shape:
   - `summary`
   - `matched_examples`
   - `excluded_examples`
   - `exception_analysis`
   - `implication_for_search`
3. The `summary` must already mention exact rows, columns, bit slices, and transformation behavior, not just a conclusion.
4. Every `operation_hypothesis` must be more specific than a generic family guess.
5. Every `operation_hypothesis` must explain why the cited binary rows support the claim and why any exception rows do not immediately destroy the hypothesis.
6. Use full binary strings only.
7. `family_tags` must come from the closed vocabulary defined in the README.

## File Targets

1. `prompts/observations_prompt_template.md`
2. `prompts.py`
3. `renderer.py`
4. `validator.py`
5. `generator_v2.py`
6. `tests/test_prompts.py`
7. `tests/test_validator.py`
8. `tests/test_generator_v2.py`

## Implementation Tasks

1. Add tests first for the new input/output contract.
2. Remove ignored `target_expression` and similar stale parameters from observation paths.
3. Replace old prose-bucket output assumptions with structured `pattern_claims` and `operation_hypotheses`.
4. Require observation explanations to include concrete binary example backing.
5. Ensure every referenced evidence id resolves to concrete evidence content present in the rendered observation prompt.

## Tests To Add Or Rewrite

1. Observation prompt receives no candidate metadata.
2. Observation prompt receives no eligibility metadata.
3. Observation output rejects old prose-bucket fields.
4. Observation output rejects generic unsupported hypotheses.
5. Observation output requires example-backed statements.
6. `Step_1` observation input contains no diff columns.
7. Observation output rejects entries missing `exception_analysis` or `implication_for_search`.
8. Observation prompt rendering contains no dangling unresolved evidence refs.

## Exit Criteria

1. Observation is candidate-blind in data and wording.
2. Observation output is example-backed and structured.
3. No stale target-expression metadata survives in observation state or artifacts.
4. Observation prompts and outputs use the richer five-part reasoning structure.
