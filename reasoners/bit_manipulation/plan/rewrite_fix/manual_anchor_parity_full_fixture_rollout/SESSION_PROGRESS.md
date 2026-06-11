# Session Progression Handoff

Date: 2026-06-11

Plan root: `reasoners/bit_manipulation/plan/rewrite_fix/manual_anchor_parity_full_fixture_rollout/`

## Current State

- No implementation phase has started under this active rollout.
- All phases are `ready-for-agent` after the pre-implementation planning cleanup.
- Work should begin with `phases/01-manual-anchor-parity-harness/`.
- The main AI agent should act as orchestrator/coordinator, not as the primary implementer.
- The main agent owns strategy, phase sequencing, context management, task slicing, subagent prompts, review, integration decisions, and execution-log updates.
- Delegate bite-sized implementation, investigation, and review tasks to subagents.
- Use one implementation subagent at a time, in phase order.
- Keep implementation details and phase records in `EXECUTION.md`, not chat context.

## Decisions Locked This Session

- Active rendered target is every validated-correct accepted canonical bit-manipulation fixture.
- The 23 rows with `validated_correct=false` and `correct=false` are excluded from the active rendered target.
- The final section contract is exactly `## Boxed answer` followed by one `\boxed{[01]{8}}` answer.
- Symbolic manual anchors may keep public symbolic proof payload lines such as `evidence:`, `source:`, `target:`, `check:`, `read_rule:`, `infer:`, `caveat_flags:`, `decision:`, `materialize:`, `validate:`, and `replay:`.
- Final CoT anchors must not contain audit/report/provenance/debug/renderer/comparator/source-cleanup metadata labels.
- `OUT` remains evidence/check data only; it is never an operation source.
- `567e3da4` is resolved: natural anchor says `5 of 9`; symbolic anchor records table-derived `5/9` and fixed-fill `0/9`; no CoT anchor keeps audit-note/source-cleanup metadata for this cleanup.

## Plan Restructure Completed

- Added `reasoners/bit_manipulation/plan/rewrite_fix/INDEX.md` as a lightweight consolidation index.
- Kept `compact_natural_renderer_rollout/` as completed historical rollout context.
- Kept this directory as the active plan root.
- Renamed Phase 07 from unsupported-family implementation to invalid-row exclusion policy:
  - Removed `phases/07-unsupported-family-public-dto-renderer-support/`.
  - Added `phases/07-invalid-fixture-exclusion-target-policy/`.
- Updated Phase 06 to confirm and lock the 23 invalid excluded rows.
- Updated Phase 07 to enforce target selection and invalid-row exclusion.
- Updated Phase 08 to gate all validated-correct accepted fixtures and report the 23 invalid excluded rows separately.

## Validation Already Run

- Manual anchor contract validation previously passed for all 22 anchors:
  - exactly one `## Boxed answer`
  - zero `## Final answer`
  - zero `### Boxed answer`
  - exactly one boxed 8-bit answer
  - symbolic anchors retain allowed symbolic payload keys
  - no banned metadata terms in anchors
- Focused renderer regression previously passed:
  - `uv run --frozen pytest -q reasoners/bit_manipulation/tests/test_fallback_render.py`
  - Result: `74 passed`
- Ruff previously passed for final-section renderer/test slice:
  - `uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py`
- Planning-doc validation after restructure passed:
  - no active `1602/1602`, `1579/1602`, `23 canonical None`, `23 None`, `unsupported family`, `unsupported-family`, `## Final answer`, `### Boxed answer`, or `The final answer is:` hits under `rewrite_fix` markdown
  - `rtk git diff --check -- reasoners/bit_manipulation/plan/rewrite_fix` passed
  - post-edit `plan-enhancer` review returned no findings

## Next Session Start Procedure

1. Work from nested repo root: `references/tonghuikang`.
2. Read, in order:
   - `reasoners/bit_manipulation/plan/rewrite_fix/INDEX.md`
   - this `SESSION_PROGRESS.md`
   - `PLAN_INDEX.md`
   - `PLAN.md`
   - `DECISIONS.md`
   - `EXECUTION.md`
   - `phases/01-manual-anchor-parity-harness/PLAN.md`
   - `phases/01-manual-anchor-parity-harness/TASK.md`
   - `phases/01-manual-anchor-parity-harness/TESTS.md`
3. Record a Phase 01 start entry in `EXECUTION.md` before editing code.
4. As the main agent, stay in orchestrator/coordinator mode: define the bite-sized task, assign it to a subagent, wait for completion, review results, and decide the next slice.
5. Delegate exactly one implementation subagent for the first Phase 01 slice.
6. Build the manual-anchor parity harness through delegated TDD slices.
7. Record RED/GREEN evidence, files changed, tests run, and reviewer notes in `EXECUTION.md` before advancing.

## Orchestrator Role

The main AI agent should primarily coordinate work rather than directly implementing large changes.

Responsibilities:

- Read the active phase docs and choose the next smallest executable slice.
- Write precise subagent prompts with file paths, constraints, expected tests, and required return format.
- Keep only one implementation subagent active at a time unless a phase explicitly permits parallel read-only review.
- Review subagent output before editing the plan state or moving to the next slice.
- Integrate small patches only when needed for coordination, conflict resolution, or final cleanup.
- Keep `EXECUTION.md` current with assigned subagent, scope, changed files, tests, RED/GREEN evidence, reviewer notes, and next-step decision.
- Stop and ask for human direction if phase status, fixture policy, or manual-anchor contract becomes ambiguous.

Subagent responsibilities:

- Execute bite-sized implementation or investigation tasks.
- Preserve public-output invariants and manual-anchor contracts.
- Return exact files changed, tests run, failures, and remaining risks.
- Avoid broad refactors or detector/core DTO changes unless the assigned slice explicitly requires them.

## Phase 01 Objective

Add the symbolic-anchor parity harness for all 11 manual anchors and make current discrepancies explicit without fixing renderer behavior in the same step unless the phase plan allows it.

Phase 01 should especially cover the under-dedicated anchors:

- `567e3da4`
- `d6f4e854`
- `e98106b7`
- `fa3cd146`
- `ffa4e736`
- `ffce9e31`

## Known Future Implementation Gaps

Do not treat these as Phase 01 detector bugs unless a red test proves the current phase needs them:

- Inverted shifted unary public evidence: `567e3da4`, `01e395d0`, `ffa4e736`; current public movement table logic compares raw input bits where manual symbolic evidence needs inverted expected bits for `NOT_SHL_*`, `NOT_SHR_*`, or `NOT_ROTL_*`.
- Derived-column target evidence: `e98106b7` needs public evidence targeting `Col_N`, not only `OUT`.
- Selected-slice/domain-group evidence: `fa3cd146` needs selected-position evidence and `missing_force_zero_domain` handling without full-width overclaiming.
- Composite replay source substitution: multi-step formula replay should substitute public source values, not only do `expression.replace("IN", source_value)`.

## Guardrails

- Do not edit manual CoT anchors casually.
- Do not remove symbolic payload lines from symbolic anchors.
- Do not reintroduce old report/debug public output.
- Do not broaden the active target to invalid rows.
- Do not change detector/core DTO code unless a phase-specific failing test proves the current reasoner fails to detect or return required evidence.
- Do not use fixture-id branches as the implementation strategy.
