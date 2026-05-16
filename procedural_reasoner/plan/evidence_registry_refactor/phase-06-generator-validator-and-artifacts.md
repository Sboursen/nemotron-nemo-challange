# Phase 06: Generator, Validators, And Artifacts

## Goal

Wire the generator, validators, and persisted artifacts to the new evidence-registry and structured observation/candidate contracts.

## Scope

1. Rewrite or add targeted tests first.
2. Update generator orchestration to build phase evidence views from the shared registry.
3. Update validators to enforce the new structured observation contract.
4. Preserve exact candidate identity validation and eligible-choice validation.
5. Persist enough structured state in `.tmp` to debug runtime behavior.

## File Targets

1. `generator_v2.py`
2. `validator.py`
3. `step_state.py`
4. `renderer.py`
5. `prompts.py`
6. `tests/test_generator_v2.py`
7. `tests/test_validator.py`
8. `tests/test_step_state.py`

## Generator Direction

Generator should assemble semantic state in this order:

1. raw visible trace snapshot,
2. shared observation evidence bundle,
3. candidate evidence bundles for shown candidates,
4. observation LLM call,
5. solver-side eligible shortlisting,
6. candidate and deduction LLM calls,
7. validated structured outputs,
8. final semantic records persisted to `.tmp`.

The generator should not rely on renderers to discover facts.

## Validator Direction

Observation validation must move from string buckets to structured records.

Candidate validation should continue to enforce:

1. exact shown `(label, expression)` pairs,
2. no missing candidates,
3. no extra candidates,
4. no duplicate expressions,
5. no candidate response `support` field after the contract cutover,
6. no candidate response that omits both `matched_examples` and `excluded_examples`,
7. no non-eligible `chosen` expression in deduction when eligible metadata is supplied.

## Artifact Direction

Persist enough state to debug:

1. raw trace snapshot,
2. structured observation evidence,
3. structured candidate evidence,
4. observation packet,
5. observation raw response,
6. parsed structured observation output,
7. solver shortlist diagnostics, observation-to-candidate ref attachments, and final eligible set,
8. candidate packet,
9. candidate raw response,
10. parsed candidate output,
11. deduction input candidates with `eligible` and `eligibility_id`,
12. deduction artifacts plus the compaction inputs and outputs needed by the later compaction phase.

Persisted semantic artifacts should not retain stale observation-only target metadata that would violate the candidate-blind observation contract.
In particular, solver-selected observation target expressions should not survive inside `ObservationRecord` or `semantic_state.json` once the observation prompt and packet are candidate-blind.

## Implementation Tasks

1. Add targeted tests first for new observation payload validation and stored artifact structure.
2. Update semantic step records to carry structured evidence bundles or stable references to them.
3. Replace old observation response field assumptions in the generator.
4. Preserve enough shortlist metadata to explain why the shown eligible set was formed.
5. Keep eligible-choice validation behavior intact for deduction, and preserve the chosen-expression checks that compaction will continue to use in the later compaction phase.
6. Validate deterministic `observation_refs` and `candidate_refs` attachment behavior.
7. Ensure `.tmp` artifacts remain useful on both success and failure paths.
8. Remove stale observation target-expression fields from semantic step records and persisted `.tmp` artifacts.

## Tests To Add Or Rewrite

1. Generator stores structured observation output instead of the old prose-bucket payload.
2. Generator stores structured evidence state needed to debug candidate selection and prompt construction.
3. Validator accepts the new observation schema and rejects the old one after cutover.
4. Validator enforces that deduction chooses exactly one shown eligible expression.
5. Candidate validation rejects outputs with `support` and requires concrete example backing.
6. Candidate and deduction validation invariants remain green.
7. Persisted semantic artifacts do not include obsolete observation target-expression metadata.

## Exit Criteria

1. Generator assembles phase packets from shared evidence records.
2. Observation schema validation reflects the new structured contract.
3. `.tmp` artifacts preserve enough structured state to debug evidence generation, shortlist formation, and prompt behavior.
4. Persisted semantic state is aligned with the candidate-blind observation architecture and does not leak stale solver-selected observation target expressions.

## Recommended Narrow Test Commands

```sh
uv run --frozen python -m pytest procedural_reasoner/tests/test_generator_v2.py procedural_reasoner/tests/test_validator.py procedural_reasoner/tests/test_step_state.py
```
