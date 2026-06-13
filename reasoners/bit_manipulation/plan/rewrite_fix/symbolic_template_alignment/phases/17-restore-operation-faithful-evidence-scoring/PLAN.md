# Phase 17 - Restore Operation-Faithful Evidence Scoring

## Status

ready-for-agent

## Problem

Phase 16 overcorrected by treating a narrower perfect slice as better than a
broader, operation-faithful slice with tolerable mismatches. That optimized a
proxy metric (`matches=100%`) instead of the real goal: reduce genuinely weak
evidence while preserving useful public operation geometry.

Example class: a two-bit `SHL_6(IN)` movement table with one bad bit cell across
eight rows is strong evidence with a row mismatch, not weak evidence to be
narrowed to one perfect bit.

## Goal

Restore operation-faithful evidence selection and add bit-cell support scoring
so `weak_support`, `partial_support`, `row_mismatch`, and row `status` values
reflect actual checked-bit support.

## Scope

- Revert Phase 16 over-narrowing where the previous broader slice was
  operation-faithful and strong enough.
- Keep or revise Phase 16 changes only when they improve genuinely weak blocks
  without hiding operation geometry.
- Implement bit-cell support scoring for movement, inverted movement,
  fixed-fill, and any affected public evidence tables.
- Allow public row `status` values: `match`, `strong`, `partial`, `weak`.
- Update frozen manual symbolic anchors when evidence policy changes, while
  preserving section skeleton, table families, proof keys, formulas, replay,
  and no-extra-prose requirements.

## Support Classification

Use bit-cell support:

```text
row_bit_support = matched checked bit cells in row / checked bit cells in row
evidence_bit_support = matched checked bit cells across rows / checked bit cells across rows
```

Thresholds:

```text
match: 100%
strong: 60% <= support < 100%
partial: 20% <= support < 60%
weak: support < 20%
```

Aggregate caveats:

```text
evidence_bit_support == 100% => no support caveat
60% <= evidence_bit_support < 100% => row_mismatch only
20% <= evidence_bit_support < 60% => partial_support,row_mismatch
evidence_bit_support < 20% => weak_support,row_mismatch
```

Independent caveats remain independent:

```text
visible_positions_only
selected_positions_only
composition_dependent
composition_masked_fixed_fill
derived_Col_check_not_OUT_check
not_standalone_output_proof
intermediate_column_not_required_to_match_output
missing_force_zero_domain
missing_force_one_domain
missing_follow_domain
root_validation_resolves_operand_caveats
```

## Selection Policy

1. Generate operation-faithful candidates first.
2. Prefer the widest operation-faithful visible slice whose support is strong or
   perfect.
3. Do not narrow a strong broader slice to a perfect tiny slice.
4. Narrow only when the broader operation-faithful candidate is weak or low
   partial.
5. Never use row-specific cherry-picks.
6. Do not propagate root validation backward into operand proof strength.
7. `OUT` remains check data only, never an operation source.

## Known Phase 16 Overcorrection To Review

- `ffce9e31` `SHL_6(IN)`: restore broader operation-faithful
  `bit_1..bit_0 -> bit_7..bit_6` if it is strong by bit-cell support. Do not
  keep a narrower `bit_0 -> bit_6` solely because it is perfect.
- `ffce9e31` `ROTL_2(IN)`: review similarly; prefer broader operation geometry
  if support is strong enough.
- `567e3da4` `ROTL_4(IN)`: review similarly; prefer broader operation geometry
  if support is strong enough.

## Genuinely Weak Blocks To Re-evaluate

- `567e3da4` `NOT_SHL_7(IN)`
- `ffa4e736` `SHL_3(IN)`
- `ffa4e736` `ROTL_6(IN)`
- `ffa4e736` `NOT_SHL_6(IN)`
- `fa3cd146` `NOT_SHR_3(IN)`

Weak-block changes are valid only when the replacement evidence is
operation-faithful and improves the weak evidence classification. A better
support ratio alone is not enough.

## Non-Goals

- No non-symbolic prose in generated or manual anchor CoTs.
- No new table families.
- No public `matched bits` column.
- No fixture-id renderer branches.
- No hard-coded manual-anchor output templates.
- No byte-for-byte whitespace contract beyond established normalization.

## Acceptance Criteria

- Focused Phase 17 tests fail before implementation and pass after.
- Tests prove broader strong operation-faithful evidence is not narrowed to a
  tiny perfect slice.
- Tests cover bit-cell support classification and row statuses.
- Manual anchors are updated only for evidence-backed symbolic changes.
- Strict symbolic anchor comparator passes for all 11 anchors.
- No-extra-prose comparator coverage remains enforced.
- Full fallback render suite passes.
- Full bit-manipulation suite passes or timeout is explicitly recorded with no
  failures before timeout.
- Ruff passes for changed Python files.
