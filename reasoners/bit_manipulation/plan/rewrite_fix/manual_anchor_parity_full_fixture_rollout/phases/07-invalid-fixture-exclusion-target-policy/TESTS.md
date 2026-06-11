# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests -q
```

Expected RED: sweep metrics count invalid rows as missing rendered fixtures or do not report exclusion explicitly.

Expected GREEN: all validated-correct accepted fixtures are in the active target, all 23 invalid rows are excluded and reported separately, and every accepted rendered fixture has exactly one correct boxed answer.
