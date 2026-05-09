# Phase 2: DAG, Evaluator, Residuals

## Goal

Establish exact procedural semantics before any narration work. At the end of this phase, the system should be able to parse formulas, build node graphs, replay outputs, and propagate local residual constraints without any model calls.

## Scope

- Add `dag.py`.
- Rewrite or replace `evaluator.py` for in-process execution.
- Add `residuals.py`.

## Must Be True Before Coding

- DAG, evaluator, and residual tests must be written first.
- Residual propagation is the mathematical core; do not start prompts or candidate logic until it is green.

## Test-First Sequence

1. Add `tests/test_dag.py`.
2. Rewrite `tests/test_evaluator.py` around the new exact evaluator.
3. Add `tests/test_residuals.py`.
4. Run just these tests and confirm expected failures:

```sh
uv run --frozen pytest references/tonghuikang/ollama_procedural/tests/test_dag.py references/tonghuikang/ollama_procedural/tests/test_evaluator.py references/tonghuikang/ollama_procedural/tests/test_residuals.py
```

## Required Test Coverage

### DAG

- Stable node IDs.
- Dependency tracking.
- Ready-node detection independent of display labels.
- Display labels assigned only at render time.

### Exact Evaluator

- Exact replay of supported operators:
  - `NOT`
  - `SHLk`, `SHRk`
  - `ROTLk`, `ROTRk`
  - `AND`, `OR`, `XOR`, `MAJ`, `CHOICE`
- Example rows and target row evaluate correctly.
- Phase 1, phase 3, and phase 5 real formulas replay correctly.

### Residual Propagation

- Residual masks use per-bit `0/1/?` semantics.
- Operator-specific propagation rules are deterministic.
- Partial residuals are supported where exact inversion is impossible.
- Tests cover at least:
  - unary transforms
  - `XOR`
  - `AND`
  - `OR`
  - `MAJ`
  - `CHOICE`

## Implementation Tasks

1. Build AST-to-DAG conversion.
2. Implement exact in-process `uint8` execution.
3. Add helpers to convert integers to display bitstrings without changing internal numeric state.
4. Implement residual mask propagation per operator.
5. Keep residual logic reusable for both winner selection and negative scoring.

## Exit Criteria

- DAG tests are green.
- Evaluator tests are green.
- Residual propagation tests are green.
- Real validated formulas can be replayed end-to-end with no LLM dependency.

## Explicit Deferrals

- No candidate ranking yet.
- No evidence packets yet.
- No rendering or LLM path yet.
