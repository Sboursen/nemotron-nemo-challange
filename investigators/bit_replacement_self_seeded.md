# Bit Replacement Self-Seeded Investigator

## Purpose

`investigators/bit_replacement_self_seeded.py` is an offline investigator for the `bit_manipulation` category.

It is not a runtime solver. It is a discovery tool for answering questions like:

- Which output bits are already expressible with very small primitive formulas?
- At what exact operator cost does each bit first become solvable?
- Which formulas fit the training examples for a bit?
- Which of those formulas also predict the correct query bit?
- Which exact formulas and higher-level templates recur across problems?

The goal is to build a clean dictionary of local bit formulas and composition patterns that can later inform better solver design.

## Why "Self-Seeded"

The investigator is called `self_seeded` because it does not depend on Tong's stage-1 selected rule vector.

It does not use:

- Tong's `default 1` locations
- transformed byte views
- hint offsets
- ternary operators

Instead, it starts from a primitive boolean basis and builds formulas by exact operator cost. A bit is considered unresolved only if no formula of lower cost has explained it yet.

## Primitive Search Space

The current implementation searches over this basis.

Atoms, cost `0`:

- `I0..I7`
- `C0`
- `C1`

Unary operators:

- `NOT`

Binary operators:

- `AND`
- `OR`
- `XOR`

The total formula cost is the number of operators in the expression tree.

Examples:

- `I3` has cost `0`
- `NOT(I7)` has cost `1`
- `OR(I1, I2)` has cost `1`
- `NOT(AND(I0, I6))` has cost `2`
- `AND(OR(I1, I2), NOT(I7))` has cost `3`

## High-Level Workflow

For each problem:

1. Load the examples, query, and gold answer.
2. Build exact-cost formula catalogs from cost `0` up to `max_cost`.
3. For each output bit `0..7`:
   - compute that bit's target training column from the examples
   - look up which semantic formula signatures match the column
   - separate matching formulas that predict the correct query bit from those that predict the wrong query bit
   - determine the bit's earliest fit cost and earliest correct cost
4. Aggregate per-bit results into a per-problem report.
5. Aggregate per-problem reports into run-level positive and negative dictionaries.

## Semantic-First Search

The implementation is built around semantic deduplication.

Each generated formula is reduced to a semantic signature:

- `train_mask`: the formula's output across the training examples
- `query_bit`: the formula's output on the query

This is stored as:

- `(train_mask, query_bit)`

This matters because many syntactically different formulas behave identically on a given problem. The investigator collapses those into one semantic bucket while still keeping representative witness expressions.

## Data Structures

### `Expr`

AST node for one formula.

Fields:

- `op`: operator name or `ATOM`
- `args`: child nodes
- `atom`: atom name for atomic nodes

### `SemanticState`

Represents one semantic signature bucket.

Fields:

- `train_mask`
- `query_bit`
- `witness`: canonical representative expression for this bucket
- `raw_count`: how many raw formulas collapsed into this bucket
- `sample_exprs`: bounded sample of raw formula strings from this bucket

### `StageCatalog`

Represents one exact-cost catalog.

Fields:

- `cost`
- `states`: mapping from `(train_mask, query_bit)` to `SemanticState`
- `generated_candidates`: number of candidate formulas attempted before semantic collapse

Derived field:

- `unique_signatures`: number of surviving semantic states in the catalog

## Exact-Cost Dynamic Programming

The search uses exact-cost dynamic programming.

### Cost 0

`build_stage_zero(problem)` creates semantic states for:

- `I0..I7`
- `C0`
- `C1`

### Cost k > 0

`build_next_stage(prior, cost, n_examples)` builds all formulas of exact cost `k` by:

1. applying `NOT` to every witness in the cost `k - 1` catalog
2. combining catalogs whose costs satisfy:

`left_cost + right_cost + 1 = k`

using binary ops `AND`, `OR`, and `XOR`

### Duplicate Avoidance by Construction

The generator avoids many structural duplicates before semantic dedup.

Implemented rules:

- commutative ops use canonical child ordering
- when `left_cost == right_cost`, binary generation only uses pairs with `j >= i`
- `NOT(NOT(x))` is not generated
- trivial identities are skipped, for example:
  - `AND(x, C0)`
  - `AND(x, C1)`
  - `OR(x, C0)`
  - `OR(x, C1)`
  - `XOR(x, C0)`
  - `XOR(x, C1)`
  - `AND(x, x)`
  - `OR(x, x)`
  - `XOR(x, x)`
  - `AND(x, NOT(x))`
  - `OR(x, NOT(x))`
  - `XOR(x, NOT(x))`

These rules keep the raw search smaller, but semantic dedup is still the main compression mechanism.

## Bit Analysis Logic

Once catalogs are built for a problem, each output bit is analyzed independently.

For one bit:

1. Extract the bit's target output column from the examples.
2. Convert that column to `target_mask`.
3. Read the gold query bit from the problem answer.
4. For each cost catalog:
   - look for signature `(target_mask, gold_query_bit)`
   - look for signature `(target_mask, 1 - gold_query_bit)`
5. Record which costs have any fits at all, and which costs have correct fits.

Because the semantic signature includes only one query bit, there are at most two fitting signatures for a given target column at a given cost:

- one with query prediction `0`
- one with query prediction `1`

## Status Meanings

Each bit receives one of four statuses.

### `unsolved`

No formula up to `max_cost` fits the target training column.

### `fit_but_wrong_query`

At least one formula fits the training column, but all fitting formulas predict the wrong query bit.

### `solved_unambiguous`

At least one formula fits the training column and predicts the correct query bit, and no fitting formula predicts the opposite query bit.

### `solved_ambiguous`

At least one fitting formula predicts the correct query bit, but there is also at least one fitting formula that predicts the wrong query bit.

This means the bit is solvable under the searched formula family, but the examples do not uniquely determine the query prediction.

## Witness Terminology

Several witness fields appear in the logs.

### `correct_witnesses`

Sample raw formulas from the correct semantic bucket for that cost.

These formulas:

- fit the training column
- predict the correct query bit

### `canonical_witnesses`

The canonical representative for the correct semantic bucket at that cost.

Current implementation detail:

- this is the best witness chosen by `expr_sort_key`
- it is not a fully rewritten algebraic normal form
- it is one preferred structural representative for that semantic bucket

### `minimal_correct_witnesses`

The `correct_witnesses` from the earliest cost where a correct fit exists.

### `minimal_correct_canonical`

The canonical representative from the earliest cost where a correct fit exists.

This is what contributes to the run-level formula dictionary.

### `minimal_wrong_query_witnesses`

The `wrong_query_witnesses` from the earliest cost where a wrong-query fit exists.

These formulas fit the training column exactly but predict the wrong query bit.

### `minimal_wrong_query_canonical`

The canonical representative from the earliest cost where a wrong-query fit exists.

This contributes to the run-level negative dictionary.

### `wrong_query_witnesses`

Sample raw formulas that fit the training column but predict the wrong query bit.

These are useful for diagnosing ambiguity.

### `fit_witnesses_sample`

Combined sample of both correct and wrong-query fitting formulas at that cost.

## Output Files

By default the investigator writes to:

`investigations/bit_replacement_self_seeded/<timestamp>/`

If `--output-dir` is provided, that path is used instead.

### `summary.json`

Run-level overview.

Contains:

- `run_dir`
- `max_cost`
- `total_problems`
- `fully_solved_by_cost_counts`
- `bit_status_counts`
- `minimal_correct_cost_counts`
- `minimal_wrong_query_cost_counts`
- `top_formulas`
- `top_templates`
- `top_negative_formulas`
- `top_negative_templates`

### `formula_dictionary.json`

Counts of exact `minimal_correct_canonical` formulas across all analyzed bits.

Example:

```json
{
  "C1": 4,
  "NOT(I7)": 1,
  "OR(I1, I2)": 1,
  "NOT(AND(I0, I6))": 1
}
```

### `template_dictionary.json`

Counts of generalized formula templates across all analyzed bits.

Concrete input indices are replaced by placeholders in order of first appearance.

Examples:

- `NOT(I7)` -> `NOT(A)`
- `OR(I1, I2)` -> `OR(A, B)`
- `NOT(AND(I0, I6))` -> `NOT(AND(A, B))`

### `negative_formula_dictionary.json`

Counts of exact `minimal_wrong_query_canonical` formulas across all analyzed bits.

These are deceptive formulas that fit the training examples but predict the wrong query bit.

### `negative_template_dictionary.json`

Counts of generalized templates for `minimal_wrong_query_canonical` formulas across all analyzed bits.

This is the template-level view of the negative dictionary.

### `raw/per_problem.jsonl`

Compact one-line-per-problem index for quick scanning and aggregation.

Each line contains only the headline fields:

- `id`
- `fully_solved_by_cost`
- `minimal_problem_cost`
- `unsolved_bits_after_max_cost`
- `bit_status_counts`
- `num_bits_first_solved_at_cost`

### `problems/<problem_id>.json`

Full detailed report for one problem.

Contains:

- problem metadata
- examples
- per-cost catalog sizes
- problem-level summary
- detailed per-bit reports

Each bit report contains:

- `bit`
- `target_train_column`
- `gold_query_bit`
- `minimal_cost`
- `minimal_correct_cost`
- `minimal_wrong_query_cost`
- `status`
- `query_predictions_among_fits`
- `minimal_correct_witnesses`
- `minimal_correct_canonical`
- `minimal_wrong_query_witnesses`
- `minimal_wrong_query_canonical`
- `costs`

Each `costs[k]` block contains:

- `generated_candidates`
- `unique_signatures`
- `fit_signature_count`
- `fit_raw_formula_count`
- `fit_query_predictions`
- `fit_witnesses_sample`
- `correct_signature_count`
- `correct_raw_formula_count`
- `correct_witnesses`
- `canonical_witnesses`
- `wrong_query_signature_count`
- `wrong_query_raw_formula_count`
- `wrong_query_canonical`
- `wrong_query_witnesses`

## Command-Line Usage

Run all bit-manipulation problems with default `max_cost = 4`:

```bash
uv run investigators/bit_replacement_self_seeded.py
```

Run a single problem:

```bash
uv run investigators/bit_replacement_self_seeded.py --problem-id 021ed764
```

Run a subset:

```bash
uv run investigators/bit_replacement_self_seeded.py --limit 25
```

Change maximum formula cost:

```bash
uv run investigators/bit_replacement_self_seeded.py --max-cost 5
```

Choose an explicit output directory:

```bash
uv run investigators/bit_replacement_self_seeded.py \
  --problem-id 021ed764 \
  --output-dir investigations/bit_replacement_self_seeded/smoke-021ed764
```

## Interpreting Results

### `minimal_cost` vs `minimal_correct_cost`

- `minimal_cost` = earliest cost where any fitting formula exists, regardless of query prediction
- `minimal_correct_cost` = earliest cost where a fitting formula also predicts the gold query bit

These differ when the first fitting formulas only explain the examples but fail on the query.

### `minimal_wrong_query_cost`

`minimal_wrong_query_cost` is the earliest cost where at least one formula fits the training column but predicts the wrong query bit.

This is the negative analogue of `minimal_correct_cost`.

### Ambiguity

If `query_predictions_among_fits` is:

- `[]`: no fitting formulas found
- `["0"]` or `["1"]`: fitting formulas agree on the query bit
- `["0", "1"]`: the examples are ambiguous under the searched family

### Problem-Level Solvability

`fully_solved_by_cost` is the earliest cost `k` such that every one of the 8 output bits has at least one correct witness at cost `<= k`.

If some bits never receive a correct witness up to `max_cost`, then:

- `fully_solved_by_cost` is `null`
- those bit indices appear in `unsolved_bits_after_max_cost`

## Relationship to Tong's Investigator

Tong's existing `investigators/bit_manipulation.py` is a whole-byte transform investigator.

This self-seeded investigator is different.

Tong's investigator:

- searches whole-byte transforms like identity, rotate, shift, and NOT variants
- combines whole-byte transformed views with byte-level boolean operators
- returns the first full-problem rule it finds

This self-seeded investigator:

- works bit-by-bit
- uses only primitive local formulas
- organizes search by exact operator cost
- keeps witness families rather than just first-hit solutions
- is designed to build a formula dictionary, not just solve individual cases

## Current Limitations

The current implementation intentionally keeps the search narrow and analyzable.

Limitations:

- no ternary operators
- no transformed-byte views
- no hint offsets
- no cross-bit joint reasoning
- canonical witnesses are preferred representatives, not fully minimized algebraic normal forms
- sample witness lists are capped by `MAX_WITNESS_SAMPLES`

Also note that this is an offline analysis harness.

It uses the gold answer to decide whether a fitting formula is correct for the query. That makes it useful for research, but not directly usable as an inference-time stopping rule.

## Why This Investigator Exists

This tool is meant to answer a narrower and more diagnostic question than Tong's whole-byte search:

"What are the smallest primitive formulas and recurring composition patterns that can explain individual output bits?"

That makes it useful for:

- measuring per-bit complexity
- identifying ambiguous bits
- identifying patterns hidden by heuristic fallback rules
- extracting exact formulas and templates for a reusable dictionary
- informing future solver or investigator designs

## Suggested Next Analyses

After running the investigator on many problems, the most useful follow-up analyses are:

- inspect `top_formulas` and `top_templates`
- compare formula families by first-success cost
- identify bits that remain `fit_but_wrong_query` or `unsolved`
- compare self-seeded results against Tong-seeded or view-guided methods
- study which templates recur in weak categories of the competition data
