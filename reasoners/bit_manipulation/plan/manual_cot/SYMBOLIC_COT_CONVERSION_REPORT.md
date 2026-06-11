# Symbolic CoT Conversion Report

This report records the symbolic-mathematical variants of the 11 natural golden
anchors.

The conversion did not replace the natural anchors. It added sibling files named
`manual-symbolic-cot-<anchor_id>.md` and preserved the public markdown CoT shape.

## Current Normalization

The latest pass normalizes symbolic anchors to compact code-style proof names:

- `Col_<number>` for materialized columns.
- `IN` for support-row inputs and operation input expressions.
- `OUT` for support-row outputs.
- Code-style operation names: `SHL`, `SHR`, `ROTL`, `ROTR`, `NOT`, `NOT_SHL`,
  `NOT_SHR`, `NOT_ROTL`, `NOT_ROTR`, `XOR`, `OR`, `AND`, `CHOICE`, and `MAJ`.
- Final answers use a single section:

```text
## Boxed answer
\boxed{00111001}
```

The latest pass intentionally removed repeated final-answer proof-key records.
It also normalizes evidence presentation to table-first order: each evidence or
domain table appears before the symbolic `evidence`/`source`/`target`/`check`
classification lines that describe it.

## Created Files

- `manual-symbolic-cot-01e395d0.md`
- `manual-symbolic-cot-0311b798.md`
- `manual-symbolic-cot-034fb629.md`
- `manual-symbolic-cot-567e3da4.md`
- `manual-symbolic-cot-780bf5c8.md`
- `manual-symbolic-cot-d6f4e854.md`
- `manual-symbolic-cot-e98106b7.md`
- `manual-symbolic-cot-f5d096da.md`
- `manual-symbolic-cot-fa3cd146.md`
- `manual-symbolic-cot-ffa4e736.md`
- `manual-symbolic-cot-ffce9e31.md`

## Verification Performed

- All 11 symbolic anchors exist.
- Every symbolic anchor keeps the required top-level sections:
  `Support rows`, `Query row`, `Formula Search`, `Found formula`,
  `Formula replay`, and `Boxed answer`.
- Every symbolic anchor contains exactly one boxed answer.
- Every symbolic anchor ends with `## Boxed answer` followed by the single boxed
  binary answer.
- Every symbolic evidence/domain table precedes the associated symbolic proof
  block.
- No symbolic anchor uses `column_`, `Column_`, or the lowercase column prefix in symbolic text.
- No symbolic anchor uses long lowercase operation-name aliases in operation
  expressions.
- No proof line uses `OUT` as an operation source.
- Fixed-fill proof lines keep `source: IN` and use `operation=...`,
  `fill_region=...`, and `fill_value=...`.
- Known caveats are represented by `caveat_flags` rather than explanatory prose.
- The original symbolic conversion did not modify natural anchors. A later
  explicit manual-CoT cleanup corrected stale natural-anchor wording where the
  preserved table showed the source prose was wrong.

## Surfaced Source Inconsistency

### `567e3da4`: top-bit inversion count mismatch

Location: `manual-symbolic-cot-567e3da4.md`, `Col_2 evidence`.

Before manual-CoT cleanup, the natural prose said the top-bit inversion relation
matched `6 of 9` support rows. The preserved evidence table showed 5 matches and
4 mismatches:

- matches: `Row_1`, `Row_2`, `Row_4`, `Row_7`, `Row_9`
- mismatches: `Row_3`, `Row_5`, `Row_6`, `Row_8`

The symbolic variant records the table-derived count as `5/9` and preserves the
table rows unchanged. The natural anchor now says `5 of 9`. Cleanup history stays
in planning/report documents; no CoT anchor keeps a structured audit note,
provenance payload, or report payload for this cleanup.

Classification: source-anchor inconsistency exposed by normalization.

## Surfaced Design Risks And Edge Cases

### Derived-column checks versus OUT-facing evidence

Anchors such as `e98106b7` contain Step_1 evidence tables that validate derived
materialized columns rather than comparing directly to support-row `OUT`.

This is useful for proof readability, but it differs from the stricter public
OUT-facing evidence policy in `nomenclature.md`. The resolved policy is to allow
`target=Col_N` derived-column materialization checks only when they carry
`derived_Col_check_not_OUT_check`, and to require a later composition/root
validation table to connect that materialized column to support-row `OUT`.

Affected anchors observed in this pass:

- `e98106b7`

Classification: resolved comparator policy.

### Partial unary evidence before composition

Several anchors intentionally materialize unary operands from partial, weak, or
masked evidence before a later composition validates the full formula.

Affected examples:

- `780bf5c8`: `SHR_7(IN)` and `NOT(IN)` are partial operands before AND.
- `567e3da4`: `ROTL_4(IN)` and `NOT_SHL_7(IN)` are tested by later AND.
- `ffce9e31`: `SHL_6(IN)` and `ROTL_2(IN)` are partial before OR.
- `01e395d0`: `SHR_4(IN)`, `ROTL_3(IN)`, and `NOT_SHL_7(IN)` carry partial or
  polarity caveats before XOR/OR composition.
- `0311b798`, `034fb629`, `ffa4e736`: at least one Step_1 operand has weak or
  partial support before MAJ/CHOICE validation.
- `fa3cd146`: several operands are weak or partial before the nested formula is
  validated.

Classification: renderer overclaiming risk. The symbolic proof language makes
these caveats more visible and should prevent complete-proof wording from being
attached to partial evidence.

### Fixed-fill evidence can be composition-masked

Some inverted shift operands have operation-implied fixed-fill regions that do
not match support-row `OUT` directly because support-row `OUT` is the result of a
later composition, not the standalone operand.

Affected examples:

- `567e3da4`: low fixed-one region for `NOT_SHL_7(IN)` mismatches final `OUT`,
  then AND composition explains the final output.
- `d6f4e854`: fixed-fill checks are visible-position support, not exhaustive
  standalone proof for every row and bit.
- `01e395d0`: `NOT_SHL_7(IN)` has complete visible fixed-fill support for the
  checked region but only partial moved top-bit support.

Classification: evidence-target/design risk. The CoT must say whether fixed-fill
tables target support-row `OUT`, a derived operand column, or a later composition
role.

### Polarity and alignment must remain separate

`01e395d0` shows that inverted-slice evidence can establish alignment while not
establishing the non-inverted polarity of a materialized operand.

The symbolic variant keeps this distinction with a caveat on `ROTL_3(IN)`. A
renderer should not collapse this to generic `partial support` because the issue
is specifically polarity-aware alignment.

Classification: renderer wording/design risk.

### Composition evidence may be selected-slice rather than full-width

`fa3cd146` shows nested composition evidence that uses selected positions rather
than full-width rows at every intermediate step. Step_3 AND evidence also shows
the follow domain without a separate force-zero table in the natural anchor.

Classification: resolved comparator policy. The comparator must allow
selected-slice composition evidence when root validation later proves the full
output, while still detecting missing required domains for simpler anchors where
both domains are expected. Rendered prose must not overclaim full-width
intermediate support from selected-position tables.

## Implication For Next Renderer Work

The symbolic anchors support a discrepancy-class loop instead of a fixture-id
loop. The next implementation should cluster renderer failures by rules such as:

- partial unary evidence overclaiming
- derived-column evidence versus support-row `OUT` evidence
- composition-masked fixed-fill evidence
- polarity-aware alignment caveats
- missing composition-domain evidence
- formula replay source substitution
- expanded formula rendering

Production renderer changes should not branch on anchor ids. Each fix should be a
general proof-pattern rule validated against all 11 symbolic anchors and the
existing natural-anchor expectations.
