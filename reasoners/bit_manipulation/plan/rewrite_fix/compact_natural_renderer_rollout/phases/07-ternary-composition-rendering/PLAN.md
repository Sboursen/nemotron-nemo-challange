# Phase 07: Ternary Composition Rendering

Status: `ready-for-agent`

## Goal

Add compact natural public evidence rendering for `MAJ` and `CHOICE` compositions.

## Scope And Non-Goals

Scope: `MAJ` majority table and `CHOICE` selector-split table with renderer-ready public rows.

Non-goals: changing public source order semantics; old report-style fallback for these families.

## Subagent Instructions

- Start with RED tests for `0311b798` and `034fb629` using structural assertions from manual anchors.
- Add public packet/export/rendering only as needed for `MAJ` and `CHOICE`.
- Preserve `CHOICE` semantic source order: selector, true source, false source.
- Treat frozen manual CoT anchors as structure/evidence references only.

## TDD Checklist

- RED: assert `0311b798` renders a majority evidence table with `majority OUT bits` before `Col_4 = `MAJ(...)``.
- RED: assert `034fb629` renders selector/true/false source columns and `selected operand bits` before `Col_4 = `CHOICE(...)``.
- GREEN: implement ternary packet creation/rendering.
- REFACTOR: integrate ternary rendering with the composition table helper if it stays readable.

## Acceptance Criteria

- `MAJ` renders source columns, `majority OUT bits`, `OUT bits`, and `status`.
- `CHOICE` renders selector bits, true operand bits, false operand bits, `selected operand bits`, `OUT bits`, and `status`.
- `CHOICE` source order is semantic, not sorted as commutative.
- Root validation remains root-only.
- No old composition report section or raw ids appear.
- Frozen anchors remain unchanged.

## Tests To Run

- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_validation_composition.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_pattern_evidence.py -q`

## Evidence And Caveats

- Anchors: `reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-0311b798.md` and `reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-034fb629.md`.
- Missing or partial selector/majority domains must be explicit if discovered; do not hide missing domains.
- `OUT` is check data only.

## Files Likely Touched

- `reasoners/bit_manipulation/patterns.py`
- `reasoners/bit_manipulation/validation.py`
- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- `reasoners/bit_manipulation/tests/test_validation_composition.py`

## Orchestrator Verification

Inspect output for `majority OUT bits` and `selected operand bits`, semantic `CHOICE` source order, and absence of old report sections.
