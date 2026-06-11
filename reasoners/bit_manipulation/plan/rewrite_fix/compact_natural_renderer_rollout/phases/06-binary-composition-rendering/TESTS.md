# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_validation_composition.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_debug_export.py -q
```

Expected RED: `01e395d0` or `780bf5c8` composition output is old report-shaped or missing domain tables.

Expected GREEN: binary composition domain tables render compactly and validate.

`test_debug_export.py` is included only to verify no public/final CoT path uses old output, not to preserve old renderer behavior.
