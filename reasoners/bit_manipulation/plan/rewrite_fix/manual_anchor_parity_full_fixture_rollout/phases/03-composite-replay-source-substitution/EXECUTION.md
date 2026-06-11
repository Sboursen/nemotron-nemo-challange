# Execution

## Phase Start

- Status: completed.
- Started: 2026-06-11.
- Assigned subagent slice: implementer, update formula replay rendering so composite calculation text uses substituted query-row source values.
- Scope guard: preserve every replay row, including duplicates, in original order; keep expression and value columns unchanged; use only public replay/source-value data.
- Expected RED: replay tests fail because composite calculation cells still contain `Col_N` operands.

## Phase Result

- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q -k 'formula_replay_substitutes'` failed before implementation because rendered replay calculations still contained `Col_N` operands.
- GREEN evidence: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q` passed with `15 passed`; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` passed with `112 passed, 14 xfailed`; `uv run --frozen pytest reasoners/bit_manipulation/tests -q` passed with `422 passed, 14 xfailed`; `uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_formula_replay.py reasoners/bit_manipulation/tests/test_fallback_render.py` passed.
- Reviewer notes: formula replay calculation text now substitutes public query-row source values for `IN` and `Col_N` operands from replay `source_values`; duplicate rows and row order remain covered by validation/tests.
- Result: complete.
