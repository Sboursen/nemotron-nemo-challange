# Phase 05: Step And Column Identity Split

## Goal

Split reasoning-step identity from visible-column identity before multi-materialization is introduced.

## Scope

1. Rewrite or add targeted tests first.
2. Remove all remaining `Step_X` visible-column aliasing.
3. Introduce stable `Col_N` records separate from `Step_N` records.
4. Preserve artifact debuggability while changing identity semantics.
5. Land this phase before phases 1-4 in the active codebase because current runtime still aliases visible columns through step identities.

## Required New Records

1. `ReasoningStepRecord`
2. `VisibleColumnRecord`
3. `MaterializedColumnRecord` if kept separate from `VisibleColumnRecord`

Minimum `ReasoningStepRecord` fields:

1. `step_id`
2. `trace_snapshot`
3. `observation_input`
4. `observation_output`
5. `candidate_input`
6. `candidate_output`
7. `deduction_input`
8. `deduction_output`
9. `materialized_column_ids`

Minimum `VisibleColumnRecord` fields:

1. `column_id`
2. `expression`
3. `rows`
4. `produced_by_step_id`
5. `consumed_node_ids`
6. `source_column_ids`
7. `creation_index`
8. `diff_column_id`

## Current Code Seams

1. `step_state._step_suffix()` and `build_step_identity()` still encode alphabetic `Step_A`-style naming.
2. `evidence.build_trace_snapshot()` still treats `previous_steps` as visible columns.
3. `generator_v2.py` still stores materialized expressions keyed by step token rather than column id.
4. `candidates.build_visible_frontier()` still substitutes materialized expressions with visible step tokens.

Use those seams as the first replacement targets.

## Locked Implementation Rules

1. `Step_N` is iteration identity only.
2. `Col_N` is visible derived-column identity only.
3. Candidate-visible expressions may reference `IN` and already-visible `Col_N`, never `Step_N`.
4. Diff columns are always `Diff_Col_N_X_OUT`.
5. Store visible-column creation order explicitly and use it everywhere later phases need ordering.
6. Do not recover ordering from lexicographic sort of string ids.

## File Targets

1. `step_state.py`
2. `generator_v2.py`
3. `candidates.py`
4. `evidence.py`
5. `cot_renderer.py`
6. `tests/test_step_state.py`
7. `tests/test_generator_v2.py`
8. `tests/test_cot_renderer.py`

## Implementation Tasks

1. Add tests first for `Step_1` and `Col_1` identities.
2. Replace alphabetic step suffix helpers with underscore-number naming.
3. Replace all visible-expression substitution that currently maps raw expressions to `Step_X` tokens.
4. Store explicit column creation order.
5. Update diff naming to `Diff_Col_N_X_OUT`.
6. Update artifact directory naming if needed so step-level and column-level identities are both preserved.
7. Replace any `sorted(previous_steps)`-style ordering with explicit creation order carried in semantic state.
8. Split semantic records so step-level records own `step_id` and `materialized_column_ids`, while column-level records own `column_id` and `produced_by_step_id`.

## Tests To Add Or Rewrite

1. `build_step_identity(1)` yields `Step_1`.
2. The first materialized visible column is `Col_1`, not `Step_1`.
3. Later visible expressions reference `Col_N`, never `Step_N`.
4. Final CoT tables and state records no longer assume `Step_X` is the previous visible column.
5. Diff ids are `Diff_Col_N_X_OUT`, never `Diff_Step_*_OUT`.

## Exit Criteria

1. Step ids and visible-column ids are separate everywhere.
2. No runtime path still uses `Step_N` as a visible operand token.
3. Tests prove the identity split before later multi-materialization changes land.
