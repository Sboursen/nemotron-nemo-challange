# Phase 07: Runtime Validator And Artifact Cutover

## Goal

Wire the generator, validators, semantic state, and persisted artifacts to the new multi-materialization contracts.

## Scope

1. Rewrite or add targeted tests first.
2. Persist step-level and column-level semantic state.
3. Validate structured phase inputs and outputs.
4. Preserve enough `.tmp` state to debug frontier construction, evidence generation, and materialization decisions.
5. Execute this phase after phase 08 in the active codebase so validators are written against the new DTOs, not retrofitted twice.

## Validator Direction

Validators should enforce:

1. observation outputs use the new `pattern_claims` and `operation_hypotheses` contract,
2. candidate outputs preserve exact candidate ids and expressions,
3. deduction output returns a non-empty `materialized_candidate_ids` array,
4. deduction output has no duplicates,
5. deduction output equals the shown eligible set exactly,
6. deduction output excludes the shown contrast candidate exactly,
7. all explanation-bearing outputs have concrete example backing,
8. all ids follow the mandatory regex patterns,
9. prompt payloads reject dangling unresolved refs before sending requests,
10. only target `OUT` and target diff cells may contain `?`.

## Artifact Direction

Persist enough state to debug:

1. pre-step `TraceSnapshot`,
2. observation evidence bundle,
3. candidate evidence bundles,
4. observation input and output,
5. candidate input and output,
6. deduction input and output,
7. step-level materialized column ids,
8. column-level produced records,
9. post-step finality status,
10. grounded summary inputs and outputs.

Persist enough details to reconstruct:

1. shown eligible candidate order,
2. `Step_N_Cand_M` id assignment,
3. contrast-selection reasoning,
4. post-step finality candidate set,
5. rewrite validation or fallback outcome.

## File Targets

1. `generator_v2.py`
2. `validator.py`
3. `step_state.py`
4. `tests/test_generator_v2.py`
5. `tests/test_validator.py`
6. `tests/test_step_state.py`

## Implementation Tasks

1. Add tests first for new semantic-state shapes.
2. Replace singular chosen-expression fields with plural materialized-set fields.
3. Persist both step-level and column-level artifacts.
4. Remove stale observation target metadata and any remaining preferred-candidate metadata.
5. Ensure failure-path artifacts remain useful after any phase validation error.
6. Persist the exact eligible set, exact shown contrast id, and exact returned `materialized_candidate_ids` side by side for debugging validator failures.
7. Persist Nemotron rewrite validation status and fallback reason without making rewrite success mandatory for the solver result.

## Tests To Add Or Rewrite

1. Semantic state stores `Step_N` and `Col_N` separately.
2. Deduction validator enforces exact eligible-set equality.
3. Persisted artifacts include materialized column records.
4. Persisted artifacts do not include obsolete `preferred_expression` or `chosen_expression` fields.
5. Failure artifacts still preserve the last valid phase state.
6. Artifacts preserve `Step_N_Cand_M` ids and deterministic shown order.
7. Artifacts preserve rewrite fallback details when Nemotron output is rejected.

## Exit Criteria

1. Generator orchestration matches the new step-scoped evidence and batch-materialization model.
2. Validators enforce the new structured contracts.
3. Persisted artifacts are sufficient to debug the new runtime.
