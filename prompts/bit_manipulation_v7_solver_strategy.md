# V7 Bit Manipulation Solver Strategy

This document explains how the v7 brute-force solver approaches 8-bit `bit_manipulation` problems as a search process.

It is intentionally about solver behavior, not code structure.

## Purpose

The v7 solver is not trying to produce a human-style explanation.

It is trying to find a rule that exactly matches all support examples, while searching a constrained rule family in a strict order.

The core mindset is:

- start with the simplest rule families
- only move to a later family when the earlier one fails exactly
- prefer the earliest and simplest exact witness
- if no exact base rule exists, try to explain the remaining mismatch as a simple residual pattern

This is why v7 behaves more like a disciplined symbolic searcher than a narrative reasoner.

## Overall Search Order

For each problem, v7 searches in this order:

1. Phase 1: single base transforms
2. Phase 2: binary combinations of base transforms
3. Phase 3: ternary selector or majority combinations
4. Phase 4: nested binary compositions built from earlier successful families
5. Phase 5: residual decomposition using a strong base expression plus a simple correction term

Once a phase finds an exact witness on all support rows, the solver stops searching later phases for that problem.

## Exact-Match Principle

V7 uses a hard rule: a candidate is accepted only if it matches every support example exactly.

There is no soft scoring over support rows. There is no partial credit. There is no preference for a candidate that is "close" unless that candidate becomes useful later as the base part of a residual decomposition.

This exactness requirement is the backbone of the solver.

## Phase 1: Base Search

The solver first asks whether the whole transformation is just one direct byte-level view of the input.

The phase-1 family is:

- `IN`
- `ZERO`
- `SHL1` through `SHL7`
- `SHR1` through `SHR7`
- `ROTL1` through `ROTL7`
- `REV`
- `NOT(...)` applied to each of the above

Important v7 choice:

- `ONES` is intentionally excluded as a direct phase-1 candidate

Interpretation:

- phase 1 checks whether the answer is just one simple transform of the input
- if yes, the solver takes that rule immediately
- if not, the solver does not improvise; it advances to phase 2

What phase 1 is good at:

- pure shifts
- pure rotations
- pure reversal
- direct complement patterns
- simple constants such as all-zero outputs

What phase 1 cannot express:

- combining evidence from multiple views of the input
- selective masking
- residual correction patterns

## Phase 2: Binary Search

If no single transform works, v7 checks whether the rule is a binary combination of two phase-1 views.

The phase-2 family is:

- `XOR(A, B)`
- `AND(A, B)`
- `OR(A, B)`

where `A` and `B` are distinct phase-1 expressions.

Interpretation:

- phase 2 asks whether two simple views are enough
- it still stays shallow: one outer binary operator, no deeper nesting yet

What phase 2 is good at:

- combining a left-shifted and right-shifted view
- masking one simple pattern by another
- merging or cancelling bits from two direct transforms

This is the workhorse phase. On the train set, most solved problems are resolved here.

## Phase 3: Ternary Search

If binary composition still fails, v7 tries a small structured ternary family.

The phase-3 family is:

- `MAJ(A, B, C)`
- `CHOICE(S, T, F)`

where each operand comes from the phase-1 family.

Interpretation:

- `MAJ` expresses per-bit majority behavior
- `CHOICE` expresses per-bit selection: use one value where the selector bit is on and another where it is off

Why this phase exists:

- some puzzles are not just unions or intersections of two direct views
- they behave more like per-bit routing or selection logic

What phase 3 is good at:

- selector-driven bit routing
- majority-like merging of three simple views
- structured per-bit control without deeper nesting

What it still avoids:

- arbitrary three-level symbolic expressions
- open-ended composition depth

## Phase 4: Nested Binary Search

If ternary search fails, v7 allows one more layer of structure, but still in a controlled way.

The phase-4 family is built from:

- one phase-1 expression combined with one phase-2 expression
- or two phase-2 expressions combined together

using one outer binary operator:

- `OR`
- `XOR`
- `AND`

Interpretation:

- phase 4 is not unrestricted expression search
- it is a narrow nested-binary grammar meant to capture the recurring hard-tail motifs in the dataset

Practical meaning:

- the solver first learned useful direct views in phases 1 and 2
- phase 4 asks whether one more controlled composition of those views yields an exact rule

This phase is especially important because many of the harder real train problems live in a repeated family of nested expressions rather than in a wide, arbitrary symbolic space.

## Phase 5: Residual Analysis

If no exact rule from phases 1 through 4 fully matches all support rows, v7 makes one final structured move.

It asks:

- is there a strong base expression that gets close
- and does the remaining mismatch itself follow a simple exact pattern

The residual idea is not vague.

It is exact decomposition:

1. choose a base candidate from an allowed earlier family
2. compare the base output to the true support output row by row
3. compute the mismatch pattern exactly
4. check whether that mismatch is itself one of the allowed simple templates
5. if yes, combine them as `base XOR residual`

The allowed residual families are narrow:

- phase-4 base XOR phase-1 template
- phase-4 base XOR phase-2 template
- phase-2 base XOR phase-2 template

Interpretation:

- phase 5 does not invent a correction term from scratch
- it only accepts a residual if the residual is already recognizable as a simple earlier-family witness

This is the key v7 idea for the hard tail:

- first find a strong structured base
- then explain the leftover error as a simple exact correction

## How V7 Chooses Between Multiple Exact Witnesses

Sometimes several different formulas match all support examples.

V7 breaks ties with a fixed bias:

1. prefer an earlier phase over a later phase
2. within a phase, prefer earlier operator families
3. prefer lower-complexity expressions
4. if still tied, prefer the lexically earlier expression

Conceptually, this means v7 is biased toward the earliest and simplest rule that fully explains the visible examples.

That bias is deliberate. It keeps the solver deterministic and compact.

It is also the main source of the remaining errors: sometimes the simplest support-consistent witness is not the true target-generalizing rule.

## What The Solver Does After Finding A Rule

Once v7 selects a winning witness, it stops searching.

It then:

1. states the final rule
2. applies that rule to the target input
3. emits the target output

If the winning rule is a direct rule from phases 1 through 4, the solver treats it as one exact expression.

If the winning rule is from phase 5, the solver treats it as:

- exact base expression
- exact residual expression
- exact XOR combination

## What V7 Is Optimized For

V7 is optimized for:

- full support-row consistency
- deterministic search order
- compact witness families
- strong performance on the recurring train-set motifs
- traceability of the final rule back to a small symbolic grammar

It is not optimized for:

- human elegance
- broad open-ended discovery
- natural-language plausibility
- exhaustive disambiguation among all possible symbolic aliases

## Why V7 Can Be Highly Effective Without Being Perfect

V7 achieves high accuracy because its rule lattice matches much of the true structure of the task family, especially the late nested and residual motifs.

But its goal is not to prove the unique underlying rule in a global mathematical sense. Its goal is to choose the best witness available under its ordered grammar and tie-breaking policy.

That distinction matters.

When v7 is wrong, it is usually wrong because:

- more than one candidate fits all support rows
- the chosen candidate is earlier or simpler
- that chosen witness does not generalize correctly to the hidden target row

So the main limitation is usually witness selection ambiguity, not lack of search coverage.

## Train-Set Behavioral Summary

In the referenced v7 run, the solver found a witness for every train problem, with most problems solved before residual search.

High-level pattern:

- most problems are solved in phases 1 through 3
- phase 4 captures a large share of the hard but still exact nested rules
- phase 5 handles the remaining structured residual cases
- the remaining errors are alias-selection failures, not complete search failures

This is the practical lesson for prompt or trace design:

- imitate the ordered search policy
- imitate the exactness requirement
- imitate the simplicity bias
- treat residuals as exact mismatch decompositions, not intuition

## Minimal Mental Model

If you want one compact summary of the v7 strategy, it is this:

1. Try one simple view of the input.
2. If that fails, try combining two simple views.
3. If that fails, try a small ternary selector family.
4. If that fails, try one controlled extra layer of binary composition.
5. If that still fails, treat the best structured near-match as a base and ask whether the remaining mismatch is itself a simple exact pattern.
6. Choose the earliest, simplest exact witness.
7. Apply it directly to the target.

That is the v7 brute-force solver's actual process strategy.
