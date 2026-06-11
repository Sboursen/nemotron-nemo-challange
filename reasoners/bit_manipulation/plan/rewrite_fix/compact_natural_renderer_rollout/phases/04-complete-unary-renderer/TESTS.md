# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_pattern_evidence.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q
```

Expected RED: a complete unary case outside `f5d096da` fails because old report rendering or missing public packets are still used.

Expected GREEN: the complete unary case renders compact natural evidence and validates.
