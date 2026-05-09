# Phase 4: Generator and Renderer Cutover

## Goal

Cut `generator_v2.py`, `renderer.py`, and `llm_renderer.py` over to the visible-candidate reranker so the chosen preferred candidate exactly matches the rendered evidence and LLM-visible packet.

## Scope

- Rewrite `generate_cot_v2()` scheduling loop around visible candidates.
- Render fused candidates directly.
- Ensure preferred, positives, and negatives all come from the reranker output.

## Must Be True Before Coding

- Visible candidate construction and packed scoring are already green in isolation.
- Rendered labels and rendered values must match the candidate actually scored.
- Step numbering may change if the preferred order changes; tests must not lock in obsolete DAG post-order assumptions.

## Test-First Sequence

1. Rewrite generator tests to assert preferred candidate selection comes from reranker output.
2. Add tests for fused visible candidates appearing in rendered packets.
3. Add tests that selected fused candidates consume multiple underlying DAG nodes.
4. Add tests for end-to-end mocked LLM generation under the new scheduler.
5. Run targeted tests and confirm failure:

```sh
uv run --frozen pytest references/tonghuikang/ollama_procedural/tests/test_generator_v2.py references/tonghuikang/ollama_procedural/tests/test_renderer.py references/tonghuikang/ollama_procedural/tests/test_llm_renderer.py
```

## Required Test Coverage

### Generator Behavior

- No fixed `for node in dag` preference remains.
- Ready-set selection chooses the highest-scoring visible candidate.
- Selected fused candidates update processed state correctly.
- Previously rendered steps still appear as previous visible steps in later packets.
- The exact visible expression chosen in an earlier step is not rendered again as a later candidate.
- The last step skips the LLM and ends with the visible table plus formula application.

### Rendering Behavior

- Preferred candidate label matches the reranker winner.
- Positive candidates exclude the preferred candidate.
- Negative candidates can include fused unary-not labels.
- Current-state and candidate tables remain deterministic.

### Prompt Alignment

- The LLM packet contains exactly the candidate labels and tables used by the reranker.
- No hidden score-only candidates exist.

## Implementation Tasks

1. Replace the fixed-order scheduling block in `generate_cot_v2()` with a visible-ready-set loop.
2. Track processed DAG node ids through `consumed_node_ids` from the chosen visible candidate.
3. Update `previous_steps_rendered` logic so fused steps store the displayed candidate values.
4. Update clean and LLM renderers to operate on visible candidates directly.
5. Skip the LLM on the final step while preserving deterministic table output.
6. Keep existing prompt-loading and response-validation behavior intact for non-final steps.

## Exit Criteria

- The generator chooses preferred candidates from the reranker, not DAG order.
- Rendered step packets are faithful to the same visible evidence used for ranking.
- Mocked end-to-end tests pass under the new scheduler.

## Explicit Deferrals

- No large prompt-redesign work.
- No arbitrary subtree fusion.
