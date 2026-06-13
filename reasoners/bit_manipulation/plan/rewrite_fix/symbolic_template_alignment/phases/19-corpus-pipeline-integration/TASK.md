# Task - Phase 19 Reasoning Pipeline Integration

Work in repo root:

```text
/home/enai/Projects/kaggle/nemotron-mrc/references/tonghuikang
```

## Required Reads

- `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/PLAN.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/EXECUTION.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/19-corpus-pipeline-integration/PLAN.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/19-corpus-pipeline-integration/TESTS.md`
- `reasoning.py`
- `corpus.py`
- `reasoners/bit_manipulation/solver.py`
- `reasoners/bit_manipulation/tests/test_reasoning_integration.py`

## Problem

The new symbolic bit-manipulation reasoner must be integrated at `reasoning.py`, not `corpus.py`. `corpus.py` should continue to consume `reasoning/<problem_id>.txt`. Current `reasoning/00066667.txt` is stale legacy verbose output, so the pipeline needs a safe way to refresh bit-manipulation reasoning files via the new public generator.

## Implementation Target

Add a category-scoped generation path to `reasoning.py`, e.g.:

```bash
uv run --frozen python reasoning.py --category bit_manipulation
```

Expected behavior:

1. No category filter:
   - Preserve existing full-run behavior as much as possible.
   - Full run may continue deleting/recreating `reasoning/`.

2. With `--category bit_manipulation`:
   - Process only `problems.jsonl` entries whose `category == "bit_manipulation"`.
   - Call the registered public generator (`GENERATORS["bit_manipulation"]`), which should be `reasoners.bit_manipulation.solver.reasoning_bit_manipulation`.
   - Write `reasoning/<id>.txt` only for generated reasoning whose boxed answer matches the official answer using `extract_answer` / `compare_answer`.
   - If an existing selected-category file exists but the new generator returns `None` or wrong answer, remove that stale selected-category reasoning file so `corpus.py` cannot consume it.
   - Do not delete or rewrite unrelated non-bit reasoning files.
   - Leave unrelated non-bit `problems.jsonl` entries untouched.

3. Keep `corpus.py` unchanged.

4. Do not implement token trimming/table caps. The user explicitly shelved token trimming.

## TDD Requirements

- Add focused failing Phase 19 tests before implementation.
- Tests should exercise `reasoning.py` with monkeypatched paths/generators and not run full 9500-problem generation.
- RED should demonstrate `--category` or equivalent selected-category behavior does not exist yet.
- GREEN should demonstrate selected bit files are written from the generator, stale selected files are removed on failure, and non-selected files/statuses are preserved.

## Final Response Required

Return concise output with:

- Summary
- Files changed
- Tests added/changed
- RED command and failure summary
- GREEN/verification commands and results
- Real smoke-check result for `00066667` if feasible
- Ruff result
- Scratch files created, exact paths or `none`
- Issues/risks
