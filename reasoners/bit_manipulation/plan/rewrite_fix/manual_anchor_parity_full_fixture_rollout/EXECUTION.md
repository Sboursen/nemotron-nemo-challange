# Execution Log

## Orchestrator Rules

- Delegate only one implementation subagent at a time.
- Do not run parallel subagents.
- Assign phases in order unless a phase is explicitly moved to `needs-info` or `wontfix` with a recorded reason.
- Before each phase, record assigned subagent, start time, and phase path.
- After each phase, record changed files, tests run, RED/GREEN evidence, result, reviewer notes, and whether the next phase may start.
- Manual CoT anchors under `reasoners/bit_manipulation/plan/manual_cot/` are behavioral anchors. Do not edit them casually; document explicit contract-normalization or table/prose corrections.
- Old report/debug public behavior is forbidden.

## Readiness

- Created from the post-rollout discovery that validation passed while deeper manual semantic comparison still found discrepancies.
- All phases are currently `ready-for-agent` after the invalid-row exclusion policy decision.
- Phase 07 has been renamed and restructured as invalid-row exclusion and active-target selection.
- Current continuation handoff is recorded in `SESSION_PROGRESS.md`.
- No implementation phase has run under this plan.

## Phase Records

No phase records yet.
