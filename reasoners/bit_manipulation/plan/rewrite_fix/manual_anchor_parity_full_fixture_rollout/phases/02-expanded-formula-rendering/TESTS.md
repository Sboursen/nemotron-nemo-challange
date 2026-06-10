# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests -q
```

Expected RED: formula parity tests fail on column-only found formulas.

Expected GREEN: affected anchors render expanded formulas without public-boundary violations.
