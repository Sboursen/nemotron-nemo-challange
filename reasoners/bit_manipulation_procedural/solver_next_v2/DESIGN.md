# solver_next_v2 Design

## Purpose

`solver_next_v2` keeps a single canonical winner for each example-output signature while preserving the solver's intended search priority.

The memoization rule is:

1. phase order
2. operator-definition order within the phase
3. complexity
4. formula string

## Why This Order

Example-output dedupe is lossy by itself. Two formulas can fit the training examples equally well but differ on the target input.

To make that collapse deterministic, the winner must follow the same order the solver already uses when enumerating candidates. That keeps the cached representative aligned with search intent instead of accidental string ordering.

## Rank Tuple

Use a rank tuple like:

```text
(phase_index, operator_index, complexity, formula_string)
```

Lower is better.

## Tie-Breaking Policy

- Prefer earlier phases over later phases.
- Within a phase, prefer the operator that appears earlier in the phase definition list.
- If two candidates still tie, prefer lower structural complexity.
- If they still tie, prefer lexicographically smaller formula text.

## Notes

- This policy is for memoization and cached winner selection, not for changing the solver's public phase order.
- If a future stage needs multiple representatives per signature, the cache key must be widened instead of changing the rank rule.

## Bit Representation

Use Python `int` for internal bitwise execution when possible.

- Parse example and target strings at the edges with `int(bits, 2)`.
- Run `&`, `|`, `^`, `~`, `<<`, and `>>` on integers inside the solver.
- Format results back at the edges with `format(n & 0xFF, "08b")`.

This keeps the solver fast while preserving the 8-bit string contract for traces, comparison, and output.

## Search Stages

The current v2 implementation still applies the same comparison pattern in phases 1, 2, and 3:

- exact match against all examples
- affine match via a constant XOR mask

Phase 4 is different:

- it uses exact residual matching only
- it does not perform another affine comparison

## Evaluation Results

Latest no-bit-slicing comparison run:

- run dir: `logs/bit_manipulation_procedural_next_v2_compare/20260427-114602-614754-no_canonical_rerun`
- canonical rerun: `false`
- total: `1602`
- current procedural reference: `1529/1602` (`95.443%`)
- v2 solver: `1532/1602` (`95.630%`)
- delta vs current: `+3`
- improved over current: `7`
- regressed from current: `4`

Mode counts for v2:

- `global_base_op`: `1372`
- `conditional_residual`: `179`
- `unsolved`: `51`

Solved by stage:

- Phase 1: `154` solved, `150` correct
- Phase 2: `899` solved, `892` correct
- Phase 3: `319` solved, `316` correct
- Phase 4: `179` solved, `174` correct
- Unsolved: `51`

Canonical snapshot used for comparison:

- `1529/1602` (`95.443%`)
- mode counts: `global_base_op=1244`, `conditional_residual=305`, `base_plus_mask=1`, `unsolved=52`
