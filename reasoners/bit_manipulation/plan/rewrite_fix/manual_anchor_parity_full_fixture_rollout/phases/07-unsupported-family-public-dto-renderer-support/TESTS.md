# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests -q
```

Expected RED: each unsupported-family representative starts as `None` or invalid.

Expected GREEN: every previously `None` fixture renders validated compact natural CoT with exactly one correct boxed answer.
