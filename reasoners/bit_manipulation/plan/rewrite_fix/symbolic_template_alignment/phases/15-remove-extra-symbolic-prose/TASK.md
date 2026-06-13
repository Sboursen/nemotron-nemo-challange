# Task

Implement Phase 15: remove extra non-symbolic prose from generated symbolic CoTs and tighten strict parity so this cannot regress.

## Required Work

1. Add focused failing tests in `reasoners/bit_manipulation/tests/test_fallback_render.py` named with `phase_15`.
2. The tests must prove that generated anchor CoTs contain no extra non-anchor prose beyond allowed whitespace/table-spacing normalization.
3. Update strict comparator behavior so extra non-symbolic prose causes failure.
4. Update `reasoners/bit_manipulation/rewrite_input.py` to emit only symbolic-anchor language for symbolic-template output.
5. Do not edit manual anchors.
6. Do not use fixture-id renderer branches or copy manual anchor text as templates.

## Explicit Prose to Remove

Generated anchor output must not include lines like:

- `Trace:`
- `Trace before:`
- `Status:`
- `Legend:`
- `Support:`
- `Rule:`
- `Sources:` when used as prose rather than `sources:` proof key
- `Root check:`
- `Column check:`
- `Root validation resolves operand caveats.`
- `Root full-width validation covers b7..b0.`
- Standalone repeated summaries such as `Col_1 = ...` when not present in the manual anchor.

Use the frozen symbolic anchors and `SYMBOLIC_COT_LANGUAGE.md` as the output contract.

## Files

- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- Plan execution logs only after implementation result is known.

## Scratchpad Rule

If scratch files are created, they must be under `reasoners/bit_manipulation/.tmp/` only. Report exact paths or `none`.
