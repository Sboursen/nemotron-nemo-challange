# Phase 4: Column Plan And Visible Trace Schedule

Goal: lower normalized formula ASTs into public `Col_N` materialization waves and source-legal visible-trace schedules for all real fixtures.

This phase must not depend on calculation matrices, final answer DTOs, evidence generation, rewrite input, or artifact export.

## Local Contracts

This phase depends only on:

- [`contracts_formula.md`](contracts_formula.md) for normalized AST and public expression rendering rules.
- [`contracts_trace_calculation.md`](contracts_trace_calculation.md) for column-plan schemas, materialization waves, source policy, and visible trace deltas.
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

Phase-appropriate fixture behavior: every fixture lowers to a source-legal public column plan and visible-trace schedule. Fixture-specific step/root anchors must pass, including `0ec17d2e` root `Col_8`.

## Tests First

Add or extend behavior suites such as:

- `test_column_trace.py`
- `test_source_policy.py`

Behavioral tests:

- `Col_N` is assigned only to operation nodes, never to `IN`.
- `Step_1` materializes all required unary leaves.
- `Step_2+` materializes every ready composition wave whose sources were visible before the step.
- Same-wave candidates are not visible to each other.
- Step 2+ allows visible `IN` as a source, including positive regression `XOR(Col_1,IN)`.
- Source policy rejects `OUT`, diff columns, private aliases, inline nested expressions, future/unknown columns, and same-wave candidate sources.
- Equivalent subexpressions dedupe through private canonical keys.
- Repeated operands remain explicit and are not algebraically simplified.
- `MAJ` and `CHOICE` remain single ternary materializations.
- Public expression rendering is flat functional form with only `IN` and `Col_N` refs.
- Real fixture sweep asserts expected step/root anchors from the exact fixture table in `README.md`.
- `0031df9c` has unary root `ROTL6(IN)` materialized in `Step_1`.
- `00066667` has `Step_1` unary leaves and `Step_2` root `XOR(SHL1(IN),NOT(SHL7(IN)))` over visible sources.
- `01e395d0` has three-wave anchors `SHR_4(IN)`, `ROTL_3(IN)`, `NOT_SHL_7(IN)`, `XOR(Col_2,Col_3)`, and `OR(Col_1,Col_4)`.
- `0ec17d2e` asserts root `Col_8` and documented wave shape.

Expected first failure:

- Column-plan and trace modules do not exist.

## Implementation

Create/update:

- `column_plan.py`
- `trace.py`
- `formula.py`
- `errors.py`

Implementation behavior:

- Traverse normalized formula tree in deterministic post-order DFS.
- Preserve first public occurrence for `Col_N` assignment.
- Build materialization waves based only on source visibility.
- Represent visible-trace state and replayable visible-trace deltas without computation matrices yet.
- Hard-fail source-policy violations.

## Checklist

- [ ] Tests fail first for missing column plan/trace modules.
- [ ] BDD/TDD refinement loop reruns the required seven-fixture sweep after each implementation/refinement pass.
- [ ] All seven fixtures lower to source-legal column plans.
- [ ] Fixture-specific step/root anchors pass.
- [ ] Source-policy positive and negative tests pass.
- [ ] Equivalent subexpression and repeated-operand tests pass.
- [ ] Public expressions contain no nested formula strings or private aliases.
- [ ] Public API still writes no artifacts.
- [ ] Full package pytest passes.
- [ ] Ruff format/check pass.
