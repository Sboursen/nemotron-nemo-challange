# Tests

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_public_api.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_debug_export.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q
```

Expected RED: at least one targeted fixture still uses old report output or public/final CoT dispatch still accepts old report behavior.

Expected GREEN: targeted public outputs are compact natural CoT only.

`test_debug_export.py` is included only to verify no public/final CoT path uses old output, not to preserve old renderer behavior.
