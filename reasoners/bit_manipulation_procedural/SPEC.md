# Procedural Bit-Manipulation Spec

## Goal

Build a standalone deterministic reasoner for `bit_manipulation` problems.

- The solver is byte-level and phase-driven.
- It must not call or reuse Tong's heuristic per-bit rule assembly.
- It should produce traces that resemble the constrained Nemotron prompt style.

## Non-Goals

- No dependency on `reasoners.bit_manipulation`.
- No left/right run matching.
- No per-bit candidate lattice.
- No `default 1` fallback heuristic.

## Input And Bit Conventions

- All inputs, outputs, residuals, masks, and predictions are 8-bit binary
  strings.
- Bit positions are referenced as `b7 b6 b5 b4 b3 b2 b1 b0` from MSB to LSB.
- The public trace must not convert byte values to decimal or hexadecimal.
- The trace should be concise and procedural, without conversational filler.

## Public API Contract

Package path:

- `reasoners.bit_manipulation_procedural`

Exports:

- `ProceduralResult`
- `solve_bit_manipulation_procedural(problem: Problem) -> ProceduralResult`
- `reasoning_bit_manipulation_procedural(problem: Problem) -> str | None`
- `solve_bit_manipulation_procedural_next(problem: Problem) -> ProceduralResult`
- `reasoning_bit_manipulation_procedural_next(problem: Problem) -> str | None`

Next-track solver notes:

- `solver.py` is preserved for backward compatibility.
- `solver_next.py` is the canonicalization-first track and does not include
  bit-slicing fallback.

Solver options:

- `debug: bool = False` to include compact candidate diagnostics in trace.
- `allow_bit_slicing: bool = False` to enable or disable the bit-slicing fallback.

`ProceduralResult` fields:

- `trace`: full reasoning trace, or `None` on invalid input
- `prediction`: final 8-bit binary prediction, or `""` on failure
- `mode`: winner class such as `constant_xor_mask`, `global_base_op`,
  `base_plus_mask`, `conditional_residual`, or `bit_slicing`
- `local_weak_bits`: output bit indices solved only in the bit-slicing fallback
- `global_weak_bits`: output bit indices unresolved before the bit-slicing fallback
- `survivors`: equivalent exact-fit formula strings before tie-break
- `chosen_formula`: final selected formula string

## Trace Contract

The solver must always emit these headers in this order, even when a phase is
logically skipped after an earlier exact match:

1. `[PHASE 1: ALIGNMENT & XOR DIFF]`
2. `[PHASE 2: CONDITIONAL RESIDUAL ANALYSIS]`
3. `[PHASE 3: RULE SYNTHESIS]`
4. `[PHASE 4: TARGET EXECUTION]`

Skipped phases should emit one compact line such as `Skipped: exact base or
affine rule already found.`

Phase 3 must contain only 1 to 2 concise synthesis lines.

The last non-empty line of the trace must be exactly:

```tex
\boxed{00000000}
```

with the predicted 8-bit string substituted in place of `00000000`.

## Solver Phases

### Phase 1: Global Base / Affine Search

Test exact byte-level matches first for these base operations:

- `IN`
- `ZERO`
- `ONES`
- `SHL1`, `SHL2`, `SHL3`
- `SHL4`, `SHL5`, `SHL6`, `SHL7`
- `SHR1`, `SHR2`, `SHR3`
- `SHR4`, `SHR5`, `SHR6`, `SHR7`
- `ROTL1`, `ROTL2`, `ROTL3`
- `ROTL4`, `ROTL5`, `ROTL6`, `ROTL7`
- `NIBBLE_SWAP`
- `REV`
- boolean compositions
- `MAJ`
- `CHOICE`
- `NOT(...)` of each of the above

Rules:

- Choose the first exact-fit winner under deterministic tie-break rules.

- If residuals are identical across all examples, the rule is `BASE(IN) XOR
  MASK`.
- If the base itself exactly matches all examples, the rule is the base op.
- If neither exact nor affine match exists, continue to Phase 2.

### Phase 2: Conditional Residual Analysis

For every base candidate, compute `RESIDUAL = BASE(IN) XOR OUT` and exact-match
that residual against the curated template library.

The residual library includes:

- `IN`, `ZERO`, `ONES`
- `SHL1(IN)` through `SHL7(IN)`
- `SHR1(IN)` through `SHR7(IN)`
- `ROTL1(IN)` through `ROTL7(IN)`
- `NIBBLE_SWAP(IN)`
- `REV(IN)`
- `NOT(<unary-template>)`
- pairwise `XOR/AND/OR`
- `MAJ(...)`
- `CHOICE(...)`

Acceptance rule:

- A residual template wins only when it matches every example exactly.
- No fuzzy ranking or entropy-based acceptance.

### Phase 3: Rule Synthesis

- Summarize the discovered rule in 1 to 2 concise lines.
- Use binary masks and bit labels only.
- No filler text.

### Phase 4: Target Execution

- Apply the chosen rule step by step to the target input.
- The final line must be the boxed 8-bit answer with no trailing text.

## Determinism Rules

When multiple exact-fit candidates survive, tie-break in this order:

1. Earlier phase wins.
2. Lower structural complexity wins:
   - pure base op
   - base plus constant mask
   - base plus residual template
   - bit slicing
3. Smaller shift or rotate amount wins.
4. Fewer distinct residual templates win.
5. Lexicographically smaller formula string wins.

## Golden Test Matrix

Initial contract tests should cover:

1. Constant XOR mask
2. Global base operation
3. Base operation plus constant mask
4. Conditional residual template such as `SHL2(IN) XOR NOT(SHL6(IN))`
5. Bit-slicing fallback via a non-global bit permutation or boolean mapping
6. Trace formatting contract:
   - all six headers present in order
   - no `0x`
   - final line is a bare boxed answer

## Open Implementation Notes

- Internal representation may use integers for exact bitwise evaluation, but the
  public trace must remain binary-string-only.
- The solver should prefer exact fits over heuristic ranking.
- Residual-template matching is the first implementation priority; trigger-style
  conditional masks can be considered later only if exact template matching leaves
  a meaningful failure bucket.
