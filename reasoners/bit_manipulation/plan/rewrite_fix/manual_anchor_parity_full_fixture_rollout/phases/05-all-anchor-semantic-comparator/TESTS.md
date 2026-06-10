# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests -q
```

Expected RED: comparator identifies any remaining manual-anchor WARN fixture.

Expected GREEN: all 11 anchors pass semantic parity and existing invariant tests remain green.
