# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_final_answer.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q
```

Expected RED: an untested invariant fails or old report remnants are still accepted.

Expected GREEN: compact renderer invariants pass and progress state is recorded.
