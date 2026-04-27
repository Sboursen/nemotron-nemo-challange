# Next Iteration Notes

## New Solver Track

Keep `solver.py` unchanged.

Implement a separate solver module with this phase order:

1. Phase 1: base ops search (exact then affine)
2. Phase 2: binary ops search (exact then affine)
3. Phase 3: ternary ops search (exact then affine)
4. Phase 4: conditional residual analysis
5. Phase 5/6: synthesis and target execution

Hard requirement for this track:

- no bit-slicing fallback path
- unresolved cases must stay `mode="unsolved"`

## Canonical Unary Seed

The unary seed should collapse semantic duplicates before matching:

- `ROTLk(IN) == ROTR(8-k)(IN)` for `k = 1..7`
- `ROTL4(IN) == ROTR4(IN) == NIBBLE_SWAP(IN)`

Current canonicalization decision:

- keep `ROTL1..ROTL7`
- drop `ROTR1..ROTR7` as duplicates of `ROTL7..ROTL1`
- drop `NIBBLE_SWAP` because it is equivalent to `ROTL4`
- keep `REV` separate

`SHLk` and `SHRk` remain distinct because they zero-pad instead of wrapping.

## Phase Buckets

- `base_ops`: unary seed + `NOT(unary)`
- `binary_ops`: `XOR/AND/OR/XNOR/NAND/NOR` over unary seed + `NOT(unary)`
- `ternary_ops`: `MAJ/CHOICE` over unary seed + `NOT(unary)`

Each phase must run the same checks in order:

- exact fit against all examples
- affine fit via constant XOR mask (`OP(IN) XOR MASK`)

Residual analysis stays separate in phase 4 and has no bit-slicing fallback.

## Phase 4 Pool Limits

- `B(IN)` candidates are limited to outputs produced by Phase 1, 2, and 3.
- `TEMPLATE(IN)` candidates are limited to outputs produced by Phase 1 and 2 only.
- Phase 4 matches exact residuals only: `B(IN) XOR OUT == TEMPLATE(IN)` over all examples.
