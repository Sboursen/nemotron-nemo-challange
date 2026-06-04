# Phase 1: API Smoke And Fixture Harness

Goal: create the package, public API boundary, error shell, and real-fixture test harness without pretending to solve problems yet.

This phase must not depend on input loaders, formula parsing, DTO schemas, rewrite input, evidence, or artifact export from later phases.

## Local Contracts

This phase depends only on:

- [`contracts_input.md`](contracts_input.md) for public API failure behavior and fixture loading expectations.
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

Phase-appropriate fixture behavior: every fixture can be located by the test helper, the public API does not raise, and the public API returns `None` until solving exists.

## Tests First

Add or extend behavior suites such as:

- `reasoners/bit_manipulation/tests/test_public_api.py`
- `reasoners/bit_manipulation/tests/fixtures.py`

Behavioral tests:

- Import `reasoners.bit_manipulation.reasoning_bit_manipulation` from `__init__.py`.
- Call `reasoning_bit_manipulation(problem)` with a minimal malformed object and assert `None`.
- Call `reasoning_bit_manipulation(problem)` with each required real fixture wrapped as the existing `reasoners.store_types.Problem` object if easily available; assert it does not raise and returns `None` until solving exists.
- Verify the real fixture helper locates all seven required ids in `problems.jsonl`.
- Verify normal API calls create no files under `references/tonghuikang/reasoners/bit_manipulation/.tmp/`.

Expected first failure:

- Package import fails because implementation files do not exist.

## Implementation

Create minimal files:

- `reasoners/bit_manipulation/__init__.py`
- `reasoners/bit_manipulation/solver.py`
- `reasoners/bit_manipulation/errors.py`
- `reasoners/bit_manipulation/tests/__init__.py`
- `reasoners/bit_manipulation/tests/fixtures.py`

Implementation behavior:

- Export `reasoning_bit_manipulation` from `__init__.py`.
- Implement `reasoning_bit_manipulation(problem) -> str | None` as a safe public boundary that catches typed reasoner failures and returns `None`.
- Define `BitReasonerFailure` and a small enum/string set of hard-fail codes in `errors.py`.
- Do not write artifacts.
- Do not attempt formula parsing or solving.

## Checklist

- [ ] Tests import the package API and initially fail before files exist.
- [ ] BDD/TDD refinement loop reruns the required seven-fixture sweep after each implementation/refinement pass.
- [ ] API returns `None` for malformed input.
- [ ] API does not raise on all seven real fixtures.
- [ ] Fixture helper locates all seven required ids from canonical JSONL.
- [ ] Normal API calls write no artifacts.
- [ ] Full package pytest passes.
- [ ] Ruff format/check pass.
