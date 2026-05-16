# Phase 01: Visible Source And Frontier Invariants

## Goal

Preserve and tighten the visible-source invariant before any later multi-materialization work depends on it.

## Scope

1. Rewrite or add targeted tests first.
2. Keep shown candidates limited to operands that are currently visible.
3. Keep contrast synthesis subject to the same legality rules.
4. Preserve the distinction between immediate on-formula frontier expressions and visible materialized columns.
5. Execute this phase after phase 05 in the active codebase so visible-source rules are enforced against `Col_N`, not the old `Step_X` aliasing.

## Locked Rules

1. A shown candidate may only use `IN` and already visible `Col_N` operands.
2. A shown candidate may never use unresolved frontier expressions as visible operands.
3. The rule applies equally to eligible candidates and the one shown `non_eligible_contrast` candidate.
4. `Step_N` is never a legal operand token.

## File Targets

1. `candidates.py`
2. `tests/test_generator_v2.py`
3. `tests/test_candidates.py` if split coverage is useful

## Implementation Tasks

1. Add tests for operand legality using `Col_N` ids rather than old `Step_X` ids.
2. Preserve the current visible-source helper behavior while renaming it to the new column namespace.
3. Ensure negative or contrast synthesis never creates illegal nested unresolved expressions.
4. Keep frontier computation separate from materialization state.

## Tests To Add Or Rewrite

1. `ROTL_4(Col_1)` is legal if `Col_1` is already visible.
2. `ROTL_4(Step_1)` is always illegal.
3. A candidate like `NOT_SHR_2(ROTL_4(IN))` is illegal if `ROTL_4(IN)` has not been materialized into a visible `Col_N`.
4. The shown contrast candidate also obeys the same visible-source rules.

## Exit Criteria

1. All shown candidates use only currently visible operands.
2. Frontier expressions and visible column aliases remain separate concepts.
3. Tests prove the invariant under the new `Col_N` namespace.
