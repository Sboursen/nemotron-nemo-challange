# Phase 05: Weak And Partial Unary Evidence

Status: `ready-for-agent`

## Goal

Render weak, partial, alignment-only, fill-only, polarity-caveat, and masked Step_1 unary evidence without overstating it.

## Scope And Non-Goals

Scope: public unary packets with multiple subrecords and statuses, anchored by `780bf5c8` and related manual fixtures.

Non-goals: full binary/ternary composition rendering beyond the minimum needed to avoid overclaiming Step_1 evidence.

## Subagent Instructions

- Start with `780bf5c8` RED assertions for `SHR_7(IN)` fixed-fill plus movement, partial `NOT(IN)`, retained mismatch rows, and materialize-for-later wording.
- Add packet/status data only as needed for rendering; do not invent unsupported arithmetic in renderer code.
- Keep mismatches visible.
- Treat frozen manual CoT anchors as structure/evidence references only.

## TDD Checklist

- RED: assert `780bf5c8` renders fixed-fill and movement subrecords before `Col_1 = `SHR_7(IN)`` and does not call the whole unary operation complete.
- RED: assert `Col_2 = `NOT(IN)`` is preceded by partial inverted same-position evidence with mismatch rows.
- GREEN: implement public packet extraction/rendering and status wording.
- REFACTOR: consolidate status-to-wording mapping after tests pass.

## Acceptance Criteria

- `SHR_7(IN)` renders fixed-fill and moved-bit evidence, including mismatch rows and support ratios or clear partial status.
- `NOT(IN)` renders inverted same-position evidence with `NOT IN bits` and mismatch rows.
- Weak/partial unary output uses materialize-for-later wording.
- Renderer never says weak/partial evidence proves or establishes the whole operation.
- Evidence rows are preserved.
- Frozen anchors remain unchanged.

## Tests To Run

- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_pattern_evidence.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_validation_composition.py -q`

## Evidence And Caveats

- Manual anchor: `reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-780bf5c8.md`.
- Additional caveat anchors: `fa3cd146`, `ffce9e31`, `ffa4e736`, `e98106b7`, `d6f4e854`, and `567e3da4`.
- Partial Step_1 evidence may justify a materialized operand only because later/subsequent composition can test its role.

## Files Likely Touched

- `reasoners/bit_manipulation/patterns.py`
- `reasoners/bit_manipulation/validation.py`
- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- `reasoners/bit_manipulation/tests/test_pattern_evidence.py`

## Orchestrator Verification

Inspect rendered `780bf5c8` output or test fixture snippets for partial wording, mismatch rows, and absence of overclaiming verbs.
