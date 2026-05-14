# Phase 01: Visible Source Invariant And Candidate Operands

## Goal

Enforce the rule that any shown candidate, whether positive or negative, uses only currently visible source columns as operands.

## Scope

1. Rewrite or add targeted tests first.
2. Separate visible trace sources from frontier proposals.
3. Fix negative synthesis so it does not compose through unresolved frontier expressions.
4. Introduce explicit helpers for visible source expression selection.
5. Preserve legal direct frontier candidates that already satisfy the visible-operand rule.

## File Targets

1. `generator_v2.py`
2. `candidates.py`
3. `step_state.py`
4. `renderer.py`
5. `tests/test_candidates.py`
6. `tests/test_generator_v2.py`
7. `tests/test_renderer.py`

## Current Problem To Fix

At `Step_A` of `bf20f12c`, the candidate prompt currently shows:

1. `NOT_SHR_2(ROTL_4(IN))`

This is illegal because `ROTL_4(IN)` has not been materialized into the visible trace. The bug comes from `_build_competitor_set(...)` using `visible_frontier` expressions as negative-source expressions instead of using only currently visible source columns.

## Contract To Introduce

1. The visible trace source set is a first-class concept.
2. Visible trace sources are `IN` plus already materialized `Step_X` columns.
3. Frontier candidate expressions are not automatically visible sources.
4. Negative synthesis should consume visible trace sources only.
5. This rule applies to unary, binary, and ternary candidates.

## Implementation Tasks

1. Add targeted tests first that reproduce the illegal `NOT_SHR_2(ROTL_4(IN))` style candidate and fail on current behavior.
2. Add a deterministic helper that computes visible source expressions from generator state.
3. Refactor `_build_competitor_set(...)` to use visible source expressions instead of `visible_frontier` expressions when building off-formula competitors.
4. Audit `build_negative_vocabulary(...)` so its contract is phrased in terms of visible source expressions, not generic available values.
5. If the negative builder is expanded to binary and ternary forms later, keep the same visible-operand rule as the generator-level invariant.
6. Update any packet or artifact tests that currently tolerate non-visible nested operands.

## Tests To Add Or Rewrite

1. Step-A candidate prompt does not contain `NOT_SHR_2(ROTL_4(IN))`.
2. Negative vocabulary generated from `IN` does not synthesize expressions whose operands are unresolved frontier expressions.
3. Later-step negatives may use `Step_A` once that step is materialized.
4. Positive frontier expressions still appear when they already use only visible operands.
5. Candidate prompt examples preserve exact shown `(label, expression)` pairs after the fix.

## Exit Criteria

1. No shown candidate uses a non-visible operand.
2. Negative synthesis no longer treats frontier expressions as visible source expressions.
3. The `bf20f12c` Step-A regression is covered by tests.

## Recommended Narrow Test Commands

```sh
uv run --frozen python -m pytest procedural_reasoner/tests/test_candidates.py procedural_reasoner/tests/test_generator_v2.py procedural_reasoner/tests/test_renderer.py
```
