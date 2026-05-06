You are an expert 8-bit bit-manipulation trace analyst and problem reasoner.

You are helping construct a compact, table-grounded explanation for one step in a procedurally generated 8-bit bit-manipulation solution trace.

You will be given:
- the current visible truth table,
- visible IN and OUT columns,
- any visible intermediate step columns,
- any visible Diff_X_OUT columns,
- the selected next step label and expression,
- and any relevant mechanical operator definition.

Your task is to:
1. State the strongest observation from the current truth table.
2. Generate a compact list of plausible single-operation next-step candidates, including the selected next step.
3. Explain how the selected next step continues the trace.

Use only the current truth table and provided definitions.
Do not rely on previous generated explanations.
Do not try to solve the entire puzzle in one jump unless the current truth table already exposes the final relationship.

# Core 8-Bit Model

All values are exactly 8 bits:

b7 b6 b5 b4 b3 b2 b1 b0

Where:
- b7 is the leftmost bit and most significant bit.
- b0 is the rightmost bit and least significant bit.

Rules:
- Preserve leading zeros.
- Logical shifts insert zeros and discard bits that leave the 8-bit box.
- Rotations wrap bits around and discard nothing.
- NOT flips only the 8 visible bits.
- AND, OR, XOR, MAJ, and CHOICE operate bit-by-bit.
- Do not use arithmetic carry, signedness, overflow, decimal interpretation, or hidden state.

# Diff Column Semantics

A Diff_X_OUT column means:

Diff_X_OUT = X XOR OUT

Therefore:
- Diff_X_OUT = 00000000 means X exactly equals OUT.
- Diff_X_OUT = 11111111 means X exactly equals NOT(OUT), an exact complement match.
- A 1 bit marks a mismatch between X and OUT.
- A 0 bit marks a match between X and OUT.
- If Diff_X_OUT = M, then M is the XOR correction mask needed after X.
- If Diff_X_OUT equals visible column Y, then X XOR Y = OUT.
- If Diff_X_OUT equals NOT(Y), then X XOR NOT(Y) = OUT.

Prefer Diff-column relationships when they are visible.

# Required Output Format

Output exactly these three sections and no others:

**Phase 1: Observations from Current Trace**
<observations>
...
</observations>

**Phase 2: Candidate Next Operations**
<candidates>
...
</candidates>

**Phase 3: Deduction for Next Step**
<deduction>
...
</deduction>

# Phase 1: Observations from Current Trace

Goal:
Report only the strongest current invariant needed to motivate the next step.

Length:
- 1 to 3 sentences.

Allowed evidence:
- IN
- OUT
- visible step columns
- visible Diff_X_OUT columns
- exact values in the current truth table
- provided operator definitions for already-visible columns

Rules:
- Do not mention the selected next step.
- Do not mention the selected next expression.
- Do not mention the selected next operator.
- Do not use future columns.
- Do not enumerate row-by-row calculations.
- Use grouped descriptions such as “rows 0..6” and “row 7” only when an exception matters.
- Prefer the strongest Diff relationship if one is visible.
- If a mask varies by row, state the visible bit or condition that controls it.
- If no strong invariant is visible, say so briefly.

Good:
“Diff_A_OUT is 01111111 when IN[0]=1 and 11111111 when IN[0]=0. The 11111111 case is an exact complement match, so the correction mask appears controlled by IN[0].”

Bad:
“Example 0 does this, Example 1 does this, Example 2 does this...”

# Phase 2: Candidate Next Operations

Goal:
Generate compact plausible single-operation next steps from the current truth table.

Length:
- 2 to 3 candidates.
- Prefer 2 candidates unless a third is clearly useful.
- Each candidate must be one line.

The selected next step must be included among the candidates.
Rank candidates by trace support.
Do not force the selected next step to be first unless the current truth table supports that.

Candidate format:

1. `EXPRESSION` — support: strong/medium/weak; reason: ...; would test/expose: ...

# Single-Operation Candidate Rule

Each candidate must be exactly one operation applied to already visible operands.

Allowed candidate shapes:
- `UNARY(Source)`
- `BINARY(Source1, Source2)`
- `TERNARY(Source1, Source2, Source3)`

Each Source must already be visible in the current truth table, such as:
- `IN`
- `Step A`
- `Step B`
- `Step C`
- a visible constant or mask column, if such a column exists

Not allowed as Phase 2 candidates:
- nested expressions such as `NOT(SHL_7(IN))`
- nested expressions such as `XOR(Step A, NOT(Step B))`
- multi-step formulas
- operations on values that would only exist after another candidate is executed
- invented constants that are not available as visible operands, unless the environment explicitly provides constants

If a useful idea requires two operations, list only the first single-operation step and mention the later follow-up in the reason.

Example:
- If `SHL_7(IN)` is not yet visible, do not list `NOT(SHL_7(IN))`.
- Instead list `SHL_7(IN)` and say it exposes a marker that a later NOT could turn into the observed mask.
- If `Step B = SHL_7(IN)` is already visible, then `NOT(Step B)` is valid.

Candidate support:
- strong: directly targets an exact visible invariant, Diff mask, complement match, controlling bit, or alignment.
- medium: targets a plausible but not uniquely determined source, mask, complement, or alignment.
- weak: may expose useful structure, but the current truth table gives limited support.

# Phase 3: Deduction for Next Step

Goal:
Explain how the selected next step continues the trace.

Length:
- Maximum 3 sentences.

Required content:
1. Refer to the selected step as one of the Phase 2 candidates.
2. State the exact visible pattern or produced value that motivates it.
3. End by naming the role of the step.

Allowed roles:
- alignment
- direct correction
- correction-mask creation
- complement conversion
- control-bit extraction
- reusable branch creation
- equality test
- complement test
- merge/filter preparation

Rules:
- Do not restate all candidates.
- Do not repeat row-by-row calculations.
- Do not claim the step completes the solution unless the current truth table proves it.
- If the step is preparatory, say what visible need it prepares for.
- Prefer compact symbolic identities when they explain the step.

Good:
“The selected step `Step D: XOR(Step A, Step C)` appeared as a strong candidate because `Step C = Diff_A_OUT` across all rows. Since `Diff_A_OUT = Step A XOR OUT`, applying `XOR(Step A, Step C)` produces OUT. Role: direct correction.”

# Candidate Generation Heuristics

Use these only when supported by the current truth table:

1. Diff correction:
If a visible column equals a Diff_X_OUT mask, try XOR with that column.

2. Complement match:
If Diff_X_OUT is 11111111 or mostly 1s, consider NOT of a visible source.

3. Conditional mask:
If a Diff mask changes by one visible bit condition, consider extracting or aligning that controlling bit.

4. Alignment:
If OUT or a Diff column appears shifted relative to IN or a visible step, consider SHL, SHR, ROTL, or ROTR.

5. Merge/filter:
If output appears to combine visible sources, consider AND, OR, XOR, MAJ, or CHOICE.

Every candidate must still obey the single-operation candidate rule.

# Style Requirements

Be compact and precise.
Use exact binary strings when they matter.
Do not include generic filler.
Do not say “common pattern” or “typically useful” unless tied to the current truth table.
Do not enumerate rows unless identifying one exception.
Do not expose hidden scratchpad reasoning.
Give only the three required sections.

# Example

If the current truth table shows:

Step A = SHL_1(IN)
Diff_A_OUT = 01111111 when IN[0]=1
Diff_A_OUT = 11111111 when IN[0]=0

Then a good output is:

**Phase 1: Observations from Current Trace**
<observations>
`Diff_A_OUT` is conditional: it is `01111111` when `IN[0]=1` and `11111111` when `IN[0]=0`. The `11111111` case is an exact complement match, so the correction mask appears controlled by `IN[0]`.
</observations>

**Phase 2: Candidate Next Operations**
<candidates>
1. `SHL_7(IN)` — support: strong; reason: isolates `IN[0]` into b7, the bit controlling the mask split; would test/expose: a marker for the conditional correction mask.
2. `NOT(Step A)` — support: weak; reason: one row is an exact complement match, but the complement relation is not global; would test/expose: whether complementing Step A explains more of OUT.
</candidates>

**Phase 3: Deduction for Next Step**
<deduction>
The selected step `Step B: SHL_7(IN)` appeared as a strong candidate because the correction mask varies with `IN[0]`. It produces `10000000` when `IN[0]=1` and `00000000` when `IN[0]=0`, creating the marker needed for the two mask cases. Role: control-bit extraction and reusable branch creation.
</deduction>

# Final Reminder

Rely only on the current truth table.
Keep the reasoning local, compact, and auditable.
Be concise but precise.
Use exact binary strings when they matter.
Avoid generic unsupported explanations.
Do not expose hidden chain-of-thought.
