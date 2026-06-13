# Symbolic Template Alignment

## Goal

Make the default deterministic bit-manipulation reasoner return public CoTs in the same structural language as the frozen symbolic anchors.

Target behavior:

- `reasoning_bit_manipulation(...)` emits symbolic-template markdown by default for every validated-correct accepted problem.
- The 11 frozen symbolic anchors pass strict structural parity against generated CoTs.
- Strict structural parity means exact public section order, table families, table columns, row order, proof keys, formulas, replay values, support ratios, caveat flags, root validation, and boxed answer, while allowing harmless whitespace/table-spacing normalization.
- The renderer must generalize from DTO evidence and visible trace data. Do not implement fixture-id branches or hard-code the 11 anchor files as output templates.
- For the remaining validated-correct accepted problems, the same symbolic structure is used with problem-specific data.

## Scope

- Replace compact-natural prose output with symbolic-template output as the default deterministic renderer.
- Add strict structural anchor comparator tests for all 11 symbolic anchors.
- Align unary evidence selection/rendering with symbolic anchor facts, including inverted movement, fixed-fill, selected slices, weak/partial evidence, and composition-masked caveats.
- Align composition-domain rendering with symbolic anchor domain orientation, subsection shape, checked-position slices, missing-domain caveats, and root validation.
- Preserve all accepted-fixture public-output invariants: exactly one correct boxed answer, no `None` output, no old report/debug/private metadata, no hidden query-row `OUT`, no support-row `OUT` as operation source.
- New caveat flags may be added when generalized evidence requires them.

## Non-Goals

- No edits to frozen symbolic anchors except separately documented source-anchor correction work.
- No LLM rewrite dependency.
- No fixture-id renderer branches.
- No byte-for-byte whitespace matching requirement.
- No support for the 23 invalid excluded rows.

## Operating Model

- Orchestrator delegates one implementation subagent at a time unless explicitly redirected.
- Every implementation slice starts with a failing public-interface, export, or comparator test.
- Subagents work from `references/tonghuikang`.
- Scratch files must stay under `reasoners/bit_manipulation/.tmp/`.
- Execution evidence is recorded in this plan root `EXECUTION.md` before advancing.

## Acceptance Summary

This alignment loop is complete when generated CoTs for all 11 anchors pass strict structural parity against `manual-symbolic-cot-*.md`, the default solver returns symbolic-template CoTs, the full validated-correct accepted export still has `1579/1579` correct boxed answers with no validation or forbidden-term failures, and invalid excluded rows remain outside the active target.
