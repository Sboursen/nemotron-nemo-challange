# Bit Manipulation V7 Solver

`investigators/bit_manipulation/solver.py` is the only retained bit-manipulation solver.

It is a brute-force exact symbolic searcher for 8-bit tasks, not a human-style reasoner.

## Public API

- `solve_bit_manipulation(problem)`
- `solve_bit_manipulation_batch(problems)`
- `solve_bit_manipulation_with_trace(problem)`

`solve_bit_manipulation(problem)` returns a `BitManipulationResult` and does not build a reasoning trace unless you pass `with_trace=True`. `solve_bit_manipulation_with_trace(problem)` is the convenience wrapper used by `references/tonghuikang/reasoning.py` when it needs the formatted trace text.

## Search Phases

1. Base transforms
2. Binary combinations of base transforms
3. Ternary `MAJ` and `CHOICE`
4. Nested binary compositions built from phase-1 and phase-2 winners
5. Residual decomposition of the form `base XOR residual`

Important v7 choices:

- `ZERO`, `ONES`, `NOT(ZERO)`, `NOT(ONES)`, `REV`, and `NOT(REV(IN))` are completely removed from the phase-1 base catalog
- ternary search runs before nested binary search
- residual search is restricted to `P4-P1`, `P4-P2`, and `P2-P2`
- ties prefer earlier phase, earlier operator family, lower complexity, then lexicographically earlier expressions

## Phase Details

### Phase 1: Base Transforms

The solver enumerates a fixed catalog of unary 8-bit transforms applied directly to `IN`. The retained phase-1 catalog keeps identity, shifts, rotates, and the remaining `NOT(...)` variants.

### Phase 2: Binary Combinations

The phase-1 winners are combined pairwise with binary operators to build a larger exact symbolic basis. This is the first place where formulas such as `XOR(ROTL1(IN),SHL2(IN))` can win directly. Candidates are ranked deterministically by complexity and a stable operator/name ordering.

### Phase 3: Ternary Search

Before attempting nested binary compositions, v7 tries exact ternary formulas. The retained ternary families are `MAJ(a,b,c)` and `CHOICE(s,t,f)`. This ordering matters: some problems have both a ternary explanation and a more complicated nested-binary explanation, and v7 deliberately prefers the simpler ternary witness.

### Phase 4: Nested Binary Search

If phases 1-3 do not solve a problem, the solver searches nested binary expressions built from phase-1 and phase-2 exact candidates. The current retained family is `P1-P2`, combined with `OR`, `XOR`, and `AND`. The computation is bucket-batched so many problems sharing the same example count can be evaluated together.

### Phase 5: Residual Decomposition

The final exact search is a restricted residual form: `base XOR residual_template`. The base expression comes from a late-stage exact candidate and the residual must match a template already seen in earlier phases. v7 only permits `P4-P1`, `P4-P2`, and `P2-P2` residual families, which keeps the search tractable while recovering formulas that need one last corrective mask.

### Phase 6: Rule Synthesis

This is the reporting stage, not a new search stage. Once an exact witness is selected, the solver records the chosen formula, whether it is a direct global rule or a conditional residual rule, and the phase that produced it.

### Phase 7: Target Execution

The chosen symbolic rule is executed on the target input (`problem.question`) to produce the final 8-bit answer. The trace renderer shows both the selected formula and the resulting `\boxed{...}` output.

## Evaluator Output

`investigators/bit_manipulation/evaluator.py` runs the solver over all `bit_manipulation` problems and writes a standalone investigation run under:

`references/tonghuikang/investigations/bit_manipulation/<timestamp>/`

Artifacts include:

- `summary.json`
- `./problems.jsonl`

The evaluator validates two things for every row:

- `prediction == answer`
- re-executing `chosen_formula` on `problem.question` reproduces `prediction`

Each `problems.jsonl` row includes:

- `id`
- `examples`
- `target`
- `gold_answer`
- `prediction`
- `correct`
- `validated_correct`
- `solved_phase`
- `phase_label`
- `chosen_formula`
- `formula_replay_error`

`summary.json` includes aggregate formula replay counts via `formula_replay_matches`, `formula_replay_mismatches`, and `formula_replay_errors`, plus `validated_correct`, `validated_accuracy`, per-phase totals, and phase timing/progress rows.

The `problems.jsonl` rows are standalone solver results. They do not compare against v5 or v6.
