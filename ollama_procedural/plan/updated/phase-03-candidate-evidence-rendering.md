# Phase 3: Candidates, Evidence, Rendering

## Goal

Make step construction fully procedural. At the end of this phase, the system should be able to choose winners, generate bounded positives and negatives, emit evidence, and render the multi-table packet without calling Gemma.

## Scope

- Add `candidates.py`.
- Add `evidence.py`.
- Add `renderer.py`.
- Introduce step-state orchestration helpers if needed.

## Must Be True Before Coding

- Candidate, evidence, and rendering tests must exist and fail first.
- Winner selection must be residual-guided, not fixed post-order replay.

## Test-First Sequence

1. Add `tests/test_candidates.py`.
2. Add `tests/test_evidence.py`.
3. Rewrite or add `tests/test_renderer.py`.
4. Run only these tests and confirm failure:

```sh
uv run --frozen pytest references/tonghuikang/ollama_procedural/tests/test_candidates.py references/tonghuikang/ollama_procedural/tests/test_evidence.py references/tonghuikang/ollama_procedural/tests/test_renderer.py
```

## Required Test Coverage

### Candidate Selection

- Ready on-formula positives only.
- Winner selected by hidden support against node-local residual.
- Stable tie-breaking.
- Off-formula negatives are:
  - single-operator only
  - dependency-ready only
  - built from real computational values only
  - scored against the selected winner slot residual
- Negative count follows uncertainty band:
  - low -> 1
  - medium -> 3
  - high -> 5

### Evidence

- Script emits stable evidence IDs.
- Evidence inventory includes:
  - row-level evidence for all candidates
  - heuristic-summary evidence for all candidates
  - operator-specific control evidence for all candidates
  - winner-only bit-level evidence for example rows
- Rationale tags come from the fixed allowlist.

### Rendering

- Every table includes example rows and target row.
- Current state table includes:
  - `IN`
  - `OUT`
  - `Diff_IN_OUT`
  - previous `Step X`
  - previous `Diff_X_OUT`
- Winner has its own dedicated table.
- Alternative positives exclude the winner.
- Positive and negative sections use combined comparison tables.
- Raw bitstrings are shown.
- Compact heuristic summaries are shown.

## Implementation Tasks

1. Implement winner scoring from residual-constrained support.
2. Implement uncertainty band calculation from selected-winner support only.
3. Implement off-formula negative generation.
4. Add structured operator-specific control fields with common schema plus operator extensions.
5. Expose detailed control fields only on notable rows.
6. Render multi-table step packets exactly in the agreed shape.

## Exit Criteria

- A full step packet can be produced procedurally with no LLM calls.
- Candidate selection is deterministic.
- Evidence inventory is deterministic.
- Rendered step tables match the agreed structure.

## Explicit Deferrals

- No live LLM client yet.
- No response validation yet.
- No end-to-end generator cutover yet.
