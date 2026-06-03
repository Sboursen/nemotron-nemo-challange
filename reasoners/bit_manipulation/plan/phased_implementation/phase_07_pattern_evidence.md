# Phase 7: Step Pattern Evidence And OperationHypothesis Descriptors

Goal: generate structured public evidence for each on-formula materialized candidate and build native `OperationHypothesis` descriptors without changing materialization decisions.

This phase must not depend on local structural validation, rewrite input, debug export, or CoT prose generation.

`OperationHypothesis` is a fresh native structured descriptor. It is not the old procedural claim/hypothesis object and must not include old prose fields such as `transformation_note`, `search_hint`, or `claim_summary`.

## Local Contracts

This phase depends only on:

- [`contracts_trace_calculation.md`](contracts_trace_calculation.md) for materialized-column and computation records.
- [`contracts_dto_disclosure.md`](contracts_dto_disclosure.md) for public id families and forbidden legacy ids/fields.
- [`contracts_evidence.md`](contracts_evidence.md) for pattern evidence, support levels, thresholds, caps, and `OperationHypothesis` schemas.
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

Phase-appropriate fixture behavior: every materialized column across all seven fixtures has formula-guided public pattern evidence, support-level and missing-family metadata, or fallback evidence per the local evidence contract, and every fixture still solves exactly.

## Tests First

Add or extend behavior suites such as:

- `test_pattern_evidence.py`
- `test_operation_hypothesis.py`

Behavioral tests:

- Step 1 unary evidence targets computed candidate/result values, not support-row `OUT`.
- Step 1 emits expected `same_slice_equality`, `inverted_slice_equality`, `shifted_slice_equality`, `inverted_shifted_slice_equality`, and shift fill-edge `constant_region` where applicable.
- Rotate evidence uses wraparound shifted evidence, not fill-edge constants.
- Coincidental rotate constants become `partial` or `diagnostic` with `coincidental_constant_possible` when applicable.
- Step 2+ evidence targets composition candidate/result values and visible sources.
- `XOR`, `AND`, `OR`, `CHOICE`, and `MAJ` primary evidence families are emitted according to [`contracts_evidence.md`](contracts_evidence.md).
- Fallback evidence is capped and lower preference.
- Pattern support levels are assigned according to the fixed contract in `README.md`: `direct`, `partial`, `diagnostic`, or `fallback`.
- Default support thresholds are `MIN_APPLICABLE_BITS=12`, `MIN_APPLICABLE_ROWS=3`, and `MIN_EXACT_ROWS=1`.
- `XOR`, `AND`, and `OR` can be `direct` only when both branches have meaningful direct evidence.
- Rotate evidence with constant-looking coincidental slices is no stronger than `partial` or `diagnostic` and carries `coincidental_constant_possible` where applicable.
- Mismatch-heavy evidence is capped at `diagnostic`; `fallback` is capped and lower preference.
- Native `OperationHypothesis` records carry exact operator, expression, public sources, result column, source visibility, pattern evidence refs, computation refs, and validation placeholders without prose/search fields.
- Pattern evidence ids use only `PE_N` and `PB_N`; public records must not introduce legacy procedural id families such as `P*`, `C*`, `H*`, `S*`, `CP*`, `CR*`, `D*`, or `G*`.
- All seven fixtures still solve exactly and produce structured evidence coverage for every materialized column.

Expected first failure:

- Pattern evidence and `OperationHypothesis` descriptors do not exist.

## Implementation

Create/update:

- `patterns.py`
- `dto.py`
- `solver.py`

Implementation behavior:

- Generate evidence only for formula-guided planned columns.
- Do not search arbitrary source combinations or produce off-formula candidates.
- Assign deterministic `PE_N` and `PB_N` ids.
- Create native `OperationHypothesis` descriptors for planned formula materializations.
- Keep evidence compact, but leave full calculation matrices intact in the public DTO.

## Checklist

- [ ] Tests fail first for missing pattern evidence and `OperationHypothesis` descriptors.
- [ ] BDD/TDD refinement loop reruns the required seven-fixture sweep after each implementation/refinement pass.
- [ ] Step 1 evidence families pass targeted tests.
- [ ] Step 2+ primary and fallback evidence families pass targeted tests.
- [ ] Support-level thresholds and policy semantics pass targeted tests before Phase 12 tuning.
- [ ] Evidence targets are candidate/result values, not intermediate `OUT` comparisons.
- [ ] Native `OperationHypothesis` descriptors are structured, public, and prose-free.
- [ ] Pattern evidence serialization rejects legacy procedural id families.
- [ ] Every materialized column in all seven fixtures has structured pattern evidence, support-level/missing-family metadata, or fallback evidence.
- [ ] Exact boxed API answers still pass for all seven fixtures.
- [ ] Public API writes no artifacts.
- [ ] Full package pytest passes.
- [ ] Ruff format/check pass.
