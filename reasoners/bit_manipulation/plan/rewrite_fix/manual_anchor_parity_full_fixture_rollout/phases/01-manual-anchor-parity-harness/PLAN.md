# Phase 01: Manual Anchor Parity Harness

Status: `ready-for-agent`

## Goal

Add fixture-specific compact-renderer parity tests for all 11 frozen manual anchors, especially the six anchors without dedicated tests.

## Scope And Non-Goals

Scope: tests/comparator helpers only, plus minimal harness wiring if needed.

Non-goals: do not fix renderer discrepancies yet; do not edit manual anchors.

## Subagent Instructions

- Work from `references/tonghuikang`.
- Read manual anchors under `reasoners/bit_manipulation/plan/manual_cot/` but do not modify them unless an explicit contract-normalization or table/prose correction is in scope.
- Use `manual-symbolic-cot-*.md` as semantic comparator oracles. Use `manual-natural-cot-*.md` as prose references only.
- For `567e3da4`, assert the symbolic table-derived `5/9` top-bit inversion fact, the fixed-fill `0/9` fact, and the absence of audit/report/provenance/debug/renderer/comparator/source-cleanup metadata in CoT anchors.
- Start with RED tests showing at least one known WARN fixture fails parity for the expected discrepancy.
- Prefer semantic assertions over full exact markdown snapshots.

## TDD Checklist

- RED: add parity tests for all 11 anchor ids and confirm WARN fixtures fail for missing expanded formula, replay substitution, caveat wording, or missing dedicated coverage.
- GREEN: only make harness/test expected behavior executable; do not change renderer behavior in this phase unless needed to run the tests.
- REFACTOR: keep comparator helpers small and reusable for phase 05.

## Acceptance Criteria

- All 11 manual anchor fixture ids are represented in test coverage.
- The six missing dedicated fixtures are explicitly named in test parametrization or individual tests.
- Tests assert no old report/debug headings or identifiers.
- Tests distinguish final-answer match from deeper manual parity.
- Tests distinguish derived-column materialization checks from direct support-row `OUT` evidence.
- Tests distinguish selected-slice intermediate evidence from full-width root validation, especially for `fa3cd146`.
- Anchors remain unchanged except for explicitly scoped contract-normalization or table/prose correction work.

## Files Likely Touched

- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- Optional helper under `reasoners/bit_manipulation/tests/`

## Orchestrator Verification

Run focused parity tests, inspect that failures are expected behavioral discrepancies, and record RED evidence before phase 02.
