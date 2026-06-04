# Bit Manipulation Reasoner Uncommitted Work Report

Date: 2026-06-04

Scope: `references/tonghuikang/reasoners/bit_manipulation/`

This report records the uncommitted work completed on the new bit-manipulation reasoner before committing it in the nested `references/tonghuikang` repository. It intentionally ignores the root repository and focuses on the new reasoner package, its tests, planning documents, exports, and final rendered proof behavior.

## Executive Summary

We built and validated a new deterministic bit-manipulation reasoner under `reasoners/bit_manipulation`. The reasoner normalizes bit-manipulation puzzle inputs, constructs column plans, computes intermediate columns, builds public proof DTOs, validates visible evidence, renders a deterministic public chain-of-thought style proof, and exports public/private debug artifacts through a CLI and batch interface.

The latest work focused on Phase 13 visible-state proof repair. The key product change is that `rendered_cot.md` now starts each relevant proof step with visible observations derived from visible state before introducing candidate columns. For fixture `01e395d0`, Candidate 1 is now linked specifically to `IO_VPO_4 | shifted_bit_equality`, not to candidate-internal `VPO_1_1`, `VPO_1_2`, or `constant_region` evidence. The generated report shows all support rows for `IO_VPO_4`, marks support as partial `7/8`, and identifies `Row_3` as the only mismatch.

Final validation passed:

```text
uv run --frozen pytest -p no:cacheprovider reasoners/bit_manipulation/tests -q
340 passed

uv run --frozen ruff check reasoners/bit_manipulation
All checks passed

uv run --frozen python -m reasoners.bit_manipulation.cli \
  --artifacts-root reasoners/bit_manipulation/.tmp/rendered-cot-validation \
  --batch-id rendered-cot-seven-fixture-final2 \
  --id 0031df9c --id 00066667 --id 000b53cf --id 01d894fb \
  --id 004ef7c7 --id 01e395d0 --id 0ec17d2e

requested=7 solved=7 skipped=0 failed=0
```

All generated validation artifacts and temp/cache/venv paths were kept under `reasoners/bit_manipulation/.tmp`.

## Commit Scope

The intended commit scope is only the new bit-manipulation reasoner:

```text
reasoners/bit_manipulation/
```

Known unrelated nested-repo working tree change outside this scope:

```text
reasoning.py
```

That file is not part of this reasoner commit and should remain unstaged.

The package-local `.tmp` directory contains generated validation artifacts and must not be committed. The repository-level `.gitignore` already ignores `.tmp/`, but staging should still be checked carefully before commit.

## Package Overview

The new package provides these primary entry points:

```text
reasoners/bit_manipulation/__init__.py
reasoners/bit_manipulation/solver.py
reasoners/bit_manipulation/cli.py
reasoners/bit_manipulation/batch.py
```

The public API exposed through `__init__.py` and `solver.py` routes normal bit-manipulation problem solving without writing artifacts by default. Explicit artifact export is handled by `debug_export.py`, `batch.py`, and `cli.py`.

The implementation is intentionally split by responsibility:

```text
input.py          input normalization and canonical fixture/problem loading
bit_ops.py        primitive 8-bit operations
formula.py        formula representation and target replay
calculation.py    column-plan evaluation and final answer path
trace.py          visible trace deltas and column justification cards
patterns.py       pattern evidence and visible observation generation
validation.py     computation, composition, operation-pattern, and root-output validation
dto.py            public proof DTO construction and serialization
disclosure.py     public/private disclosure validation
rewrite_input.py  public rewrite-input packaging and deterministic fallback rendering
debug_export.py   public/private artifact export
batch.py          batch artifact export and summaries
calibration.py    calibration/export support and accepted-set guards
cli.py            command-line export interface
errors.py         explicit hard-fail/failure types
```

The test suite covers these modules through public behavior and integration-style exports:

```text
tests/test_public_api.py
tests/test_input_normalization.py
tests/test_bit_ops.py
tests/test_formula_replay.py
tests/test_column_trace.py
tests/test_final_answer.py
tests/test_pattern_evidence.py
tests/test_validation_composition.py
tests/test_disclosure_contract.py
tests/test_rewrite_input.py
tests/test_fallback_render.py
tests/test_debug_export.py
tests/test_batch_export.py
tests/test_calibration.py
tests/test_cli.py
tests/test_reasoning_integration.py
tests/test_errors.py
tests/fixtures.py
```

## Planning and Contract Documents

The reasoner includes a planning tree at:

```text
reasoners/bit_manipulation/plan/
reasoners/bit_manipulation/plan/phased_implementation/
```

The planning documents capture nomenclature, research notes, phased implementation strategy, and contracts for input, formula replay, trace/calculation, evidence, DTO/disclosure, rewrite/export/calibration, validation, and Phase 13 visible pattern evidence repair.

Important plan documents include:

```text
plan/readme.md
plan/nomenclature.md
plan/research.md
plan/implementation.md
plan/exploration.md
plan/additional_checklist.md
plan/cot_implementation_planning_checklist.md
plan/phased_implementation/README.md
plan/phased_implementation/contracts_input.md
plan/phased_implementation/contracts_formula.md
plan/phased_implementation/contracts_trace_calculation.md
plan/phased_implementation/contracts_evidence.md
plan/phased_implementation/contracts_dto_disclosure.md
plan/phased_implementation/contracts_rewrite_export_calibration.md
plan/phased_implementation/phase_01_api_smoke.md
plan/phased_implementation/phase_02_input_normalization.md
plan/phased_implementation/phase_03_bit_ops_formula_replay.md
plan/phased_implementation/phase_04_column_plan_trace.md
plan/phased_implementation/phase_05_calculation_final_answer.md
plan/phased_implementation/phase_06_dto_disclosure.md
plan/phased_implementation/phase_07_pattern_evidence.md
plan/phased_implementation/phase_08_validation_composition.md
plan/phased_implementation/phase_09_rewrite_input_fallback.md
plan/phased_implementation/phase_10_reasoning_compatibility.md
plan/phased_implementation/phase_11_debug_export.md
plan/phased_implementation/phase_12_calibration.md
plan/phased_implementation/phase_13_visible_pattern_evidence_repair.md
```

The Phase 13 document is the current authority for visible-state proof repair. It supersedes older render behavior where unary candidate self-patterns were displayed as though they were visible proof from the puzzle state.

## Core Reasoner Behavior

The reasoner solves bit-manipulation tasks by evaluating deterministic formula/column plans against support rows and the query row.

The canonical public flow is:

1. Normalize the input problem into support rows and query input.
2. Build/evaluate an 8-bit column plan.
3. Materialize intermediate columns and a root column.
4. Validate support computations and query computation.
5. Build public proof DTOs with only allowed public evidence.
6. Build rewrite input from the proof DTO.
7. Render deterministic fallback Markdown.
8. Validate the render contract.
9. Export public artifacts and optional private diagnostics when explicitly requested.

The normal public API intentionally writes no artifacts. Artifact writing happens only through explicit export interfaces.

## Input Normalization

`input.py` handles canonical puzzle loading and normalization. The official bit-manipulation fixture format is converted into structured problems with support examples and query input.

Covered behaviors include:

- Canonical loading from the expected JSONL source.
- Filtering by fixture ID.
- Limiting runs for batch/debug export.
- Stable row IDs such as `Row_1` through `Row_N`.
- Explicit query row handling.
- Error handling for malformed inputs.

Relevant tests:

```text
tests/test_input_normalization.py
tests/test_errors.py
tests/fixtures.py
```

## Bit Operations and Formula Replay

`bit_ops.py` implements primitive 8-bit operations used by formulas and column plans. `formula.py` handles formula replay so the target/query row can be evaluated through the same operations used on support rows.

Covered operation families include unary shifts/rotates/inversions and binary operations such as XOR, OR, and AND.

Formula replay is used for target answer proof, not just answer production. The final public artifacts include the target replay path so the rendered answer can be traced from target input through intermediate columns to the root output.

Relevant tests:

```text
tests/test_bit_ops.py
tests/test_formula_replay.py
tests/test_final_answer.py
```

## Calculation and Final Answer Path

`calculation.py` evaluates the column plan and records computed values for support rows and query row. It creates the final answer path from the root column and locks the boxed answer.

Important behavior:

- Every materialized column has support row values.
- Every materialized column has a query row value.
- The root column output is the final answer.
- The final answer is rendered exactly once as `\boxed{...}`.

The accepted standing fixture answers remain:

```text
0031df9c -> \boxed{00110100}
00066667 -> \boxed{10010111}
000b53cf -> \boxed{01000011}
01d894fb -> \boxed{11000000}
004ef7c7 -> \boxed{11111111}
01e395d0 -> \boxed{01011101}
0ec17d2e -> \boxed{00111111}
```

Relevant tests:

```text
tests/test_final_answer.py
tests/test_reasoning_integration.py
tests/test_public_api.py
```

## Trace and Column Justification Cards

`trace.py` builds visible trace deltas. After each materialization, newly available columns are added to the visible trace. Phase 13 added structured `ColumnJustificationCard` records so later steps can refer back to why a prior column was introduced.

Key concepts:

- `visible_trace_before`: columns visible before a step.
- `visible_trace_delta`: columns introduced by the step.
- `visible_columns_after`: visible state after materialization.
- `ColumnJustificationCard`: public card tying a column to expression, sources, visible observations, operation introductions, operation-pattern validations, and root-output validation where applicable.

This matters because later steps must be able to use prior intermediate columns as visible state without leaking private search or ranking details.

Relevant tests:

```text
tests/test_column_trace.py
tests/test_debug_export.py
```

## Pattern Evidence and Visible Observations

`patterns.py` builds candidate pattern evidence and visible pattern observations.

Earlier phases established pattern evidence for unary and binary operations. Phase 13 tightened the distinction between:

- Candidate-local operation evidence: evidence that a candidate expression was computed correctly.
- Visible-state proof evidence: evidence observed from visible puzzle state such as `IN`, `OUT`, and already-introduced columns.

The important user-facing correction is that visible proof should not start by explaining the candidate from itself. It must first say what was visible in the trace, then explain why a candidate is relevant to that observation.

For fixture `01e395d0`, the support rows are:

```text
Row_1 IN=10111100 OUT=00011011
Row_2 IN=00101100 OUT=10011110
Row_3 IN=10001101 OUT=00011011
Row_4 IN=11101000 OUT=10111110
Row_5 IN=01101010 OUT=10101110
Row_6 IN=01000001 OUT=01110101
Row_7 IN=01111111 OUT=10000111
Row_8 IN=00110010 OUT=01101111
```

The solved column plan is:

```text
Col_1 = SHR_4(IN)        -> query 00001101
Col_2 = ROTL_3(IN)       -> query 10100110
Col_3 = NOT_SHL_7(IN)    -> query 11111111
Col_4 = XOR(Col_2,Col_3) -> query 01011001
Col_5 = OR(Col_1,Col_4)  -> query/final 01011101
```

The critical visible observation for Candidate 1 is:

```text
IO_VPO_4 | shifted_bit_equality
Check: OUT[b1] = IN[b5]
Support status: partial (7/8)
Mismatch: Row_3
```

Candidate 1 is relevant because `Col_1 = SHR_4(IN)` carries `IN[b5]` into the candidate value, which connects it to the visible `OUT[b1]` hook. `constant_region` is only a mechanical property of the shift and is not visible-state proof that the candidate explains the puzzle.

Relevant tests:

```text
tests/test_pattern_evidence.py
tests/test_debug_export.py
```

## Validation Model

`validation.py` validates computation, composition, operation-pattern observations, and root-output agreement.

Important Phase 13 validation rules:

- Every introduced public column should have non-empty linked visible observations.
- Every materialization with visible observations should have operation-pattern validation.
- Root-output validation is root/final-only.
- Intermediate columns should not have root-output validation refs.
- Root/final columns must compare against visible `OUT` across support rows.
- Public proof must not expose private aggregate search details.

Validation is separated into public-safe structures so the exported proof can show why a column is valid without exposing private branch counts, rankings, scores, thresholds, or rejected alternatives.

Relevant tests:

```text
tests/test_validation_composition.py
tests/test_disclosure_contract.py
tests/test_pattern_evidence.py
```

## DTO and Disclosure Model

`dto.py` builds the public proof DTO. `disclosure.py` validates that exported public artifacts do not contain private/debug data or forbidden fields.

Key public DTO artifacts:

```text
bit_proof_dto.json
rewrite_input.json
rendered_cot.md
render_status.json
steps/<Step_N>/step_dto.json
steps/<Step_N>/visible_trace_before.json
steps/<Step_N>/materializations.json
steps/<Step_N>/pattern_evidence.json
steps/<Step_N>/visible_pattern_observations.json
steps/<Step_N>/calculations.json
steps/<Step_N>/validation.json
steps/<Step_N>/visible_trace_delta.json
steps/<Step_N>/operation_introductions.json
steps/<Step_N>/operation_pattern_validation_target.json
steps/<Step_N>/operation_pattern_validation.json
steps/<RootStep>/root_output_validation_target.json
steps/<RootStep>/root_output_validation.json
steps/<RootStep>/target_formula_replay.json
```

Disclosure hardening rejects public leakage of private/debug concepts such as:

```text
coverage_ratio
branch_coverage
applicable_bit_count
matched_bit_count
mismatched_bit_count
mismatch_count
score
threshold
ranking
rejected_alternatives
artifact metadata
private/debug markers
```

Relevant tests:

```text
tests/test_disclosure_contract.py
tests/test_debug_export.py
```

## Rewrite Input and Deterministic Rendering

`rewrite_input.py` packages the public proof DTO into a public rewrite input and renders deterministic fallback Markdown.

The renderer is validated by `validate_rendered_rewrite()` before `rendered_cot.md` is written. Validation checks include:

- Rendered output is non-empty and not JSON-shaped.
- Exactly one boxed answer appears.
- The boxed answer matches the locked final answer.
- The boxed answer is the last answer-like expression.
- No strict `Answer:` line is present.
- Forbidden private/debug terms are absent.
- Public IDs in the render are known.
- Required ordered steps/columns/evidence are represented.

### Latest Render-Layer Phase 13 Fix

The latest TDD loop changed `render_deterministic_fallback()` and helper functions so `rendered_cot.md` follows the visible-observation-first structure.

Before the fix, Step 1 rendered compact candidate-local evidence like:

```text
Visible pattern observations: VPO_1_1:shifted_slice_equality, VPO_1_2:constant_region
Pattern bundle PB_1: families shifted_slice_equality, constant_region, support direct.
Operation introduction OI_1: introduce Col_1 = SHR_4(IN) from IN.
```

This confused candidate materialization evidence with visible-state proof. The user specifically flagged that `Col_1 = SHR_4(IN)` should be explained by the visible observation `IO_VPO_4 | shifted_bit_equality`, not by both `VPO_1_1` and `VPO_1_2`, and not by `constant_region`.

After the fix, the generated `01e395d0` Step 1 section begins:

```md
### Visible Observations From Visible Trace
IO_VPO_4 | shifted_bit_equality | Col_1 = SHR_4(IN)
Check: OUT[b1] = IN[b5]
Support status: partial (7/8)
| row | OUT bit | expected from IN | status |
| --- | --- | --- | --- |
| Row_1 | 1 | 1 | match/true |
| Row_2 | 1 | 1 | match/true |
| Row_3 | 1 | 0 | mismatch/false |
| Row_4 | 1 | 1 | match/true |
| Row_5 | 1 | 1 | match/true |
| Row_6 | 0 | 0 | match/true |
| Row_7 | 1 | 1 | match/true |
| Row_8 | 1 | 1 | match/true |
- IO_VPO_3 | shifted_bit_equality | Col_2 = ROTL_3(IN)
- IO_VPO_7 | inverted_shifted_bit_equality | Col_3 = NOT_SHL_7(IN)
#### Candidate 1 (candidate_1) materializes Col_1 = SHR_4(IN).
  Linked visible observations: IO_VPO_4 | shifted_bit_equality.
```

Details of this fix:

- Added step-level render projection for visible `IN`/`OUT` observations.
- Rendered visible observations before candidate sections.
- Kept Candidate 1 linked to `IO_VPO_4 | shifted_bit_equality`.
- Removed `VPO_1_1`, `VPO_1_2`, and `constant_region` from Candidate 1 linked visible proof.
- Added all-row rendering for the `IO_VPO_4` observation.
- Fixed bit-indexing so displayed bit labels are LSB-based: `b7` is leftmost/MSB and `b0` is rightmost/LSB. The render helper now maps a bit label to string index with `len(value) - 1 - bit_label`.
- Suppressed empty `0/0` observation tables. When a projected IO observation has no valid row comparisons, it renders as a one-line bullet rather than an empty table.

This remains a render-layer bridge. The stronger future architecture is to make direct `IO_VPO_*` visible observations native in the proof DTO/model layer, rather than deriving them in the renderer.

Relevant tests added/strengthened:

```text
test_01e395d0_rendered_cot_links_candidate_1_to_prior_visible_observation
test_01e395d0_rendered_cot_starts_with_visible_observation_row_table
```

Both tests write artifacts only under package-local `.tmp` paths:

```text
reasoners/bit_manipulation/.tmp/test-rendered-cot-visible-observation
reasoners/bit_manipulation/.tmp/test-rendered-cot-visible-observation-table
```

## Debug Export and CLI

`debug_export.py` writes explicit artifacts only when requested. Public artifacts are separated from private diagnostics:

```text
public/<problem_id>/...
private/<problem_id>/...
status/<problem_id>.json
batches/<batch_id>/...
```

`cli.py` supports explicit export runs:

```text
python -m reasoners.bit_manipulation.cli \
  --id <problem_id> \
  --batch-id <batch_id> \
  --artifacts-root <root>
```

Supported flags include:

```text
--id
--limit
--input-path
--artifacts-root
--batch-id
--export-private / --no-export-private
```

The default artifact root resolves under package-local `.tmp` when no root is passed. During validation, explicit roots were also kept under package-local `.tmp`.

The most recent single-fixture comparison run was:

```text
uv run --frozen python -m reasoners.bit_manipulation.cli \
  --artifacts-root reasoners/bit_manipulation/.tmp/compare-01e395d0 \
  --batch-id compare-01e395d0 \
  --id 01e395d0
```

Result:

```text
batch_dir=reasoners/bit_manipulation/.tmp/compare-01e395d0/batches/compare-01e395d0
requested=1 solved=1 skipped=0 failed=0
```

Main comparison file:

```text
reasoners/bit_manipulation/.tmp/compare-01e395d0/public/01e395d0/rendered_cot.md
```

Relevant tests:

```text
tests/test_debug_export.py
tests/test_batch_export.py
tests/test_cli.py
```

## Calibration Support

`calibration.py` supports accepted-set calibration/export flows and guards against accidental accepted-full inventory drift.

Covered behaviors include:

- Package-local artifact root resolution.
- Batch summary/status generation.
- Accepted-full inventory lock-in guard.
- Explicit export paths for calibration results.

The full accepted-set calibration over all 1579 problems was not run in this session. That remains a follow-up.

Relevant tests:

```text
tests/test_calibration.py
```

## Phase 13 Visible-State Proof Repair Details

The Phase 13 repair was the most recent and user-driven part of the work.

### Problem

The public `rendered_cot.md` for `01e395d0` showed Candidate 1 evidence as though the candidate was justified by its own unary operation internals:

```text
VPO_1_1: shifted_slice_equality
VPO_1_2: constant_region
```

The user correctly pointed out that this does not answer why `Col_1 = SHR_4(IN)` is useful. It only validates how `SHR_4(IN)` was computed. The visible proof must instead link the candidate to an observation made from the visible trace.

### Correct Reasoning

For `01e395d0`, the visible trace provides:

```text
IO_VPO_4: OUT[b1] = IN[b5]
family: shifted_bit_equality
coverage: 7/8
mismatch: Row_3
```

Candidate 1 is relevant because:

```text
Col_1 = SHR_4(IN)
```

maps the `IN[b5]` signal into a candidate column bit that can participate in later root construction. Therefore Candidate 1 should link specifically to `IO_VPO_4 | shifted_bit_equality`.

### TDD Loop Used

The work was coordinated as a subagent TDD loop:

1. RED: Added a failing test asserting the rendered CoT contains visible observations before Candidate 1 and Candidate 1 links to `IO_VPO_4 | shifted_bit_equality`.
2. GREEN: Added a render-layer visible IO observation projection and Candidate headings/links.
3. RED: Added a stronger failing test requiring no candidate-local dump before Candidate 1 and requiring an all-row `IO_VPO_4` table.
4. GREEN: Rendered the all-row table and suppressed candidate-local `Visible pattern observations:` and `Pattern bundle` lines before Candidate 1.
5. RED/GREEN correction: Fixed bit-label indexing so `IO_VPO_4` reports `partial (7/8)` with only `Row_3` mismatching.
6. Cleanup: Suppressed empty `partial (0/0)` tables for observations without valid row comparisons.

### Current Limitations

The current fix is intentionally render-layer scoped. It improves the user-facing Markdown without changing the deeper proof DTO shape.

Remaining architectural improvement:

```text
Move direct visible IN/OUT observations such as IO_VPO_4 into the proof DTO/model layer.
```

That future work should make the JSON artifacts natively carry the same visible-observation-first evidence the Markdown now shows.

## Artifact Hygiene

The user explicitly required temp/scratch/generated artifacts to remain under:

```text
references/tonghuikang/reasoners/bit_manipulation/.tmp
```

Final validation commands used package-local environment settings:

```text
TMPDIR=reasoners/bit_manipulation/.tmp
UV_CACHE_DIR=reasoners/bit_manipulation/.tmp/uv-cache
UV_PROJECT_ENVIRONMENT=reasoners/bit_manipulation/.tmp/uv-venv
PYTHONDONTWRITEBYTECODE=1
```

Pytest cache was disabled with:

```text
-p no:cacheprovider
```

Generated artifacts from this session include package-local roots such as:

```text
reasoners/bit_manipulation/.tmp/compare-01e395d0/
reasoners/bit_manipulation/.tmp/rendered-cot-validation/
reasoners/bit_manipulation/.tmp/test-rendered-cot-visible-observation/
reasoners/bit_manipulation/.tmp/test-rendered-cot-visible-observation-table/
reasoners/bit_manipulation/.tmp/uv-cache/
reasoners/bit_manipulation/.tmp/uv-venv/
```

These are generated artifacts and should not be committed.

## Validation History

The following validation was run successfully during the final state of this work.

Full reasoner tests:

```text
TMPDIR=reasoners/bit_manipulation/.tmp \
UV_CACHE_DIR=reasoners/bit_manipulation/.tmp/uv-cache \
UV_PROJECT_ENVIRONMENT=reasoners/bit_manipulation/.tmp/uv-venv \
PYTHONDONTWRITEBYTECODE=1 \
uv run --frozen pytest -p no:cacheprovider reasoners/bit_manipulation/tests -q

340 passed in 81.84s
```

Ruff:

```text
TMPDIR=reasoners/bit_manipulation/.tmp \
UV_CACHE_DIR=reasoners/bit_manipulation/.tmp/uv-cache \
UV_PROJECT_ENVIRONMENT=reasoners/bit_manipulation/.tmp/uv-venv \
PYTHONDONTWRITEBYTECODE=1 \
uv run --frozen ruff check reasoners/bit_manipulation

All checks passed
```

Seven-fixture gate:

```text
TMPDIR=reasoners/bit_manipulation/.tmp \
UV_CACHE_DIR=reasoners/bit_manipulation/.tmp/uv-cache \
UV_PROJECT_ENVIRONMENT=reasoners/bit_manipulation/.tmp/uv-venv \
PYTHONDONTWRITEBYTECODE=1 \
uv run --frozen python -m reasoners.bit_manipulation.cli \
  --artifacts-root reasoners/bit_manipulation/.tmp/rendered-cot-validation \
  --batch-id rendered-cot-seven-fixture-final2 \
  --id 0031df9c \
  --id 00066667 \
  --id 000b53cf \
  --id 01d894fb \
  --id 004ef7c7 \
  --id 01e395d0 \
  --id 0ec17d2e

batch_dir=reasoners/bit_manipulation/.tmp/rendered-cot-validation/batches/rendered-cot-seven-fixture-final2
requested=7 solved=7 skipped=0 failed=0
```

Single-fixture comparison run:

```text
TMPDIR=reasoners/bit_manipulation/.tmp \
UV_CACHE_DIR=reasoners/bit_manipulation/.tmp/uv-cache \
UV_PROJECT_ENVIRONMENT=reasoners/bit_manipulation/.tmp/uv-venv \
PYTHONDONTWRITEBYTECODE=1 \
uv run --frozen python -m reasoners.bit_manipulation.cli \
  --artifacts-root reasoners/bit_manipulation/.tmp/compare-01e395d0 \
  --batch-id compare-01e395d0 \
  --id 01e395d0

batch_dir=reasoners/bit_manipulation/.tmp/compare-01e395d0/batches/compare-01e395d0
requested=1 solved=1 skipped=0 failed=0
```

## Files Added or Materially Changed

The new reasoner adds implementation files:

```text
reasoners/bit_manipulation/__init__.py
reasoners/bit_manipulation/batch.py
reasoners/bit_manipulation/bit_ops.py
reasoners/bit_manipulation/calculation.py
reasoners/bit_manipulation/calibration.py
reasoners/bit_manipulation/cli.py
reasoners/bit_manipulation/debug_export.py
reasoners/bit_manipulation/disclosure.py
reasoners/bit_manipulation/dto.py
reasoners/bit_manipulation/errors.py
reasoners/bit_manipulation/formula.py
reasoners/bit_manipulation/input.py
reasoners/bit_manipulation/patterns.py
reasoners/bit_manipulation/rewrite_input.py
reasoners/bit_manipulation/solver.py
reasoners/bit_manipulation/trace.py
reasoners/bit_manipulation/validation.py
```

It adds and updates tests:

```text
reasoners/bit_manipulation/tests/__init__.py
reasoners/bit_manipulation/tests/fixtures.py
reasoners/bit_manipulation/tests/test_batch_export.py
reasoners/bit_manipulation/tests/test_bit_ops.py
reasoners/bit_manipulation/tests/test_calibration.py
reasoners/bit_manipulation/tests/test_cli.py
reasoners/bit_manipulation/tests/test_column_trace.py
reasoners/bit_manipulation/tests/test_debug_export.py
reasoners/bit_manipulation/tests/test_disclosure_contract.py
reasoners/bit_manipulation/tests/test_errors.py
reasoners/bit_manipulation/tests/test_fallback_render.py
reasoners/bit_manipulation/tests/test_final_answer.py
reasoners/bit_manipulation/tests/test_formula_replay.py
reasoners/bit_manipulation/tests/test_input_normalization.py
reasoners/bit_manipulation/tests/test_pattern_evidence.py
reasoners/bit_manipulation/tests/test_public_api.py
reasoners/bit_manipulation/tests/test_reasoning_integration.py
reasoners/bit_manipulation/tests/test_rewrite_input.py
reasoners/bit_manipulation/tests/test_validation_composition.py
```

It adds and updates planning and report files:

```text
reasoners/bit_manipulation/plan/...
reasoners/bit_manipulation/reports/uncommitted_reasoner_work_report.md
```

## Follow-Up Work

Recommended next steps after this commit:

1. Move direct `IO_VPO_*` visible observations from render-layer projection into the proof DTO/model layer.
2. Regenerate visible-observation-first reports for the other required fixtures if user-facing comparison is needed.
3. Run accepted-set calibration over all 1579 problems.
4. Consider a richer Markdown renderer that prints all-row tables for Step 2/Step 3 binary conditional observations in the same style as `IO_VPO_4`.
5. Keep artifact generation under `reasoners/bit_manipulation/.tmp` and avoid external temp directories in future validation runs.

## Final State

At the time this report was written:

- The reasoner passes all package tests.
- Ruff passes for the package.
- The seven required fixtures solve successfully through the CLI export gate.
- `01e395d0` renders the corrected visible-observation-first Candidate 1 proof.
- Package-local artifacts were generated only under `reasoners/bit_manipulation/.tmp`.
- The next commit should stage and commit `reasoners/bit_manipulation` only, leaving unrelated `reasoning.py` changes untouched.
