# Phase 11 - Direct Ternary Selected Unary Evidence

Status: ready-for-agent

## Goal

Align selected unary evidence for direct ternary root anchors where Step_1 materializes three unary operands and Step_2 directly validates `MAJ` or `CHOICE`.

Primary targets:

- `0311b798` (`MAJ(SHL_3(IN),SHR_4(IN),ROTL_5(IN))`)
- `034fb629` (`CHOICE(ROTL_2(IN),ROTL_5(IN),SHR_3(IN))`)

## Scope

- Prefer selected single-bit movement evidence for each unary operand when direct ternary root validation later resolves operand caveats.
- Suppress broad/full-output movement evidence and low-value fixed-fill evidence when the symbolic structure uses selected movement witnesses only.
- Preserve direct root `MAJ`/`CHOICE` validation structure from prior phases.
- Generalize from visible support-row evidence, operation semantics, and direct ternary root composition. Do not branch on fixture id.

## Non-Goals

- Do not solve nested selected-slice evidence for `fa3cd146`.
- Do not solve weak ternary evidence for `ffa4e736` unless it naturally follows without broadening scope.
- Do not edit frozen symbolic anchors.
- Do not change formula search, replay, boxed answer, derived-column evidence, or invalid-row policy.

## TDD Target

Start with focused RED tests for `0311b798` and `034fb629`:

- `0311b798`:
  - `Col_1 = SHL_3(IN)` selected movement `bit_2 -> bit_5` with `7/7` support.
  - `Col_2 = SHR_4(IN)` selected movement `bit_7 -> bit_3` with `7/7` support.
  - `Col_3 = ROTL_5(IN)` selected movement `bit_0 -> bit_5` with `6/7` support.
- `034fb629`:
  - `Col_1 = ROTL_2(IN)` selected movement `bit_4 -> bit_6` with `8/9` support.
  - `Col_2 = ROTL_5(IN)` selected movement `bit_1 -> bit_6` with `9/9` support.
  - `Col_3 = SHR_3(IN)` selected movement `bit_7 -> bit_4` with `9/9` support.

Expected improvement: both anchors should pass strict structural parity, raising strict comparator from `6 passed, 5 failed` to at least `8 passed, 3 failed`.

## Verification

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q -k 'phase_11 or 0311b798 or 034fb629'
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_generated_cot_strictly_matches_symbolic_manual_anchor_structure -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py
```
