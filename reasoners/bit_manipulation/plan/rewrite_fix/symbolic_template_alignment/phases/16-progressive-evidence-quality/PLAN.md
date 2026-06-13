# Phase 16: Progressive Evidence Quality

Status: `ready-for-agent`

## Goal

Improve public evidence quality for the 11 symbolic anchors without changing the frozen symbolic CoT structure.

The renderer should prefer stronger honest visible slices inside the existing movement, inverted-movement, and fixed-fill table families. It must not add public table columns, prose, new proof keys, or fixture-id branches.

## Scope

- Upgrade selected checked positions where the same existing table type has strictly better stable global support.
- Keep `weak_support` when the rendered selected evidence still has row mismatches or remains only a hint.
- Remove `partial_support`/`row_mismatch` only when the rendered evidence rows no longer contain mismatches.
- Preserve `selected_positions_only`, `visible_positions_only`, `composition_dependent`, `composition_masked_fixed_fill`, and `not_standalone_output_proof` when the evidence remains slice-local or composition-dependent.
- Update frozen symbolic anchors only when visible trace evidence justifies the changed selected slice.

## Target Findings From Read-Only Audit

- `567e3da4` `Col_2 = NOT_SHL_7(IN)`: replace full fixed-fill `bit_6..bit_0` `0/9` with best stable selected fixed-fill `bit_0` `6/9`; keep `weak_support,row_mismatch`.
- `ffa4e736` `Col_1 = SHL_3(IN)`: replace selected movement `bit_1 -> bit_4` `2/10` with best stable movement `bit_4 -> bit_7` `7/10`; keep `weak_support,row_mismatch`.
- `ffa4e736` `Col_2 = ROTL_6(IN)`: replace selected movement `bit_1 -> bit_7` `4/10` with best stable movement `bit_7 -> bit_5` `8/10`; keep `weak_support,row_mismatch`.
- `ffa4e736` `Col_3 = NOT_SHL_6(IN)`: keep current inverted movement `6/10` and fixed-fill `bit_2..bit_0` `10/10`; do not remove `weak_support` because the combined block still has movement mismatches.
- `ffce9e31` `Col_1 = SHL_6(IN)`: replace selected movement `bit_1..bit_0 -> bit_7..bit_6` `7/8` with stronger stable movement `bit_0 -> bit_6` `8/8`; remove `partial_support,row_mismatch` from that block only.
- `ffce9e31` `Col_2 = ROTL_2(IN)`: replace broad movement `4/8` with stable selected movement `[bit_3..bit_0,bit_7..bit_6] -> bit_5..bit_0` `8/8`; remove `partial_support,row_mismatch` from that block only.
- `567e3da4` `Col_1 = ROTL_4(IN)`: replace full movement `7/9` with stable selected movement `[bit_2..bit_0,bit_7..bit_4] -> bit_6..bit_0` `9/9`; remove `partial_support,row_mismatch` from that block only.

## Non-Goals

- No new public table columns such as `matched bits`.
- No new public table families.
- No row-specific opportunistic cherry-picking.
- No root-validation back-propagation into operand evidence strength.
- No broad optimization across invalid/excluded rows.

## Acceptance Criteria

- The 11 generated symbolic anchor CoTs still pass strict normalized-content parity against updated symbolic anchors.
- Phase 16 focused tests prove the targeted selected-slice upgrades and caveat preservation/removal.
- Existing no-extra-prose Phase 15 tests continue to pass.
- Full fallback renderer suite passes.
- Full bit-manipulation test suite passes if feasible in the session.
- Ruff passes for changed Python files.
