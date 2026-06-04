# Native Bit Manipulation Reasoner Phased Implementation

This directory is the implementation-ready BDD/TDD plan for the native bit-manipulation reasoner under:

```text
references/tonghuikang/reasoners/bit_manipulation/
```

This directory is the standalone implementation specification for the native reasoner. A coding agent should be able to implement phases 1-13 by reading this README, the current phase file, and the local contract appendices in this directory only.

Phase names describe implementation sequencing only. Tests must be organized by stable behavior, not by phase number.

## Standalone Spec Contract

This directory owns the active implementation contract for phases 1-13.

Standalone acceptance criteria:

- A coding agent must not need any parent planning document to implement phases 1-13.
- Every referenced type has a field-level schema in a local contract appendix.
- Every referenced id family has explicit allowed/forbidden rules in a local contract appendix.
- Every phase links to the local contract appendices it depends on.
- Exact optional LLM prompt/template work is out of scope for phases 1-13; deterministic fallback rendering and render validation are specified locally.
- Original planning docs may remain as historical notes, but implementation requirements must be resolved here before coding continues.

Core decisions preserved here:

- Use `target_input` for the query-row `IN`, not artifact `target`, outside input loading.
- Keep support rows public with `IN` and `OUT`; keep query row public with `target_input` and no `OUT`.
- Build formula-guided public column plans, not search/deduction traces. Phase 13 corrects evidence semantics: formula-guided planning may select materializations privately, but public pattern evidence must be derived from visible public state before candidate operations are revealed.
- Use `BitProofDTO`, `ColumnPlanNode`, `VisibleTraceDelta`, `OperationHypothesis`, `BitRewriteInput`, and `BitReasonerFailure` as defined in the local contract appendices.
- Keep `OperationHypothesis` as a fresh native structured descriptor, not a port of old procedural claim/hypothesis objects.
- Keep `BitRewriteInput` free of `problem_id`; debug/export paths may carry ids outside the payload.
- Use deterministic fallback CoT/render guardrails at the rewrite boundary; exact optional LLM template/prompt work is out of scope for phases 1-13.
- Preserve the public/private split: public DTOs use `dto_kind="public"`; private/debug records use `dto_kind="private"` and never feed rewrite input or final output.
- Keep normal `reasoning.py` execution clean: no DTO/debug artifacts, rewrite input files, private failures, or skip records are written by the public API.

## Contract Appendices

Read the phase file first, then the linked local contracts for that phase.

| Contract | Scope |
| --- | --- |
| [`contracts_input.md`](contracts_input.md) | Canonical JSONL row schema, normalization, `Problem` adapter, row ids, hard-fail behavior, and failure codes. |
| [`contracts_formula.md`](contracts_formula.md) | Exact 8-bit operations, bit labels, formula grammar, normalization, AST/canonical-key rules, and private replay. |
| [`contracts_trace_calculation.md`](contracts_trace_calculation.md) | Column plan, materialization waves, source policy, visible trace deltas, calculation matrices, root validation, and final answer path. |
| [`contracts_dto_disclosure.md`](contracts_dto_disclosure.md) | `BitProofDTO`, public rows, serialization, allowed/forbidden id families, forbidden fields, and disclosure validation. |
| [`contracts_evidence.md`](contracts_evidence.md) | Pattern evidence, support levels, `OperationHypothesis`, validation evidence, local structural evidence, comparisons, and composition evidence. |
| [`contracts_rewrite_export_calibration.md`](contracts_rewrite_export_calibration.md) | `BitRewriteInput`, deterministic fallback rendering, render validation, public API text behavior, debug/export layout, and calibration reports. |

## Mandatory BDD/TDD Loop

Every phase follows the same loop:

- Write or update behavioral tests first.
- Add or extend behavior-oriented test suites; do not create phase-numbered test files.
- Include assertions for every required real fixture id listed below.
- Run the relevant behavior tests and confirm the intended new test fails.
- Implement the smallest correct behavior slice.
- Run `uv run --frozen pytest reasoners/bit_manipulation/tests -q`.
- Inspect fixture-specific failures and refine implementation or tests.
- Rerun the full package test suite after every refinement pass.
- Do not mark the phase complete until the required seven-fixture sweep passes at that phase's behavioral level.

Required real-fixture sweep expectations for every phase:

| Fixture id | Expected formula/path anchor | Expected answer |
| --- | --- | --- |
| `0031df9c` | Unary root `ROTL6(IN)`; `Step_1` | `00110100` |
| `00066667` | Binary root `XOR(SHL1(IN),NOT(SHL7(IN)))`; `Step_1`, `Step_2` | `10010111` |
| `000b53cf` | Ternary root `CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))` | `01000011` |
| `01d894fb` | Binary root `AND(SHL2(IN),ROTL3(IN))` | `11000000` |
| `004ef7c7` | Nested multi-wave root `OR(SHR3(IN),XOR(...))` | `11111111` |
| `01e395d0` | Three-wave trace: `SHR_4(IN)`, `ROTL_3(IN)`, `NOT_SHL_7(IN)`, `XOR(Col_2,Col_3)`, `OR(Col_1,Col_4)` | `01011101` |
| `0ec17d2e` | Stress formula with reused subexpressions; root `Col_8` | `00111111` |

Behavior-oriented test suites should use stable product names. Extend these suites instead of creating phase-numbered files:

| Behavior area | Test suite |
| --- | --- |
| Public API and import surface | `reasoners/bit_manipulation/tests/test_public_api.py` |
| Fixture loading helpers | `reasoners/bit_manipulation/tests/fixtures.py` |
| Problem adapter and row normalization | `reasoners/bit_manipulation/tests/test_input_normalization.py` |
| Error hard-fail boundaries | `reasoners/bit_manipulation/tests/test_errors.py` |
| Bit operations | `reasoners/bit_manipulation/tests/test_bit_ops.py` |
| Formula parsing and replay | `reasoners/bit_manipulation/tests/test_formula_replay.py` |
| Column plans and trace construction | `reasoners/bit_manipulation/tests/test_column_trace.py` |
| Calculation and boxed final answers | `reasoners/bit_manipulation/tests/test_final_answer.py` |
| Public/private DTO disclosure | `reasoners/bit_manipulation/tests/test_disclosure_contract.py` |
| Pattern evidence and support levels | `reasoners/bit_manipulation/tests/test_pattern_evidence.py` |
| Validation and composition evidence | `reasoners/bit_manipulation/tests/test_validation_composition.py` |
| Rewrite input and fallback rendering | `reasoners/bit_manipulation/tests/test_rewrite_input.py` |
| `reasoning.py` compatibility | `reasoners/bit_manipulation/tests/test_reasoning_integration.py` |
| Debug/export behavior | `reasoners/bit_manipulation/tests/test_debug_export.py` |
| Calibration and reporting | `reasoners/bit_manipulation/tests/test_calibration.py` |

Support-level semantics are fixed before implementation; only empirical tuning remains for calibration:

- Default thresholds are `MIN_APPLICABLE_BITS=12`, `MIN_APPLICABLE_ROWS=3`, and `MIN_EXACT_ROWS=1` unless Phase 12 full accepted-set calibration justifies a documented change.
- `direct` means the planned operation is visibly supported by enough rows/bits and, for `XOR`, `AND`, and `OR`, both branches have meaningful direct evidence.
- `partial` means there is useful but incomplete visible evidence, including rotate evidence with coincidental constant-looking slices.
- `diagnostic` means evidence is retained for explanation/debug quality but mismatches or weak coverage prevent using it as direct support.
- `fallback` means no stronger family applies and the record exists only as capped low-preference evidence.
- Mismatch-heavy evidence is capped at `diagnostic`; threshold/cap changes must not gate materialization or final-answer correctness.

## Verification Commands

Run commands from:

```text
references/tonghuikang/
```

Use explicit package-scoped commands because default pytest discovery points elsewhere:

```bash
uv run --frozen pytest reasoners/bit_manipulation/tests -q
uv run --frozen ruff format reasoners/bit_manipulation
uv run --frozen ruff check reasoners/bit_manipulation
```

Do not use bare `pytest` as the package signal.

## Phase Index

| Phase | Document | First passing behavior on all real fixtures |
| --- | --- | --- |
| 1 | [`phase_01_api_smoke.md`](phase_01_api_smoke.md) | API imports, fixture harness locates all ids, API safely returns `None`, and no artifacts are written. |
| 2 | [`phase_02_input_normalization.md`](phase_02_input_normalization.md) | All fixtures normalize to `BitInvestigationProblem`; malformed rows hard-fail. |
| 3 | [`phase_03_bit_ops_formula_replay.md`](phase_03_bit_ops_formula_replay.md) | All fixture formulas replay privately over support rows and target input. |
| 4 | [`phase_04_column_plan_trace.md`](phase_04_column_plan_trace.md) | All fixtures lower to source-legal public column plans and visible-trace schedules. |
| 5 | [`phase_05_calculation_final_answer.md`](phase_05_calculation_final_answer.md) | All fixtures solve exactly through public API with one boxed answer. |
| 6 | [`phase_06_dto_disclosure.md`](phase_06_dto_disclosure.md) | All fixtures produce disclosure-valid public DTOs and still solve exactly. |
| 7 | [`phase_07_pattern_evidence.md`](phase_07_pattern_evidence.md) | All fixtures include public pattern evidence and native `OperationHypothesis` descriptors while still solving exactly. |
| 8 | [`phase_08_validation_composition.md`](phase_08_validation_composition.md) | All fixtures include validation/composition evidence and still solve exactly. |
| 9 | [`phase_09_rewrite_input_fallback.md`](phase_09_rewrite_input_fallback.md) | All fixtures package `BitRewriteInput` and deterministic fallback CoT/render guardrails with locked answer. |
| 10 | [`phase_10_reasoning_compatibility.md`](phase_10_reasoning_compatibility.md) | Existing `reasoning.py` caller contract and no-artifact normal behavior are verified. |
| 11 | [`phase_11_debug_export.md`](phase_11_debug_export.md) | Explicit debug/export writes separated public/private artifacts without changing normal API. |
| 12 | [`phase_12_calibration.md`](phase_12_calibration.md) | Calibration reports improve evidence quality without changing final-answer correctness. |
| 13 | [`phase_13_visible_pattern_evidence_repair.md`](phase_13_visible_pattern_evidence_repair.md) | Hotfix authority for visible-state pattern evidence: mandatory observations, separated operation introductions, operation-pattern validation for every introduced column, root-output validation, target replay, and vertical BDD/TDD slices. |

## Phase Completion Rules

Each phase is complete only when all of the following are true:

- Behavior tests were written before implementation.
- The phase-specific real-fixture sweep covers all seven required fixture ids.
- The BDD/TDD refinement loop reran the seven-fixture sweep after each implementation/refinement pass.
- `uv run --frozen pytest reasoners/bit_manipulation/tests -q` passes.
- `uv run --frozen ruff format reasoners/bit_manipulation` has been run.
- `uv run --frozen ruff check reasoners/bit_manipulation` passes.
- Normal public API execution writes no artifact files unless the phase explicitly implements opt-in debug/export tooling.
- Any implementation discovery that contradicts the settled docs is resolved in the docs before continuing.

## CoT Scope

Exact optional LLM CoT section/template/prompt design is out of scope for phases 1-13. The standalone in-scope contract is deterministic fallback rendering plus strict render validation in [`contracts_rewrite_export_calibration.md`](contracts_rewrite_export_calibration.md).

Out-of-scope optional LLM work includes:

- Exact CoT section template and ordering.
- Final optional LLM evidence packet shape beyond the local rewrite-input minimum.
- Prompt-facing rendering rules for materialization tables and evidence prose.
- Rewrite-dot prompt.
- Post-rewrite coverage validator for detailed CoT sections.

Do not block phases 1-13 on optional LLM prompt/template work.

## Standalone Audit

Before treating this directory as implementation-ready, verify:

- No implementation requirement links to parent planning documents.
- Every type named in phase docs appears in one local contract file.
- Every id family named in phase docs appears in [`contracts_dto_disclosure.md`](contracts_dto_disclosure.md).
- Every evidence family named in phase docs appears in [`contracts_evidence.md`](contracts_evidence.md).
- Every fixture expectation appears in the fixture table above.
- Every debug/export artifact filename appears in [`contracts_rewrite_export_calibration.md`](contracts_rewrite_export_calibration.md).
- Every calibration report field appears in [`contracts_rewrite_export_calibration.md`](contracts_rewrite_export_calibration.md).
