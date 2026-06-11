# Phase 02: Convert Fallback Contract Tests

Status: `ready-for-agent`

## Goal

Move fallback tests away from old report sections and toward compact natural CoT contract assertions across the existing required fallback test surface.

## Scope And Non-Goals

Scope: update tests and validation expectations that currently require `## Target evaluation`, `## Steps`, raw materialization ids, or raw evidence ids in rendered output.

Non-goals: do not implement all operator-specific evidence rendering in this phase; use fixture-specific skips or focused assertions only when a later phase owns the missing renderer capability.

## Subagent Instructions

- Start by making one old-contract assertion fail for the correct reason, such as expecting `## Formula replay` instead of `## Target evaluation`.
- Replace old-renderer assertions with compact natural structural assertions.
- Keep tests public-interface focused: `render_deterministic_fallback`, `validate_rendered_rewrite`, and `reasoning_bit_manipulation`.
- Do not require candidate ids or raw evidence ids to appear.
- Treat `reasoners/bit_manipulation/plan/manual_cot/` as frozen anchors; tests should use them as behavioral/structure references, not mutable text snapshots.

## TDD Checklist

- RED: convert one or more fallback tests so the old report renderer fails.
- GREEN: update validation/rendering minimally enough that converted tests pass where renderer coverage exists.
- REFACTOR: centralize compact section-order/forbidden-term test helpers if useful.

## Acceptance Criteria

- Tests no longer assert `## Target evaluation` as required output.
- Validator accepts semantic compact coverage without raw candidate/evidence ids.
- Validator rejects forbidden old report/debug terms when present in final CoT.
- Existing `f5d096da` compact test still passes.
- Frozen anchors remain unchanged.

## Tests To Run

- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_rewrite_input.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_public_api.py -q`

## Evidence And Caveats

- Do not fake compact natural evidence by allowing summary-only prose to satisfy all future phases.
- Tests may defer operator-specific fixture expectations to later phases, but must not preserve old report assertions as the default target.
- Manual CoTs are anchors for structure and evidence boundaries; do not create exact full-prose golden snapshots from them.

## Files Likely Touched

- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- `reasoners/bit_manipulation/tests/test_rewrite_input.py`
- `reasoners/bit_manipulation/rewrite_input.py`

## Orchestrator Verification

Check that tests express the compact public contract and do not merely loosen all validation. Record converted assertions and remaining deferred fixtures.
