# Phase 1: Contract And Formula

## Goal

Replace the old dataset contract and build the self-contained formula layer that the rest of the rewrite depends on.

## Scope

- Add `investigation_loader.py`.
- Add `formula.py`.
- Stop designing around `v7_steps`.
- Support real `chosen_formula` syntax from validated investigation rows.

## Must Be True Before Coding

- No implementation work starts until the new loader and parser tests exist and fail.
- Tests must cover real formulas taken from the investigation artifact, not just synthetic toy strings.

## Test-First Sequence

1. Add `tests/test_investigation_loader.py`.
2. Add `tests/test_formula.py`.
3. Add or replace fixtures so tests can exercise validated rows like:
   - `00066667`
   - `000b53cf`
   - `0031df9c`
   - `fa3cd146`
4. Run only those new tests and confirm failure:

```sh
uv run --frozen pytest references/tonghuikang/ollama_procedural/tests/test_investigation_loader.py references/tonghuikang/ollama_procedural/tests/test_formula.py
```

## Required Test Coverage

### Loader

- Reads `references/tonghuikang/investigations/bit_manipulation/problems.jsonl` by default.
- Filters to rows where:
  - `validated_correct == true`
  - `chosen_formula` is present
  - `formula_replay_error` is null
- Exposes normalized fields for:
  - `id`
  - `examples`
  - `target`
  - `gold_answer`
  - `phase_label`
  - `chosen_formula`

### Formula Parser

- Supports compact syntax like `SHL1(IN)`.
- Supports canonical syntax like `SHL_1(IN)`.
- Supports nested formulas.
- Supports top-level infix residual ` XOR `.
- Canonicalizes formulas deterministically.
- Rejects `REV`, `ZERO`, and `ONES`.
- Rejects malformed operator spellings and bad arity.

## Implementation Tasks

1. Create a small investigation row dataclass.
2. Implement loader filtering and normalization.
3. Implement a self-contained parser owned by `ollama_procedural`.
4. Normalize infix residual XOR into a binary AST.
5. Add canonical rendering helpers so downstream code never depends on the raw input spelling.

## Exit Criteria

- New loader tests are green.
- New parser tests are green.
- Real validated rows parse successfully.
- No new code in this phase depends on old `expressions.py` behavior.

## Explicit Deferrals

- No DAG construction yet.
- No evaluator yet.
- No LLM or prompt work yet.
