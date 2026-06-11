# Phase 07: Invalid Fixture Exclusion And Sweep Target Policy

Status: `ready-for-agent`

## Goal

Enforce the policy that the 23 invalid rows are excluded from the active rendered target, and that sweep gates operate on validated-correct accepted fixtures only.

## Scope And Non-Goals

Scope: target-selection tests/helpers, excluded-id assertions, and public reporting that separates accepted fixture rendering from invalid excluded rows.

Non-goals: do not implement renderer support for invalid rows; do not loosen input acceptance; do not add old report/debug fallbacks; do not use hidden query-row `OUT`.

## Subagent Instructions

- Use phase 06 classification as the source of truth for excluded ids.
- Start with a failing target-selection test that proves invalid rows are not counted as accepted fixture rendering failures.
- Assert all excluded ids are rejected for `validated_correct=false` and `correct=false` before DTO/rewrite/rendering.
- Ensure accepted-fixture sweep metrics report accepted rendered count separately from invalid excluded count.
- Keep renderer behavior unchanged for excluded invalid rows.

## TDD Checklist

- RED: sweep target treats invalid rows as missing rendered fixtures or reports the target ambiguously.
- GREEN: sweep target counts only validated-correct accepted rows and separately reports the 23 invalid excluded rows.
- REFACTOR: keep target-selection code reusable by the final sweep gate.

## Acceptance Criteria

- All 23 invalid row ids are excluded from the active rendered target.
- Accepted-fixture metrics cannot silently include invalid rows as renderer failures.
- Excluded rows remain rejected before DTO/rewrite/rendering unless a future policy explicitly revalidates them.
- No rendered old report/debug terms appear for accepted fixtures.
- Boxed answer validation passes for every accepted rendered fixture.

## Files Likely Touched

- `reasoners/bit_manipulation/tests/test_reasoning_integration.py`
- Optional sweep/target-selection helper under `reasoners/bit_manipulation/tests/`
- Phase/root execution docs

## Orchestrator Verification

Run target-selection tests, integration tests, fallback render tests, disclosure tests, and full bit-manipulation tests before phase 08.
