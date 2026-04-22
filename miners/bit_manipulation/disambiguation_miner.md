# Bit-Manipulation Disambiguation Miner

## Purpose

This miner exists to answer a narrow question:

- when the primitive early-stop bit search finds both a correct candidate and a wrong-query competitor, what non-gold signals can help us rank the correct candidate higher?

The project already established that primitive exact-cost search is expressive enough to cover the bit-manipulation tasks. The remaining issue is disambiguation, not formula discovery.

So the miner is designed as an offline analysis tool that learns from ambiguous cases rather than a runtime solver.

## Core Framing

The primitive search gives us:

- at least one candidate that fits the training examples and predicts the correct query bit
- sometimes one or more candidates that fit the training examples but predict the wrong query bit

That means the missing capability is a disambiguation layer.

This layer should not try to rediscover the gold answer directly. Instead, it should use structural signals available at inference time to reject or down-rank wrong-query competitors.

## Why We Mine From Early-Stop Outputs

We use the early-stop investigator output as the source artifact because it best matches the shape of a practical solver:

- it only inspects stages until each bit first becomes solvable
- it preserves whether wrong-query competitors appear at the same stage or an earlier stage
- it already records enough witness information to rebuild candidate sets for ambiguous bits

This avoids mining on late-arriving ambiguity that would never be seen by a stop-early solver.

## Ambiguity Types

The miner keeps the two ambiguity types separate:

1. `same_stage`
- the winning correct candidate and a wrong-query competitor appear at the same cost
- this is primarily a ranking / tie-break problem

2. `earlier_stage`
- a wrong-query competitor appears at a lower cost than the first correct candidate
- this is primarily a premature-commit / veto problem

The two buckets are intentionally preserved in the artifacts because the eventual runtime logic may need different rules for each.

## Label Policy

For one ambiguous bit, we treat:

- all correct candidates at the winning stage as positives
- all wrong-query candidates at the earliest wrong-query stage as negatives

This is a deliberate design choice.

We are not trying to recover one uniquely preferred symbolic formula. We are trying to rank any correct candidate above any wrong-query competitor.

So the primary evaluation question is:

- is the top-ranked candidate positive?

## Why We Use Canonical Formulas, Not Raw Witness Strings

The investigator often stores several raw witnesses for the same candidate behavior. If we use raw strings directly, the miner overweights easy syntactic rewrites.

So the miner currently works at the canonical-formula level:

- formulas are parsed
- normalized into a canonical display form
- templates and operand sets are derived from the parsed tree

This gives cleaner supervision while still keeping the formula structure visible for neighbor comparison.

We intentionally did not jump all the way to semantic buckets yet. Semantic buckets are a better long-term label unit, but canonical formulas are the better first implementation because they are simple, stable, and still let us compare explicit formulas with neighboring solved bits.

## Why We Use Unambiguous Bits As Anchors

When a bit is ambiguous, the most natural in-problem source of extra signal is the set of already-solved, unambiguous bits in the same problem.

Those anchor bits let us ask questions like:

- does this candidate reuse operands seen in clean bits?
- does it share a template with other solved bits?
- does it share the same top-level operator family?
- does it agree with local neighboring solved bits more than the competitor does?

This matches the broader project direction: use local brute-force search to generate candidates, then use structure and cross-bit consistency to disambiguate.

## First-Pass Feature Set

The current miner uses only transparent, hand-built anchor features:

- `shared_template_anchor_bits`
- `shared_top_op_anchor_bits`
- `shared_operand_anchor_bits`
- `shared_operand_total_occurrences`
- `neighbor_operand_overlap`
- `neighbor_template_match`
- `anchor_count`
- `operand_count`
- `is_atom`
- `is_composite`
- `is_constant`
- `is_input_atom`

These are intentionally modest. The goal of the first pass is to produce analyzable artifacts, not to claim final solver quality.

## Ranking Policy

The current ranking function is deliberately simple and explicit.

Candidates are sorted by a lexicographic score favoring:

1. more template reuse with anchors
2. more top-op reuse with anchors
3. more anchor-bit operand overlap
4. more neighbor-template support
5. more neighbor-operand support
6. more total shared operand occurrences
7. composite formulas over atoms
8. cheaper formulas
9. shorter canonical form

This should be viewed as a baseline scoring rule, not as the final disambiguation logic.

## Artifact Design

The miner writes four artifact files:

1. `summary.json`
- run-level counts and heuristic performance summaries

2. `problem_index.jsonl`
- one row per problem
- records how many ambiguous bits exist and whether the current top-1 heuristic resolves them all

3. `ambiguous_bits.jsonl`
- one row per ambiguous bit
- includes anchor bits, positive candidates, negative candidates, and the chosen top candidate

4. `candidate_pairs.jsonl`
- one row per positive-vs-negative pair
- includes feature deltas for pairwise mining and later rule induction

This split keeps the miner useful for both manual EDA and later scripted learning / heuristic extraction.

## Why We Ignored `data/test.csv`

We initially considered using `data/test.csv` as a held-out evaluation set. That file currently contains only three rows, so it is not useful as a real evaluation split.

The decision was:

- ignore `data/test.csv`
- mine directly from the existing train-side ambiguity artifacts
- later create procedural held-out bit-manipulation problems if we need a stronger evaluation set

This is feasible for bit manipulation because procedural generation is possible in this category.

## Folder Placement Decision

This tooling lives under:

- `miners/bit_manipulation/`

The reason is that the code is not a runtime reasoner and not just a passive investigation script. It actively constructs supervision rows, feature deltas, and heuristic evaluations for downstream disambiguation-rule mining.

So `miners/` is a better conceptual home than `reasoners/`, `investigators/`, or a generic `utilities/` folder.

## Current Scope

The first implementation is intentionally scoped to:

- loading the early-stop run
- extracting ambiguous bits
- constructing positive and negative candidate sets
- computing anchor-based structural features
- producing a transparent baseline ranking result

It does not yet:

- learn weights automatically
- use Tong’s full trace text as features
- reconstruct byte-level transforms directly
- build semantic candidate buckets beyond canonical formulas

## Expected Next Steps

The next development steps should be:

1. Run the miner on the full early-stop artifact set.
2. Analyze `candidate_pairs.jsonl` for repeated positive-over-negative feature wins.
3. Separate mined heuristics by ambiguity type:
   - same-stage tie-break rules
   - earlier-stage veto rules
4. Add stronger cross-bit features, especially:
   - repeated operand motifs across multiple bits
   - richer neighboring-bit agreement
   - optional Tong-style transform-family hints
5. Promote the best-performing rules into a more solver-like disambiguation layer.

## Guiding Principle

The miner is based on one central decision:

- do not search for more formulas
- search for reasons to trust one candidate over another

That is the actual bottleneck in the current primitive-search regime.
