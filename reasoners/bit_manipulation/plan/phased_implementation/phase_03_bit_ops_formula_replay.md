# Phase 3: Bit Operations, Formula Parser, And Private Replay

Goal: implement exact 8-bit operations, parse and normalize formulas, evaluate chosen formulas privately, and replay all real fixtures against support rows and target input.

This phase must not depend on public column plans, DTOs, evidence, rewrite input, or rendering.

## Local Contracts

This phase depends only on:

- [`contracts_input.md`](contracts_input.md) for normalized problem fields and hard-fail behavior.
- [`contracts_formula.md`](contracts_formula.md) for exact bit operations, formula grammar, normalization, AST rules, and private replay.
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

Phase-appropriate fixture behavior: formula replay matches every support-row `OUT`, and private target-input replay matches each documented answer. Public API still returns `None` because public proof construction is not implemented yet.

## Tests First

Add or extend behavior suites such as:

- `test_bit_ops.py`
- `test_formula_replay.py`

Behavioral tests:

- Exact 8-bit `NOT`, `SHL`, `SHR`, `ROTL`, `AND`, `OR`, `XOR`, `MAJ`, and `CHOICE`.
- Invalid bit strings and invalid shift amounts fail loudly inside core helpers.
- Parse compact and underscored suffixes such as `SHL1(IN)` and `SHL_1(IN)`.
- Normalize `ROTR_k` to `ROTL_(8-k)%8`.
- Normalize `CH` to `CHOICE`.
- Parse top-level infix ` XOR ` into normal `XOR(left,right)` AST form.
- Preserve or deliberately normalize fused negated unary leaves such as `NOT(SHL7(IN)) -> NOT_SHL_7(IN)` for public rendering.
- Reject bare `IN` root and formula constants as unsupported v1 shapes.
- Privately evaluate every required fixture formula on every support input and assert it equals support `OUT`.
- Privately evaluate every required fixture formula on `target_input` and assert it equals the exact expected answer table from `README.md`.
- Assert these formula roots explicitly: `ROTL6(IN)`, `XOR(SHL1(IN),NOT(SHL7(IN)))`, `CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))`, `AND(SHL2(IN),ROTL3(IN))`, nested `OR(SHR3(IN),XOR(...))`, the `01e395d0` three-wave formula anchors, and `0ec17d2e` reused-subexpression stress formula.
- Public API still returns `None` for every fixture until public proof construction exists.

Expected first failure:

- Bit ops and formula parser are missing or incomplete.

## Implementation

Create/update:

- `bit_ops.py`
- `formula.py`
- `solver.py`

Implementation behavior:

- Copy/adapt safe old bit primitives while preserving strict plain 8-bit string validation.
- Implement canonical formula AST with private structural keys.
- Preserve artifact argument order for traversal while using canonical keys only for deduping/equivalence.
- Implement private formula evaluator used only for replay and validation scaffolding.
- Keep replay private; do not expose `chosen_formula` or formula provenance publicly.

## Checklist

- [ ] Tests fail first for missing bit ops/parser.
- [ ] BDD/TDD refinement loop reruns the required seven-fixture sweep after each implementation/refinement pass.
- [ ] Exact operation tests pass.
- [ ] Invalid operation inputs fail loudly.
- [ ] Parser handles compact, underscored, alias, rotate, fused-negation, and top-level infix cases.
- [ ] Unsupported root `IN` and constants hard-fail.
- [ ] Formula replay matches support `OUT` for all seven fixtures.
- [ ] Formula replay target values match the exact seven-fixture answer table in `README.md`.
- [ ] Public API still writes no artifacts.
- [ ] Full package pytest passes.
- [ ] Ruff format/check pass.
