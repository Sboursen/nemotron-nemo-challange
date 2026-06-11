# Phase 01: Lock f5d096da Baseline

Status: `ready-for-agent`

## Goal

Make the existing compact `f5d096da` behavior the public renderer baseline and explicitly reject old report/debug terms for that slice.

## Scope And Non-Goals

Scope: strengthen the current narrow compact test and validation around `ROTL_5(IN)` root-only rendering.

Non-goals: do not generalize every unary operator yet; do not preserve old report behavior for this matched case.

## Subagent Instructions

- Work from `references/tonghuikang`.
- Start with a failing test that would fail if `f5d096da` used the old report renderer.
- Keep the implementation minimal; this phase should mostly lock behavior and validator expectations.
- Treat `reasoners/bit_manipulation/plan/manual_cot/` as frozen anchors; read them for behavior and structure only.

## TDD Checklist

- RED: add or tighten `test_f5d096da_compact_natural_fallback_rendering` assertions for section order, forbidden old terms, no candidate ids, no raw evidence ids, and exactly one boxed answer.
- GREEN: adjust renderer/validator only if the strengthened assertions fail.
- REFACTOR: remove any narrow duplication only after tests pass.

## Acceptance Criteria

- `f5d096da` starts with `# Bit manipulation proof`.
- It includes `## Support rows`, `## Query row`, `## Formula Search`, `## Found formula`, `## Formula replay`, and `## Boxed answer` in order.
- It does not include `## Column plan`, `## Target`, `## Target evaluation`, `## Steps`, `candidate_`, raw evidence ids, `Target_Explaining_Bundle`, or report labels.
- It renders complete visible support before `Col_1 = `ROTL_5(IN)``.
- It renders root validation with `OUT full value` and `status`.
- Frozen anchors remain unchanged.

## Tests To Run

- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_f5d096da_compact_natural_fallback_rendering -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q`

## Evidence And Caveats

- Use `reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-f5d096da.md` as the compact anchor.
- Do not add composition wording to this simple unary root case.
- Do not remove evidence rows or root-validation rows.

## Files Likely Touched

- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- `reasoners/bit_manipulation/rewrite_input.py`

## Orchestrator Verification

Run the phase tests, inspect the diff for old-renderer compatibility logic, and record results in the root `EXECUTION.md` plus this phase `EXECUTION.md`.
