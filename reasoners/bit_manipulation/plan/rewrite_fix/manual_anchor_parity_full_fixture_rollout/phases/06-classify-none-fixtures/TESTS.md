# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests -q
```

Expected RED: classification gate observes the current 23 invalid rejected rows.

Expected GREEN: every invalid excluded row is deterministically classified and recorded with the input-acceptance exclusion reason.
