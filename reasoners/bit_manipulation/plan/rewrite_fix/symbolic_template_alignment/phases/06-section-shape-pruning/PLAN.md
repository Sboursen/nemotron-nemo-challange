# Phase 06 - Section Shape Pruning

Status: ready-for-agent

## Goal

Align symbolic section inclusion and pruning for generated CoTs against the frozen symbolic anchors without changing evidence row selection yet.

## Scope

- Remove `#### Step_1 materialization` sections when the symbolic structure does not require a grouped materialization table.
- Suppress root composition domain subsections when the symbolic anchor shape goes directly from materialization/root validation to `## Found formula`.
- Add missing root `#### Col_N evidence` sections for derived/root composition cases whose symbolic shape includes them.
- Keep the implementation generalized; use structural/evidence properties, not fixture-id branches.
- Add focused RED/GREEN tests before renderer changes.

## Non-Goals

- Do not solve selected-slice evidence row choice.
- Do not edit frozen manual anchors.
- Do not reintroduce compact-natural prose as the primary template.
- Do not use fixture-id branches or copy anchor text.

## Current Mismatch Targets

- `780bf5c8`: generated has extra `#### Step_1 materialization`; symbolic anchor goes from `#### Col_2 evidence` to `### Step_2`.
- `567e3da4`, `d6f4e854`, `ffce9e31`: generated emits root composition domain subsections where symbolic anchors go directly to `## Found formula` after Step_1 materialization/root validation.
- `e98106b7`, `ffa4e736`: generated misses root `#### Col_4 evidence` where symbolic anchors include it.

## Acceptance

- Focused section-shape tests pass for the target anchors above.
- Strict comparator failure classes for those anchors no longer include the section-shape mismatches targeted in this phase.
- Full fallback module is expected to still fail the strict comparator for unresolved evidence-row parity, but unrelated tests should pass.
- Ruff passes for changed files.
- Scratch files, if needed, are only under `reasoners/bit_manipulation/.tmp/`.
