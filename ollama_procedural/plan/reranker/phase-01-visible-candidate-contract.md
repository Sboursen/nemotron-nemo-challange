# Phase 1: Visible Candidate Contract

## Goal

Introduce a first-class visible step-candidate layer that sits above the execution DAG and can represent fused unary-not candidates such as `NOT_SHL_6` and `NOT_ROTL_2`.

## Scope

- Add scheduler-facing visible candidate data structures.
- Add frontier construction helpers.
- Add immediate unary `NOT(child)` fusion for visible candidates only.
- Extend negative-vocabulary planning to include fused unary-not forms.

## Must Be True Before Coding

- Tests define the visible candidate contract before any implementation changes.
- The execution DAG remains unchanged in this phase.
- No score logic is introduced yet beyond placeholders needed by tests.

## Test-First Sequence

1. Add or rewrite targeted tests for visible frontier construction.
2. Add or rewrite tests for fused label generation.
3. Add or rewrite tests for consumed-node behavior.
4. Add or rewrite tests for negative vocabulary eligibility.
5. Run only those tests and confirm failure:

```sh
uv run --frozen pytest references/tonghuikang/ollama_procedural/tests/test_candidates.py references/tonghuikang/ollama_procedural/tests/test_generator_v2.py
```

## Required Test Coverage

### Visible Frontier Construction

- Ready raw unary nodes still appear as direct visible candidates.
- Ready `NOT(child)` patterns produce a fused visible candidate when `child` is a single supported unary op.
- A fused candidate may coexist with its direct child candidate only when the exact direct child expression is also its own unresolved on-formula operation elsewhere in the formula.
- Fused candidate labels are deterministic:
  - `NOT`
  - `NOT_SHL_6`
  - `NOT_SHR_1`
  - `NOT_ROTL_2`
  - `NOT_ROTR_5`
- Unsupported patterns do not fuse.

### Consumed-Node Behavior

- Selecting a direct visible candidate consumes one DAG node.
- Selecting a fused visible candidate consumes both the child node and the wrapping `NOT` node.
- A consumed child/wrapper pair must not reappear in later ready sets.
- Once a visible candidate expression has been materialized as a step, that exact visible candidate must not appear again, even if the underlying expression occurs multiple times.
- A distinct direct expression may still appear later if it was never materialized as a step.

### Positive / Negative Eligibility

- On-formula visible candidates may be fused.
- Off-formula negatives may also be fused unary-not forms.
- Negative candidates come from the current visible frontier after removing already materialized expressions and current positive/on-formula candidates.
- Duplicate labels are excluded across preferred, positive, and negative candidates.

## Implementation Tasks

1. Introduce a visible candidate model with fields like:
   - `label`
   - `values`
   - `operator`
   - `amount`
   - `is_on_formula`
   - `consumed_node_ids`
   - `source_node_ids`
2. Add helper(s) that derive a visible frontier from the current processed-node set.
3. Implement immediate unary `NOT(child)` fusion for supported child operators.
4. Extend negative generation design so fused unary-not forms are part of the current visible-frontier vocabulary.
5. Keep all logic deterministic and stable under repeated runs.

## Exit Criteria

- The code can derive visible step candidates independently from raw DAG traversal order.
- Fused unary-not visible candidates exist as real schedulable candidates.
- Positives and negatives can both include fused unary-not forms.
- The visible frontier can enumerate all unresolved on-formula next operations for a step.

## Explicit Deferrals

- No final score computation yet.
- No generator cutover yet.
- No renderer/LLM renderer match-semantics rewrite yet.
