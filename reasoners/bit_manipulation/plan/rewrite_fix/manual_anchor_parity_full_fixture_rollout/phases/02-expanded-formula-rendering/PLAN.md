# Phase 02: Expanded Formula Rendering

Status: `ready-for-agent`

## Goal

Render found formulas with manual-anchor-style expanded public expressions instead of only final `Col_N` references.

## Scope And Non-Goals

Scope: compact natural `## Found formula` rendering and validation/tests for anchor parity.

Non-goals: do not change solver formula selection; do not expose private formula DAG ids or canonical structural keys.

## Subagent Instructions

- Start from phase 01 RED failures tied to column-referenced found formulas.
- Use public column expressions and public source order only.
- Preserve deterministic compact output and old-term rejection.

## TDD Checklist

- RED: assert manual-anchor-equivalent expanded formulas for affected anchors.
- GREEN: render expanded formulas from public materialization/final-answer path data.
- REFACTOR: centralize expression expansion only if it avoids duplication and remains public-boundary safe.

## Acceptance Criteria

- Anchor found formulas are expanded enough to match manual semantics.
- Expanded formulas use public operation names and public source refs only.
- No private ids, hidden answers, candidate ids, or old report/debug terms appear.
- Existing final boxed answers remain unchanged.

## Files Likely Touched

- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/tests/test_fallback_render.py`

## Orchestrator Verification

Run focused anchor formula tests and the fallback render suite before phase 03.
