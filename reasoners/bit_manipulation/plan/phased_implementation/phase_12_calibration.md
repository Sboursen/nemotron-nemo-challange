# Phase 12: Detector Calibration And Evidence Quality Loop

Goal: optimize provisional evidence thresholds and detector caps after behavior is correct, without changing final-answer correctness or public/private policy.

This phase must not depend on CoT prompt design or optional LLM rewrite.

## Local Contracts

This phase depends only on:

- [`contracts_evidence.md`](contracts_evidence.md) for support-level semantics, thresholds, caps, pattern evidence, and validation/composition evidence.
- [`contracts_rewrite_export_calibration.md`](contracts_rewrite_export_calibration.md) for calibration modes, report fields, lock-in rules, and artifact boundaries.
- [`contracts_dto_disclosure.md`](contracts_dto_disclosure.md) for public/private policy regressions.

## Required Fixture Sweep

Rerun this sweep after every implementation/refinement pass:

- `0031df9c`
- `00066667`
- `000b53cf`
- `01d894fb`
- `004ef7c7`
- `01e395d0`
- `0ec17d2e`

Phase-appropriate fixture behavior: calibration reports cover all seven fixtures, and threshold/cap changes preserve exact final answers and disclosure validity for all seven fixtures.

## Tests First

Add or extend behavior suites such as:

- `test_calibration.py`
- `test_evidence_quality_regressions.py`

Behavioral tests:

- Calibration can run on the seven documented fixtures, a configurable accepted-sample subset for fast iteration, and the full accepted artifact set before threshold lock-in.
- Reports aggregate Step 1 pattern family counts, Step 2+ pattern family counts, local structural validation counts, root comparison counts, composition-evidence counts, support-level distribution, fallback use, cap pruning, and mismatch counts.
- Threshold changes cannot alter exact final answers for all seven fixtures.
- Threshold changes cannot introduce public/private leakage.
- Threshold changes cannot demote or promote support levels contrary to the fixed semantics in `README.md` and [`contracts_evidence.md`](contracts_evidence.md) unless the local contract is updated first.
- Exact-same-slice duplicate suppression works.
- Single-bit support-region suppression preserves single-bit density evidence when required.
- Composition evidence cap accounting remains deterministic.

Expected first failure:

- Calibration report entry points do not exist.

## Implementation

Create/update:

- `calibration.py` if separate module is warranted.
- `patterns.py`
- `validation.py`
- `debug_export.py` only if calibration reports are exported.

Implementation behavior:

- Treat thresholds as evidence-quality controls, not materialization gates.
- Keep final-answer correctness driven by mechanical computation and root validation.
- Support fast subset calibration during implementation, but run full accepted-set calibration and review aggregate detector/validation reports before locking new thresholds or caps.
- Record calibration output only through explicit debug/calibration commands.
- `accepted_sample` is deterministic even when no seed is supplied: the implementation uses fixed default seed `0`, while the report keeps `config.random_seed = None` to indicate no caller seed was provided.
- `accepted_full` lock-in requires authoritative canonical inventory proof from `investigations/bit_manipulation/problems.jsonl` rows with both `correct = true` and `validated_correct = true`. Caller-supplied full accepted inventories are diagnostics only and cannot certify a partial run as complete.
- Calibration remains an explicit tooling submodule and must not alter the runtime package API imported by normal reasoning.

## Checklist

- [ ] Tests fail first for missing calibration reports.
- [ ] BDD/TDD refinement loop reruns the required seven-fixture sweep after each implementation/refinement pass.
- [ ] Calibration runs on all seven fixtures.
- [ ] Calibration can run on a small accepted sample without changing normal API behavior.
- [ ] Calibration can run on the full accepted artifact set before threshold/cap lock-in.
- [ ] Threshold/cap adjustments preserve exact answers for all seven fixtures.
- [ ] Calibration reports aggregate the required counts.
- [ ] Public/private disclosure tests still pass.
- [ ] Full package pytest passes.
- [ ] Ruff format/check pass.
