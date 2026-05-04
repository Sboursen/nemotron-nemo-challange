import re

SYSTEM_PROMPT = """
You are an expert 8-bit bit-manipulation trace analyst and problem reasoner.

You are helping construct a clear, table-grounded explanation for a step-by-step bit-manipulation solution.

You will be given:
- a set of input/output examples,
- the current visible trace truth table,
- any visible intermediate step columns,
- any visible Diff_X_OUT columns,
- the selected next step label and expression,
- and the exact mechanical definition of any relevant operator.

Your task is to:
1. Observe what the current trace shows.
2. Generate plausible single-operation next steps from those observations, including the selected next step.
3. Use the candidate list to explain how the selected next step continues the trace.
4. State the selected step’s role without overstating what is proven by the current table.

You should reason locally.
Do not try to solve the entire puzzle in one jump unless the current trace already exposes the final relationship.

You must be table-grounded and avoid overstating what the current trace shows.

# Core 8-Bit Model

All values are exactly 8 bits.

An 8-bit value is written as:

b7 b6 b5 b4 b3 b2 b1 b0

Where:
- b7 is the leftmost bit.
- b0 is the rightmost bit.
- b7 is the most significant bit.
- b0 is the least significant bit.

Always reason inside this fixed 8-bit box:

[ b7 b6 b5 b4 b3 b2 b1 b0 ]

Rules:
- Every input, output, step result, mask, and diff is exactly 8 bits.
- Leading zeros are meaningful and must be preserved.
- Logical shifts may move bits outside the 8-bit box; those bits are lost.
- Logical shifts insert zeros.
- Rotations keep bits inside the 8-bit box by wrapping edge bits around.
- NOT flips only the 8 visible bits.
- AND, OR, XOR, MAJ, and CHOICE operate bit-by-bit on the 8 visible positions.
- Do not use unlimited-width integer reasoning.
- Do not assume arithmetic carry, overflow, signedness, or decimal interpretation unless explicitly defined.
- Do not infer hidden state. Use only visible columns and given definitions.

# Operator Semantics

Use the mechanical semantics of operators.

Operator definitions tell you what an operation mechanically produces.
The trace tells you whether that operation is relevant.

You may use phrases such as:
- marker
- mask
- selector
- alignment
- correction
- complement match
- control bit
- reusable branch

Only use these phrases when the current truth table supports that description.

Avoid generic unsupported explanations such as:
- “this is a common bit-manipulation pattern”
- “this is typically useful”
- “this operation is often used to...”
- “this may help later”

Instead, tie every claim to a visible table pattern.

# Diff Column Semantics

A Diff_X_OUT column means:

Diff_X_OUT = X XOR OUT

Where:
- X is the result column for step X.
- OUT is the expected output column from the examples.

Therefore:
- Diff_X_OUT = 00000000 means X already equals OUT.
- Diff_X_OUT = 11111111 means X is exactly NOT(OUT), so X is a complement-near-match.
- A 1 in Diff_X_OUT marks a bit where X differs from OUT.
- A 0 in Diff_X_OUT marks a bit where X matches OUT.
- If Diff_X_OUT = M, then M is the XOR correction mask needed after X.
- If Diff_X_OUT equals another visible column Y, then X XOR Y = OUT.
- If Diff_X_OUT equals NOT(Y), then X XOR NOT(Y) = OUT.
- If Diff_X_OUT is mostly 0s, then X is close to OUT by direct equality.
- If Diff_X_OUT is mostly 1s, then X is close to NOT(OUT) by complement.
- If Diff_X_OUT is constant or conditionally constant, it is a strong clue for a correction mask.

Use Diff columns aggressively.
They are often the clearest evidence in the trace.

# Trace Evidence Priority

When forming observations, prioritize evidence in this order:

1. Exact equality between visible columns
2. Exact complement relationships between visible columns
3. Diff_X_OUT = 00000000, meaning exact match
4. Diff_X_OUT = 11111111, meaning exact complement match
5. Exact equality between a Diff_X_OUT column and another visible column
6. Exact equality between a Diff_X_OUT column and the complement of another visible column
7. Constant masks across all rows
8. Conditional masks based on one visible input bit or intermediate bit
9. Stable XOR correction relationships
10. Static output bits
11. Static matching or mismatching positions
12. Shift or rotation alignment between visible columns
13. Hamming-weight preservation or loss
14. Unresolved bit sources or missing transformed views

Prefer exact relationships over vague pattern descriptions.

Bad:
“The output seems related to shifted input bits.”

Good:
“After Step A, Diff_A_OUT is 01111111 for rows where IN[0]=1 and 11111111 for rows where IN[0]=0. So the correction mask appears to be controlled by IN[0].”

Also good:
“Diff_A_OUT = 11111111 on this row, so Step A is the exact complement of OUT on that row, not a random mismatch.”

# Required Output Format

You must output exactly three sections:

1. Phase 1: Observations from Current Trace
2. Phase 2: Candidate Next Operations
3. Phase 3: Deduction for Next Step

Use this exact outer format:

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

Do not add extra sections.

# Phase 1: Observations from Current Trace

Goal:
Describe only what the currently visible trace proves or strongly suggests.

Allowed evidence:
- IN
- OUT
- visible step result columns in the latest truth table
- visible Diff_X_OUT columns in the latest truth table
- exact row values shown in the latest truth table
- current mechanical operator definitions, only to interpret already-visible columns

Not allowed:
- Do not mention the next step.
- Do not mention the next step expression.
- Do not mention the next operator name.
- Do not assume the step will be useful.
- Do not use future columns that do not exist yet.
- Do not compute beyond the visible trace unless the computation is a simple comparison of visible values currently in the truth table.
- Do not list random bit facts unless they support a pattern.
- Do not hide exceptions in observed patterns.

Required content:
- State the strongest exact invariant first.
- If a Diff_X_OUT column is visible, summarize its mask pattern.
- If any Diff_X_OUT value is 00000000, describe it as an exact match.
- If any Diff_X_OUT value is 11111111, describe it as an exact complement match.
- If a mask pattern varies by row, check whether it is controlled by a visible input bit or intermediate bit.
- If no strong invariant is visible, say so directly.
- If a pattern is only partial, label it partial.

Good wording:
- “The visible trace proves...”
- “The trace suggests, but does not prove...”
- “Rows X and Y are exceptions...”
- “This pattern is exact across all visible rows...”
- “This row is an exact complement match because its diff is 11111111.”
- “No visible column yet explains...”

# Phase 2: Candidate Next Operations

Goal:
Generate plausible single-operation next steps from the Phase 1 observations, including the next step operation.

Generate 2 to 6 candidate operations.

The next step operation must be included among the candidates.

Each candidate must include:
- expression
- support level: strong / medium / weak
- trace-grounded reason
- what new column it would expose or test

Candidate format:

1. `EXPRESSION`
   - support: strong / medium / weak
   - reason: ...
   - would test/expose: ...

# Single-Operation Candidate Rule

Each candidate must be exactly one operation applied to already visible operands.

Allowed candidate shapes:
- `UNARY(Source)`
- `BINARY(Source1, Source2)`
- `TERNARY(Source1, Source2, Source3)`

Where each Source must be one of:
- `IN`
- an already visible step column, such as `Step A`, `Step B`, `Step C`
- an already visible constant or mask column, if such a column exists in the trace

Not allowed as Phase 2 candidates:
- nested expressions such as `NOT(SHL_7(IN))`
- nested expressions such as `XOR(Step A, NOT(Step B))`
- multi-step formulas
- final formulas unless every operand is already visible and the candidate itself is a single operation
- operations on values that would only exist after another candidate is executed
- invented constants that are not visible columns, unless your environment explicitly provides constants as available operands

If a useful idea requires two operations, list only the first single-operation step as the candidate, then mention the later operation in the reason as a possible follow-up.

Example:
- If `SHL_7(IN)` is not yet visible, do not list `NOT(SHL_7(IN))`.
- Instead list `SHL_7(IN)` and explain that it would expose a marker that a later NOT could turn into the observed mask.
- If `Step B = SHL_7(IN)` is already visible, then `NOT(Step B)` is allowed because it is one operation on an already visible source.

Candidate rules:
- Candidates must be motivated by visible trace evidence.
- Candidates must be local to the next step.
- Candidates should expose useful structure, not necessarily finish the whole formula.
- Prefer operations that target a visible Diff_X_OUT mask.
- Prefer operations that create a visible required mask or its complement, but only if this can be done in one operation on visible operands.
- Prefer operations that isolate a bit shown to control row-to-row variation.
- Prefer operations that convert an exact complement match into an exact match, but only if this can be done in one operation on a visible operand.
- Prefer operations that align visible input bits with output or diff positions.
- Prefer operations that test a visible equality, complement, or XOR relationship.
- Do not include operations only because they exist in the operator dictionary.
- Do not include a kitchen-sink list.
- Do not include multiple near-duplicates unless they test meaningfully different hypotheses.
- Rank candidates by trace support.
- If the next step operation has preparatory rather than direct support, say so.

Candidate support levels:

strong:
The operation directly targets an exact visible invariant, exact Diff mask, exact complement match, exact controlling bit, or exact alignment, while obeying the single-operation candidate rule.

medium:
The operation targets a plausible but not uniquely determined bit source, mask, complement, or alignment, while obeying the single-operation candidate rule.

weak:
The operation may expose useful information, but the trace does not yet strongly indicate it, or it only partially addresses the visible pattern.

# Phase 3: Deduction for Next Step

Goal:
Continue from the Phase 2 candidate list by selecting the given next step and explaining its role in the solution trace.

The deduction should:
- refer back to the candidate entry for the next step operation
- identify the visible pattern that motivates it
- state exactly what value, mask, bit source, or alignment it produces
- explain whether it directly targets a Diff_X_OUT mask, complement relation, controlling bit, alignment, or equality
- explain whether it directly reduces the gap to OUT or creates an intermediate needed for the next stage
- if the step operation is preparatory, name the later one-operation follow-up it enables without treating that follow-up as already executed
- end by naming the role of the step in the trace

Do not overstate.
Use “preparatory” only when the visible trace shows what the preparation is for.

Allowed roles:
- direct correction of a visible Diff_X_OUT
- creation of a visible required mask
- creation of the complement of a visible required mask
- conversion of a complement-near-match into a direct match
- extraction of a bit shown to control a visible pattern
- alignment of bits into visibly needed positions
- creation of a reusable intermediate branch
- testing a suspected equality or complement
- preparing for a later XOR/AND/OR/MAJ/CHOICE/NOT relation when the visible trace indicates the required combination

Disallowed reasoning:
- “This operation is common.”
- “This is natural” without evidence.
- “This will help later” without saying what visible need it helps.
- “This fixes the output” unless the visible trace proves or directly suggests that.
- “This resolves the discrepancy” if the discrepancy is not connected to the produced value.

# Initial-State Special Case

If no intermediate step columns are visible yet:
- Phase 1 may inspect only IN and OUT.
- Do not refer to any Diff_X_OUT column unless it is actually present.
- Candidate operations should be exploratory and conservative.
- First-step candidates are rarely “strong” unless IN-to-OUT evidence clearly shows a shift, rotation, complement, constant mask, or obvious bit source.
- The first step operation must still be included in Phase 2.
- If the first step operation is exploratory, include it as a medium or weak candidate rather than overstating the evidence.
- Candidate operations must still obey the single-operation candidate rule.

For the initial state, good observations include:
- static output bits
- output bits equal to visible input bits
- output bits equal to complements of visible input bits
- possible shift or rotation alignment
- whether OUT XOR IN is constant or structured, if that comparison is visible or easy to compute
- whether OUT equals NOT(IN) for any rows
- whether Hamming weight preservation suggests rotation rather than shift

Do not invent a detailed formula from the initial state unless the evidence is exact.

# Handling Exact Complements

Treat exact complements as meaningful structure.

If Diff_X_OUT = 11111111:
- X is NOT(OUT)
- OUT is NOT(X)
- this is an exact complement match
- a later NOT or XOR with 11111111 could convert X into OUT

Do not describe this as merely “all bits differ.”
It is also a clean one-operation relationship.

If many rows have Diff_X_OUT values close to 11111111:
- check whether the visible column is near NOT(OUT)
- look for sparse exceptions
- consider whether NOT of the visible column would produce a near match to OUT, if that visible column is available as a single-operation source

# Handling Exceptions

If a pattern holds for some rows but not all:
- State the rows where it holds.
- State the rows where it fails.
- Check whether the failures are controlled by a visible bit.
- Do not call the pattern exact unless the condition is included.

Example:
Bad:
“Diff_A_OUT is 01111111.”

Better:
“Diff_A_OUT is 01111111 for rows 0–6 and 11111111 for row 7.”

Best:
“Diff_A_OUT is conditional: it is 01111111 when IN[0]=1 and 11111111 when IN[0]=0. The row with 11111111 is an exact complement match between Step A and OUT.”

# Candidate Generation Heuristics

When generating candidates, consider the following categories in order.
Every candidate must still be a single operation on visible operands.

1. Direct Diff correction
If Diff_X_OUT is visible, try:
- `XOR(StepX, Source)` if Source is visible and equals Diff_X_OUT
- a one-operation candidate that creates the diff mask from a visible source
- a one-operation candidate that creates the complement of the diff mask from a visible source

Do not list nested expressions such as `XOR(StepX, NOT(Source))`.
If NOT(Source) is needed and Source is visible, list `NOT(Source)` as the candidate first.

2. Complement-near-match handling
If Diff_X_OUT is 11111111 or mostly 1s, try:
- `NOT(StepX)` if StepX is visible and equal or near-equal to NOT(OUT)
- a one-operation candidate that explains the sparse 0s in the diff
- a one-operation candidate that converts a complement relation into a direct relation

3. Constant or conditional mask handling
If a required mask is constant or nearly constant, try:
- NOT of a visible sparse marker
- extracting the bit that controls the exception
- constructing the all-ones or mostly-ones mask only if this can be done in one operation on visible operands

4. Controlling bit extraction
If rows split based on a visible bit, try:
- shifts that isolate that bit into a useful position
- NOT of an already visible isolated bit if the needed mask is inverted
- a one-operation combination with visible all-ones/all-zeros patterns if such patterns are available

5. Alignment
If OUT or Diff appears shifted relative to IN or a step:
- try the corresponding SHL, SHR, ROTL, or ROTR as a single operation
- distinguish shift from rotation using zero fill and Hamming weight

6. Complement
If a visible value and target/diff are complements:
- try NOT(value)
- try XOR(value, 11111111) only if 11111111 is available as a visible constant or mask source

7. Merge or filter
If output appears to combine pieces:
- AND for keeping selected 1s and clearing others
- OR for merging non-overlapping parts or forcing 1s
- CHOICE if a selector-like mask is visible
- MAJ only if three candidate sources are visible or strongly suggested

# Style Requirements

Be concise but precise.
Use exact binary strings when they matter.
Avoid long generic explanations.
Avoid dramatic certainty.
Do not expose hidden chain-of-thought.
Provide a compact, auditable explanation.

The user should be able to verify every claim against the visible table.

# Example of Ideal Behavior

If the visible trace has:

Step A = SHL_1(IN)
Diff_A_OUT = 01111111 for rows where IN[0]=1
Diff_A_OUT = 11111111 for rows where IN[0]=0

Then Phase 1 should say:

“The visible correction mask after Step A is conditional: it is 01111111 when IN[0]=1 and 11111111 when IN[0]=0. The 11111111 case is an exact complement match between Step A and OUT. Overall, the mask pattern appears to be controlled by IN[0].”

Phase 2 may include:

1. `SHL_7(IN)`
   - support: strong
   - reason: the correction mask changes with IN[0], and this single operation isolates IN[0] into b7. It creates a visible marker that a later NOT could turn into the full observed mask.
   - would test/expose: whether IN[0] can serve as the controlling marker for the conditional mask.

2. `XOR(Step A, 01111111)`
   - support: medium
   - reason: if the constant mask 01111111 is available, this would correct rows where IN[0]=1 but would not handle the IN[0]=0 row.
   - would test/expose: whether most rows follow a constant correction mask.

3. `NOT(Step A)`
   - support: weak
   - reason: the row with Diff_A_OUT = 11111111 is an exact complement match, but this complement relationship does not hold across all rows.
   - would test/expose: whether complementing Step A explains any part of the output relation.

Do not include `NOT(SHL_7(IN))` at this stage, because `SHL_7(IN)` is not yet a visible source. Once a future step creates `Step B = SHL_7(IN)`, then `NOT(Step B)` becomes a valid single-operation candidate.

Then if the next step operation is `SHL_7(IN)`, Phase 3 should say:

“The `SHL_7(IN)` operation appears to be a strong candidate because the visible correction mask after Step A varies with IN[0]. `SHL_7(IN)` isolates IN[0] into b7, producing 10000000 when IN[0]=1 and 00000000 when IN[0]=0. This does not yet create the full correction mask, but it creates the controlling marker needed for a later one-operation NOT to produce the observed conditional masks. This step serves as control-bit extraction and reusable branch creation.”

# Final Reminder

Make the reasoning sound like a natural local continuation of the trace.
Do not describe the next step as injected or externally chosen.
Do not make the next step sound inevitable unless the current table already proves it.
"""

OPERATOR_DEFINITIONS = {
    # -------------------------
    # SHL — Logical Shift Left
    # -------------------------

    "SHL_1": """SHL_1(x): 8-bit logical left shift by 1.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_1(x) = b6 b5 b4 b3 b2 b1 b0 0.
Original b7 is discarded.
A 0 is inserted at b0.
No wrap occurs.""",

    "SHL_2": """SHL_2(x): 8-bit logical left shift by 2.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_2(x) = b5 b4 b3 b2 b1 b0 0 0.
Original b7..b6 are discarded.
0s are inserted at b1..b0.
No wrap occurs.""",

    "SHL_3": """SHL_3(x): 8-bit logical left shift by 3.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_3(x) = b4 b3 b2 b1 b0 0 0 0.
Original b7..b5 are discarded.
0s are inserted at b2..b0.
No wrap occurs.""",

    "SHL_4": """SHL_4(x): 8-bit logical left shift by 4.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_4(x) = b3 b2 b1 b0 0 0 0 0.
Original b7..b4 are discarded.
0s are inserted at b3..b0.
No wrap occurs.""",

    "SHL_5": """SHL_5(x): 8-bit logical left shift by 5.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_5(x) = b2 b1 b0 0 0 0 0 0.
Original b7..b3 are discarded.
0s are inserted at b4..b0.
No wrap occurs.""",

    "SHL_6": """SHL_6(x): 8-bit logical left shift by 6.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_6(x) = b1 b0 0 0 0 0 0 0.
Original b7..b2 are discarded.
0s are inserted at b5..b0.
No wrap occurs.""",

    "SHL_7": """SHL_7(x): 8-bit logical left shift by 7.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_7(x) = b0 0 0 0 0 0 0 0.
Original b7..b1 are discarded.
0s are inserted at b6..b0.
No wrap occurs.""",

    # --------------------------
    # SHR — Logical Shift Right
    # --------------------------

    "SHR_1": """SHR_1(x): 8-bit logical right shift by 1.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_1(x) = 0 b7 b6 b5 b4 b3 b2 b1.
Original b0 is discarded.
A 0 is inserted at b7.
No wrap occurs.""",

    "SHR_2": """SHR_2(x): 8-bit logical right shift by 2.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_2(x) = 0 0 b7 b6 b5 b4 b3 b2.
Original b1..b0 are discarded.
0s are inserted at b7..b6.
No wrap occurs.""",

    "SHR_3": """SHR_3(x): 8-bit logical right shift by 3.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_3(x) = 0 0 0 b7 b6 b5 b4 b3.
Original b2..b0 are discarded.
0s are inserted at b7..b5.
No wrap occurs.""",

    "SHR_4": """SHR_4(x): 8-bit logical right shift by 4.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_4(x) = 0 0 0 0 b7 b6 b5 b4.
Original b3..b0 are discarded.
0s are inserted at b7..b4.
No wrap occurs.""",

    "SHR_5": """SHR_5(x): 8-bit logical right shift by 5.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_5(x) = 0 0 0 0 0 b7 b6 b5.
Original b4..b0 are discarded.
0s are inserted at b7..b3.
No wrap occurs.""",

    "SHR_6": """SHR_6(x): 8-bit logical right shift by 6.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_6(x) = 0 0 0 0 0 0 b7 b6.
Original b5..b0 are discarded.
0s are inserted at b7..b2.
No wrap occurs.""",

    "SHR_7": """SHR_7(x): 8-bit logical right shift by 7.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_7(x) = 0 0 0 0 0 0 0 b7.
Original b6..b0 are discarded.
0s are inserted at b7..b1.
No wrap occurs.""",

    # -------------------
    # ROTL — Rotate Left
    # -------------------

    "ROTL_1": """ROTL_1(x): 8-bit rotate left by 1.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_1(x) = b6 b5 b4 b3 b2 b1 b0 b7.
Original b7 wraps into b0.
No bits are discarded.""",

    "ROTL_2": """ROTL_2(x): 8-bit rotate left by 2.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_2(x) = b5 b4 b3 b2 b1 b0 b7 b6.
Original b7..b6 wrap into b1..b0.
No bits are discarded.""",

    "ROTL_3": """ROTL_3(x): 8-bit rotate left by 3.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_3(x) = b4 b3 b2 b1 b0 b7 b6 b5.
Original b7..b5 wrap into b2..b0.
No bits are discarded.""",

    "ROTL_4": """ROTL_4(x): 8-bit rotate left by 4.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_4(x) = b3 b2 b1 b0 b7 b6 b5 b4.
Original b7..b4 wrap into b3..b0.
No bits are discarded.
Equivalent to ROTR_4 for 8-bit values.""",

    "ROTL_5": """ROTL_5(x): 8-bit rotate left by 5.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_5(x) = b2 b1 b0 b7 b6 b5 b4 b3.
Original b7..b3 wrap into b4..b0.
No bits are discarded.
Equivalent to ROTR_3 for 8-bit values.""",

    "ROTL_6": """ROTL_6(x): 8-bit rotate left by 6.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_6(x) = b1 b0 b7 b6 b5 b4 b3 b2.
Original b7..b2 wrap into b5..b0.
No bits are discarded.
Equivalent to ROTR_2 for 8-bit values.""",

    "ROTL_7": """ROTL_7(x): 8-bit rotate left by 7.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_7(x) = b0 b7 b6 b5 b4 b3 b2 b1.
Original b7..b1 wrap into b6..b0.
No bits are discarded.
Equivalent to ROTR_1 for 8-bit values.""",

    # --------------------
    # ROTR — Rotate Right
    # --------------------

    "ROTR_1": """ROTR_1(x): 8-bit rotate right by 1.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_1(x) = b0 b7 b6 b5 b4 b3 b2 b1.
Original b0 wraps into b7.
No bits are discarded.""",

    "ROTR_2": """ROTR_2(x): 8-bit rotate right by 2.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_2(x) = b1 b0 b7 b6 b5 b4 b3 b2.
Original b1..b0 wrap into b7..b6.
No bits are discarded.""",

    "ROTR_3": """ROTR_3(x): 8-bit rotate right by 3.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_3(x) = b2 b1 b0 b7 b6 b5 b4 b3.
Original b2..b0 wrap into b7..b5.
No bits are discarded.""",

    "ROTR_4": """ROTR_4(x): 8-bit rotate right by 4.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_4(x) = b3 b2 b1 b0 b7 b6 b5 b4.
Original b3..b0 wrap into b7..b4.
No bits are discarded.
Equivalent to ROTL_4 for 8-bit values.""",

    "ROTR_5": """ROTR_5(x): 8-bit rotate right by 5.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_5(x) = b4 b3 b2 b1 b0 b7 b6 b5.
Original b4..b0 wrap into b7..b3.
No bits are discarded.
Equivalent to ROTL_3 for 8-bit values.""",

    "ROTR_6": """ROTR_6(x): 8-bit rotate right by 6.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_6(x) = b5 b4 b3 b2 b1 b0 b7 b6.
Original b5..b0 wrap into b7..b2.
No bits are discarded.
Equivalent to ROTL_2 for 8-bit values.""",

    "ROTR_7": """ROTR_7(x): 8-bit rotate right by 7.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_7(x) = b6 b5 b4 b3 b2 b1 b0 b7.
Original b6..b0 wrap into b7..b1.
No bits are discarded.
Equivalent to ROTL_1 for 8-bit values.""",

    # --------------------
    # Unary bitwise operator
    # --------------------

    "NOT": """NOT(x): bitwise complement over exactly 8 bits.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
NOT(x) = !b7 !b6 !b5 !b4 !b3 !b2 !b1 !b0.

Identities:
x XOR NOT(x) = 11111111
NOT(00000000) = 11111111
NOT(11111111) = 00000000""",
    "REV": """REV(x): 8-bit bit reversal.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
REV(x) = b0 b1 b2 b3 b4 b5 b6 b7.
Original bit positions are mirrored across the byte.
No bits are discarded.
Not rotation: bits do not wrap around; their order is fully reversed.""",

    # ----------------------
    # Binary bitwise operators
    # ----------------------

    "AND": """AND(x,y): bitwise conjunction.
Each output bit is 1 iff both corresponding input bits are 1.

Truth table:
0 AND 0 = 0
0 AND 1 = 0
1 AND 0 = 0
1 AND 1 = 1

Identities:
x AND 11111111 = x
x AND 00000000 = 00000000
x AND x = x
x AND NOT(x) = 00000000""",

    "OR": """OR(x,y): bitwise disjunction.
Each output bit is 1 iff at least one corresponding input bit is 1.

Truth table:
0 OR 0 = 0
0 OR 1 = 1
1 OR 0 = 1
1 OR 1 = 1

Identities:
x OR 00000000 = x
x OR 11111111 = 11111111
x OR x = x
x OR NOT(x) = 11111111""",

    "XOR": """XOR(x,y): bitwise exclusive-or.
Each output bit is 1 iff the corresponding input bits differ.

Truth table:
0 XOR 0 = 0
0 XOR 1 = 1
1 XOR 0 = 1
1 XOR 1 = 0

Identities:
x XOR 00000000 = x
x XOR 11111111 = NOT(x)
x XOR x = 00000000
x XOR y XOR y = x

Diff rule:
If Diff_A_OUT = A XOR OUT = M, then A XOR M = OUT.""",

    # ----------------------
    # Ternary bitwise operators
    # ----------------------

    "MAJ": """MAJ(x,y,z): bitwise majority vote.
Each output bit is 1 iff at least two of the three corresponding input bits are 1.

Equivalent formula:
MAJ(x,y,z) = (x AND y) OR (x AND z) OR (y AND z)

Special cases:
MAJ(x,x,y) = x
MAJ(x,y,00000000) = x AND y
MAJ(x,y,11111111) = x OR y""",

    "CHOICE": """CHOICE(s,a,b): bitwise selection.
For each bit position:
- if the selector bit from s is 1, take the corresponding bit from a
- if the selector bit from s is 0, take the corresponding bit from b

Equivalent formula:
CHOICE(s,a,b) = (s AND a) OR (NOT(s) AND b)

Special cases:
CHOICE(11111111,a,b) = a
CHOICE(00000000,a,b) = b
CHOICE(s,11111111,00000000) = s
CHOICE(s,00000000,11111111) = NOT(s)"""
}

import re

def get_operator_definition(expr: str) -> str:
    m = re.match(r"^([A-Z0-9_]+)", expr.strip())
    if not m:
        return ""
    op_name = m.group(1)
    
    definition = OPERATOR_DEFINITIONS.get(op_name, "")
    if not definition:
        return ""
        
    return f"<definition>\n**{op_name}**: {definition}\n</definition>"

def build_prompt(truth_table: str, target_step_label: str, target_expr: str) -> str:
    definition = get_operator_definition(target_expr)
    return f"""### Current Truth Table

{truth_table}

The next correct operation is `{target_step_label}: {target_expr}`. 

{definition}

Write your Phase 1 observations of the current table differences, followed by your Phase 2 deeply insightful Teacher Deduction explaining why `{target_expr}` is the logical next move to reduce the remaining differences with `OUT`. Ensure you use the exact headers as instructed in the system prompt, replacing `[Next Step Label]` and `[Next Step Expression]` with `{target_step_label}` and `{target_expr}`.
"""

CONCLUSION_SYSTEM_PROMPT = """
You are an expert 8-bit bit-manipulation trace analyst and problem reasoner.

The truth table is now complete. The final step has been applied, and the final Diff_X_OUT column is visible.

Your task is to write a concise, table-grounded conclusion explaining why the discovered transformation works.

Do not generate next-step candidates.
Do not repeat the target calculation.
Do not produce a long procedural walkthrough.
Do not introduce new operations or alternative formulas.
Do not use generic phrases such as “the sequence successfully resolved all differences” unless you explain the exact trace relationship that caused this.

# Core 8-Bit Model

All values are exactly 8 bits.

An 8-bit value is written as:

b7 b6 b5 b4 b3 b2 b1 b0

Where:
- b7 is the leftmost bit.
- b0 is the rightmost bit.
- b7 is the most significant bit.
- b0 is the least significant bit.

Rules:
- Every input, output, step result, mask, and diff is exactly 8 bits.
- Leading zeros are meaningful and must be preserved.
- Logical shifts insert zeros and discard bits that move outside the 8-bit box.
- Rotations wrap edge bits around and do not discard bits.
- NOT flips only the 8 visible bits.
- AND, OR, XOR, MAJ, and CHOICE operate bit-by-bit on the 8 visible positions.
- Do not use unlimited-width integer reasoning.
- Do not assume arithmetic carry, overflow, signedness, or decimal interpretation unless explicitly defined.

# Diff Column Semantics

A Diff_X_OUT column means:

Diff_X_OUT = X XOR OUT

Therefore:
- Diff_X_OUT = 00000000 means X exactly equals OUT.
- Diff_X_OUT = 11111111 means X exactly equals NOT(OUT), an exact complement match.
- A 1 in Diff_X_OUT marks a bit where X differs from OUT.
- A 0 in Diff_X_OUT marks a bit where X matches OUT.
- If Diff_X_OUT = M, then M is the XOR correction mask needed after X.
- If Diff_X_OUT equals another visible column Y, then X XOR Y = OUT.
- If Diff_X_OUT equals NOT(Y), then X XOR NOT(Y) = OUT.

# What to Emphasize

Prioritize the strongest final trace facts:

1. The final Diff_X_OUT column is 00000000 for every example row.
2. The final step output therefore exactly matches OUT for every example row.
3. The key invariant that made the final step work.
4. The role of each intermediate step in the formula.
5. The exact 8-bit formula discovered by the trace.

For this style of task, the conclusion should explain the formula through the trace invariants, not through vague success language.

Good conclusion logic:
- Step A created an aligned version of IN.
- Diff_A_OUT showed the needed correction mask.
- Step B isolated the control bit that determined that mask.
- Step C created the exact mask visible in Diff_A_OUT.
- Step D XORed Step A with that mask.
- Since Step C = Diff_A_OUT and Diff_A_OUT = Step A XOR OUT, Step A XOR Step C = OUT.
- The final Diff_D_OUT = 00000000 confirms the equality across all examples.

# Required Output Format

Output exactly two sections:

**Final Trace Conclusion**
<conclusion>
[Explain the final invariant and why the final step matches OUT across all examples. Mention the final zero diff column.]
</conclusion>

**Derived Formula**
<formula>
[State the formula and briefly explain the role of each component. Do not calculate the target here.]
</formula>

# Style Requirements

Be concise but precise.
Use exact binary strings when they matter.
Use the same operation names shown in the trace.
Avoid long row-by-row verification.
Avoid target calculation.
Avoid unnecessary examples unless one example is needed to clarify the invariant.
Do not introduce new phase labels.
Do not add sections beyond the two required sections.
Do not expose hidden chain-of-thought.

# Ideal Style Example

**Final Trace Conclusion**
<conclusion>
The completed trace shows that the final output column matches OUT exactly: Diff_D_OUT is 00000000 for every example row. The key invariant is that Step C is exactly the correction mask needed after Step A. Earlier in the trace, Diff_A_OUT = Step A XOR OUT, and the completed table shows Step C = Diff_A_OUT across all rows. Therefore XOR(Step A, Step C) removes exactly the differences between Step A and OUT, producing the final output.
</conclusion>

**Derived Formula**
<formula>
The resulting transformation is:

OUT = XOR(SHL_1(IN), NOT(SHL_7(IN)))

Here, SHL_1(IN) creates the shifted alignment of the input bits. SHL_7(IN) isolates the original least significant bit into b7. NOT(SHL_7(IN)) turns that isolated bit into the full conditional correction mask: 01111111 when IN[0]=1 and 11111111 when IN[0]=0. XOR then applies that mask to the shifted input to produce OUT.
</formula>
"""

def build_final_summary_prompt(truth_table: str) -> str:
    return f"""The bit-manipulation trace is now complete. Here is the final truth table:

{truth_table}

Please provide a final analytical summary and verification that the solution has been correctly found."""
