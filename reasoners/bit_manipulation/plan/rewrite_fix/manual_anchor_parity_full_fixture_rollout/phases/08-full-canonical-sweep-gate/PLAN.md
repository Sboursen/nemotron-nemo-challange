# Phase 08: Full Canonical Sweep Gate

Status: `ready-for-agent`

## Goal

Add and pass the final accepted-fixture sweep gate requiring every validated-correct accepted canonical fixture to render with strict public-output invariants, while reporting the 23 invalid excluded rows separately.

## Scope And Non-Goals

Scope: full accepted-fixture sweep test/gate, invariant reporting, excluded-row reporting, and minimal final fixes.

Non-goals: do not loosen validation to pass; do not hide accepted-fixture `None` outputs as `rule_unknown`; do not count invalid rows as accepted fixtures; do not reintroduce old public report/debug behavior.

## Subagent Instructions

- Start from a full sweep gate that fails unless every validated-correct accepted canonical fixture renders.
- Require no accepted-fixture `None`, no boxed mismatches, no multibox outputs, no validation errors, and no old report/debug public terms.
- Require the 23 invalid excluded rows to be reported separately from active rendered metrics.
- Keep the sweep deterministic and actionable on failure.

## TDD Checklist

- RED: full sweep gate fails if any accepted fixture returns `None` or any invariant violation remains.
- GREEN: full sweep reports all validated-correct accepted fixtures rendered, 23 invalid rows excluded, and zero violations.
- REFACTOR: keep reporting concise and stable.

## Acceptance Criteria

- Active target: all validated-correct accepted canonical fixtures.
- Excluded invalid rows: `23`.
- Accepted-fixture rendered public outputs: all active target rows.
- Accepted-fixture `None` outputs: `0`.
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

Run full accepted-fixture sweep gate, all-anchor comparator, fallback render tests, disclosure tests, formula replay tests, and full bit-manipulation suite. Record final accepted-target and excluded-row metrics in root `EXECUTION.md`.
