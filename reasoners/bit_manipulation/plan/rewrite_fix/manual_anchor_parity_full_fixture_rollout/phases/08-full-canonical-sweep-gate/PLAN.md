# Phase 08: Full Canonical Sweep Gate

Status: `ready-for-agent`

## Goal

Add and pass the final canonical sweep gate requiring `1602/1602` rendered public outputs and strict public-output invariants.

## Scope And Non-Goals

Scope: full canonical sweep test/gate, invariant reporting, and minimal final fixes.

Non-goals: do not loosen validation to pass; do not hide `None` outputs as `rule_unknown`; do not reintroduce old public report/debug behavior.

## Subagent Instructions

- Start from a full sweep gate that fails unless every canonical fixture renders.
- Require no `None`, no boxed mismatches, no multibox outputs, no validation errors, and no old report/debug public terms.
- Keep the sweep deterministic and actionable on failure.

## TDD Checklist

- RED: full sweep gate fails if any `None` or invariant violation remains.
- GREEN: full sweep reports `1602/1602` rendered and zero violations.
- REFACTOR: keep reporting concise and stable.

## Acceptance Criteria

- Canonical total: `1602`.
- Rendered public outputs: `1602`.
- `None` outputs: `0`.
- Boxed mismatches: `0`.
- Multibox outputs: `0`.
- Validation errors: `0`.
- Old report/debug public outputs: `0`.
- Manual anchors still pass `11/11` semantic comparator parity.

## Files Likely Touched

- `reasoners/bit_manipulation/tests/test_reasoning_integration.py`
- Optional sweep helper under `reasoners/bit_manipulation/tests/`
- Minimal renderer/DTO fixes only if the gate exposes a residual issue

## Orchestrator Verification

Run full canonical sweep gate, all-anchor comparator, fallback render tests, disclosure tests, formula replay tests, and full bit-manipulation suite. Record final metrics in root `EXECUTION.md`.
