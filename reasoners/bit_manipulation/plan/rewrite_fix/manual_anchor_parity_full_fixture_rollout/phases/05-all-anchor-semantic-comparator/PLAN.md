# Phase 05: All-Anchor Semantic Comparator

Status: `ready-for-agent`

## Goal

Add the final semantic comparator gate requiring all 11 manual anchors to pass rendered/manual parity.

## Scope And Non-Goals

Scope: comparator rules, all-anchor test gate, and any minimal renderer fixes needed after phases 02-04.

Non-goals: do not require exact full-prose equality; do not edit manual anchors.

## Subagent Instructions

- Build on phase 01 harness.
- Compare renderer output to symbolic-anchor semantics for structure, section order, table families, expanded formula semantics, replay calculation semantics, caveat/status classes, final boxed answer, and forbidden terms.
- Do not compare against full natural prose snapshots. Natural anchors are prose references; symbolic anchors are the semantic oracles.
- Treat table-derived symbolic facts as authoritative when natural prose conflicts with preserved tables. For `567e3da4`, expect the top-bit inversion `5/9`, the fixed-fill `0/9`, and no audit/provenance/source-cleanup metadata in anchors.
- Accept derived-column checks only as materialization proof until a later composition/root validation links them to support-row `OUT`.
- Accept selected-slice composition evidence only for the listed positions and fail renderer wording that overclaims full-width intermediate support.
- Keep comparator output actionable by fixture id and discrepancy class.

## TDD Checklist

- RED: all-anchor comparator reports remaining WARN discrepancies.
- GREEN: all 11 anchors pass semantic comparator parity.
- REFACTOR: keep comparator reusable for future anchor additions.

## Acceptance Criteria

- `f5d096da`, `780bf5c8`, `01e395d0`, `0311b798`, `034fb629`, `567e3da4`, `d6f4e854`, `e98106b7`, `fa3cd146`, `ffa4e736`, and `ffce9e31` all pass.
- Comparator fails on missing expanded formula, missing replay substitution, collapsed caveats, old terms, multibox, or boxed mismatch.
- Comparator does not depend on private/debug artifacts.
- Comparator uses canonical caveat flag spelling, including `intermediate_column_not_required_to_match_output`.
- Frozen anchors remain unchanged.

## Files Likely Touched

- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- Optional comparator helper under `reasoners/bit_manipulation/tests/`
- `reasoners/bit_manipulation/rewrite_input.py` only for minimal remaining fixes

## Orchestrator Verification

Run all-anchor comparator, fallback render tests, and full bit-manipulation test suite before phase 06.
