# Phase 12 - Weak Direct Ternary Selected Unary Evidence

Status: ready-for-agent

## Goal

Align weak selected unary evidence for the remaining direct ternary root anchor `ffa4e736`.

## Scope

- Render selected weak movement evidence for low-support unary operands.
- Preserve weak-support caveat flags exactly when support is weak but still useful as a materialized operand.
- Render `NOT_SHL_6(IN)` inverted movement and selected composition-masked fixed-fill evidence in the symbolic anchor shape.
- Preserve grouped Step_1 materialization and root `CHOICE` validation.
- Generalize from visible support-row evidence, operation semantics, and direct ternary root composition. Do not branch on fixture id.

## Non-Goals

- Do not solve nested selected-slice evidence for `fa3cd146`.
- Do not solve the composite two-step case `01e395d0`.
- Do not edit frozen symbolic anchors.
- Do not change formula search, replay, boxed answer, derived-column evidence, or invalid-row policy.

## TDD Target

Start with focused RED tests for `ffa4e736`:

- `Col_1 = SHL_3(IN)` selected movement `bit_1 -> bit_4`, support `2/10`, caveats `[weak_support,row_mismatch,visible_positions_only,not_standalone_output_proof,composition_dependent]`.
- `Col_2 = ROTL_6(IN)` selected movement `bit_1 -> bit_7`, support `4/10`, same weak caveat class.
- `Col_3 = NOT_SHL_6(IN)` inverted movement `bit_1 -> bit_7`, support `6/10`, with `NOT IN bits`.
- `Col_3` fixed-fill table uses selected checked positions `b2..b0`, expected `111`, support `10/10`, while proof records fill region `bit_5..bit_0`.
- `ffa4e736` strict structural parity passes after the slice.

Expected improvement: strict comparator rises from `8 passed, 3 failed` to at least `9 passed, 2 failed`.

## Verification

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q -k 'phase_12 or ffa4e736'
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_generated_cot_strictly_matches_symbolic_manual_anchor_structure -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py
```
