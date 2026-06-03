# Phase 6: Public DTO Schema And Disclosure Validator

Goal: build the public `BitProofDTO` around already-correct materialization behavior and enforce public/private disclosure rules.

This phase must not depend on rich pattern evidence, rewrite input, LLM rewrite, or debug/export artifacts.

## Local Contracts

This phase depends only on:

- [`contracts_trace_calculation.md`](contracts_trace_calculation.md) for public column, step, materialization, calculation, and final answer path records.
- [`contracts_dto_disclosure.md`](contracts_dto_disclosure.md) for `BitProofDTO`, serialization, allowed id families, forbidden fields, and disclosure validation.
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

Phase-appropriate fixture behavior: every fixture produces a stable, disclosure-valid public `BitProofDTO` and still solves exactly through the public API.

## Tests First

Add or extend behavior suites such as:

- `test_dto.py`
- `test_disclosure_contract.py`

Behavioral tests:

- Public DTO serializes stably to plain dict/list payloads.
- Every major public DTO object has `dto_kind="public"`.
- Disclosure validator rejects any nested `dto_kind="private"` in public payloads.
- Public rows use `Row_1..Row_N` and `Query_Row`.
- Query row has `output_value=None`.
- Public DTO has no hidden/gold answer, prediction, formula replay metadata, private formula node ids, canonical structural keys, query-row `OUT`, raw artifact metadata, or old prose/search/deduction fields.
- Column plan and visible-trace deltas are replayable to reconstruct public visible state.
- Final answer path references a public materialized root column.
- All seven fixtures produce disclosure-valid DTOs and still solve exactly through the API.

Expected first failure:

- DTO and disclosure modules do not exist.

## Implementation

Create/update:

- `dto.py`
- `disclosure.py`
- `trace.py`
- `solver.py`

Implementation behavior:

- Define frozen DTO dataclasses and explicit serializers.
- Add disclosure validation after proof construction and before public rendering.
- Hard-fail to API `None` if disclosure validation fails.
- Keep private failure details in memory only unless debug/export mode exists and is explicitly enabled later.

## Checklist

- [ ] Tests fail first for missing DTO/disclosure behavior.
- [ ] BDD/TDD refinement loop reruns the required seven-fixture sweep after each implementation/refinement pass.
- [ ] All seven fixtures produce stable public DTO serialization.
- [ ] Disclosure validator accepts valid DTOs and rejects private leakage fixtures.
- [ ] Final answer path is public-root-column based.
- [ ] Exact boxed API answers still pass for all seven fixtures.
- [ ] Public API writes no artifacts.
- [ ] Full package pytest passes.
- [ ] Ruff format/check pass.
