# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_rewrite_input.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_public_api.py -q
```

Expected RED: at least one converted test fails against old report-style output.

Expected GREEN: compact section/forbidden-term validation passes without requiring raw ids.
