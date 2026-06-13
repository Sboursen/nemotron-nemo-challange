# Phase 19 - Reasoning Pipeline Integration

## Status

ready-for-agent

## Goal

Integrate the new public symbolic bit-manipulation reasoner at the tonghuikang reasoning-generation layer (`references/tonghuikang/reasoning.py`) so the downstream corpus pipeline can continue consuming `reasoning/<problem_id>.txt` files without learning from stale legacy bit CoTs.

## Corrected Scope

The first draft incorrectly targeted `corpus.py`. The user corrected the scope: the integration belongs in `reasoning.py`.

Correct architecture:

```text
reasoning.py  -> generates/refreshes reasoning/<problem_id>.txt
corpus.py     -> consumes reasoning/<problem_id>.txt
```

Do not move bit reasoner calls into `corpus.py`.

## Context

- `reasoning.py` already has a public registry entry for `GENERATORS["bit_manipulation"]`.
- Current checked working data still has legacy verbose bit files, e.g. `reasoning/00066667.txt` begins with `We need to deduce...`.
- Running the generation layer should refresh bit files so `corpus.py` naturally consumes the new symbolic-template CoTs.
- Current `reasoning.py` full-run behavior deletes/recreates `reasoning/`, which is too broad when the user only wants to refresh bit-manipulation after a reasoner change.
- The user explicitly shelved token trimming. Do not implement the 7200-token budget/table-row cap in this phase.

## Target Behavior

Add a focused `reasoning.py` path for refreshing bit-manipulation reasoning outputs through the registered public generator.

Recommended implementation:

- Add a category filter CLI such as `uv run --frozen python reasoning.py --category bit_manipulation`.
- When no category filter is provided, preserve current full-run behavior.
- When a category filter is provided:
  - process only matching `problems.jsonl` entries;
  - do not delete the entire `reasoning/` directory;
  - overwrite/delete only reasoning files for processed matching entries as needed;
  - leave non-selected categories and their statuses/files untouched;
  - use `GENERATORS["bit_manipulation"]`, which must be the new public `reasoning_bit_manipulation` solver;
  - write symbolic-template output to `reasoning/<id>.txt` when answer validation succeeds;
  - avoid leaving stale bit files for selected bit entries whose generator now returns `None` or wrong answer.

## Non-Goals

- No `corpus.py` behavior change.
- No token trimming/table budgeting.
- No changes to symbolic renderer output language, anchors, caveat flags, or strict comparator behavior unless a genuine integration bug is discovered.
- No fixture-id branches in the reasoner.
- No broad rewrite of non-bit category generation behavior.
- No commit unless explicitly requested.

## Guardrails

- Use `uv`, never `pip`.
- Implementation scratch files, if any, must remain under `reasoners/bit_manipulation/.tmp/`.
- Preserve corpus segment/mask/completion behavior by keeping `corpus.py` as a file consumer.
- Avoid importing optional/debug bit-manipulation tooling on the normal solver path.

## Acceptance

- Focused Phase 19 tests fail before implementation and pass after implementation.
- Tests prove a category-scoped `reasoning.py` run refreshes bit-manipulation output through `GENERATORS["bit_manipulation"]` and does not consume stale `reasoning/<id>.txt`.
- Tests prove category-scoped generation does not delete unrelated non-bit reasoning files or mutate unrelated statuses.
- Tests prove stale selected-category files are removed/overwritten when the selected generator returns `None` or an incorrect boxed answer.
- Existing bit reasoner integration test still passes: `test_reasoning_py_uses_public_bit_manipulation_import_path`.
- Real smoke check for `00066667` through the new `reasoning.py` path, if feasible, shows refreshed output contains symbolic-template headings and not old verbose `We need to deduce...` text.
- Ruff passes for changed Python files.
