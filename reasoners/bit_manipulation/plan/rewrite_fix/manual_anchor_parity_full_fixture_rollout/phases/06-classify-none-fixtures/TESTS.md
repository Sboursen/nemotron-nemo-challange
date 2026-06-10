# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests -q
```

Expected RED: classification gate observes the current 23 `None` outputs.

Expected GREEN: every `None` fixture is deterministically classified and recorded.
