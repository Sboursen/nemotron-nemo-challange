# Phase 8: Validation Evidence And Candidate-Frontier Composition Evidence

Goal: add local structural evidence, comparison evidence, root outcome records, and deterministic formula-adjacent composition evidence without changing already-correct final answers.

This phase must not depend on rewrite input, debug export, or CoT rendering.

## Local Contracts

This phase depends only on:

- [`contracts_trace_calculation.md`](contracts_trace_calculation.md) for computation matrices and visible-source rules.
- [`contracts_dto_disclosure.md`](contracts_dto_disclosure.md) for public id families, legacy-id rejection, and disclosure validation.
- [`contracts_evidence.md`](contracts_evidence.md) for validation evidence, local structural evidence, comparisons, composition evidence, support levels, and caps.
- [`contracts_rewrite_export_calibration.md`](contracts_rewrite_export_calibration.md) for the no-artifact normal execution rule.

## Required Fixture Sweep

Rerun this sweep after every implementation/refinement pass:

- `0031df9c`
- `00066667`
- `000b53cf`
- `01d894fb`
- `004ef7c7`
- `01e395d0`
- `0ec17d2e`

Phase-appropriate fixture behavior: every fixture includes validation/root/composition evidence according to deterministic policy, remains disclosure-valid, and still solves exactly.

## Tests First

Add or extend behavior suites such as:

- `test_validation_composition.py`
- `test_disclosure_contract.py`

Behavioral tests:

- Local structural evidence is candidate-internal and never compares to `OUT`.
- `ColumnComparison` records compare candidates/columns to support-row `OUT`, prior visible columns, or same-frontier candidates as allowed.
- Root validation strictly matches every support-row `OUT`.
- Candidate-frontier `CompositionEvidence` is emitted deterministically for immediate formula-adjacent parent groups whose operands are available, unless a deterministic cap prunes it.
- Composition evidence emission does not depend on subjective support-row `OUT` fit thresholds.
- Weak or mismatching selected composition evidence records carry appropriate support level.
- Absence of composition evidence never weakens materialization correctness.
- Candidate-candidate, candidate-visible-column, and candidate-`IN` composition evidence cases are covered.
- `CHOICE` and `MAJ` composition evidence preserve roles.
- `MAX_COMPOSITION_EVIDENCE_PER_STEP = 4` cap accounting is deterministic.
- Disclosure validation accepts only current public id families: `Row_N`, `Query_Row`, `Step_N`, `Col_N`, `PE_N`, `PB_N`, `VE_N`, `CE_N`, and `CMP_N`.
- Disclosure validation rejects legacy procedural prefixes in public payloads, including `P*`, `C*`, `H*`, `S*`, `CP*`, `CR*`, `D*`, and `G*`.
- All seven fixtures still solve exactly and pass disclosure validation.

Expected first failure:

- Validation evidence and composition evidence records are missing.

## Implementation

Create/update:

- `validation.py`
- `patterns.py`
- `dto.py`
- `solver.py`

Implementation behavior:

- Add `VE_N`, `CE_N`, and `CMP_N` id families.
- Split local structural evidence from comparison-to-`OUT` evidence.
- Implement provisional v1 thresholds for validation signals.
- Preserve query-row no-`OUT` discipline.

## Checklist

- [ ] Tests fail first for missing validation/composition evidence.
- [ ] BDD/TDD refinement loop reruns the required seven-fixture sweep after each implementation/refinement pass.
- [ ] Local structural evidence has no `OUT` comparison.
- [ ] Root outcome records pass for all seven fixtures.
- [ ] Deterministic same-frontier comparison and cap/pruning policy passes tests.
- [ ] Candidate-frontier composition evidence passes binary, ternary, candidate-`IN`, and cap tests.
- [ ] Disclosure validation rejects legacy procedural id families after `VE_N`, `CE_N`, and `CMP_N` records are introduced.
- [ ] Exact boxed API answers still pass for all seven fixtures.
- [ ] Disclosure validation still passes for all seven fixtures.
- [ ] Public API writes no artifacts.
- [ ] Full package pytest passes.
- [ ] Ruff format/check pass.
