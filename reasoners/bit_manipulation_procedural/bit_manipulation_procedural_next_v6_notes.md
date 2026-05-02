# Bit Manipulation Procedural Next V6 Notes

This note is the engineering companion to `solver_next_v6.py`.

## Goal

V5 still had a large unsolved bucket on `bit_manipulation`, and the working hypothesis was that the solver lacked formula composition power.

V6 addresses that by inserting a new compositional phase before residual analysis.

## Public Phase Contract

V6 phases are:

1. `BASE OPS SEARCH`
2. `BINARY OPS SEARCH`
3. `TERNARY OPS SEARCH`
4. `NESTED BINARY OPS SEARCH`
5. `CONDITIONAL RESIDUAL ANALYSIS`
6. `RULE SYNTHESIS`
7. `TARGET EXECUTION`

`ProceduralResult` now also carries `solved_phase` explicitly so evaluators do not need to infer it from trace text.

## Phase 4 Search Space

Phase 4 composes operands from the union of deduped phase-1 and phase-2 candidates.

Allowed outer combinations:

- `P1 op P2`
- `P2 op P2`

Skipped intentionally:

- `P1 op P1`, because phase 2 already covers that space

Outer operators:

- `XOR`
- `AND`
- `OR`

Phase 4 supports both:

- exact match
- affine match via constant XOR mask

## Why Dedup Was Necessary

Raw candidate counts from v5 metadata were:

- `|P1| = 50`
- `|P2| = 3675`

Theoretical phase-4 size before pruning:

- `(|P1| * |P2| + |P2| * (|P2| - 1) / 2) * 3`
- `20,804,175` nested-binary candidates

That is too large for an exhaustive fully batched pass over all problems.

So v6 does per-problem signature dedup first:

- keep only the best-ranked representative for each `(example-output signature, target_out)` pair
- then compose on the reduced per-problem pools

This preserves the important search semantics much better than global pruning, while keeping runtime manageable.

## Important Design Result

The strongest result from the first v6 run is not direct phase-4 solving.

It is that phase-5 residual search becomes much stronger once phase-4 candidates are allowed as bases and templates.

Empirically:

- phase-4 direct solves contributed only `1` improvement over v5
- phase-5 residual contributed `47` improvements over v5

So nested-binary composition is most valuable as an intermediate expression generator.

## Actual Winner Families

The full v6 grammar is much broader than the formulas actually selected on the first compare run.

Observed unique `v6_chosen_formula` counts:

- overall unique formulas used: `762`
- phase 1 unique formulas: `21`
- phase 2 unique formulas: `324`
- phase 3 unique formulas: `244`
- phase 4 unique formulas: `130`
- phase 5 unique formulas: `43`

This matters because it means future pruning should target unused grammar volume, not the small subset of repeated winning motifs.

## Actual Phase 4 Winner Mix

Although phase 4 allows both `P1 op P2` and `P2 op P2`, the winning formulas are overwhelmingly `P1-P2`.

From the stored compare run:

- `173 / 178` phase-4 winners are `P1-P2`
- `5 / 178` phase-4 winners are `P2-P2`

Outer operator usage among phase-4 winners:

- `OR`: `168`
- `XOR`: `10`
- `AND`: `0`

Typical winning motif:

- `OR(P1, XOR(P1, NOT(P1)))`

Representative winners:

- `OR(SHR3(IN),XOR(SHL3(IN),NOT(ROTL1(IN))))`
- `OR(SHR6(IN),XOR(SHL7(IN),NOT(ROTL1(IN))))`
- `OR(SHR4(IN),XOR(SHL7(IN),NOT(ROTL3(IN))))`
- `XOR(SHL4(IN),OR(SHR3(IN),NOT(ROTL2(IN))))`

The rare `P2-P2` winners were:

- `3a7dd604`: `XOR(XOR(SHL1(IN),NOT(ROTL7(IN))),XOR(SHL6(IN),ROTL1(IN)))`
- `3b7dab4c`: `XOR(AND(SHL4(IN),SHL6(IN)),OR(SHR1(IN),NOT(ROTL1(IN))))`
- `78d02fc5`: `XOR(XOR(SHL1(IN),NOT(ROTL2(IN))),XOR(SHL6(IN),ROTL1(IN)))`
- `7973c1b7`: `OR(AND(IN,SHR2(IN)),XOR(SHL6(IN),NOT(ROTL2(IN))))`
- `ae006a91`: `XOR(XOR(SHL1(IN),NOT(ROTL2(IN))),XOR(SHL7(IN),ROTL1(IN)))`

This is a strong simplification signal. If phase 4 needs to be narrowed while preserving most of its direct solving power, `P2-P2` is the first family to gate or demote.

## Actual Phase 5 Winner Mix

Phase 5 searches over candidates from phases 1 to 4, but the actual winning formulas in the first run did not use ternary expressions.

Observed result:

- no returned phase-5 winner contains `MAJ(...)`
- no returned phase-5 winner contains `CHOICE(...)`

So the realized phase-5 winners were built from phase-1, phase-2, and phase-4 style expressions only, even though the search pool included phase 3.

Representative phase-5 winners:

- `AND(OR(SHL2(IN),SHR1(IN)),XOR(SHL2(IN),SHR3(IN))) XOR NOT(ROTL7(IN))`
- `AND(NOT(SHL4(IN)),OR(ROTL2(IN),NOT(SHR1(IN)))) XOR XOR(SHR1(IN),ROTL2(IN))`
- `AND(OR(SHL1(IN),ROTL2(IN)),XOR(SHR2(IN),ROTL2(IN))) XOR NOT(SHL1(IN))`
- `OR(AND(SHR1(IN),SHR2(IN)),XOR(SHR1(IN),NOT(ROTL3(IN)))) XOR SHL4(IN)`

## Evaluation Snapshot

Run:

- `logs/bit_manipulation_procedural_next_v6_compare/20260428-213031-221512-no_v5_rerun/`

Summary:

- total: `1602`
- v5 correct: `1533`
- v6 correct: `1578`
- delta vs v5: `+45`
- v6 accuracy: `98.5019%`
- no remaining `unsolved` cases
- still wrong: `24`

Solved / correct / wrong by phase:

| Phase | Solved | Correct | Wrong |
|---|---:|---:|---:|
| 1 | 154 | 150 | 4 |
| 2 | 899 | 892 | 7 |
| 3 | 319 | 316 | 3 |
| 4 | 178 | 173 | 5 |
| 5 | 52 | 47 | 5 |

## Improvements And Regressions

Over v5:

- improved: `48`
- regressed: `3`
- changed but still wrong: `7`

Improvement source:

- phase 4: `1`
- phase 5: `47`

Regression source:

- phase 4: `2`
- phase 5: `1`

Regression ids:

- `177b7d80`
- `7973c1b7`
- `d9ce7d0d`

## Interpretation

V6 moved the bottleneck.

Before v6, the dominant failure mode was missing expression power.

After v6:

- many previously unsolved cases now have plausible symbolic witnesses
- most remaining failures look more like ambiguity and witness ranking problems
- direct exact acceptance in phase 4 is somewhat riskier than earlier phases

That suggests a next iteration should focus less on adding another larger formula family immediately, and more on improving acceptance and ranking rules for composed expressions.

## Suggested Next Iteration

1. Keep phase-4 candidates available to residual.
2. Be more conservative about accepting phase-4 direct exact winners.
3. Add a tie-break or veto layer for ambiguous exact witnesses.
4. Inspect the `24` remaining wrong problems and cluster them by repeated wrong-rule motif.

## V7 Follow-Up

The next iteration did two things at once:

1. simplified the grammar relative to v6
2. restored true batched execution in the expensive late phases

Final v7 semantics:

- no affine search
- no `ONES` in phase 1
- phase order: base -> binary -> ternary -> nested binary -> residual
- residual restricted to `P4-P1`, `P4-P2`, and `P2-P2`

The important engineering fix was not just the grammar change. The first v7 attempt still called the batch entry point but fell back to per-problem nested-binary and residual enumeration. That was replaced with bucket-batched streaming of:

- phase-4 `P1-P2` and `P2-P2` outer-op evaluation
- phase-5 residual matching against packed signature arrays

This preserved v7 semantics while bringing runtime back into a practical range.

Full run:

- `logs/bit_manipulation_procedural_next_v7_compare/20260429-132559-400688-no_v6_rerun/summary.json`

Headline:

- total: `1602`
- v6 correct: `1578`
- v7 correct: `1581`
- delta vs v6: `+3`
- v7 accuracy: `98.6891%`
- regressions: `0`

Solved / correct / wrong by phase:

| Phase | Solved | Correct | Wrong |
|---|---:|---:|---:|
| 1 | 154 | 150 | 4 |
| 2 | 899 | 892 | 7 |
| 3 | 319 | 316 | 3 |
| 4 | 178 | 174 | 4 |
| 5 | 52 | 49 | 3 |

Notably, the solved-by-phase counts are unchanged from v6. The net gain comes entirely from fewer wrong witnesses in the late composed phases:

- phase 4 wrong: `5 -> 4`
- phase 5 wrong: `5 -> 3`

Improved ids over v6:

- `4b8f6727`
- `693bb27c`
- `d9ce7d0d`

Interpretation:

- v6 already achieved `1602 / 1602` symbolic coverage
- v7 preserved that full coverage
- v7's win is quality, not reach: better batching plus a narrower residual grammar reduced witness-selection mistakes without introducing regressions
