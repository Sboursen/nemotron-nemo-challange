# Phase 03: Composite Replay Source Substitution

Status: `ready-for-agent`

## Goal

Render formula replay calculations for composite operations with substituted query-row source values instead of opaque `Col_N` operands.

## Scope And Non-Goals

Scope: `## Formula replay` calculation column semantics for composite rows, duplicate row preservation, and row order preservation.

Non-goals: do not omit replay rows or collapse duplicate computed values.

## Subagent Instructions

- Start from anchor parity failures where replay calculations show `Col_N` operands.
- Use query-row values from visible replay/materialization data.
- Preserve public binary strings; do not convert to decimal or hex.

## TDD Checklist

- RED: assert substituted calculations for representative composite anchors.
- GREEN: substitute source values in replay calculation text while preserving expression and value columns.
- REFACTOR: keep substitution deterministic and public DTO-boundary safe.

## Acceptance Criteria

- Composite replay calculations show concrete source values for public operands.
- Duplicate formula replay rows are preserved.
- Replay row order matches the materialization/final-answer path order.
- Existing invariant tests for replay completeness remain green.

## Files Likely Touched

- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/tests/test_formula_replay.py`
- `reasoners/bit_manipulation/tests/test_fallback_render.py`

## Orchestrator Verification

Run formula replay tests, fallback render tests, and full bit-manipulation tests before phase 04.
