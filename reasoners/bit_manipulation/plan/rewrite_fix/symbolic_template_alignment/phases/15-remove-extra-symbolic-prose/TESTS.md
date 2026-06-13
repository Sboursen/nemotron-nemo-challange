# Tests

## RED

Run a focused Phase 15 test that fails before cleanup because generated output contains extra prose compared with manual symbolic anchors:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q -k phase_15
```

The expected initial failure should identify extra non-symbolic lines such as `Trace:`, `Status:`, `Legend:`, `Support:`, `Rule:`, `Root check:`, or `Column check:`.

## GREEN

After implementation, run:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q -k phase_15
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_generated_cot_strictly_matches_symbolic_manual_anchor_structure -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests -q
uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py
```

If the full bit-manipulation suite exceeds command timeout, report the timeout and the last visible progress, then recommend a longer/background run.
