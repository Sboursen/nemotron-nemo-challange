# Phase 11: Opt-In Debug And Per-Step Artifact Export

Goal: add explicit debug/batch export tooling after public DTO/disclosure behavior is stable, without changing normal API behavior.

This phase must not depend on CoT prompt design or optional LLM rewrite.

## Local Contracts

This phase depends only on:

- [`contracts_dto_disclosure.md`](contracts_dto_disclosure.md) for public/private artifact content constraints.
- [`contracts_rewrite_export_calibration.md`](contracts_rewrite_export_calibration.md) for opt-in debug/export layout, skipped records, batch summaries, and normal no-artifact behavior.

## Required Fixture Sweep

Rerun this sweep after every implementation/refinement pass:

- `0031df9c`
- `00066667`
- `000b53cf`
- `01d894fb`
- `004ef7c7`
- `01e395d0`
- `0ec17d2e`

Phase-appropriate fixture behavior: normal API still writes no artifacts, while explicit debug/export mode writes separated public/private artifacts for all seven solved fixtures.

## Tests First

Add or extend behavior suites such as:

- `test_debug_export.py`
- `test_batch_export.py`

Behavioral tests:

- Normal API still writes no artifacts.
- Explicit debug/export mode writes by default under `references/tonghuikang/reasoners/bit_manipulation/.tmp/<timestamp>/`.
- Public export writes authoritative `bit_proof_dto.json` for solved problems.
- Public per-step exports are derived from the authoritative public DTO and include `step_dto.json`, `visible_trace_before.json`, `materializations.json`, `pattern_evidence.json`, `calculations.json`, `validation.json`, `visible_trace_delta.json`, and Step 2+ `frontier_composition_evidence.json` where applicable.
- Private export writes failure/debug records only in `private/` paths.
- Private artifacts never feed `rewrite_input.py`, fallback render, public DTO construction, or final API output.
- Skipped problems in explicit debug/batch mode get skip records but no public DTO or rewrite input.
- Batch summaries aggregate failure/stage/code counts.
- All seven solved fixtures export valid public/private-separated artifacts when export mode is enabled.

Expected first failure:

- Debug/export modules and writers do not exist.

## Implementation

Create/update:

- `debug_export.py`
- `batch.py` if batch execution is needed now.
- `dto.py` serializers if export needs additional stable dict helpers.

Implementation behavior:

- Make debug/export opt-in through explicit function/config, never by normal API default.
- Keep public and private paths separate.
- Derive per-step public files from `BitProofDTO`; do not create a second source of truth.
- Sanitize path components.

## Checklist

- [ ] Tests fail first for missing debug/export behavior.
- [ ] BDD/TDD refinement loop reruns the required seven-fixture sweep after each implementation/refinement pass.
- [ ] Normal API no-artifact regression still passes.
- [ ] Explicit export writes expected public per-step layout.
- [ ] Explicit export writes private debug data only in private paths.
- [ ] Skipped debug/batch records do not create public proof artifacts.
- [ ] Private artifacts never feed rewrite/fallback/public output.
- [ ] All seven fixtures export valid separated artifacts.
- [ ] Full package pytest passes.
- [ ] Ruff format/check pass.
