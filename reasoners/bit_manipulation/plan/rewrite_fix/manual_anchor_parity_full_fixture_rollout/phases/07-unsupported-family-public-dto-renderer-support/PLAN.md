# Phase 07: Unsupported Family Public DTO And Renderer Support

Status: `ready-for-agent`

## Goal

Implement support for the 23 classified `None` fixtures through public DTO and compact natural renderer support.

## Scope And Non-Goals

Scope: vertical fixture-family slices for unsupported public proof DTO data, renderer-ready evidence, compact rendering, validation, and final answers.

Non-goals: do not add old report/debug fallbacks; do not bypass public proof validation; do not use hidden query-row `OUT`.

## Subagent Instructions

- Use phase 06 classification to choose the smallest next unsupported family slice.
- Start with a failing fixture-level integration test for one representative unsupported fixture.
- Fix each family through public DTO and renderer-ready evidence semantics.
- Preserve duplicate rows/order and formula replay invariants.
- If phase 07 becomes too large, record sub-slices in this phase `EXECUTION.md` rather than creating parallel work.

## TDD Checklist

- RED: representative unsupported fixture returns `None` or fails validation.
- GREEN: representative fixture renders compact natural CoT with one correct boxed answer.
- REFACTOR: generalize only across the classified family after a representative is green.

## Acceptance Criteria

- All 23 previously `None` fixtures render non-`None` compact natural public CoT.
- Public DTOs contain only public evidence, visible trace, validation, materialization, formula replay, and locked final answer data.
- No rendered old report/debug terms appear.
- Boxed answer validation passes for every newly supported fixture.

## Files Likely Touched

- `reasoners/bit_manipulation/rewrite_input.py`
- Reasoner public DTO construction modules as needed
- `reasoners/bit_manipulation/tests/test_reasoning_integration.py`
- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- Family-specific tests under `reasoners/bit_manipulation/tests/`

## Orchestrator Verification

Run representative family tests, integration tests, fallback render tests, disclosure tests, and full bit-manipulation tests before phase 08.
