# Execution

## 2026-06-09

Subagent: implementation subagent in current session.

Status: complete.

Changed files:

- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/phases/04-complete-unary-renderer/EXECUTION.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/EXECUTION.md`

TDD notes:

- RED: added `test_0031df9c_compact_natural_complete_rotl6_rendering`, a non-`f5d096da` complete unary root fixture. It failed because `ROTL_6(IN)` still used the generic fallback and omitted the compact complete-support movement table.
- GREEN: generalized the single-step unary-root compact renderer to select complete `public_evidence_tables` for `IN`-sourced unary roots, render movement/fixed-fill/inversion table families from public DTO rows, preserve support rows/root rows/final boxed answer, and keep `OUT` as check data only.
- REFACTOR: removed the `ROTL_5(IN)`-only renderer gate; `f5d096da` now passes through the same table-driven complete-unary path.

Verification:

- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_0031df9c_compact_natural_complete_rotl6_rendering -q`
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_f5d096da_compact_natural_fallback_rendering -q`
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` (43 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_pattern_evidence.py -q` (49 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q` (15 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_rewrite_input.py -q` (21 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_validation_composition.py -q` (33 passed)
- PASS: `uv run --frozen ruff format reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py`
- PASS: `uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py`

Renderer capability:

- Complete single-step unary roots with public `unary_movement` tables render compact natural movement evidence before introducing `Col_N`; verified for `ROTL_5(IN)` and `ROTL_6(IN)`.
- Complete `SHL`/`SHR` roots are eligible only when both movement and fixed-fill public tables are complete.
- `NOT(IN)`/fused inversion roots are eligible only when the public inversion table covers the full root domain; weak/partial/fill-only cases remain deferred to phase 05.

Manual CoT freeze:

- Read-only anchors under `reasoners/bit_manipulation/plan/manual_cot/` were not modified.

Notes:

- Existing unrelated worktree changes were present outside this phase's touched files and were left unchanged.
- Phase 05 may start after review; weak/partial unary evidence remains intentionally unsupported by this compact complete-root path.
