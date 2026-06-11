# Execution

## 2026-06-11 Start

- Status: completed.
- Assigned subagent slice: implementer, add manual-anchor-equivalent expanded found-formula rendering with tests.
- Scope guard: compact natural `## Found formula` rendering and validation/tests only; do not change solver formula selection or expose private formula DAG ids/canonical structural keys.
- RED target: formula parity tests fail on current column-only found formulas.

## 2026-06-11 Completion

- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_01e395d0_found_formula_expands_public_column_expressions -q` failed because `## Found formula` lacked public per-column lines and an expanded full formula.
- GREEN evidence: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` passed with `110 passed, 14 xfailed`; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q` passed with `15 passed`; `uv run --frozen pytest reasoners/bit_manipulation/tests -q` passed with `420 passed, 14 xfailed`; `uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py` passed.
- Implementation notes: `## Found formula` now lists public column-plan formulas and a recursively expanded root formula using only public `Col_N` expressions.
- Remaining expected gaps: formula replay rows still use `Col_N` operands in calculations; caveat wording and final all-anchor semantic parity remain future-phase work.
- Result: complete; Phase 03 may start.
