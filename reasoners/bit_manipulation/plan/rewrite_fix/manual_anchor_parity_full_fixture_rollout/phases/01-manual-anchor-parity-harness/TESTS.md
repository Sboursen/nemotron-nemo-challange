# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests -q
```

Expected RED: new all-anchor parity assertions fail for known WARN fixtures while existing final-answer and no-old-term checks continue to pass.

Expected GREEN for this phase: harness is committed with clear expected failures or marked xfail only where the next phases intentionally resolve them.
