# Execution - Phase 19 Reasoning Pipeline Integration

## 2026-06-12 Start

- Status: completed.
- Initial draft incorrectly targeted `corpus.py`; user corrected that the integration belongs in `references/tonghuikang/reasoning.py`.
- Correct architecture: `reasoning.py` generates/refreshes `reasoning/<problem_id>.txt`; `corpus.py` consumes those files unchanged.
- Reason: current `reasoning/00066667.txt` is legacy verbose output, so the pipeline needs a safe way to refresh bit-manipulation reasoning files via the new public generator.
- User explicitly shelved token trimming; this phase must not implement table caps or token-budget rendering.
- Scope: add a category-scoped `reasoning.py` path, e.g. `--category bit_manipulation`, that refreshes selected bit files through `GENERATORS["bit_manipulation"]` without deleting unrelated non-bit reasoning files/statuses.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.

## Completion

- Wrong first attempt was reverted: `corpus.py` has no diff and remains a pure consumer of `reasoning/<problem_id>.txt`.
- Changed files: `reasoning.py`, `reasoners/bit_manipulation/tests/test_reasoning_integration.py`.
- Implementation: added `reasoning.py --category <category>` scoped refresh path.
- No category filter: preserves existing full-run behavior as much as possible, including deleting/recreating `reasoning/`.
- With `--category bit_manipulation`: processes only bit entries, calls `GENERATORS["bit_manipulation"]`, writes only correct generated outputs, removes stale selected-category files on `None` or wrong boxed answer, and preserves unrelated reasoning files/statuses.
- RED evidence: focused Phase 19 tests initially failed with `SystemExit: 2` because `--category bit_manipulation` was an unrecognized argument.
- GREEN evidence: focused Phase 19 tests passed (`2 passed, 9 deselected`).
- Existing registration guard passed: `test_reasoning_py_uses_public_bit_manipulation_import_path` (`1 passed`).
- Strict symbolic anchor comparator passed (`11 passed`).
- Full reasoning integration module passed (`11 passed in 649.12s`).
- Ruff passed for `reasoning.py` and `test_reasoning_integration.py`.
- `rtk git diff --check`: clean.
- Real smoke check for `00066667` through `reasoning.GENERATORS["bit_manipulation"]`: output non-`None`, does not contain legacy `We need to deduce`, contains `## Formula Search`, boxed answer `10010111`, official answer `10010111`, comparison passed.
- Scratch files: none.
- Next operational command when the user wants to refresh actual bit reasoning files: `uv run --frozen python reasoning.py --category bit_manipulation`.
