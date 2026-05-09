# Phase 2: Match Semantics and Feature Extraction

## Goal

Define the exact visible evidence that drives reranking, and make scheduler, renderer, and LLM renderer agree on match semantics.

## Scope

- Correct match semantics in renderers.
- Add reusable visible-diff analysis helpers.
- Define the raw scheduler feature vector from visible evidence.

## Must Be True Before Coding

- Current tests that treat stable `Diff == 1` as a match must be rewritten first.
- The scheduler must not invent evidence that is not rendered.
- Feature extraction must handle arbitrary numbers of examples deterministically.

## Test-First Sequence

1. Rewrite `tests/test_renderer.py` for corrected match semantics.
2. Rewrite `tests/test_llm_renderer.py` for corrected match semantics.
3. Add targeted tests for visible feature extraction helpers.
4. Run only those tests and confirm failure:

```sh
uv run --frozen pytest references/tonghuikang/ollama_procedural/tests/test_renderer.py references/tonghuikang/ollama_procedural/tests/test_llm_renderer.py references/tonghuikang/ollama_procedural/tests/test_candidates.py
```

## Required Test Coverage

### Match Semantics

- Full-match bits count only positions where `Diff == 0` for all example rows.
- Partial-match bits count only positions with strong but not perfect `Diff == 0` support.
- Stable `Diff == 1` positions are not reported as full or partial matches.

### Feature Extraction

These features are not standalone diagnostics. At each step, the scheduler will compute them separately for every ready visible candidate from that candidate's rendered diff columns. The resulting per-candidate feature vector becomes the input to the packed reranker score in Phase 3.

For each visible diff column, tests must cover computation of:

- `z_b`: number of example rows with diff bit `0`
- `N`: example count
- row Hamming weights
- derived values:
  - `full_bits`
  - maximal zero-diff blocks with `min_rows = 2` and `min_bits = 3`
  - `largest_partial_block_area`
  - `largest_partial_block_rows`
  - `largest_partial_block_bits`
  - `sum_partial_block_areas`
  - `exact_rows`
  - `near_rows_1`
  - `near_rows_2`

For this phase, a partial-support block means a maximal zero-diff submatrix inside one visible diff column. Partial-support features are block-based, not just per-bit frequency counts.

### Secondary Columns

- Secondary diff columns aggregate deterministically.
- Secondary block features aggregate by sum.
- Empty secondary-column sets are handled as zero-valued features.
- Unknown target rows do not affect example-row feature computation.

### How Phase 2 Feeds Reranking

- For one scheduler step, build the visible packet for each ready candidate.
- Extract the primary-column features from that candidate's `Diff_OUT` column.
- Extract aggregated secondary-column features from that candidate's other visible diff columns.
- Store the resulting feature vector on the candidate for Phase 3 scoring.
- Do not choose a winner in this phase; this phase only guarantees that every ready candidate can be converted into deterministic ranking features.

## Implementation Tasks

1. Factor visible diff analysis into shared helper(s) usable by scheduler and renderers.
2. Replace current renderer logic that treats stable ones as match bits.
3. Define the visible scheduler feature vector using only rendered columns, with explicit mapping from visible diff columns to per-candidate ranking features, including maximal partial-support block summaries.
4. Keep raw feature values inspectable for debugging and tests.

## Exit Criteria

- Match semantics are consistent across renderer, LLM renderer, and scheduler helpers.
- Visible feature extraction is deterministic for any example count.
- The system can compute scheduler-ready feature vectors from rendered evidence.

## Explicit Deferrals

- No packed scalar score yet.
- No ready-set winner selection yet.
- No generator cutover yet.
