# Phase 5: Hardening, Docs, Cutover

## Goal

Finish the rewrite cleanly: remove obsolete assumptions, align docs, stabilize tests, and leave the package ready for serious iteration.

## Scope

- Update `README.md`.
- Remove or rewrite legacy tests that lock old behavior.
- Clean up dead prompt/docs paths.
- Tighten failure logging and run artifacts.

## Must Be True Before Coding

- Documentation and cleanup changes still follow TDD where behavior is involved.
- No legacy behavior should survive only because an old test still expects it.

## Test-First Sequence

1. Rewrite any remaining legacy tests that still assume:
   - reasoning dataset input
   - `v7_steps`
   - `Step [A-Z]` semantic logic
   - `ollama.Client()` runtime usage
   - old truth-table discovery prompts
2. Add regression tests for failure metadata and partial artifact markers if still missing.
3. Run the full package suite first to identify stragglers, then fix them with targeted updates.

```sh
uv run --frozen pytest references/tonghuikang/ollama_procedural/tests
```

## Required Cleanup Coverage

- README describes the new investigation input contract.
- README documents provider-agnostic configuration.
- Prompt docs align with the new four-block output contract.
- Legacy unused prompt fragments are removed or clearly marked dead.
- No stale tests remain that enforce the old architecture.

## Implementation Tasks

1. Rewrite package docs for the new architecture.
2. Remove or replace dead code paths.
3. Ensure logs include enough information to debug failed steps.
4. Run formatting and lint checks:

```sh
uv run --frozen ruff format references/tonghuikang/ollama_procedural
uv run --frozen ruff check references/tonghuikang/ollama_procedural
```

## Exit Criteria

- Full package tests are green.
- Docs match the rewritten runtime.
- No remaining runtime dependence on the old architecture.
- The package is ready for iterative prompt and scoring improvements on top of the new procedural core.

## Final Review Checklist

- Investigation loader is the default path.
- Parser rejects banned legacy syntax.
- Exact evaluator and residual engine are stable.
- Winner selection is residual-guided.
- Negative generation is bounded and uncertainty-scaled.
- Visible CoT is clean prose XML.
- Hidden JSON is mandatory.
- Invalid LLM steps produce partial artifacts with termination markers.
