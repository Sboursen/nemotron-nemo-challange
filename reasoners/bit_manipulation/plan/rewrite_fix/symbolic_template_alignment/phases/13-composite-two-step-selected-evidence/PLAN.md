# Phase 13 - Composite Two-Step Selected Evidence

Status: ready-for-agent

## Goal

Align the composite two-step symbolic structure for `01e395d0`.

## Scope

- Align Step_1 selected unary evidence for `SHR_4(IN)`, `ROTL_3(IN)`, and `NOT_SHL_7(IN)`.
- Render `ROTL_3(IN)` as polarity/alignment evidence with `NOT IN bits` when the symbolic anchor uses inverted-alignment support.
- Render `NOT_SHL_7(IN)` inverted movement plus composition-masked fixed-fill rows.
- Suppress the extra `#### Step_1 materialization` heading while keeping `materialize: support_rows(Col_1,Col_2,Col_3)` and the combined materialization table.
- Align Step_2 intermediate `XOR(Col_2,Col_3)` selected-domain evidence and `support_rows(Col_4)` shape.
- Align Step_3 root `OR(Col_1,Col_4)` selected-domain evidence and root validation shape.
- Generalize from visible support-row evidence, operation semantics, and non-root/root composition role. Do not branch on fixture id.

## Non-Goals

- Do not solve nested multi-step selected-slice evidence for `fa3cd146`.
- Do not edit frozen symbolic anchors.
- Do not change formula search, replay, boxed answer, derived-column evidence, or invalid-row policy.

## TDD Target

Start with focused RED tests for `01e395d0`:

- Step_1:
  - `Col_1 = SHR_4(IN)` selected movement `bit_5 -> bit_1`, support `7/8`.
  - `Col_2 = ROTL_3(IN)` inverted-alignment table with `bit_3..bit_1 -> bit_6..bit_4`, `NOT IN bits`, support `8/8`, caveats `[alignment_only,polarity_not_established,composition_dependent]`.
  - `Col_3 = NOT_SHL_7(IN)` inverted movement `bit_0 -> bit_7`, support `5/8`, plus selected fixed-fill rows support `8/8`.
- Step_2:
  - No extra `#### Col_4 evidence` wrapper/domain headings beyond the symbolic anchor shape.
  - XOR follow domain `3/3`, invert domain `8/8`, selected positions only.
- Step_3:
  - No extra `#### Col_5 evidence` wrapper/domain headings beyond the symbolic anchor shape.
  - OR follow domain `8/8`, force-one domain `8/8`, root validation resolves operand caveats.

Expected improvement: strict comparator rises from `9 passed, 2 failed` to at least `10 passed, 1 failed`, with `01e395d0` newly passing.

## Verification

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q -k 'phase_13 or 01e395d0'
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_generated_cot_strictly_matches_symbolic_manual_anchor_structure -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py
```
