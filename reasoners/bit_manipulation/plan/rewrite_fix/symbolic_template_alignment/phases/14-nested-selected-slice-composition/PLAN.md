# Phase 14 - Nested Selected-Slice Composition

Status: ready-for-agent

## Goal

Align the final remaining strict symbolic anchor, `fa3cd146`, which uses nested selected-slice unary and composition evidence across four steps.

## Scope

- Align Step_1 selected unary evidence for five materialized operands:
  - `NOT_ROTL_4(IN)` inverted movement on selected bit `bit_6 -> bit_2`, support `6/8`.
  - `ROTL_1(IN)` selected movement `bit_7 -> bit_0`, support `6/8`.
  - `NOT_SHR_3(IN)` selected high-fill `b7` support `5/8`, then selected inverted movement `bit_3 -> bit_0`, support `4/8`.
  - `SHL_1(IN)` selected movement `bit_4 -> bit_5`, support `5/8`, then selected low-fill `b0`, support `2/8`.
  - `SHR_3(IN)` selected high-fill `b5`, support `7/8`, then selected movement `bit_6 -> bit_3`, support `6/8`.
- Suppress extra `#### Step_1 materialization` heading while keeping combined materialization table.
- Align Step_2 selected intermediate `OR` and `XOR` domain groups and combined materialization table for `Col_6`, `Col_7`.
- Align Step_3 selected `AND` follow-only evidence with `missing_force_zero_domain` caveat and `Col_8` materialization.
- Align Step_4 full-width root `XOR` validation and root materialization.
- Generalize from nested composition roles, selected checked positions, and materialized operand caveats. Do not branch on fixture id or copy anchor text.

## Non-Goals

- Do not edit frozen symbolic anchors.
- Do not change formula search, replay, boxed answer, derived-column evidence, or invalid-row policy.
- Do not regress the ten anchors already passing strict structural parity.

## TDD Target

Start with focused RED tests for `fa3cd146` covering:

- Step_1 selected unary evidence and proof-line order.
- Step_2 selected `OR`/`XOR` domain table source order and combined `Col_6`,`Col_7` materialization.
- Step_3 follow-only `AND` evidence with `missing_force_zero_domain`.
- Step_4 full-width root `XOR` validation.

Expected improvement: strict comparator rises from `10 passed, 1 failed` to `11 passed`.

## Verification

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q -k 'phase_14 or fa3cd146'
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_generated_cot_strictly_matches_symbolic_manual_anchor_structure -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests -q
uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py
```
