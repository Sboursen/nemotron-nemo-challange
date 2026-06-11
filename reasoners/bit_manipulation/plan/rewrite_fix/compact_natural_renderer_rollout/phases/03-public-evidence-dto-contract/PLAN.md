# Phase 03: Public Evidence DTO Contract

Status: `ready-for-agent`

## Goal

Define and test the public procedural renderer input/DTO contract required to render compact natural CoT from frozen manual anchors without relying on old report fields or ad hoc renderer inference.

## Scope And Non-Goals

Scope: public evidence packet shape, DTO/export fields, validator expectations, and public-interface tests that expose renderer-ready table metadata for unary and composition anchors.

Non-goals: full unary/composition prose rendering, generated rewrite output, changing frozen anchors, preserving the old report renderer.

## Subagent Instructions

- Work from `references/tonghuikang`.
- Start with RED tests that inspect the public procedural renderer input/DTO for frozen anchors.
- Require fields needed for final compact natural CoT tables: table kind, status, source expression/column, target expression/column, row id, checked bit positions, source/input bits, OUT bits, expected/forced/majority/selected bits when applicable, mismatch rows, support ratios, and caveat/missing-domain metadata.
- Include anchors `f5d096da`, `780bf5c8`, and one composition anchor, preferably `01e395d0` or `0311b798`.
- Treat `reasoners/bit_manipulation/plan/manual_cot/` as frozen anchors; read them for behavior and structure only.
- Keep the contract procedural and deterministic; do not introduce generated rewrite steps.

## TDD Checklist

- RED: add DTO/public-input tests showing `f5d096da` exposes complete unary table kind/status/source/target/row fields before rendering.
- RED: add DTO/public-input tests showing `780bf5c8` exposes fixed-fill, movement, partial inversion, mismatch rows, support ratios, and caveats without overclaiming completeness.
- RED: add DTO/public-input tests showing `01e395d0` or `0311b798` exposes composition table kind/status/source/target/row fields and required derived bit columns.
- GREEN: add the minimal DTO/export data needed for those tests while preserving public evidence constraints.
- REFACTOR: consolidate DTO field names and status vocabulary after the tests pass.

## Acceptance Criteria

- Public procedural renderer input contains explicit table metadata instead of forcing renderers to infer table families from prose or old report sections.
- Required fields include table kind, status, source, target, row, checked bit positions, evidence bits, support ratio, mismatch rows, and caveat/missing-domain fields where relevant.
- `OUT` appears only as evidence/check data; operation sources are `IN` or prior visible `Col_N` values.
- Weak, partial, alignment, fill, polarity, and missing-domain states are represented as limited evidence states, not promoted to proof.
- Frozen anchors remain unchanged.

## Tests To Run

- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_rewrite_input.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_pattern_evidence.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_validation_composition.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_f5d096da_compact_natural_fallback_rendering -q`

## Evidence And Caveats

- Anchors: `reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-f5d096da.md`, `reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-780bf5c8.md`, and `reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-01e395d0.md` or `reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-0311b798.md`.
- Preserve evidence rows, mismatch rows, support ratios, and caveat metadata in the DTO even when the renderer later chooses compact prose.
- If a field is unavailable for an anchor, encode that as an explicit missing/partial status rather than omitting the evidence state.

## Files Likely Touched

- `reasoners/bit_manipulation/dto.py`
- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/patterns.py`
- `reasoners/bit_manipulation/validation.py`
- `reasoners/bit_manipulation/tests/test_rewrite_input.py`
- `reasoners/bit_manipulation/tests/test_pattern_evidence.py`
- `reasoners/bit_manipulation/tests/test_validation_composition.py`

## Orchestrator Verification

Run the phase tests, inspect the DTO assertions for anchor coverage and required fields, confirm frozen anchors are unchanged, and record results in the root `EXECUTION.md` plus this phase `EXECUTION.md`.
