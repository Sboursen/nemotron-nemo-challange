# Phase 09: Token, Invariant, And Progress Verification

Status: `ready-for-agent`

## Goal

Verify compact natural renderer invariants and record rollout progress without weakening evidence constraints.

## Scope And Non-Goals

Scope: invariant tests, token/prose checks where tooling exists, progress documentation, and final procedural renderer verification.

Non-goals: new renderer features, evidence deletion for token savings, generated rewrite output.

## Subagent Instructions

- Start with RED invariant tests if any core invariant is not yet tested.
- Add token/prose checks only if they are deterministic and lightweight.
- Update progress docs only after code/tests prove the rollout state.
- Treat `reasoners/bit_manipulation/plan/manual_cot/` as frozen anchors; read them for behavior and structure only.

## TDD Checklist

- RED: add missing invariant tests for forbidden headings/terms, exactly one boxed answer, root-only `OUT full value`, formula replay completeness, and duplicate query-value preservation.
- GREEN: fix renderer/validator only if invariants fail.
- REFACTOR: consolidate invariant helpers.
- RECORD: update rollout/progress documentation with completed phases and residual risks.

## Acceptance Criteria

- Compact output keeps all support rows, evidence rows, mismatch rows, materialization rows, found-formula rows, formula-replay rows, and one boxed answer.
- No old report/debug terms appear in final CoT.
- Formula replay includes every public column in order and preserves duplicate query values as separate rows.
- Root-only validation rule is enforced.
- Progress docs identify invalid excluded rows separately from validated-correct accepted renderer coverage.
- Frozen anchors remain unchanged.

## Tests To Run

- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_final_answer.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q`

## Evidence And Caveats

- Token reduction may only remove repeated prose, not evidence.
- If token checks fail, record the largest prose sinks; do not remove mandatory rows.
- Docs/progress updates must state any procedural renderer residual risks without treating generated rewrite output as a rollout target.

## Files Likely Touched

- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- `reasoners/bit_manipulation/tests/test_reasoning_integration.py`
- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/EXECUTION.md`

## Orchestrator Verification

Run the invariant tests, inspect progress-doc changes for accuracy, and record final rollout status plus any residual risks.
