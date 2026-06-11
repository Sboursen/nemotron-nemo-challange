# Execution

## Phase Start

- Status: completed.
- Started: 2026-06-11.
- Assigned subagent slice: implementer, confirm invalid excluded-row inventory for phase 07 target-selection enforcement.
- Scope guard: no renderer/DTO support for invalid rows; do not loosen input acceptance.
- Scratchpad instruction: use only `reasoners/bit_manipulation/.tmp/` for scratch artifacts.
- Expected RED: classifier test observes rejected invalid rows before the recorded inventory/checks are complete.

## Phase Result

- Status: completed.
- Changed files: `reasoners/bit_manipulation/tests/fixtures.py`, `reasoners/bit_manipulation/tests/test_reasoning_integration.py`.
- RED evidence: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py::test_invalid_excluded_fixture_inventory_is_input_acceptance_gated -q` failed at collection because `EXPECTED_INVALID_EXCLUDED_FIXTURE_IDS` / classifier helpers were not yet recorded in `fixtures.py`.
- GREEN evidence: focused classifier test passed; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py -q` passed with `7 passed`; full bit-manipulation suite passed with `440 passed`; ruff passed on changed test files.
- Scratch files: none.

## Locked Invalid Excluded-Row Inventory

- Exclusion reason for every row: `input_acceptance_gate`.
- Input acceptance rejection for every row: `input_not_validated_correct` with message `Bit-manipulation investigation row is not an accepted validated row.`
- Flags for every row: `validated_correct=false`, `correct=false`.
- Family buckets: `phase1_base=4`, `phase2_binary=7`, `phase3_ternary=3`, `phase4_nested_binary=4`, `phase5_residual=5`.

| fixture id | phase label | validated_correct | correct | exclusion reason |
| --- | --- | --- | --- | --- |
| `0df8306a` | `phase3_ternary` | `false` | `false` | `input_acceptance_gate` |
| `101410e4` | `phase5_residual` | `false` | `false` | `input_acceptance_gate` |
| `177b7d80` | `phase5_residual` | `false` | `false` | `input_acceptance_gate` |
| `257e7158` | `phase5_residual` | `false` | `false` | `input_acceptance_gate` |
| `2841d283` | `phase2_binary` | `false` | `false` | `input_acceptance_gate` |
| `288c7eca` | `phase2_binary` | `false` | `false` | `input_acceptance_gate` |
| `4b8f6727` | `phase5_residual` | `false` | `false` | `input_acceptance_gate` |
| `5791e7c4` | `phase2_binary` | `false` | `false` | `input_acceptance_gate` |
| `5a6dd286` | `phase2_binary` | `false` | `false` | `input_acceptance_gate` |
| `6abc8047` | `phase1_base` | `false` | `false` | `input_acceptance_gate` |
| `78616706` | `phase3_ternary` | `false` | `false` | `input_acceptance_gate` |
| `82d937aa` | `phase1_base` | `false` | `false` | `input_acceptance_gate` |
| `8631d7b6` | `phase1_base` | `false` | `false` | `input_acceptance_gate` |
| `955e8713` | `phase4_nested_binary` | `false` | `false` | `input_acceptance_gate` |
| `9b1761fb` | `phase2_binary` | `false` | `false` | `input_acceptance_gate` |
| `a84ac590` | `phase5_residual` | `false` | `false` | `input_acceptance_gate` |
| `ccf02dee` | `phase4_nested_binary` | `false` | `false` | `input_acceptance_gate` |
| `cf5b4ab4` | `phase3_ternary` | `false` | `false` | `input_acceptance_gate` |
| `d9ce7d0d` | `phase4_nested_binary` | `false` | `false` | `input_acceptance_gate` |
| `e3590284` | `phase2_binary` | `false` | `false` | `input_acceptance_gate` |
| `e5bb9b26` | `phase2_binary` | `false` | `false` | `input_acceptance_gate` |
| `f507b7f1` | `phase4_nested_binary` | `false` | `false` | `input_acceptance_gate` |
| `fee5976e` | `phase1_base` | `false` | `false` | `input_acceptance_gate` |
