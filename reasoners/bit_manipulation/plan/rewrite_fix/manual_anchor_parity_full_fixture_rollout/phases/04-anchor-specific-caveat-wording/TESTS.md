# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests -q
```

Expected RED: caveat tests fail because rendered wording collapses anchor-specific cases into generic partial/limited wording.

Expected GREEN: all anchor caveat semantics pass without overclaiming or old report/debug leakage.
