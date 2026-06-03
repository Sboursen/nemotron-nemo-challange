# Phase 10: Normal `reasoning.py` Compatibility And No-Artifact Regression

Goal: verify the new reasoner works through the existing caller contract and preserves clean normal execution semantics.

This phase must not depend on optional debug/export tooling or CoT prompt design.

## Local Contracts

This phase depends only on:

- [`contracts_input.md`](contracts_input.md) for `Problem` adapter behavior and hard-fail compatibility.
- [`contracts_dto_disclosure.md`](contracts_dto_disclosure.md) for successful-output public/private constraints.
- [`contracts_rewrite_export_calibration.md`](contracts_rewrite_export_calibration.md) for public API text behavior and no-artifact normal execution.

## Required Fixture Sweep

Rerun this sweep after every implementation/refinement pass:

- `0031df9c`
- `00066667`
- `000b53cf`
- `01d894fb`
- `004ef7c7`
- `01e395d0`
- `0ec17d2e`

Phase-appropriate fixture behavior: every fixture works with the repo-level `Problem` object type described in the local input contract, successful outputs contain exactly one boxed answer, and normal calls write no artifacts.

## Tests First

Add or extend behavior suites such as:

- `test_reasoning_integration.py`
- `test_public_api.py`

Behavioral tests:

- Existing `references/tonghuikang/reasoning.py` import path can import `reasoning_bit_manipulation`.
- `reasoning_bit_manipulation(problem)` accepts repo-level `Problem` objects with `id: str` and ignores prompt/answer fields for bit investigation lookup.
- `None` responses remain compatible with `rule_unknown` handling.
- Successful responses contain exactly one boxed answer and no hidden/private fields.
- Normal calls on all seven fixtures do not write `.tmp/bit-manipulation-reasoner/` artifacts, skip records, DTO JSON, private failure JSON, rewrite inputs, or rendered CoT/debug files.

Expected first failure:

- Any mismatch between direct tests and caller object shape appears here.

## Implementation

Create/update:

- `solver.py`
- `input.py`
- compatibility tests only unless bugs are found.

Implementation behavior:

- Keep adapter normalization strict but compatible.
- Do not add side-effect writes to normal API path.
- Preserve public `str | None` return type.

## Checklist

- [ ] Tests fail first if caller compatibility is incomplete.
- [ ] BDD/TDD refinement loop reruns the required seven-fixture sweep after each implementation/refinement pass.
- [ ] Existing caller object type works for all seven fixtures.
- [ ] `None -> rule_unknown` compatibility is preserved.
- [ ] Successful text has exactly one boxed answer.
- [ ] Normal calls write no artifacts.
- [ ] Full package pytest passes.
- [ ] Ruff format/check pass.
