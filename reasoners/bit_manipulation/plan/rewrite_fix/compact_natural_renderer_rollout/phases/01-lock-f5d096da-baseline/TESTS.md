# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_f5d096da_compact_natural_fallback_rendering -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
```

Expected RED: strengthened assertions fail only if old report/debug behavior still appears for `f5d096da` or validation requires raw ids.

Expected GREEN: compact `f5d096da` passes without old headings or identifiers.
