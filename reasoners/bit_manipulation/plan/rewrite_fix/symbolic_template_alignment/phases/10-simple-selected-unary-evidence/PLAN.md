# Phase 10 - Simple Selected Unary Evidence

Status: ready-for-agent

## Goal

Align simple selected unary evidence for non-nested binary composition anchors, starting with `d6f4e854`.

## Scope

- Prefer selected visible movement rows over broad/full-operation movement or low-value fixed-fill evidence when a unary operand is only materialized for later composition.
- Preserve selected visible fixed-fill rows when they are useful evidence, including sparse checked positions and grouped bit formatting.
- Render movement first, then fixed-fill, then a combined `infer:` line and caveat flags, matching symbolic-anchor order for `SHL_N`/`SHR_N` operands.
- Keep grouped Step_1 materialization and root composition behavior from earlier phases.
- Generalize from visible support-row evidence and operation semantics. Do not branch on fixture id.

## Non-Goals

- Do not solve nested selected-slice evidence for `fa3cd146`.
- Do not solve weak ternary selected evidence for `ffa4e736` unless it naturally falls out of the generalized logic.
- Do not edit frozen symbolic anchors in this phase.
- Do not change formula search, formula replay, boxed answer behavior, or invalid-row policy.

## TDD Target

Start with focused RED tests for `d6f4e854`:

- `Col_1 = SHL_3(IN)` uses selected movement `bit_1 -> bit_4` with `9/9` support.
- `Col_1` fixed-fill table uses selected visible low-fill positions with `8/8` support.
- `Col_2 = SHR_4(IN)` uses selected movement `bit_5 -> bit_1` with `9/9` support.
- `Col_2` fixed-fill table uses selected visible high-fill positions with `5/5` support.
- `d6f4e854` strict structural parity passes after the slice.

## Verification

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_generated_cot_strictly_matches_symbolic_manual_anchor_structure -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py
```

Expected improvement: `d6f4e854` should pass strict structural parity, raising strict comparator from `5 passed, 6 failed` to at least `6 passed, 5 failed`.
