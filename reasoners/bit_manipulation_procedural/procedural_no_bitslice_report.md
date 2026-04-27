# Procedural No-BitSlicing Report

Scope: `PROCEDURAL_ALLOW_BIT_SLICING=0`

## Goal

Expand the exact global operator search space and measure whether that improves procedural accuracy without relying on bit-slicing fallback.

## Baseline

- Baseline run: `logs/bit_manipulation_procedural/20260425-172628-138074-no_bitslice`
- Correct: `1055 / 1602`
- Accuracy: `65.86%`
- Delta vs baseline solver: `-309`
- Main modes:
  - `global_base_op`: 149
  - `conditional_residual`: 926
  - `unsolved`: 527

## Iteration Summary

| Iter | Hypothesis | Correct | Accuracy | Delta | Result |
|---|---|---:|---:|---:|---|
| 1 | Add `NOT(unary)` and binary `XOR/AND/OR` | 1366/1602 | 85.27% | +2 | Big jump, mostly from exact global hits |
| 2 | Add `MAJ` and `CHOICE` | 1367/1602 | 85.33% | +3 | Minor gain, mostly search-space coverage |
| 3 | Expand binary seeds to full unary family | 1372/1602 | 85.64% | +8 | Best early gain; many cases moved to `global_base_op` |
| 4 | Add `ZERO`, `ONES`, `XNOR`, `NAND`, `NOR` | 1512/1602 | 94.38% | +148 | Major breakthrough |
| 5 | Add ternary `XOR3/AND3/OR3` | 1512/1602 | 94.38% | +148 | Plateau; no net gain |

## What Worked

1. Broad exact global coverage.
2. Full unary seed expansion for composition operators.
3. Constant-like and higher-arity boolean families in phase 2.

The biggest improvement came from Iteration 4, which turned many prior `unsolved` and `conditional_residual` cases into exact `global_base_op` matches.

## What Did Not Help Much

- Small early expansions (Iteration 1 and 2) gave only marginal gains.
- Ternary operators in Iteration 5 increased expressiveness, but did not change total accuracy.

## Regression Pattern

By the end of the loop, regressions were mostly not wrong-rule selections. They were still mostly `unsolved` cases where the search space had not captured the rule.

- Iteration 4 regressions: `21`
- Iteration 4 remaining unsolved: `62`
- Of those unsolved cases, only `14` were true regressions from baseline-correct problems.

## Final Best Result

- Best no-bit-slicing score: `1512 / 1602`
- Accuracy: `94.38%`
- Run: `logs/bit_manipulation_procedural/20260425-184230-863108-no_bitslice`

## Recommendation

Keep the Iteration 4 global operator set as the best no-bit-slicing configuration. Further gains are more likely to come from pruning runtime or selectively targeting the remaining 62 unsolved cases than from adding more broad operator families.
