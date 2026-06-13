# Task - Phase 17 Restore Operation-Faithful Evidence Scoring

## Objective

Correct the Phase 16 overcorrection and implement operation-faithful bit-cell
support scoring for public symbolic evidence.

The key nuance: do not optimize for perfect tiny slices. A broad
operation-faithful slice with a few mismatched bit cells is often better public
evidence than a narrower perfect slice. `weak_support` means genuinely low
bit-cell support or cherry-picked non-explanatory evidence, not merely any
row/bit mismatch.

## Must Preserve

- Existing symbolic section skeleton.
- Existing table families and proof keys.
- No non-symbolic prose.
- No public `matched bits` column.
- No fixture-id branches or manual-anchor templating.
- Visible-trace-only evidence.
- Support-row `OUT` is check data only, never an operation source.
- Root validation must not back-propagate into operand proof strength.
- Scratch files only under `reasoners/bit_manipulation/.tmp/`.

## Allowed Changes

- Update `rewrite_input.py` generalized evidence scoring/selection.
- Update `test_fallback_render.py` focused/regression tests.
- Update `test_debug_export.py` only if expectations are directly affected.
- Update manual anchors when evidence-backed and symbolic-structure-preserving.
- Update `SYMBOLIC_COT_LANGUAGE.md` only if implementation needs small wording
  refinements to the already-added threshold policy.

## Required Evidence Policy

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

Public row statuses may be:

```text
match
strong
partial
weak
```

Aggregate caveat mapping:

```text
100% => no support caveat
60%..<100% => row_mismatch only
20%..<60% => partial_support,row_mismatch
<20% => weak_support,row_mismatch
```

Keep independent caveats separately when applicable.

## Selection Rule

Prefer the widest operation-faithful visible slice whose aggregate bit-cell
support is strong or perfect. Do not narrow a strong broader slice to a perfect
tiny slice. Narrow only when the broader candidate is weak or low partial.

## Specific Review Targets

Review and correct Phase 16 changes:

1. `ffce9e31` `SHL_6(IN)`
   - The earlier broad `bit_1..bit_0 -> bit_7..bit_6` table with a small
     mismatch should be restored if bit-cell support is strong.
   - Do not keep `bit_0 -> bit_6` only because it is perfect.

2. `ffce9e31` `ROTL_2(IN)`
   - Prefer broader operation geometry if strong by bit-cell support.

3. `567e3da4` `ROTL_4(IN)`
   - Prefer broader operation geometry if strong by bit-cell support.

Re-evaluate genuinely weak blocks with the same policy:

- `567e3da4` `NOT_SHL_7(IN)`
- `ffa4e736` `SHL_3(IN)`
- `ffa4e736` `ROTL_6(IN)`
- `ffa4e736` `NOT_SHL_6(IN)`
- `fa3cd146` `NOT_SHR_3(IN)`

If a weak-block upgrade improves support but hides operation geometry, do not
promote it. If no operation-faithful upgrade exists, keep current evidence and
its caveats.

## TDD Expectations

1. Add focused `phase_17` tests before implementation.
2. RED should demonstrate the current Phase 16 behavior over-narrows strong
   broader evidence or lacks threshold row statuses.
3. Implement generalized scoring/selection changes.
4. Update manual anchors only after evidence-backed expected output is clear.
5. Keep strict all-anchor comparator passing.

## Final Response Requirements For Subagent

Return concise output only:

- Summary
- Files changed
- Tests added or changed
- RED command and failure summary
- GREEN/verification commands and results
- Strict comparator pass/fail count
- Full fallback result
- Full bit-manipulation result or timeout details
- Ruff result
- Manual anchors changed and why
- Weak/partial/strong classification changes
- Scratch files created, exact paths or `none`
- Issues encountered
- Suggested next step
