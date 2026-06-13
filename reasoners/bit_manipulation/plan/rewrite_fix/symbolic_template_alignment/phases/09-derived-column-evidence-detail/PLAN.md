# Phase 09 - Derived Column Evidence Detail

Status: ready-for-agent

## Goal

Align derived-column evidence rendering with the symbolic-anchor structure, starting with `e98106b7`.

## Scope

- Render derived `Col_N` checks with the same table families and proof keys as symbolic anchors.
- Include source `IN` positions, checked target positions, `IN` bits, optional `NOT IN bits`, and derived `Col_N` bits.
- Emit `policy: derived_Col_check; OUT_not_operation_source` before each derived evidence proof block.
- Emit movement/fixed-fill symbolic proof lines using target `Col_N`, not `OUT`.
- Preserve grouped Step_1 materialization and root `Col_4 evidence` shape already introduced by earlier phases.
- Keep the implementation generalized from public DTO/materialization data. Do not branch on fixture id or copy anchor text.

## Non-Goals

- Do not solve selected-slice evidence discovery for `01e395d0`, `0311b798`, `034fb629`, `d6f4e854`, `fa3cd146`, or `ffa4e736`.
- Do not edit frozen symbolic anchors.
- Do not change formula search, formula replay, boxed answer behavior, or invalid-row policy.
- Do not introduce private/debug/provenance terms.

## TDD Target

Start with focused RED tests for `e98106b7` showing derived-column table/proof mismatches:

- `Col_1 = ROTL_5(IN)` table has `source IN positions`, `checked bit positions`, `IN bits`, and `Col_1` bits.
- `Col_2 = ROTL_2(IN)` table has the same derived movement structure.
- `Col_3 = NOT_SHL_2(IN)` has an inverted movement table with `NOT IN bits` and a fixed-fill table for `b1..b0`.
- Proof lines include `policy`, `evidence`, `source`, `target`, `check`, `read_rule`, `infer`, `caveat_flags`, `decision`, and `materialize` in symbolic-anchor order.

## Verification

Run from `references/tonghuikang`:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_generated_cot_strictly_matches_symbolic_manual_anchor_structure -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py
```

Expected improvement: `e98106b7` should pass strict structural parity, raising strict comparator from `4 passed, 7 failed` to at least `5 passed, 6 failed`.
