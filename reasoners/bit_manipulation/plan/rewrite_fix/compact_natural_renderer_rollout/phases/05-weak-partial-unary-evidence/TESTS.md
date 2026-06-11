# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_pattern_evidence.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_validation_composition.py -q
```

Expected RED: `780bf5c8` lacks renderer-ready weak/partial unary evidence or overstates Step_1 support.

Expected GREEN: weak/partial unary evidence renders with preserved mismatches and caveats.
