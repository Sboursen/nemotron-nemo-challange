# Execution

Date: 2026-06-09

Subagent: implementation subagent in current session.

Changed files:

- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/phases/07-ternary-composition-rendering/EXECUTION.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/EXECUTION.md`

Result:

- Added compact natural renderer regressions for `0311b798` (`MAJ`) and `034fb629` (`CHOICE`).
- Packaged renderer-ready ternary public evidence tables for `MAJ` and `CHOICE` from materialized public source values and support-row OUT check data.
- Rendered ternary composition evidence with compact `Rule:` lines, table-first evidence, support ratios, mismatches, source operands, `majority OUT bits`, `selected operand bits`, `OUT bits`, and status before materializing `Col_4`.
- Preserved `CHOICE` semantic source order as selector, true source, false source.
- Kept root validation root-only and preserved support-row `OUT` as check data only.
- Frozen manual CoT anchors remained untouched.

Verification:

- RED observed: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_0311b798_compact_natural_maj_composition_rendering -q` failed because the MAJ rule/table was absent.
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_0311b798_compact_natural_maj_composition_rendering -q`
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_034fb629_compact_natural_choice_composition_rendering -q`
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` (48 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_validation_composition.py -q` (33 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_pattern_evidence.py -q` (49 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_rewrite_input.py -q` (21 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_debug_export.py -q` (22 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q` (15 passed)
- PASS: `uv run --frozen ruff format reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py`
- PASS: `uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py`
- PASS after formatting: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` (48 passed)

Reviewer notes:

- Existing unrelated worktree changes were present outside this phase's touched files and were left unchanged.
- Phase 08 may start after review; ternary `MAJ`/`CHOICE` compact composition rendering is implemented for complete support-table evidence.
