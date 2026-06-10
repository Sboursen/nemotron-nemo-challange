# Phase 06: Classify None Fixtures

Status: `ready-for-agent`

## Goal

Identify and classify the 23 canonical fixtures that currently return `None` so full fixture support or fixture-acceptance policy can be implemented by vertical slices.

## Scope And Non-Goals

Scope: diagnostic test/report for the known `None` fixture ids, family classification, and public DTO/rendering/input-acceptance gap labels.

Non-goals: do not fix unsupported families in this phase unless a tiny harness bug blocks classification.

## Subagent Instructions

- Start from the pre-plan inventory below, then add a focused classifier test/tool to keep it reproducible.
- Record all 23 fixture ids and families in this phase `EXECUTION.md` and root `EXECUTION.md`.
- Expected family buckets from prior run: `phase1_base=4`, `phase2_binary=7`, `phase3_ternary=3`, `phase4_nested_binary=4`, `phase5_residual=5`.
- Classify by input acceptance gate, public DTO gap, renderer gap, or solver unsupported path.

## Pre-Plan Inventory

All 23 currently fail in `build_bit_manipulation_proof_dto` with `Bit-manipulation investigation row is not an accepted validated row.` Each row has `validated_correct=false`, so the current gap label is `input_acceptance_gate` until phase 06 decides whether to support, revalidate, or exclude it.

| fixture id | phase label | formula | gold | prediction |
| --- | --- | --- | --- | --- |
| `0df8306a` | `phase3_ternary` | `CHOICE(SHR6(IN),NOT(SHR2(IN)),SHL3(IN))` | `10000000` | `10000010` |
| `101410e4` | `phase5_residual` | `AND(SHR3(IN),OR(ROTL1(IN),ROTL2(IN))) XOR XOR(SHL2(IN),NOT(ROTL1(IN)))` | `10001101` | `10001100` |
| `177b7d80` | `phase5_residual` | `AND(NOT(ROTL3(IN)),OR(SHL2(IN),NOT(SHR2(IN)))) XOR XOR(SHL5(IN),SHR2(IN))` | `10011111` | `10001111` |
| `257e7158` | `phase5_residual` | `AND(SHR4(IN),OR(ROTL1(IN),ROTL3(IN))) XOR XOR(SHL1(IN),NOT(ROTL3(IN)))` | `00001001` | `00001000` |
| `2841d283` | `phase2_binary` | `OR(SHR1(IN),NOT(SHR2(IN)))` | `10010111` | `11010111` |
| `288c7eca` | `phase2_binary` | `XOR(SHL6(IN),NOT(SHL7(IN)))` | `01111111` | `00111111` |
| `4b8f6727` | `phase5_residual` | `AND(ROTL6(IN),OR(IN,NOT(SHR3(IN)))) XOR OR(SHR3(IN),NOT(SHL4(IN)))` | `11010110` | `11010010` |
| `5791e7c4` | `phase2_binary` | `AND(SHR4(IN),SHR6(IN))` | `01000001` | `00000001` |
| `5a6dd286` | `phase2_binary` | `OR(ROTL1(IN),ROTL3(IN))` | `10111100` | `10111101` |
| `6abc8047` | `phase1_base` | `ROTL7(IN)` | `00101001` | `10101001` |
| `78616706` | `phase3_ternary` | `CHOICE(SHL7(IN),ROTL3(IN),SHR3(IN))` | `00000111` | `10000111` |
| `82d937aa` | `phase1_base` | `ROTL7(IN)` | `11111011` | `11111010` |
| `8631d7b6` | `phase1_base` | `SHL7(IN)` | `00000000` | `10000000` |
| `955e8713` | `phase4_nested_binary` | `XOR(SHL2(IN),OR(SHR4(IN),NOT(ROTL7(IN))))` | `11010111` | `11010011` |
| `9b1761fb` | `phase2_binary` | `AND(SHL1(IN),SHL7(IN))` | `10000000` | `00000000` |
| `a84ac590` | `phase5_residual` | `OR(ROTL3(IN),AND(SHR1(IN),SHR2(IN))) XOR XOR(SHL4(IN),NOT(SHR1(IN)))` | `11111110` | `11101110` |
| `ccf02dee` | `phase4_nested_binary` | `OR(SHR6(IN),XOR(ROTL3(IN),NOT(SHL1(IN))))` | `10111001` | `10111011` |
| `cf5b4ab4` | `phase3_ternary` | `CHOICE(ROTL3(IN),SHR1(IN),ROTL7(IN))` | `11101100` | `01101100` |
| `d9ce7d0d` | `phase4_nested_binary` | `OR(NOT(ROTL5(IN)),XOR(SHL7(IN),SHR7(IN)))` | `00000111` | `10000111` |
| `e3590284` | `phase2_binary` | `OR(ROTL3(IN),NOT(SHR6(IN)))` | `11111111` | `11111110` |
| `e5bb9b26` | `phase2_binary` | `XOR(SHL7(IN),ROTL6(IN))` | `11110001` | `01110001` |
| `f507b7f1` | `phase4_nested_binary` | `OR(SHR3(IN),XOR(ROTL2(IN),NOT(SHL3(IN))))` | `11001100` | `11011100` |
| `fee5976e` | `phase1_base` | `ROTL6(IN)` | `11100001` | `11100000` |

## TDD Checklist

- RED: add a full-sweep or focused assertion proving `None` outputs exist and are identified.
- GREEN: produce deterministic classification output without changing renderer support.
- REFACTOR: keep classification usable by phase 07.

## Acceptance Criteria

- All 23 current `None` fixture ids are listed.
- Each id has a family bucket and likely support gap.
- The classifier verifies the current `input_acceptance_gate` gap for `validated_correct=false` rows before phase 07 chooses support or policy resolution.
- Classifier does not write public debug artifacts during normal test runs unless explicitly temporary/test-local.
- Old report/debug behavior remains absent for rendered fixtures.

## Files Likely Touched

- `reasoners/bit_manipulation/tests/test_reasoning_integration.py`
- Optional test helper under `reasoners/bit_manipulation/tests/`
- Phase/root execution docs

## Orchestrator Verification

Run the classifier test and ensure it records the complete 23-id set before phase 07.
