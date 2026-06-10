# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests -q
```

Expected RED: replay tests fail because composite calculations still use `Col_N` operands.

Expected GREEN: calculations include substituted binary source values and replay invariants still pass.
