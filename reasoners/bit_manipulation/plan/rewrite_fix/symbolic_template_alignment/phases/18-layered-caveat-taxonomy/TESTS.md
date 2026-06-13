# Tests - Phase 18 Layered Caveat Taxonomy

Run from nested repo root:

```text
/home/enai/Projects/kaggle/nemotron-mrc/references/tonghuikang
```

## Focused RED/GREEN

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q -k phase_18
```

Expected RED before implementation: generated/manual symbolic output still uses legacy caveat flags such as `weak_support`, `row_mismatch`, `composition_dependent`, `not_standalone_output_proof`, and `root_validation_resolves_operand_caveats`.

Expected GREEN after implementation: focused taxonomy tests pass.

## Strict Anchor Comparator

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_generated_cot_strictly_matches_symbolic_manual_anchor_structure -q
```

Expected: `11 passed`.

## Fallback Renderer Suite

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
```

Expected: pass.

## Full Bit-Manipulation Suite

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests -q
```

Use extended timeout if necessary. If it times out, report timeout duration and last visible progress.

## Ruff

```bash
uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py reasoners/bit_manipulation/tests/test_debug_export.py
```

Expected: pass.

## Whitespace/Diff Check

```bash
rtk git diff --check
```

Expected: clean.

## Optional Export Check

If time permits, regenerate the accepted public CoT export or run the existing public-output gate to confirm no old report/debug/private terms and no invalid inclusions remain.
