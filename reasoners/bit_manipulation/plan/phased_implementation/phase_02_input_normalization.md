# Phase 2: Input Normalization And Hard-Fail Boundaries

Goal: load and normalize canonical investigation rows, adapt the existing `reasoners.store_types.Problem` object, and hard-fail malformed rows deterministically.

This phase must not depend on formula parsing, column planning, DTO construction, evidence, rewrite input, or rendering.

## Local Contracts

This phase depends only on:

- [`contracts_input.md`](contracts_input.md) for canonical row schema, normalization, row ids, `Problem` adapter behavior, and hard-fail codes.
- [`contracts_rewrite_export_calibration.md`](contracts_rewrite_export_calibration.md) for the no-artifact normal execution rule.

## Required Fixture Sweep

Rerun this sweep after every implementation/refinement pass:

- `0031df9c`
- `00066667`
- `000b53cf`
- `01d894fb`
- `004ef7c7`
- `01e395d0`
- `0ec17d2e`

Phase-appropriate fixture behavior: all seven fixtures normalize to `BitInvestigationProblem`, preserve private metadata, expose stable row ids, and still return `None` at the public API because solving is not implemented yet.

## Tests First

Add or extend behavior suites such as:

- `test_input_normalization.py`
- `test_errors.py`

Behavioral tests:

- Load `problems.jsonl` and select each required fixture by id.
- Normalize artifact field `target` to `target_input`.
- Assign support row ids `Row_1..Row_N` and query row id `Query_Row`.
- Store evaluation-only fields inside private `BitInvestigationMetadata`.
- Reject missing `chosen_formula`, invalid binary strings, invalid `formula_replay_error`, `validated_correct != True`, and `correct == False` when present.
- Adapt the existing `reasoners.store_types.Problem` object by using `problem.id` to select the matching investigation row.
- Allow internal tests to pass a normalized `BitInvestigationProblem` directly.
- Public API still returns `None` for every fixture because formula solving is not implemented yet.
- Public API still writes no artifacts.

Expected first failure:

- Normalization types and JSONL loader do not exist.

## Implementation

Create/update:

- `input.py`
- `errors.py`
- `solver.py`

Implementation behavior:

- Define frozen `BitInvestigationExample`, `BitInvestigationProblem`, and `BitInvestigationMetadata`.
- Implement canonical JSONL loader and deterministic selection by id and optional limit.
- Implement adapter normalization for `reasoners.store_types.Problem` and direct `BitInvestigationProblem` inputs.
- Represent hard failures as typed `BitReasonerFailure` in memory.
- Public API catches hard failures and returns `None`.

## Checklist

- [ ] Tests fail first for missing loader/normalizer.
- [ ] BDD/TDD refinement loop reruns the required seven-fixture sweep after each implementation/refinement pass.
- [ ] All seven fixtures normalize successfully.
- [ ] `target` is never exposed as the normalized field name outside loader mapping.
- [ ] Row ids are stable and start at `Row_1`.
- [ ] Query row has no public `OUT`.
- [ ] Private metadata captures hidden/evaluation fields but is not public proof data.
- [ ] Malformed rows hard-fail with typed codes.
- [ ] API accepts `reasoners.store_types.Problem` and direct `BitInvestigationProblem`.
- [ ] Public API still writes no artifacts.
- [ ] Full package pytest passes.
- [ ] Ruff format/check pass.
