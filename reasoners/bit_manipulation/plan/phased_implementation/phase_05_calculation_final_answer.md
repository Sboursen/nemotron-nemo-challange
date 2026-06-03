# Phase 5: Calculation, Materialization, Root Validation, And Minimal Solving

Goal: mechanically compute every materialized column over support rows and query row, validate root support matches, lock the final answer, and return a minimal boxed output for every real fixture.

This is the first phase where all documented fixtures must solve through the public API with exact answers.

This phase must not depend on pattern evidence, local structural evidence, DTO disclosure, rewrite input, optional LLM rewrite, or debug/export artifacts.

## Local Contracts

This phase depends only on:

- [`contracts_trace_calculation.md`](contracts_trace_calculation.md) for calculation matrices, root validation, and final answer locking.
- [`contracts_dto_disclosure.md`](contracts_dto_disclosure.md) for fields that must not leak in public API output.
- [`contracts_rewrite_export_calibration.md`](contracts_rewrite_export_calibration.md) for boxed text compatibility and no-artifact normal execution.

## Required Fixture Sweep

Rerun this sweep after every implementation/refinement pass:

- `0031df9c`
- `00066667`
- `000b53cf`
- `01d894fb`
- `004ef7c7`
- `01e395d0`
- `0ec17d2e`

Phase-appropriate fixture behavior: every fixture solves through `reasoning_bit_manipulation(problem)` with exactly one `\boxed{answer}` matching the exact fixture table in `README.md`.

## Tests First

Add or extend behavior suites such as:

- `test_calculation.py`
- `test_final_answer.py`
- `test_public_api.py`

Behavioral tests:

- Every materialized column computes an 8-bit value for every support row and the query row.
- Every computed row value includes deterministic bit order `b7..b0` calculation details.
- Query row is computed but never compared to `OUT`.
- Root column matches every support-row `OUT` for all seven fixtures.
- Final answer equals root computed query value for all seven fixtures and matches the exact answer table in `README.md`.
- Public API returns non-empty text containing exactly one `\boxed{answer}` for all seven fixtures, with answers `00110100`, `10010111`, `01000011`, `11000000`, `11111111`, `01011101`, and `00111111` for the required fixture ids in README order.
- Public API output has no strict separate `Answer:` line.
- Public API does not expose `chosen_formula`, `gold_answer`, `prediction`, `validated_correct`, `formula_replay_error`, query-row `OUT`, private formula node ids, or artifact metadata.
- Normal execution writes no artifacts.

Expected first failure:

- Calculation and final-answer path do not exist.

## Implementation

Create/update:

- `calculation.py`
- `validation.py`
- `solver.py`

Implementation behavior:

- Evaluate public column-plan expressions from visible source values, not by reusing nested private formulas.
- Store full computation matrices in memory for support rows and query row.
- Validate root column against support-row `OUT` strictly.
- Lock `final_answer` as raw 8-bit binary and `boxed_final_answer = f"\\boxed{{{final_answer}}}"`.
- Return deterministic minimal text with exactly one boxed answer until the rewrite boundary replaces it with deterministic fallback CoT/render behavior.

## Checklist

- [ ] Tests fail first for missing calculation/final-answer behavior.
- [ ] BDD/TDD refinement loop reruns the required seven-fixture sweep after each implementation/refinement pass.
- [ ] All materialized columns compute values on all rows.
- [ ] Query row is never compared to `OUT`.
- [ ] Root support validation passes for all seven fixtures.
- [ ] Exact boxed API answer passes for all seven fixtures.
- [ ] Public API output contains exactly one boxed answer and no strict `Answer:` line.
- [ ] Public API output contains no private/evaluation/artifact fields.
- [ ] Public API writes no artifacts.
- [ ] Full package pytest passes.
- [ ] Ruff format/check pass.
