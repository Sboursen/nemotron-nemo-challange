# Tests

## RED

- Focused `phase_16` tests should initially fail because the renderer still uses older selected slices:
  - `567e3da4` fixed-fill `NOT_SHL_7(IN)` full/visible-region `0/9` instead of selected `bit_0` `6/9`.
  - `ffa4e736` `SHL_3(IN)` `2/10` and `ROTL_6(IN)` `4/10` instead of stronger selected movement slices.
  - `ffce9e31` and `567e3da4` movement evidence still includes avoidable row mismatches.

## GREEN

- Focused Phase 16 tests pass.
- Strict comparator passes for all 11 anchors after manual anchors are updated to the new visible evidence.
- Full fallback renderer suite passes.
- Full bit-manipulation suite passes if feasible.
- Ruff passes.

## Regression Guards

- No generated CoT extra prose.
- No public `matched bits` column.
- No hidden query-row output.
- No support-row `OUT` used as an operation source.
- No fixture-id renderer branches.
