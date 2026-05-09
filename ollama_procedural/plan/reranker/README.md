# Ollama Procedural Reranker Plan

This directory breaks the reranker and scheduler redesign into phased, test-driven execution.

## Goal

Replace fixed DAG-order hint selection with an explainable reranker that:

1. scores only the same visible evidence shown to the LLM,
2. packs a deterministic feature vector into one integer score,
3. allows fused visible candidates like `NOT_SHL_6` and `NOT_ROTL_2`, and
4. keeps execution semantics grounded in the existing formula AST and evaluation DAG.

## Non-Negotiable Rules

1. The preferred candidate must be explainable from the visible packet alone.
2. Hidden formula-aware boosts are not allowed in the score.
3. The execution DAG remains the semantic source of truth unless a later phase explicitly replaces it.
4. The scheduler may operate on visible step candidates that map to one or more DAG nodes.
5. Immediate unary inversion fusion is allowed for visible candidates: `NOT(IN)`, `NOT_SHL_k`, `NOT_SHR_k`, `NOT_ROTL_k`, `NOT_ROTR_k`.
6. Arbitrary `NOT(subtree)` fusion is out of scope for the first pass.
7. Match semantics must be consistent across scheduler, renderer, and LLM renderer.
8. `Diff == 0` means match. Stable `Diff == 1` is not a match.
9. All possible on-formula next operations are shown as visible candidates at each LLM-scored step; negatives are used only if that set is smaller than 3.
10. Once a visible candidate has been materialized as a step, that exact visible expression must not be shown again in later steps.
11. The final step skips the LLM and only shows the visible table plus the application of the found formula.
12. Every phase is TDD-first and shippable on its own.

## Architecture Direction

Use two layers:

1. Execution layer.
   - Existing `formula.py`, `dag.py`, and `evaluator.py` stay semantically correct.
   - DAG nodes still represent actual formula operations.

2. Visible step-candidate layer.
   - Scheduler, reranker, renderer, and LLM packet operate on visible candidates.
   - A visible candidate may consume one DAG node or a short linear chain.
   - Example: `NOT(SHL_6(IN))` remains two execution nodes but can appear as one visible candidate `NOT_SHL_6`.
   - Direct and fused visible candidates may coexist when the exact direct expression is also its own unresolved on-formula operation elsewhere in the formula.
   - Visible candidate identity is the exact rendered expression key, not just the underlying DAG node ids.

## Scoring Direction

The scheduler will compute a visible-evidence feature vector, then pack it into one integer using mixed-radix encoding.

Core shape after inversion normalization:

```text
V(candidate) = (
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

- The exact vector may include extra diagnostics during rollout, but sorting must remain lexicographic in spirit.
- The raw vector must be kept for tests and debugging.
- The packed integer is only the operational sort key.
- Exact ties are broken deterministically by `consumed_node_ids`, then visible `label`.

## Required Test Commands

Use these commands throughout the reranker work:

```sh
uv run --frozen pytest references/tonghuikang/ollama_procedural/tests
uv run --frozen ruff format references/tonghuikang/ollama_procedural/*.py references/tonghuikang/ollama_procedural/tests/*.py
uv run --frozen ruff check references/tonghuikang/ollama_procedural/*.py references/tonghuikang/ollama_procedural/tests/*.py
```

Add targeted pytest paths per phase before running the full suite.

## Phase Order

1. `phase-01-visible-candidate-contract.md`
2. `phase-02-match-semantics-and-feature-extraction.md`
3. `phase-03-packed-score-and-ready-set-ranking.md`
4. `phase-04-generator-renderer-cutover.md`
5. `phase-05-hardening-and-evaluation.md`

## Cross-Phase Invariants

- The chosen preferred candidate must always be present in the rendered packet.
- The score must be derived only from columns visible in that packet.
- Fused visible candidates must preserve deterministic labels and deterministic consumed-node behavior.
- Positive and negative candidate vocabularies must both allow fused unary-not forms.
- Negative candidates come from the current visible frontier after positive/on-formula exclusions.
- The scheduler must remain deterministic under ties.
- Existing formula parsing and in-process evaluation semantics must remain correct.

## Deliverables At Completion

- A ready-set scheduler based on visible candidates rather than raw DAG post-order.
- Deterministic packed integer reranker score.
- Renderer and LLM renderer using the same corrected match semantics as the scheduler.
- Support for fused positive and negative candidates such as `NOT_SHL_6` and `NOT_ROTL_2`.
- Regression tests covering frontier construction, score ordering, fused candidate consumption, and end-to-end generator behavior.
