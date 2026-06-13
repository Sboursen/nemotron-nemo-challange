# Execution

## 2026-06-11 Start

- Pre-work commit: `77e31a882c Complete manual anchor rollout`.
- User contract: do not overfit the CoT template to anchors, but make the default reasoner output use the symbolic-anchor structure. For the 11 anchors, generated CoTs should match the frozen symbolic golden CoTs structurally; for other validated-correct problems, the same structure applies with different data.
- Strictness: strict structural parity, not byte-for-byte whitespace equality.
- Default output decision: `reasoning_bit_manipulation(...)` should emit symbolic-template CoT by default.
- Scratchpad: subagents must use only `reasoners/bit_manipulation/.tmp/` for scratch files.

## Phase Records

### Phase 01 - Strict Symbolic Comparator

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/01-strict-symbolic-comparator/`.
- Assigned subagent slice: implementer, add strict structural comparator tests for all 11 frozen symbolic anchors and expose current renderer mismatches.
- Scope guard: tests/comparator helpers only unless tiny harness wiring is required; do not fix renderer behavior in this phase.
- Expected RED: generated CoTs fail strict structural parity against symbolic anchors for known intermediate evidence/template mismatch classes.
- Changed files: `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_generated_cot_strictly_matches_symbolic_manual_anchor_structure -q` failed `11 failed`.
- Failure classes: `proof_keys`, `proof_lines`, `section_skeleton`, `table_headers`, `table_rows`.
- Full impacted suite after comparator addition: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` => `11 failed, 129 passed`.
- Ruff: `uv run --frozen ruff check reasoners/bit_manipulation/tests/test_fallback_render.py` passed.
- Reviewer note: comparator covers all 11 frozen symbolic anchors and compares generated renderer output to symbolic anchors only. Natural anchors are not used.
- Next decision: start renderer alignment with universal symbolic-template emission rather than fixture-specific fixes.

### Phase 02 - Symbolic Proof-Line Renderer

- Status: completed.
- Started: 2026-06-11.
- Assigned subagent slice: implementer, add generalized symbolic proof-key/proof-line rendering for evidence blocks, preserving public boundary and no fixture-id branches.
- Expected RED: focused strict comparator failures show missing `visible`, `sources`, `policy`, `evidence`, `source`, `target`, `check`, `read_rule`, `infer`, `caveat_flags`, `decision`, `materialize`, `validate`, and `replay` proof lines.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: focused tests for `f5d096da` and `780bf5c8` initially failed because generated output missed symbolic `visible:` and evidence proof lines.
- GREEN evidence: focused symbolic proof-line tests passed.
- Strict comparator after this slice: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_generated_cot_strictly_matches_symbolic_manual_anchor_structure -q` => `10 failed, 1 passed`; `f5d096da` now passes strict structure.
- Full fallback render suite after this slice: `10 failed, 132 passed`.
- Ruff: `uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py` passed.
- Scratch files: none.
- Reviewer note: remaining strict failures are concentrated in section/materialization grouping, table headers/rows, and exact evidence selection/order.

### Phase 03 - Materialization and Table Skeleton Alignment

- Status: completed.
- Started: 2026-06-11.
- Assigned subagent slice: implementer, align symbolic section skeletons and materialization table grouping for multi-column Step_1/Step_N blocks.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Expected RED: remaining strict comparator failures show missing `#### Step_1 materialization` and extra root/intermediate `#### Col_N evidence` sections, plus split one-column materialization tables where anchors use combined materialization tables.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: focused tests failed for missing `#### Step_1 materialization`, split one-column materialization tables, and extra `#### Col_4 evidence` in `0311b798` / `034fb629`.
- GREEN evidence: focused Phase 03 tests passed (`4 passed`).
- Strict comparator after this slice: `10 failed, 1 passed`; `f5d096da` remains pass.
- Full fallback render suite after this slice: `10 failed, 136 passed`.
- Ruff passed for `rewrite_input.py` and `test_fallback_render.py`.
- Scratch files: none.
- Reviewer note: strict comparator count did not improve because the remaining failures are dominated by evidence selection/table headers/rows and exact proof-line order.

### Phase 04 - Unary Evidence Selection and Headers

- Status: completed.
- Started: 2026-06-11.
- Assigned subagent slice: implementer, align unary evidence table families, headers, selected bit positions, inverted movement, fixed-fill labels, and proof lines for representative unary anchors.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Expected RED: strict comparator still shows mismatched unary table headers/rows such as `checked OUT positions` vs `checked bit positions`, direct movement where anchors require inverted movement, full-width/fixed-fill overchecks where anchors require selected visible movement rows, and expression labels such as `SHR_7(IN) high zero-fill` vs `SHR_7 high fill`.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: focused tests failed for old fixed-fill headers/labels, direct `NOT_*` movement instead of inverted movement, and zero-support fixed-fill evidence before useful selected movement evidence.
- GREEN evidence: focused Phase 04 tests passed (`3 passed`).
- Strict comparator after this slice: `10 failed, 1 passed`; `f5d096da` remains pass.
- Ruff passed for `rewrite_input.py` and `test_fallback_render.py`.
- Scratch files: none.
- Reviewer note: unary formatting improved for `780bf5c8`, `567e3da4`, and `ffce9e31`, but remaining strict failures are dominated by composition-domain section shape/orientation plus deeper selected-slice evidence selection.

### Phase 05 - Composition Domain Structure

- Status: completed.
- Started: 2026-06-11.
- Assigned subagent slice: implementer, align composition-domain sections, control/source orientation, domain labels, proof lines, and root materialization suppression for representative binary/ternary anchors.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Expected RED: current strict failures show extra `#### Col_N evidence` headings for root composition, `expected_output` where anchors require `forced_output`, AND domain control/source reversal, and lowercase `majority OUT bits` vs `MAJ OUT bits`.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: focused Phase 05 tests initially failed for `780bf5c8` force-domain `read_rule`, `567e3da4` AND control/source orientation, and `0311b798` majority table label.
- GREEN evidence: focused Phase 05 tests passed (`3 passed`); focused plus regression passed (`4 passed`).
- Strict comparator after this slice: `10 failed, 1 passed`; `f5d096da` remains pass.
- Full fallback render suite after this slice: `140 passed, 10 failed`.
- Ruff passed for `rewrite_input.py` and `test_fallback_render.py`.
- Scratch files: none.
- Reviewer note: composition-domain orientation and labels improved, but remaining strict failures are dominated by section-shape inclusion/pruning and selected-slice evidence selection.

### Phase 06 - Section Shape Pruning

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/06-section-shape-pruning/`.
- Assigned subagent slice: implementer, align section inclusion/pruning for materialization, root composition domains, and missing root evidence sections.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Expected RED: focused tests fail for extra `#### Step_1 materialization`, extra root domain subsections, and missing root `#### Col_4 evidence` sections.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: focused Phase 06 tests failed for extra `#### Step_1 materialization` in `780bf5c8`, extra root domain subheadings in `567e3da4`/`d6f4e854`/`ffce9e31`, and missing root `#### Col_4 evidence` in `e98106b7`/`ffa4e736`.
- GREEN evidence: focused Phase 06 tests passed (`6 passed`); focused plus related shape tests passed (`8 passed`).
- Strict comparator after this slice: `2 passed, 9 failed`; newly passing anchor: `780bf5c8`. Passing anchors: `f5d096da`, `780bf5c8`.
- Full fallback render suite after this slice: `147 passed, 9 failed`; failures are remaining strict comparator cases.
- Ruff passed for `rewrite_input.py` and `test_fallback_render.py`.
- Scratch files: none.
- Reviewer note: remaining failures are evidence/table/proof-line parity, especially selected-slice unary evidence, derived-column table detail, and caveat flag exactness.

### Phase 07 - Proof-Line Exactness

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/07-proof-line-exactness/`.
- Assigned subagent slice: implementer, align proof-line formatting/flags for `ffce9e31` and `567e3da4` without changing selected-slice evidence discovery.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Expected RED: focused tests fail for missing `visible_positions_only`, wrapped bit-range formatting, caveat flag exactness, and missing `validate: support_rows(Col_N,OUT)`.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: focused Phase 07 tests failed for missing `visible_positions_only` in `ffce9e31`, and for `567e3da4` wrapped movement proof/table formatting plus missing `validate: support_rows(Col_3,OUT)`.
- GREEN evidence: focused Phase 07 tests passed (`2 passed`).
- Strict comparator after this slice: `3 passed, 8 failed`; newly passing anchor: `ffce9e31`. Passing anchors: `f5d096da`, `780bf5c8`, `ffce9e31`.
- Full fallback render suite after this slice: `150 passed, 8 failed`; failures are remaining strict comparator cases.
- Ruff passed for `rewrite_input.py` and `test_fallback_render.py`.
- Scratch files: none.
- Reviewer note: `567e3da4` is reduced to one fixed-fill table-row mismatch; selected-slice evidence discovery remains out of scope for this phase.

### Phase 08 - Masked Fixed-Fill Row Format

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/08-masked-fixed-fill-row-format/`.
- Assigned subagent slice: implementer, align composition-masked fixed-fill row formatting for `NOT_SHL_*` without fixture-id branches.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Expected RED: focused test fails because generated `567e3da4` fixed-fill row renders full `b6..b0` fill instead of masked checked positions `b6..b4,b1..b0`.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: focused Phase 08 test failed because generated `567e3da4` row rendered `b6..b0 | 1111111 | 0010011` instead of `b6..b4,b1..b0 | 111 / 11 | 001 / 11`.
- GREEN evidence: focused Phase 08 test and strict `567e3da4` comparator passed (`2 passed`).
- Strict comparator after this slice: `4 passed, 7 failed`; newly passing anchor: `567e3da4`. Passing anchors: `f5d096da`, `780bf5c8`, `567e3da4`, `ffce9e31`.
- Full fallback render suite after this slice: `152 passed, 7 failed`; failures are remaining strict comparator cases.
- Ruff passed for `rewrite_input.py` and `test_fallback_render.py`.
- Scratch files: none.
- Reviewer note: remaining failures are outside this phase and involve selected-slice unary evidence, derived-column table detail, and complex intermediate composition evidence.

### Phase 09 - Derived Column Evidence Detail

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/09-derived-column-evidence-detail/`.
- Assigned subagent slice: implementer, align derived-column evidence table/proof detail for `e98106b7` without selected-slice discovery or fixture-id branches.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Expected RED: focused tests fail because derived-column tables are too compact and missing source `IN` positions/bits, `NOT IN bits`, and symbolic derived-column proof lines.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`, `reasoners/bit_manipulation/plan/manual_cot/manual-symbolic-cot-e98106b7.md`.
- RED evidence: focused Phase 09 tests initially failed because generated derived-column evidence tables were compact and missing source `IN` positions/bits, `NOT IN bits`, derived `Col_N` proof-line order, and fixed-fill detail.
- GREEN evidence: focused Phase 09 tests passed (`2 passed`).
- Source-anchor correction: Phase 09 exposed an inconsistent frozen symbolic row in `manual-symbolic-cot-e98106b7.md`: Row_6 `Col_1 = ROTL_5(IN)` listed `IN bits` as `000 / 01101`, but `IN=01000011` with source positions `b2..b0,b7..b3` gives `011 / 01000` and `ROTL_5(IN)=01101000`. User approved correcting the anchor row to `011 / 01000`.
- Strict `e98106b7` comparator after correction: passed (`1 passed`).
- Strict comparator after this slice: `5 passed, 6 failed`; newly passing anchor: `e98106b7`. Passing anchors: `f5d096da`, `780bf5c8`, `567e3da4`, `e98106b7`, `ffce9e31`.
- Full fallback render suite after this slice: `155 passed, 6 failed`; failures are remaining strict comparator cases.
- Ruff passed for `rewrite_input.py` and `test_fallback_render.py`.
- Scratch files: none.
- Reviewer note: remaining failures are selected-slice unary evidence and complex intermediate composition evidence for `01e395d0`, `0311b798`, `034fb629`, `d6f4e854`, `fa3cd146`, and `ffa4e736`.

### Phase 10 - Simple Selected Unary Evidence

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/10-simple-selected-unary-evidence/`.
- Assigned subagent slice: implementer, align simple selected unary movement/fixed-fill evidence for `d6f4e854` without fixture-id branches.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Expected RED: focused tests fail because generated `d6f4e854` still prefers broad/full-output fixed-fill and movement checks instead of selected visible movement/fill evidence.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: focused `phase_10 or d6f4e854` command initially failed because generated `d6f4e854` used broad fixed-fill/movement instead of selected `bit_1 -> bit_4`, `bit_5 -> bit_1`, and selected fill evidence.
- GREEN evidence: focused Phase 10 tests passed (`7 passed, 155 deselected`).
- Strict `d6f4e854` comparator: passed (`1 passed`).
- Strict comparator after this slice: `6 passed, 5 failed`; newly passing anchor: `d6f4e854`. Passing anchors: `f5d096da`, `780bf5c8`, `567e3da4`, `d6f4e854`, `e98106b7`, `ffce9e31`.
- Full fallback render suite after this slice: `157 passed, 5 failed`; failures are remaining strict comparator cases.
- Ruff passed for `rewrite_input.py` and `test_fallback_render.py`.
- Scratch files: none.
- Reviewer note: remaining failures are selected-slice/complex composition cases for `01e395d0`, `0311b798`, `034fb629`, `fa3cd146`, and `ffa4e736`.

### Phase 11 - Direct Ternary Selected Unary Evidence

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/11-direct-ternary-selected-unary/`.
- Assigned subagent slice: implementer, align direct ternary selected unary evidence for `0311b798` and `034fb629` without fixture-id branches.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Expected RED: focused tests fail because generated `0311b798`/`034fb629` still use broad/full-output movement or fixed-fill evidence instead of selected single-bit movement witnesses.
- Restart note: initial delegation stopped before editing because this phase plan incorrectly listed `0311b798` `Col_3` as `bit_6 -> bit_3` and `034fb629` `Col_3` as `bit_6 -> bit_3`. The frozen symbolic anchors require `0311b798` `Col_3` `bit_0 -> bit_5` and `034fb629` `Col_3` `bit_7 -> bit_4`. Plan corrected to target frozen anchors exactly.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: focused Phase 11 command initially failed because generated `0311b798`/`034fb629` still used broad/full-output movement or fixed-fill evidence and extra Step_1 materialization.
- GREEN evidence: focused Phase 11 command passed (`18 passed, 146 deselected`).
- Strict comparators for `0311b798` and `034fb629`: both passed.
- Strict comparator after this slice: `8 passed, 3 failed`; newly passing anchors: `0311b798`, `034fb629`. Remaining failing anchors: `01e395d0`, `fa3cd146`, `ffa4e736`.
- Full fallback render suite after this slice: `161 passed, 3 failed`; failures are remaining strict comparator cases.
- Ruff passed for `rewrite_input.py` and `test_fallback_render.py`.
- Scratch files: none.
- Reviewer note: remaining failures are one weak/direct ternary case (`ffa4e736`) and two complex/nested cases (`01e395d0`, `fa3cd146`).

### Phase 12 - Weak Direct Ternary Selected Unary Evidence

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/12-weak-direct-ternary-selected-unary/`.
- Assigned subagent slice: implementer, align weak direct ternary selected unary evidence for `ffa4e736` without fixture-id branches.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Expected RED: focused tests fail because generated `ffa4e736` still renders broad fixed-fill/evidence before selected weak movement witnesses.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: focused Phase 12 command initially failed because generated `ffa4e736` still rendered broad fixed-fill/evidence before selected weak movement witnesses.
- GREEN evidence: focused Phase 12 command passed (`8 passed, 158 deselected`).
- Strict `ffa4e736` comparator: passed.
- Strict comparator after this slice: `9 passed, 2 failed`; newly passing anchor: `ffa4e736`. Remaining failing anchors: `01e395d0`, `fa3cd146`.
- Full fallback render suite after this slice: `164 passed, 2 failed`; failures are remaining strict comparator cases.
- Ruff passed for `rewrite_input.py` and `test_fallback_render.py`.
- Scratch files: none.
- Reviewer note: remaining failures are the composite two-step case `01e395d0` and nested selected-slice/composition case `fa3cd146`.

### Phase 13 - Composite Two-Step Selected Evidence

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/13-composite-two-step-selected-evidence/`.
- Assigned subagent slice: implementer, align composite two-step selected evidence for `01e395d0` without fixture-id branches.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Expected RED: focused tests fail because generated `01e395d0` still uses broad unary movement, extra Step_1 materialization heading, extra composition wrappers/domain headings, and broad intermediate/root domain rows.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: focused Phase 13 command initially failed because generated `01e395d0` still used broad unary movement, extra Step_1 materialization heading, extra composition wrappers/domain headings, and broad intermediate/root domain rows.
- GREEN evidence: focused Phase 13 command passed (`13 passed, 155 deselected`).
- Strict `01e395d0` comparator: passed.
- Strict comparator after this slice: `10 passed, 1 failed`; newly passing anchor: `01e395d0`. Remaining failing anchor: `fa3cd146`.
- Full fallback render suite after this slice: `167 passed, 1 failed`; failure is remaining strict comparator case.
- Ruff passed for `rewrite_input.py` and `test_fallback_render.py`.
- Scratch files: none.
- Reviewer note: final remaining failure is nested selected-slice/composition evidence for `fa3cd146`.

### Phase 14 - Nested Selected-Slice Composition

- Status: completed.
- Started: 2026-06-11.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/14-nested-selected-slice-composition/`.
- Assigned subagent slice: implementer, align nested selected-slice unary/composition evidence for `fa3cd146` without fixture-id branches.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Expected RED: focused tests fail because generated `fa3cd146` still has broad unary evidence, extra Step_1/root wrappers, source-order mismatches in intermediate composition tables, and full/broad domain evidence instead of selected groups.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: focused Phase 14 command initially failed because generated `fa3cd146` lacked selected unary evidence, Step_2 source order/grouping, Step_3 missing-domain shape, and Step_4 root validation shape.
- GREEN evidence: focused Phase 14 command passed (`8 passed, 162 deselected`).
- Strict `fa3cd146` comparator: passed.
- Strict comparator after this slice: `11 passed`; all frozen symbolic anchors now pass strict structural parity.
- Full fallback render suite after this slice: `170 passed`.
- Full bit-manipulation test suite after this slice: `483 passed`.
- Ruff passed for `rewrite_input.py` and `test_fallback_render.py`.
- Scratch files: none.
- Reviewer note: Phase 14 completed the final remaining strict symbolic-anchor mismatch while preserving all previously passing anchors.

## Final Verification

- Strict symbolic anchor comparator: `11 passed`.
- Full fallback renderer suite: `170 passed`.
- Full bit-manipulation test suite: `483 passed`.
- Ruff: passed for changed renderer/test files.
- All implementation subagents were instructed to use `reasoners/bit_manipulation/.tmp/` for scratch only; Phase 09-14 subagents reported no scratch files created.

### Phase 16 - Progressive Evidence Quality

- Status: completed.
- Started: 2026-06-12.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/16-progressive-evidence-quality/`.
- Read-only audit used three subagents: fixed-fill evidence audit, movement/inversion evidence audit, and composition-caveat audit.
- Decision: preserve frozen symbolic structure and table families; improve selected checked positions only when visible trace evidence justifies it.
- Guardrail: no public `matched bits` column; matched-bit/per-bit scoring is internal/debug selection aid only.
- Guardrail: do not remove `weak_support` when selected evidence still has row mismatches or remains composition-dependent.
- Target implementation: selected-slice upgrades for `567e3da4`, `ffa4e736`, and `ffce9e31` while preserving strict symbolic parity after anchor updates.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`, `reasoners/bit_manipulation/plan/manual_cot/manual-symbolic-cot-567e3da4.md`, `reasoners/bit_manipulation/plan/manual_cot/manual-symbolic-cot-ffa4e736.md`, and `reasoners/bit_manipulation/plan/manual_cot/manual-symbolic-cot-ffce9e31.md`.
- Manual anchor updates were limited to evidence-backed selected-slice upgrades inside existing table families for `567e3da4`, `ffa4e736`, and `ffce9e31`.
- RED evidence: focused Phase 16 tests initially failed (`3 failed, 184 deselected`) because renderer still emitted the old weaker selected slices/support ratios.
- GREEN evidence: focused Phase 16 tests passed (`3 passed, 184 deselected`).
- Strict symbolic anchor comparator after this slice: `11 passed`.
- Full fallback render suite after this slice: `187 passed`.
- Full bit-manipulation test suite after this slice: `500 passed`.
- Ruff passed for `rewrite_input.py` and `test_fallback_render.py`.
- `weak_support` removal: none. Weak flags remain on mismatching/weak blocks in `567e3da4`, `ffa4e736`, and `fa3cd146`; only `partial_support,row_mismatch` were removed where selected movement rows now all match.
- Scratch files: none reported by implementation subagent.

## Final Verification After Phase 16

- Strict symbolic anchor comparator: `11 passed`.
- Full fallback renderer suite: `187 passed`.
- Full bit-manipulation test suite: `500 passed`.
- Ruff: passed for changed renderer/test files.

### Phase 17 - Restore Operation-Faithful Evidence Scoring

- Status: completed.
- Started: 2026-06-12.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/17-restore-operation-faithful-evidence-scoring/`.
- Reason: user identified Phase 16 as overcorrecting by narrowing useful partial/strong operation-faithful evidence to tiny perfect slices. The actual issue is genuinely weak evidence where most checked bits/rows mismatch.
- Decision: classify support by checked bit cells, not binary row success only.
- Thresholds: `weak <20%`, `partial 20%..<60%`, `strong 60%..<100%`, `match 100%`.
- Public row statuses may be `match`, `strong`, `partial`, `weak`.
- Aggregate caveats: `100% => none`, `60%..<100% => row_mismatch`, `20%..<60% => partial_support,row_mismatch`, `<20% => weak_support,row_mismatch`.
- Guardrail: prefer widest operation-faithful visible slice when support is strong/perfect; do not narrow solely to make support perfect.
- Guardrail: preserve symbolic structure, table families, proof keys, visible-trace-only evidence, no prose, no fixture-id branches, no root-validation back-propagation.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`, `reasoners/bit_manipulation/plan/manual_cot/SYMBOLIC_COT_LANGUAGE.md`, `reasoners/bit_manipulation/plan/manual_cot/manual-symbolic-cot-567e3da4.md`, `reasoners/bit_manipulation/plan/manual_cot/manual-symbolic-cot-ffa4e736.md`, and `reasoners/bit_manipulation/plan/manual_cot/manual-symbolic-cot-ffce9e31.md`.
- RED evidence: focused Phase 17 tests initially failed (`4 failed, 187 deselected`) because Phase 16 behavior still over-narrowed strong broader evidence and retained old caveat behavior.
- GREEN evidence: focused Phase 17 tests passed (`4 passed, 187 deselected`).
- Strict symbolic anchor comparator after this slice: `11 passed`.
- Full fallback render suite after this slice: `191 passed`.
- Full bit-manipulation test suite after this slice: `504 passed`.
- Ruff passed for `rewrite_input.py`, `test_fallback_render.py`, and `test_debug_export.py`.
- `rtk git diff --check`: clean.
- Manual anchor updates: restored broad strong operation-faithful evidence for `ffce9e31` and `567e3da4`; updated `ffa4e736` weak/strong support classification where bit-cell support is strong; retained symbolic structure and no prose.
- Classification examples: `ffce9e31 SHL_6` broad `15/16` => `row_mismatch` only; `ffce9e31 ROTL_2` broad `59/64` => `row_mismatch` only; `567e3da4 ROTL_4` broad `70/72` => `row_mismatch` only; `567e3da4 NOT_SHL_7` remains `partial_support,row_mismatch`; selected `ffa4e736` blocks remove inappropriate `weak_support` where support is strong.
- Scratch files: none reported by implementation subagent.

## Final Verification After Phase 17

- Strict symbolic anchor comparator: `11 passed`.
- Full fallback renderer suite: `191 passed`.
- Full bit-manipulation test suite: `504 passed`.
- Ruff: passed for changed renderer/test files.
- `rtk git diff --check`: clean.

### Phase 18 - Layered Caveat Taxonomy

- Status: completed.
- Started: 2026-06-12.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/18-layered-caveat-taxonomy/`.
- Reason: read-only weak-evidence EDA showed current caveat flags are semantically overloaded. User approved proceeding to TDD implementation with subagents.
- Decision: do not add a new Step_1 cross-unary/residual/complement section. Step_1 may state current support/scope/dependency limitations only; later steps/root may state resolution only when their validation is actually rendered.
- Target taxonomy: rename support flags (`weak_support`, `partial_support`, `row_mismatch`, etc.) into `support_*`; scope flags into `scope_*`; dependency/masking flags into explicit `depends_on_later_composition`, `requires_later_output_validation`, and `fixed_fill_masked_by_composition`; root resolution into `root_validation_resolves_prior_caveats`.
- Guardrails: preserve symbolic structure, table families, proof keys, no-extra-prose comparator behavior, visible-trace-only evidence, no fixture-id branches, no offline EDA/provenance labels in public CoTs.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Expected RED: focused Phase 18 tests fail because generated/manual symbolic output still uses legacy caveat flag names.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`, `reasoners/bit_manipulation/plan/manual_cot/SYMBOLIC_COT_LANGUAGE.md`, and manual symbolic anchors requiring caveat vocabulary updates.
- RED evidence: focused Phase 18 tests initially failed (`3 failed, 11 passed, 191 deselected`) because generated output and docs still used legacy caveat flag names.
- GREEN evidence after initial taxonomy implementation: focused Phase 18 tests passed (`14 passed, 191 deselected`); strict comparator passed (`11 passed`); fallback suite passed (`205 passed`); ruff passed; diff-check clean.
- Full-suite regression found by orchestrator: public-output gate failed because `scope_*` caveat names uppercase to `SCOPE_*`, which contains forbidden old debug token `PE_`.
- Final safe vocabulary adjustment:
  - `scope_visible_positions_only` -> `extent_visible_positions_only`.
  - `scope_selected_positions_only` -> `extent_selected_positions_only`.
  - `scope_derived_column_check` -> `target_derived_column_check`.
  - `scope_intermediate_not_output` -> `target_intermediate_not_output`.
- Final taxonomy keeps `support_*` support names, `depends_on_later_composition`, `requires_later_output_validation`, `fixed_fill_masked_by_composition`, and `root_validation_resolves_prior_caveats`.
- Final verification:
  - Focused Phase 18: `15 passed, 191 deselected`.
  - Strict symbolic anchor comparator: `11 passed`.
  - Full fallback renderer suite: `206 passed`.
  - Full bit-manipulation suite: `519 passed`.
  - Ruff passed for changed Python files.
  - `rtk git diff --check`: clean.
- Full accepted-problem public CoT export for inspection: `reasoners/bit_manipulation/.tmp/validated-correct-cot-runs/20260612T220106Z/` with `1579` rendered outputs and `0` violations.
- Tokenizer counts for the exported CoTs were generated with `tokenizer.json`:
  - `token_counts.csv`
  - `token_counts.json`
  - `token_count_summary.json`
  - Summary: `1579` CoTs; min `1115`; median `3522`; mean `3654.95`; p90 `5123`; p95 `5568`; p99 `8860`; max `9972`; total `5771161`.
- Scratch files created by subagents: none. Export/token artifacts are under `reasoners/bit_manipulation/.tmp/`.

## Final Verification After Phase 18

- Strict symbolic anchor comparator: `11 passed`.
- Full fallback renderer suite: `206 passed`.
- Full bit-manipulation test suite: `519 passed`.
- Accepted-problem export: `1579` rendered, `0` violations.
- Token count artifacts: `reasoners/bit_manipulation/.tmp/validated-correct-cot-runs/20260612T220106Z/token_counts.csv`, `.json`, and `token_count_summary.json`.

### Phase 19 - Reasoning Pipeline Integration

- Status: completed.
- Started: 2026-06-12.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/19-corpus-pipeline-integration/`.
- Initial draft incorrectly targeted `corpus.py`; user corrected that the integration belongs in `references/tonghuikang/reasoning.py`.
- Correct architecture: `reasoning.py` generates/refreshes `reasoning/<problem_id>.txt`; `corpus.py` consumes those files unchanged.
- Reason: current `reasoning/00066667.txt` is legacy verbose output, so the pipeline needs a safe way to refresh bit-manipulation reasoning files via the new public generator.
- User explicitly shelved token trimming; this phase must not implement table caps or token-budget rendering.
- Scope: add a category-scoped `reasoning.py` path, e.g. `--category bit_manipulation`, that refreshes selected bit files through `GENERATORS["bit_manipulation"]` without deleting unrelated non-bit reasoning files/statuses.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Wrong first attempt was reverted: `corpus.py` has no diff and remains a pure consumer of `reasoning/<problem_id>.txt`.
- Changed files: `reasoning.py`, `reasoners/bit_manipulation/tests/test_reasoning_integration.py`.
- Implementation: added `reasoning.py --category <category>` scoped refresh path.
- No category filter: preserves existing full-run behavior as much as possible, including deleting/recreating `reasoning/`.
- With `--category bit_manipulation`: processes only bit entries, calls `GENERATORS["bit_manipulation"]`, writes only correct generated outputs, removes stale selected-category files on `None` or wrong boxed answer, and preserves unrelated reasoning files/statuses.
- RED evidence: focused Phase 19 tests initially failed with `SystemExit: 2` because `--category bit_manipulation` was an unrecognized argument.
- GREEN evidence: focused Phase 19 tests passed (`2 passed, 9 deselected`).
- Existing registration guard passed: `test_reasoning_py_uses_public_bit_manipulation_import_path` (`1 passed`).
- Strict symbolic anchor comparator passed (`11 passed`).
- Full reasoning integration module passed (`11 passed in 649.12s`).
- Ruff passed for `reasoning.py` and `test_reasoning_integration.py`.
- `rtk git diff --check`: clean.
- Real smoke check for `00066667` through `reasoning.GENERATORS["bit_manipulation"]`: output non-`None`, does not contain legacy `We need to deduce`, contains `## Formula Search`, boxed answer `10010111`, official answer `10010111`, comparison passed.
- Scratch files: none.
- Next operational command when the user wants to refresh actual bit reasoning files: `uv run --frozen python reasoning.py --category bit_manipulation`.

## Reopened Follow-up

### Phase 15 - Remove Extra Symbolic Prose

- Status: completed.
- Started: 2026-06-12.
- Phase path: `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/15-remove-extra-symbolic-prose/`.
- Reason: manual inspection of generated public reasoner outputs showed extra prose lines not present in manual symbolic anchors. This contradicts the original acceptance contract, which allowed harmless whitespace/table-spacing normalization only.
- Comparator gap: the existing strict comparator ignored non-proof prose lines because it compared extracted headings, tables, proof-key lines, formulas, replay rows, and boxed answer only.
- Required correction: tighten parity tests to reject extra non-anchor prose and remove such prose from renderer output without fixture-id branches or manual-anchor templating.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`, `reasoners/bit_manipulation/tests/test_debug_export.py`.
- RED evidence: focused Phase 15 tests initially failed (`11 failed, 3 passed`) because generated output included extra lines such as `Trace:`, `Sources:`, `Status:`, and `Legend:`.
- Implementation: tightened strict symbolic parity to compare all normalized nonblank content lines, then removed extra symbolic-template prose from renderer output. Updated affected renderer/export tests to expect symbolic proof language instead of obsolete prose.
- GREEN evidence: focused Phase 15 tests passed (`14 passed, 170 deselected`).
- Strict comparator after this slice: `11 passed`; extra non-anchor prose is now rejected by comparator coverage.
- Full fallback render suite after this slice: `184 passed`.
- Full bit-manipulation test suite after this slice: `497 passed`.
- Ruff passed for `rewrite_input.py`, `test_fallback_render.py`, and `test_debug_export.py`.
- Generated anchor CoTs refreshed under `reasoners/bit_manipulation/.tmp/generated_symbolic_anchors/` for manual inspection.
- Scratch files reported by subagent: `reasoners/bit_manipulation/.tmp/test-rendered-cot-visible-observation/`, `reasoners/bit_manipulation/.tmp/test-rendered-cot-visible-observation-table/`.

## Final Verification After Phase 15

- Strict symbolic anchor comparator: `11 passed` with normalized full-content comparison, so extra non-anchor prose is rejected.
- Full fallback renderer suite: `184 passed`.
- Full bit-manipulation test suite: `497 passed`.
- Ruff: passed for changed renderer/test files.
