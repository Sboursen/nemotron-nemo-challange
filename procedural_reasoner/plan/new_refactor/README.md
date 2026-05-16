# Procedural Reasoner New Refactor Plan

This directory is the implementation plan for the next `procedural_reasoner` refactor.

The goal is to fully decouple:

1. what is rendered and sent to the LLM,
2. what semantic state is stored by the generator, and
3. what is written into the final human-facing CoT.

## Locked Decisions

These decisions are already made and are not open during implementation:

1. `REV` and all other unsupported operators are removed from active code, prompts, docs, and tests.
2. Operator definitions move from `docs/` into the `prompts/` surface and only describe supported operators.
3. `candidate.label` stays the bare operator label, such as `SHL_3` or `NOT_SHL_3`.
4. `candidate.expression` is the exact visible source-qualified identity, such as `SHL_3(IN)` or `SHL_3(Step_A)`.
5. Deduction and compaction `chosen` must be the exact visible expression, not the bare label.
6. Candidate-evaluation responses must be validated against the exact shown `(label, expression)` pair set.
7. Current-state diff columns use the normalized contract `Diff_Step_A_OUT`.
8. Runtime uses 4 LLM calls for each narrated reasoning step that actually needs reasoning:
   - observations,
   - candidates,
   - deduction,
   - compaction.
9. The final calculation-only step does not call the LLM, unless the whole formula has exactly one step.
10. The first 3 LLM calls in each narrated step use the shared system prompt. The compaction call uses only the compaction user prompt and no system prompt.
11. `deducation` spelling is renamed first.
12. Legacy paths must be removed without breaking the active `generator_v2` flow.
13. README and runtime docs should state that generated artifacts are written under `.tmp`, and failed problems should log an error beside their artifacts.

## Non-Negotiable Rules

1. Shared semantic records are the only coupling point between prompt rendering and final CoT rendering.
2. Prompt packet markdown must never be concatenated into the final CoT.
3. Raw prompts and raw LLM outputs must be persisted under `.tmp` for debugging on both success and failure paths.
4. The final CoT is human-first, step-structured, and rendered from a deterministic frame plus validated compaction sections.
5. Prompt packets are model-first and may include extra scaffolding that never appears in the CoT outside the validated compaction step sections.
6. Off-formula negatives must respect the one-step invariant.
7. All work is TDD-first.
8. Each implementation phase starts by updating or adding the targeted tests before implementation code changes.
9. Preserve unrelated working behavior while refactoring the targeted contract for a phase.

## Target End State

At completion, the active architecture should have 3 clear layers.

1. Semantic layer.
   - Canonical step IDs, step labels, step tokens, visible columns, diff columns, candidate records, phase responses, and final decisions.
   - No markdown formatting responsibility.

2. LLM packet layer.
   - Prompt-only rendering for observation, candidate, deduction, and compaction calls.
   - The compaction call is user-only and does not send the shared system prompt.
   - Operator definitions and prompt scaffolding live only here, under `prompts/`.

3. Final CoT layer.
   - Deterministic outer frame: `### Target Problem`, per-step tables, `Chosen for Step_X`, `### Target Calculation`, final `\boxed{...}`.
   - Per-step `#### Observations`, `#### Candidates`, and `#### Deduction` bodies sourced from validated compaction output.
   - No raw observation/candidate/deduction packet headings, no `<definition>` blocks, no copied packet tables.

## Canonical Naming Rules

These rules should be introduced early and then treated as invariants.

1. Step label and step token:
   - `Step_A`, `Step_B`, ..., `Step_Z`, `Step_AA`, `Step_AB`, ...
2. Current-state diff key:
   - `Diff_Step_A_OUT`, `Diff_Step_B_OUT`, `Diff_Step_AA_OUT`, ...
3. Candidate label:
   - bare operator label, such as `SHL_3` or `NOT_SHL_3`
4. Candidate expression:
   - exact visible expression string, such as `SHL_3(IN)` or `SHL_3(Step_A)`
5. Chosen identity:
   - exact visible expression string, such as `SHL_3(Step_A)`
6. Candidate metadata:
   - keep base operator, amount, source labels, and source expressions as separate fields

## Final CoT Contract

The final CoT structure is locked.

1. Start with `### Target Problem` and the target-problem instruction sentence.
2. `### Step_A` uses the table `Row | IN | OUT`.
3. `### Step_B` and later step headings use the table `Row | IN | Step_{N-1} | Diff_Step_{N-1}_OUT`.
4. After each step table, render:
   - `#### Observations`
   - `#### Candidates`
   - `#### Deduction`
5. The bodies of those 3 sections come from the validated compaction output for that step.
6. After `#### Deduction`, render `Chosen for Step_X: ...` using the validated chosen expression.
7. End with `### Target Calculation` and the final `\boxed{...}` answer.
8. For later steps, never replay older step columns beyond `Step_{N-1}`.

## Phase Order

1. `phase-01-contracts-and-normalized-identities.md`
2. `phase-02-semantic-step-state-and-evidence.md`
3. `phase-03-candidate-contract-and-one-step-invariant.md`
4. `phase-04-llm-packet-redesign-and-client-wiring.md`
5. `phase-05-cot-renderer-decoupling-and-output-contract.md`
6. `phase-06-generator-cutover-legacy-removal-and-docs.md`
7. `phase-07-prompt-alignment-and-token-trimming.md`
8. `phase-08-full-renaming-and-cleanup.md`

## Phase Execution Rule

Every phase follows the same workflow:

1. update or add the targeted tests first,
2. run the narrowest relevant pytest slice,
3. make the smallest implementation change that satisfies the new contract,
4. rerun the narrow slice, then the wider package slice,
5. update docs and examples only after runtime and tests agree.

## Required Test Commands

Use targeted pytest paths during each phase, then run the package slice from `references/tonghuikang`:

```sh
uv run --frozen python -m pytest procedural_reasoner/tests
uv run --frozen ruff format procedural_reasoner/*.py procedural_reasoner/tests/*.py
uv run --frozen ruff check procedural_reasoner/*.py procedural_reasoner/tests/*.py
```

Add narrower pytest targets per phase before the full run.

Do not use plain `uv run --frozen python -m pytest` as the package signal here; `pyproject.toml` currently sends default pytest discovery to `.claude`.

## Completion Gates

The refactor is only complete when all of the following are true:

1. `generator_v2` is the only active generation path.
2. `result.cot` follows the locked frame: `Target Problem`, per-step table, `Observations`, `Candidates`, `Deduction`, chosen line, `Target Calculation`, boxed answer.
3. Observation/candidate/deduction prompt-packet scaffolding never appears mechanically in `result.cot`.
4. Unsupported operators are gone from active code, tests, docs, and prompts.
5. Candidate-set validation rejects missing, extra, duplicate, or renamed `(label, expression)` pairs, and rejects invalid `chosen` expressions.
6. Nested unresolved unary negatives are no longer shown as one-step candidates.
7. Runtime artifacts in `.tmp`, plus per-problem error logs, are enough to debug any failed problem without reading the final CoT.
8. Later-step CoT tables show only `IN`, `Step_{N-1}`, and `Diff_Step_{N-1}_OUT`.
9. The compaction call is sent without the shared system prompt.
10. The final-step LLM skip rule is preserved and tested.
11. Legacy builder and manual entry points are either removed or delegated to the active generator path.
