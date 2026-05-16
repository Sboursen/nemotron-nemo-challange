# Phase 03: Candidate Contract And One-Step Invariant

## Goal

Make candidate generation, validation, and deduction operate on one locked contract without breaking the one-operation-added-per-step rule.

## Scope

1. Rewrite or add targeted tests first.
2. Preserve the bare-label plus exact-expression candidate contract.
3. Enforce exact shown `(label, expression)` pairs in candidate evaluation.
4. Enforce exact-expression `chosen` validation in deduction and compaction.
5. Remove forbidden off-formula nested-unary negatives while preserving valid fused frontier candidates.
6. Add definition coverage for supported fused frontier operators.
7. Retokenize prior-step source expressions to visible `Step_X` forms.
8. Update helper logic, sorting, deduping, and competitor synthesis together.

## File Targets

1. `candidates.py`
2. `generator_v2.py`
3. `step_state.py`
4. `validator.py`
5. `renderer.py`
6. `prompts.py`
7. `expressions.py`
8. `prompts/operator_definitions.md`
9. `tests/test_candidates.py`
10. `tests/test_validator.py`
11. `tests/test_generator_v2.py`
12. `tests/test_renderer.py`
13. `tests/test_prompts.py`
14. `tests/test_operator_docs_contract.py`

## Locked Candidate Contract

The active candidate identity contract remains:

1. `candidate.label` is the bare operator label.
2. `candidate.expression` is the exact visible source-qualified expression.
3. candidate evaluation responses include both `label` and `expression`.
4. deduction `chosen` is the exact visible source-qualified expression.
5. compaction must echo the same chosen expression that deduction validated.

Examples:

1. `label="SHL_4"`, `expression="SHL_4(IN)"`
2. `label="SHR_2"`, `expression="SHR_2(Step_C)"`
3. `label="NOT_SHL_1"`, `expression="NOT_SHL_1(Step_A)"`

Once a step has been materialized, later visible candidates must use that visible source token in `candidate.expression`.

Examples:

1. use `ROTL_1(Step_A)`, not `ROTL_1(SHL_1(IN))`,
2. use `NOT_SHL_1(Step_A)`, not `NOT_SHL_1(SHL_1(IN))`.

## Fused Operator Definition Coverage

Supported fused frontier candidate shapes must not lose their operator definitions.

That includes runtime-visible forms such as:

1. `NOT_SHL_7(IN)`
2. `NOT_SHR_2(Step_A)`
3. other supported fused `NOT_*` frontier expressions that are legal one-step candidates

This phase must establish one runtime-safe rule:

1. candidate packets and deduction prompts must receive a non-empty operator definition for supported fused frontier candidates,
2. the source of truth is the runtime candidate shape such as `NOT_SHL_7(IN)`, not an alternate spelling such as `NOT(SHL_7(IN))`.

Coverage for supported fused runtime shapes should live directly in explicit fused sections in `prompts/operator_definitions.md`.

Do not rely on masked alternate spellings or future resolver-only behavior for the active contract.

## One-Step Candidate Invariant

Each candidate shown in a narrated step must add exactly one new operation to an already visible source.

Allowed:

1. direct candidates such as `SHL_4(IN)`,
2. direct candidates such as `SHR_2(Step_A)`,
3. fused on-formula unary wrappers such as `NOT_SHL_1(IN)` only when that fused form is itself the visible next frontier step.

Not allowed:

1. fresh off-formula nested-unary negatives derived from unresolved candidate expressions,
2. negatives synthesized from arbitrary visible frontier expressions when they are not one legal next step,
3. any candidate that effectively adds more than one new operation in the current step.

## Validator Direction

Validators should move beyond shape-only checks.

Candidate validation should reject:

1. missing shown pairs,
2. extra shown pairs,
3. duplicate identical `(label, expression)` pairs within the same shown set,
4. duplicate expressions,
5. mismatched label/expression combinations,
6. unsupported `support` values.

Deduction validation should reject:

1. `chosen` expressions not present in the shown candidate set,
2. empty or malformed chosen expressions,
3. chosen values that disagree with the preferred exact expression when that constraint is supplied.

Compaction validation should reject:

1. chosen-expression echoes that do not match the validated deduction result,
2. chosen-expression echoes that do not exist in the shown candidate set.

Generator handling should treat those compaction mismatches as normal step validation failures, not uncaught exceptions after the LLM phase appears to have succeeded.

## Helper-Coupling Rule

Because the current code assumes bare labels in multiple places, helper changes must move together.

This phase must update together:

1. direct candidate construction,
2. fused candidate construction,
3. competitor-set synthesis,
4. negative-vocabulary generation,
5. sorting and tie-breaking,
6. label/expression deduping,
7. definition-key propagation,
8. visible-source retokenization as semantic/runtime candidate identity,
9. packet rendering expectations,
10. validator expectations.

## Implementation Tasks

1. Rewrite or add targeted tests first for valid bare-label/exact-expression pairs, invalid pair mismatches, invalid chosen expressions, and the one-step invariant.
2. Add `expression` to the candidate-evaluation response contract and validation surface.
3. Update generator and validator logic so candidate evaluation is checked against exact shown `(label, expression)` pairs.
4. Update deduction and compaction validation so `chosen` is the validated exact expression.
5. Fix candidate helper logic so one-step candidate generation does not emit forbidden off-formula nested-unary negatives.
6. Preserve valid fused frontier `NOT_*` candidates where they are genuine one-step frontier moves.
7. Retokenize visible prior-step source expressions so materialized sources become `Step_X`-based candidate-expression identity instead of nested formula fragments.
8. Add direct definition coverage in `prompts/operator_definitions.md` for supported fused frontier operators so runtime shapes such as `NOT_SHL_7(IN)` do not fall back to empty definitions.
9. Update renderer, prompts, and tests so candidate packets and deduction inputs use the same direct fused-definition coverage without reintroducing basis-note coupling.
10. Move compaction chosen-expression mismatch handling into the active validator/failure path across `step_state.py`, `validator.py`, and `generator_v2.py` so generator failures are returned cleanly.

## Tests To Add Or Rewrite

1. candidate responses require both `label` and `expression`,
2. candidate validation rejects missing, extra, duplicate, or mismatched `(label, expression)` pairs,
3. deduction validation rejects `chosen` expressions outside the shown set,
4. compaction chosen-expression mismatches are rejected,
5. unresolved nested-unary negatives are not generated,
6. fused frontier `NOT_*` candidates still work when they are the actual one-step frontier,
7. `get_operator_definition("NOT_SHL_7(IN)")` and equivalent supported fused runtime shapes return non-empty definitions,
8. later-step visible candidates use `Step_X` source references instead of nested formula text,
9. same bare labels may coexist when their exact expressions differ, but duplicate identical shown pairs are rejected,
10. compaction chosen-expression mismatches produce a failed validation/result instead of an uncaught exception,
11. `tests/test_operator_docs_contract.py` covers supported fused runtime shapes such as `NOT_SHL_7(IN)` and normalized `Step_X` examples,
12. preferred exact-expression candidates remain present in the rendered packet.

## Exit Criteria

1. Candidate generation respects the one-step invariant.
2. Candidate validation is based on exact shown `(label, expression)` pairs.
3. Deduction and compaction `chosen` values are validated as exact expressions.
4. Supported fused frontier candidates have runtime-safe operator-definition coverage.
5. Later-step visible candidates use normalized visible source tokens such as `Step_A` instead of nested formula fragments.
6. Helper logic no longer silently assumes a different identity contract than the validators and prompts.
