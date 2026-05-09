# Phase 3: Packed Score and Ready-Set Ranking

## Goal

Turn the visible feature vector into a deterministic packed integer score and use it to rank the full ready set of visible candidates.

## Scope

- Add score-vector construction.
- Add mixed-radix packing.
- Add deterministic ready-set winner selection.
- Cut negative generation over to the visible-candidate layer.

## Must Be True Before Coding

- The raw feature vector is already tested and trusted.
- The winner must be derivable from visible columns alone.
- The packed score must be strictly equivalent to lexicographic ordering.

## Test-First Sequence

1. Add tests for lexicographic ordering vs packed score ordering.
2. Add tests for tie-breaking by lower `node_id` or stable visible-candidate key.
3. Add tests for ready-set ranking over mixed direct and fused candidates.
4. Add tests for negative-vocabulary ordering and exclusions.
5. Run the targeted tests and confirm failure:

```sh
uv run --frozen pytest references/tonghuikang/ollama_procedural/tests/test_candidates.py references/tonghuikang/ollama_procedural/tests/test_generator_v2.py
```

## Required Test Coverage

### Packed Score

- Bases are computed from explicit feature bounds.
- Packing preserves the intended priority ordering exactly.
- Larger primary full-match support always dominates lower-priority features.
- Exact score ties fall through deterministically to `consumed_node_ids`, then visible `label`.

### Ready-Set Ranking

- The scheduler considers all visible ready candidates, not the next DAG node only.
- Preferred winner is the highest packed score.
- Remaining visible on-formula candidates become positive contrasts.
- All unresolved on-formula next operations are shown as visible candidates.
- Negative candidates are selected from the current visible frontier only when the on-formula candidate count is smaller than 3.

### Fused Candidate Ranking

- Fused unary-not candidates can outrank direct candidates when their visible evidence is stronger.
- Fused candidates compare fairly against direct candidates under the same feature vector schema.

## Proposed Ranking Vector

For each scheduler step:

1. collect the full ready set of visible candidates,
2. build or reuse the Phase 2 feature vector for each candidate,
3. pack each candidate's vector into one integer score,
4. rank the ready set by that packed score, and
5. choose the highest-scoring candidate as the preferred candidate for the step.

First-pass recommended vector:

```text
(
  primary_full_bits,
  largest_primary_partial_block_area,
  largest_primary_partial_block_rows,
  largest_primary_partial_block_bits,
  sum_primary_partial_block_areas,
  secondary_full_bits_total,
  secondary_partial_block_area_total,
  primary_exact_rows,
  primary_near_rows_1,
  primary_near_rows_2
)
```

Notes:

- `primary` refers to the main evidence column for the candidate, expected to be `Diff_OUT` in the first pass.
- `secondary` refers to other rendered visible comparison columns such as `Diff_<previous step>`.
- Partial support is represented by maximal zero-diff blocks with `min_rows = 2` and `min_bits = 3`, not by a simple per-bit partial count.
- Exact score ties are broken outside the packed score by `consumed_node_ids`, then visible `label`.
- The scheduler must sort by this vector only after it has been extracted from the same visible evidence shown to the LLM for that candidate.

## Implementation Tasks

1. Add score-vector builder(s) for visible candidates.
2. Add mixed-radix base calculation from feature bounds.
3. Add packed integer scoring for one candidate at a time from its extracted feature vector.
4. Add deterministic ready-set reranker that returns:
   - preferred candidate
   - positive contrasts
   - negative contrasts
5. Move negative generation to the current visible-frontier vocabulary, including fused unary-not forms.

## Exit Criteria

- A single integer score can sort the ready set exactly as intended.
- Visible candidate ranking replaces fixed DAG-order preference.
- Positive and negative candidate lists both come from the visible-candidate world.
- Exact visible expressions that already became steps do not re-enter later ready sets.

## Explicit Deferrals

- No end-to-end generator artifact rewiring yet.
- No prompt/trace verification yet.
