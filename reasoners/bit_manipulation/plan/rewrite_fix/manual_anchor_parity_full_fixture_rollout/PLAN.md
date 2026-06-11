# Manual Anchor Parity And Full Fixture Rollout

## Goal

Make deterministic compact natural CoT output semantically match all manual anchors and cover every validated-correct accepted canonical bit-manipulation fixture with a rendered public output, while explicitly excluding the current 23 invalid rows.

Target metrics:

- Manual anchors: `11/11` pass rendered/manual semantic parity.
- Accepted canonical sweep: all validated-correct accepted fixtures render public outputs.
- Excluded invalid rows: all 23 rows with `validated_correct=false` and `correct=false` remain outside the active rendered target.
- Invariants on accepted fixtures: `0` boxed mismatches, `0` multibox outputs, `0` validation errors, `0` old report/debug outputs, `0` `None` outputs.

## Scope

- Fixture-specific manual-anchor parity tests for all 11 anchors.
- Dedicated tests for missing anchors: `567e3da4`, `d6f4e854`, `e98106b7`, `fa3cd146`, `ffa4e736`, `ffce9e31`.
- Expanded found-formula rendering that mirrors manual-anchor formula expansion.
- Formula replay calculations with source-value substitution for composite operations.
- Duplicate formula-replay rows and row order preservation.
- Anchor-specific caveat/status wording for weak visible support, partial visible support, fill-only checks, alignment-only checks, and polarity-aware alignment.
- Final all-anchor semantic comparator.
- Classification and exclusion-policy lock for the 23 invalid rows. Current evidence shows these fail the input acceptance gate because `validated_correct=false`, before public DTO, rewrite-input, or renderer support.
- Full accepted-fixture sweep gate requiring no `None` outputs and no public-output regressions among validated-correct accepted fixtures.

## Non-Goals

- No implementation or test changes in this planning/report task.
- No edits to `reasoners/bit_manipulation/plan/manual_cot/`.
- No LLM-generated rewrite output; target remains procedural/deterministic compact natural CoT.
- No old report/debug fallback behavior, labels, headings, raw evidence ids, private formula ids, or candidate ids in public CoT.
- No support-row `OUT` as an operation source.
- No hidden query-row `OUT`, gold answer, private formula DAG ids, canonical structural keys, or artifact metadata in rendered CoT.
- No deletion of evidence rows, mismatch rows, materialization rows, root validation rows, or formula replay rows to save tokens.

## Operating Model

- The orchestrator delegates one implementation subagent at a time.
- Subagents work from `references/tonghuikang`.
- Each executable phase starts with a failing public-interface, integration, or comparator test.
- Implementation is the smallest change needed to satisfy the phase.
- The orchestrator records phase outcomes in root `EXECUTION.md` and phase `EXECUTION.md`.
- Manual CoT anchors are behavioral anchors throughout. Do not edit them casually; explicit contract-normalization or table/prose corrections must be documented.
- Phase 01 and Phase 05 use symbolic-anchor semantics as the comparator oracle. Natural anchors remain prose references; if prose conflicts with a preserved evidence table, table-derived symbolic facts win.

## Evidence And Rendering Constraints

- Use `query_input`, `computed_query_value`, `support-row OUT`, `checked bit positions`, `source IN positions`, `checked OUT positions`, `OUT bits`, `expected OUT bits`, `forced OUT bits`, `majority OUT bits`, `selected operand bits`, `full value`, and `formula replay` per `nomenclature.md`.
- Public CoT section order remains compact natural: support rows, query row, `## Formula Search`, `## Found formula`, `## Formula replay`, `## Boxed answer`.
- Found formulas should be readable as expanded public expressions, not only final `Col_N` references, when manual anchors expand them.
- Formula replay should show calculation values, not just column refs, for composite operations.
- Weak or partial evidence must keep ratios, mismatch rows, missing domains, and caveats visible.
- Anchor-specific caveats must not collapse into generic `limited` language when the manual anchor distinguishes fill-only, alignment-only, polarity, masked, or partial support.
- Derived-column checks prove materialized intermediate columns, not support-row `OUT`, unless later root/composition validation connects them back to `OUT`.
- Selected-slice composition evidence proves only listed positions and must not be described as full-width intermediate support. Full-output claims require root validation or final materialization.

## Acceptance Summary

This rollout is complete when all 11 manual anchors pass semantic comparator parity, every validated-correct accepted canonical fixture produces validated compact natural public CoT with exactly one correct boxed answer, no accepted fixture returns `None`, all 23 invalid rows are explicitly excluded, and no old report/debug public behavior appears.
