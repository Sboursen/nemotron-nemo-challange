# Phase 5: Hardening and Evaluation

## Goal

Stabilize the reranker rollout with regression tests, real-trace inspection, and targeted evaluation on known problematic formulas such as `CHOICE(...)` and formulas containing fused unary-not candidates.

## Scope

- End-to-end regression coverage.
- Real artifact inspection.
- Documentation updates for the new scheduling semantics.

## Must Be True Before Coding

- Generator cutover is already complete.
- There is at least one real trace exercising a fused unary-not preferred candidate or negative candidate.
- The reranker vector and packed score are already inspectable in tests or logs.

## Test-First Sequence

1. Add regression tests for previously observed failure modes.
2. Add targeted tests for real formulas containing `NOT(SHL_k(IN))` or `NOT(ROTL_k(IN))`.
3. Run targeted tests and confirm failure where appropriate.
4. Run the full package slice after fixes:

```sh
uv run --frozen pytest references/tonghuikang/ollama_procedural/tests
uv run --frozen ruff format references/tonghuikang/ollama_procedural/*.py references/tonghuikang/ollama_procedural/tests/*.py
uv run --frozen ruff check references/tonghuikang/ollama_procedural/*.py references/tonghuikang/ollama_procedural/tests/*.py
```

## Required Test Coverage

### Regression Cases

- `CHOICE(SHL_1(IN),SHR_1(IN),ROTL_2(IN))` no longer forces the next raw DAG node as preferred.
- Formulas containing `NOT(SHL_k(IN))` can surface `NOT_SHL_k` as a visible candidate.
- Negative generation can surface `NOT_ROTL_k` when eligible and not excluded.
- A visible expression already materialized as a step does not reappear later, while a distinct direct sibling expression may still appear if unresolved.

### Trace Integrity

- The preferred candidate chosen by the reranker matches the tables shown in `cot_*.md` and `llm_turns_*.md`.
- Feature vectors and packed scores are inspectable enough to debug ranking disagreements.

### Documentation

- New plan/docs describe visible candidates, fused unary-not support, and packed-score semantics accurately.

## Implementation Tasks

1. Add any missing regression coverage discovered during rollout.
2. Run real-problem artifact generation and inspect representative outputs.
3. Add lightweight debug logging or trace hooks only if needed for score inspection.
4. Update docs if the final vector or candidate model differs from the initial plan.

## Exit Criteria

- The reranker is stable under the full targeted test slice.
- Known scheduling pathologies are covered by regression tests.
- Documentation and traces reflect the new candidate model accurately.

## Explicit Deferrals

- No arbitrary `NOT(subtree)` fusion unless a separate follow-up plan approves it.
- No speculative score tuning beyond test-backed corrections.
