# Ollama Procedural Rewrite Plan

This directory breaks the `ollama_procedural` rewrite into phased, test-driven execution.

## Non-Negotiable Rules

1. Every phase is TDD-first: write failing tests before implementation.
2. Keep each phase shippable on its own, even if the full rewrite is not complete.
3. Do not mix multiple architectural leaps into one phase.
4. Preserve deterministic procedural behavior; Gemma only narrates bounded packets.
5. Do not reintroduce runtime dependence on `v7_steps`, `Step [A-Z]` string semantics, or direct `ollama.Client()` calls.

## Global TDD Loop

For every task in every phase:

1. Add or rewrite targeted tests.
2. Run the narrowest relevant pytest target and confirm it fails for the expected reason.
3. Implement the smallest change that makes the tests pass.
4. Refactor only after green tests.
5. Re-run the full package test slice before closing the phase.

## Required Test Commands

Use these commands throughout the rewrite:

```sh
uv run --frozen pytest references/tonghuikang/ollama_procedural/tests
uv run --frozen ruff format references/tonghuikang/ollama_procedural
uv run --frozen ruff check references/tonghuikang/ollama_procedural
```

Add targeted pytest paths per phase before running the full suite.

## Phase Order

1. `phase-01-contract-and-formula.md`
2. `phase-02-dag-evaluator-residuals.md`
3. `phase-03-candidate-evidence-rendering.md`
4. `phase-04-llm-validation-and-generator.md`
5. `phase-05-hardening-docs-and-cutover.md`

## Cross-Phase Invariants

- Dataset source must become `references/tonghuikang/investigations/bit_manipulation/problems.jsonl`.
- Semantic source of truth is `chosen_formula` only.
- Unsupported legacy syntax stays rejected: `REV`, `ZERO`, `ONES`.
- Internal execution uses exact in-process `uint8` semantics.
- Visible CoT remains prose in XML blocks; machine grounding lives in hidden JSON.
- Invalid LLM responses terminate the current problem, write a partial artifact, and continue batch processing.

## Suggested Milestone Reviews

- After Phase 1: parser and loader handle real validated rows.
- After Phase 2: exact evaluation and residual propagation work without any LLM dependency.
- After Phase 3: step selection, negatives, evidence, and tables are fully procedural.
- After Phase 4: narration path is provider-agnostic and structurally validated.
- After Phase 5: old architecture is removed, docs are current, and the rewritten suite is stable.
