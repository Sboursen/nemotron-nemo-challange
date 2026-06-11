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

### Phase 01 - Manual Anchor Parity Harness

- Status: completed.
- Started: 2026-06-11.
- Pre-work checkpoint commit: `2ea31a095d Checkpoint manual anchor rollout state`.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/manual_anchor_parity_full_fixture_rollout/phases/01-manual-anchor-parity-harness/`.
- Assigned subagent slice: implementer, add the all-manual-anchor parity harness and fixture-specific tests only.
- Scope guard: tests/comparator helpers only unless a tiny harness wiring change is required; do not fix renderer discrepancies in Phase 01.
- Expected RED: at least one known WARN/manual-parity discrepancy is exposed while final-answer and public-output invariants remain separate.
- Changed files: `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: delegated subagent first ran `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_manual_anchor_parity_red_567e3da4_replay_substitution -q`; it failed as expected because the rendered replay used `AND(Col_1,Col_2)` instead of the symbolic-anchor substituted replay `AND(10000100,11111111)`.
- GREEN evidence: focused fallback suite `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` passed with `98 passed, 14 xfailed`; full bit-manipulation suite `uv run --frozen pytest reasoners/bit_manipulation/tests -q` passed with `408 passed, 14 xfailed`; `uv run --frozen ruff check reasoners/bit_manipulation/tests/test_fallback_render.py` passed.
- Reviewer notes: all 11 manual anchor ids are represented; the six previously under-dedicated ids are explicit; final-answer/public-output validity is separate from deeper symbolic parity; known renderer parity gaps are encoded as xfails for later phases; manual anchors and renderer code were not modified.
- Next phase decision: Phase 02 may start.
- Result: Phase 01 complete.

### Phase 02 - Expanded Formula Rendering

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/manual_anchor_parity_full_fixture_rollout/phases/02-expanded-formula-rendering/`.
- Assigned subagent slice: implementer, add manual-anchor-equivalent expanded found-formula rendering with tests.
- Scope guard: compact natural `## Found formula` rendering and validation/tests only; do not change solver formula selection or expose private formula ids/keys.
- Expected RED: formula parity tests fail on column-only found formulas.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: delegated subagent first ran `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_01e395d0_found_formula_expands_public_column_expressions -q`; it failed because `## Found formula` lacked public per-column lines such as `Col_1 = `SHR_4(IN)``.
- GREEN evidence: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` passed with `110 passed, 14 xfailed`; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q` passed with `15 passed`; full bit-manipulation suite `uv run --frozen pytest reasoners/bit_manipulation/tests -q` passed with `420 passed, 14 xfailed`; `uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py` passed.
- Reviewer notes: renderer now emits every public `Col_N = expression` line from `column_plan` and recursively expands the root formula from public column expressions; replay substitutions remain intentionally unchanged for Phase 03; no manual anchors were modified.
- Next phase decision: Phase 03 may start.
- Result: Phase 02 complete.

### Phase 03 - Composite Replay Source Substitution

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/manual_anchor_parity_full_fixture_rollout/phases/03-composite-replay-source-substitution/`.
- Assigned subagent slice: implementer, substitute public query-row source values into composite formula replay calculations while preserving replay expression/value columns, duplicate rows, and row order.
- Scope guard: `## Formula replay` calculation text and validation/tests only; do not omit replay rows, collapse duplicate values, change solver formula selection, or expose private formula ids/keys.
- Expected RED: representative composite replay tests fail because calculations still show `Col_N` operands instead of concrete binary source values.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: delegated subagent first ran `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q -k 'formula_replay_substitutes'`; both focused replay-substitution tests failed because composite calculations still used opaque operands such as `AND(Col_1,Col_2)` and `XOR(Col_2,Col_3)`.
- GREEN evidence: orchestrator verified `uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q` passed with `15 passed`; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` passed with `112 passed, 14 xfailed`; full bit-manipulation suite `uv run --frozen pytest reasoners/bit_manipulation/tests -q` passed with `422 passed, 14 xfailed`; `uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_formula_replay.py reasoners/bit_manipulation/tests/test_fallback_render.py` passed.
- Reviewer notes: replay rendering and replay validation now share public `source_values` substitution, preserving expression/value columns, duplicate replay rows, and materialization/final-answer-path order; no manual anchors were modified.
- Next phase decision: Phase 04 may start.
- Result: Phase 03 complete.

### Phase 04 - Anchor-Specific Caveat Wording

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/manual_anchor_parity_full_fixture_rollout/phases/04-anchor-specific-caveat-wording/`.
- Assigned subagent slice: implementer, restore manual-anchor-specific caveat/status semantics in compact natural rendering while preserving mismatch rows, support ratios, and missing-domain metadata.
- Scope guard: caveat/status selection and compact materialize-for-later prose only; do not overclaim weak Step_1 evidence as a complete proof, delete mismatch or missing-domain data, or reintroduce old report/debug terms.
- Expected RED: focused caveat tests fail because rendered wording collapses weak/partial/fill/alignment/polarity cases into generic partial/limited wording.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: delegated subagent first ran `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q -k 'manual_anchor_caveats_render_weak_fill_and_polarity_specific_terms or manual_anchor_composition_caveats_keep_selected_intermediate_distinct'`; both focused tests failed because rendered output lacked caveat terms including `weak visible support` and `selected positions only`.
- GREEN evidence: orchestrator verified `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` passed with `115 passed, 13 xfailed`; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q` passed with `64 passed`; full bit-manipulation suite `uv run --frozen pytest reasoners/bit_manipulation/tests -q` passed with `425 passed, 13 xfailed`; `uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py` passed.
- Reviewer notes: renderer now distinguishes weak visible support, composition-masked fixed-fill caveats, alignment-only/polarity-aware alignment, materialized-operand wording, selected-position intermediate evidence, missing composition domains, and root caveat resolution without deleting ratios/mismatch rows or introducing old report/debug terms; an obsolete `567e3da4` xfail marker was removed after the tripwire began passing.
- Next phase decision: Phase 05 may start.
- Result: Phase 04 complete.

### Phase 05 - All-Anchor Semantic Comparator

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/manual_anchor_parity_full_fixture_rollout/phases/05-all-anchor-semantic-comparator/`.
- Assigned subagent slice: implementer, create and pass the final semantic comparator gate requiring all 11 frozen manual anchors to pass rendered/manual parity.
- Scope guard: comparator rules, all-anchor test gate, and minimal remaining renderer fixes only; do not require exact full-prose equality, depend on private/debug artifacts, or edit manual anchors.
- Expected RED: all-anchor comparator reports remaining fixture-specific discrepancy classes before final fixes.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: delegated subagent ran the strict manual-anchor parity gate with `--runxfail`; all 11 anchors failed due to remaining ratio/caveat-class comparator gaps. Dedicated strict tripwires for `e98106b7` and `fa3cd146` failed because `e98106b7` lacked derived-column rendering and `fa3cd146` lacked explicit root full-width validation wording.
- GREEN evidence: orchestrator verified `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` passed with `129 passed`; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q` passed with `15 passed`; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q` passed with `64 passed`; full bit-manipulation suite `uv run --frozen pytest reasoners/bit_manipulation/tests -q` passed with `439 passed`; `uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py` passed.
- Reviewer notes: manual-anchor parity xfails were retired; all 11 symbolic anchors now pass the strict semantic comparator; comparator checks expanded formulas, replay rows, root validation, caveat classes, boxed answer, and forbidden terms without exact full-prose snapshots; renderer gained minimal public derived-column materialization and root full-width validation wording; no manual anchors were modified.
- Next phase decision: Phase 06 may start.
- Result: Phase 05 complete.

### Phase 06 - Confirm Invalid Excluded Rows

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/manual_anchor_parity_full_fixture_rollout/phases/06-classify-none-fixtures/`.
- Assigned subagent slice: implementer, confirm and lock the 23 invalid excluded-row inventory with family buckets, `validated_correct=false`, `correct=false`, and `input_acceptance_gate` exclusion reason.
- Scope guard: diagnostic classifier/test and execution-record updates only; do not implement renderer/DTO support for invalid rows or loosen input acceptance.
- Scratchpad instruction: any scratch files must be written only under `reasoners/bit_manipulation/.tmp/`.
- Expected RED: classification gate observes the current 23 invalid rejected rows and fails until the deterministic inventory/classifier is recorded.
- Changed files: `reasoners/bit_manipulation/tests/fixtures.py`, `reasoners/bit_manipulation/tests/test_reasoning_integration.py`, phase/root `EXECUTION.md`.
- Locked invalid ids: `0df8306a`, `101410e4`, `177b7d80`, `257e7158`, `2841d283`, `288c7eca`, `4b8f6727`, `5791e7c4`, `5a6dd286`, `6abc8047`, `78616706`, `82d937aa`, `8631d7b6`, `955e8713`, `9b1761fb`, `a84ac590`, `ccf02dee`, `cf5b4ab4`, `d9ce7d0d`, `e3590284`, `e5bb9b26`, `f507b7f1`, `fee5976e`.
- Family buckets: `phase1_base=4`, `phase2_binary=7`, `phase3_ternary=3`, `phase4_nested_binary=4`, `phase5_residual=5`.
- Exclusion policy verified for every row: `validated_correct=false`, `correct=false`, rejected by `input_acceptance_gate` / `input_not_validated_correct` with message `Bit-manipulation investigation row is not an accepted validated row.`
- RED evidence: focused classifier test failed before helper/inventory implementation because the invalid inventory/classifier symbols were missing from `fixtures.py`.
- GREEN evidence: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py::test_invalid_excluded_fixture_inventory_is_input_acceptance_gated -q` passed; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py -q` passed with `7 passed`; `uv run --frozen pytest reasoners/bit_manipulation/tests -q` passed with `440 passed`; ruff checks passed.
- Reviewer notes: invalid-row inventory is reusable from `tests/fixtures.py`; public renderer/DTO acceptance behavior was not loosened; no scratch files were created.
- Next phase decision: Phase 07 may start.
- Result: Phase 06 complete.

### Phase 07 - Invalid Fixture Exclusion Target Policy

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/manual_anchor_parity_full_fixture_rollout/phases/07-invalid-fixture-exclusion-target-policy/`.
- Assigned subagent slice: implementer, enforce accepted-fixture sweep target selection that excludes the 23 invalid rows and reports accepted rendered metrics separately from invalid excluded metrics.
- Scope guard: target-selection tests/helpers and reporting only; do not implement renderer support for invalid rows, loosen input acceptance, add old report/debug fallbacks, or use hidden query-row `OUT`.
- Scratchpad instruction: any scratch files must be written only under `reasoners/bit_manipulation/.tmp/`.
- Expected RED: target-selection metrics either count invalid rows as accepted rendering failures or do not report their exclusion explicitly.
- Changed files: `reasoners/bit_manipulation/tests/fixtures.py`, `reasoners/bit_manipulation/tests/test_reasoning_integration.py`.
- RED evidence: delegated subagent first ran `uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py -q`; collection failed because `select_validated_correct_fixture_targets` did not exist yet.
- GREEN evidence: orchestrator verified `uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py -q` passed with `8 passed`; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` passed with `129 passed`; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q` passed with `64 passed`; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q` passed with `15 passed`; full bit-manipulation suite `uv run --frozen pytest reasoners/bit_manipulation/tests -q` passed with `441 passed`; `uv run --frozen ruff check reasoners/bit_manipulation/tests/fixtures.py reasoners/bit_manipulation/tests/test_reasoning_integration.py` passed.
- Reviewer notes: target-selection helper reports accepted render targets separately from invalid excluded rows; all 23 invalid ids are excluded from accepted metrics, counted separately, and not treated as renderer failures; renderer behavior and input acceptance remained unchanged; subagent created no scratch files.
- Next phase decision: Phase 08 may start.
- Result: Phase 07 complete.

### Phase 08 - Full Canonical Sweep Gate

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/manual_anchor_parity_full_fixture_rollout/phases/08-full-canonical-sweep-gate/`.
- Assigned subagent slice: implementer, add and pass the final accepted-fixture sweep gate for every validated-correct accepted canonical fixture with separate invalid excluded-row reporting.
- Scope guard: full accepted-fixture sweep test/gate, invariant reporting, excluded-row reporting, and minimal final fixes only; do not loosen validation, hide accepted-fixture `None` outputs as `rule_unknown`, count invalid rows as accepted fixtures, or reintroduce old report/debug behavior.
- Scratchpad instruction: any scratch files must be written only under `reasoners/bit_manipulation/.tmp/`.
- Expected RED: full sweep gate fails if any accepted fixture returns `None` or violates boxed/validation/old-report invariants.
- Changed files: `reasoners/bit_manipulation/tests/fixtures.py`, `reasoners/bit_manipulation/tests/test_reasoning_integration.py`.
- RED evidence: delegated subagent first ran `uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py::test_full_validated_correct_accepted_fixture_sweep_public_output_gate -q`; it timed out at 120s before completion, proving the initial gate needed long-running sweep handling, but no invariant failure was observed because the longer run passed.
- GREEN evidence: orchestrator verified focused final sweep `uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py::test_full_validated_correct_accepted_fixture_sweep_public_output_gate -q` passed with `1 passed in 463.95s`; full integration suite `uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py -q` passed with `9 passed in 482.45s`; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` passed with `129 passed`; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q` passed with `64 passed`; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q` passed with `15 passed`; full bit-manipulation suite `uv run --frozen pytest reasoners/bit_manipulation/tests -q` passed with `442 passed`; `uv run --frozen ruff check reasoners/bit_manipulation/tests/fixtures.py reasoners/bit_manipulation/tests/test_reasoning_integration.py reasoners/bit_manipulation/rewrite_input.py` passed.
- Final sweep metrics: accepted target count `1579`; invalid excluded count `23`; accepted-fixture `None` outputs `0`; boxed mismatches `0`; multibox outputs `0`; validation errors `0`; old report/debug public outputs `0`.
- Reviewer notes: final sweep uses accepted validated targets from the Phase 07 target-selection helper, excludes invalid rows from active rendering metrics, validates rendered public output against rewrite input, and keeps failures actionable by fixture id/invariant; no scratch files were created.
- Next phase decision: rollout implementation complete.
- Result: Phase 08 complete.
