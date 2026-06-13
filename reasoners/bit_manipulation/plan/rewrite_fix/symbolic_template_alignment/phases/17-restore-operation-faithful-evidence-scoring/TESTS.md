# Tests - Phase 17 Restore Operation-Faithful Evidence Scoring

## Focused RED/GREEN

Run:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q -k phase_17
```

Focused tests should cover:

- Broad strong operation-faithful evidence is preferred over a narrower perfect
  slice.
- `ffce9e31` `SHL_6(IN)` uses/restores broad `bit_1..bit_0 -> bit_7..bit_6`
  when bit-cell support is strong.
- `ffce9e31` `ROTL_2(IN)` and `567e3da4` `ROTL_4(IN)` do not narrow solely for
  perfect support when broad evidence is strong.
- Row `status` values classify per-row bit-cell support as `match`, `strong`,
  `partial`, or `weak` where applicable.
- Aggregate support caveats classify evidence support as no support caveat,
  `row_mismatch`, `partial_support,row_mismatch`, or
  `weak_support,row_mismatch`.
- Genuinely weak blocks are not upgraded unless the replacement is
  operation-faithful.

## Strict Anchor Comparator

Run:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_generated_cot_strictly_matches_symbolic_manual_anchor_structure -q
```

Expected: `11 passed`.

This comparator must still reject extra non-anchor prose via normalized full
content comparison.

## Full Fallback Renderer Suite

Run:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
```

Expected: all pass.

## Full Bit-Manipulation Suite

Run with extended timeout if needed:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests -q
```

Expected: all pass. If it times out, report timeout duration and last progress
with no failures before timeout.

## Ruff

Run:

```bash
uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py reasoners/bit_manipulation/tests/test_debug_export.py
```

If `test_debug_export.py` is untouched and not affected, it is still safe to
include in ruff.

## Hygiene

Run before final handoff if feasible:

```bash
rtk git diff --check
```

Expected: no whitespace errors.
