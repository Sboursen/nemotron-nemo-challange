# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests -q
```

Expected RED: gate fails until no validated-correct accepted fixture returns `None` and all invariants are zero.

Expected GREEN: all validated-correct accepted fixtures rendered, 23 invalid rows excluded and reported separately, `0` boxed mismatches, `0` multibox, `0` validation errors, `0` old report/debug outputs.
