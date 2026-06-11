# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_validation_composition.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_pattern_evidence.py -q
```

Expected RED: `MAJ` or `CHOICE` lacks renderer-ready public composition evidence or uses old report output.

Expected GREEN: `MAJ` and `CHOICE` render approved public tables and validate.
