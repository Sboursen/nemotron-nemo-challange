# Tests - Phase 19 Reasoning Pipeline Integration

## Focused Tests

Add focused tests named with `phase_19`, likely in `reasoners/bit_manipulation/tests/test_reasoning_integration.py` or a small dedicated reasoning-pipeline test module.

Suggested command:

```bash
uv run --frozen pytest -q -k phase_19
```

Required assertions:

- A selected-category run such as `--category bit_manipulation` writes bit reasoning from `GENERATORS["bit_manipulation"]` and overwrites old stale selected-category file content.
- A selected-category run leaves non-selected category reasoning files untouched.
- A selected-category run leaves non-selected `problems.jsonl` entries/statuses untouched.
- If the selected generator returns `None`, an existing stale selected-category reasoning file is removed or otherwise cannot be consumed by `corpus.py`.
- If the selected generator returns the wrong boxed answer, an existing stale selected-category reasoning file is removed or otherwise cannot be consumed by `corpus.py`.

Focused tests should monkeypatch paths and generators; do not run the full repository generation.

## Existing Integration Guard

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py::test_reasoning_py_uses_public_bit_manipulation_import_path -q
```

Expected: pass.

## Real Smoke Check

If feasible, run a small real check for a known bit problem such as `00066667` through the new `reasoning.py` selected-category path or a helper that it uses.

Expected:

- Refreshed/resolved text is not the old legacy verbose `reasoning/00066667.txt` text.
- Refreshed/resolved text contains symbolic-template public CoT shape, e.g. `## Visible trace`, `## Formula Search`, or another stable symbolic heading.
- Boxed answer matches `train.csv` / problem answer.

Do not run full `uv run reasoning.py` unless explicitly necessary; it can rewrite many files.

## Broader Verification

Run as feasible:

```bash
uv run --frozen pytest -q -k phase_19
uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py::test_reasoning_py_uses_public_bit_manipulation_import_path -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_generated_cot_strictly_matches_symbolic_manual_anchor_structure -q
uv run --frozen ruff check reasoning.py reasoners/bit_manipulation/tests/test_reasoning_integration.py
rtk git diff --check
```

Full `reasoners/bit_manipulation/tests -q` is optional unless the implementation touches bit renderer internals.
