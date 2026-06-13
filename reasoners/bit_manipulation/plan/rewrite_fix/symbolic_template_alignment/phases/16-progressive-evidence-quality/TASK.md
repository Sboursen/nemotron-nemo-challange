# Task

Implement Phase 16 with TDD.

## Constraints

- Work from `references/tonghuikang`.
- Use `uv`; never use `pip`.
- If scratch files are needed, create them only under `reasoners/bit_manipulation/.tmp/`.
- Do not add fixture-id renderer branches.
- Do not add public table columns, public prose, new proof keys, or new table families.
- Preserve existing symbolic section order and table-family structure.
- Update manual symbolic anchors only for evidence-slice upgrades justified by visible trace rows.

## Required Tests

Add focused `phase_16` tests in `reasoners/bit_manipulation/tests/test_fallback_render.py` that fail before implementation and cover:

- `567e3da4` `NOT_SHL_7(IN)` fixed-fill selected bit `bit_0`, support `6/9`, and retained `weak_support,row_mismatch`.
- `ffa4e736` stronger movement slices for `SHL_3(IN)` (`bit_4 -> bit_7`, `7/10`) and `ROTL_6(IN)` (`bit_7 -> bit_5`, `8/10`) with `weak_support,row_mismatch` retained.
- `ffce9e31` stronger selected movement slices for `SHL_6(IN)` and `ROTL_2(IN)`, with `partial_support,row_mismatch` removed from those blocks.
- `567e3da4` stronger selected movement slice for `ROTL_4(IN)`, with `partial_support,row_mismatch` removed from that block.
- Strict symbolic parity against all 11 updated manual symbolic anchors.

## Implementation Notes

- Prefer generic selected-slice scoring helpers over anchor-specific conditions.
- Score stable global bits/slices within operation geometry.
- Use selected fixed-fill for composition-masked full-region failures when it improves support but keep weak caveats if mismatches remain.
- Keep row evidence honest: row status must reflect selected checked positions only.
- Avoid row-specific selected positions unless operation geometry already requires split contiguous groups.

## Verification Commands

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q -k phase_16
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_generated_cot_strictly_matches_symbolic_manual_anchor_structure -q
uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q
uv run --frozen pytest reasoners/bit_manipulation/tests -q
uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py
```
