# Phase 06: Binary Composition Rendering

Status: `ready-for-agent`

## Goal

Render compact natural public composition evidence for `XOR`, `AND`, and `OR` using prior visible columns and support-row `OUT` as check data.

## Scope And Non-Goals

Scope: `XOR` follow/invert, `AND` force-zero/follow, and `OR` follow/force-one domain rendering.

Non-goals: `MAJ` and `CHOICE`; old composition observation report sections.

## Subagent Instructions

- Start with RED structural tests for `01e395d0` and `780bf5c8` composition sections.
- Ensure composition evidence uses only prior visible `Col_N` columns as operation sources.
- Render expression-bearing headers and approved derived bit headers.
- Keep domain mismatch/missing-domain data visible if present.
- Treat frozen manual CoT anchors as structure/evidence references only.

## TDD Checklist

- RED: assert `01e395d0` renders `XOR` follow/invert and `OR` follow/force-one before materialization.
- RED: assert `780bf5c8` renders `AND` force-zero/follow domains and root validation.
- GREEN: implement binary composition packets/rendering.
- REFACTOR: share domain table rendering only after all binary family tests pass.

## Acceptance Criteria

- `XOR` uses follow and invert domains with `expected OUT bits` or `NOT Col_N bits` as appropriate.
- `AND` uses `forced OUT bits` and `expected OUT bits` domains.
- `OR` uses `expected OUT bits` and `forced OUT bits` domains.
- Same-position tables put `checked bit positions` immediately after `row`.
- Non-root materialization tables do not include `OUT full value`.
- Root validation includes `OUT full value` and `status`.
- Frozen anchors remain unchanged.

## Tests To Run

- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_validation_composition.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_debug_export.py -q`

## Evidence And Caveats

- Anchors: `reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-01e395d0.md`, `reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-780bf5c8.md`, and `reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-fa3cd146.md`.
- Composition evidence may explain earlier weak unary roles only from shown facts.
- Do not retroactively upgrade partial Step_1 evidence into standalone proof.
- `test_debug_export.py` may remain in this phase command only to verify no public/final CoT path uses old output, not to preserve old renderer behavior.

## Files Likely Touched

- `reasoners/bit_manipulation/patterns.py`
- `reasoners/bit_manipulation/validation.py`
- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/debug_export.py`
- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- `reasoners/bit_manipulation/tests/test_validation_composition.py`

## Orchestrator Verification

Check rendered snippets for correct domain names, table headers, root-only `OUT full value`, and no old `## Composition observations` report section.
