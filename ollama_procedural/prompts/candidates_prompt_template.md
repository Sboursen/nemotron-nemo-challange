### Phase

Candidate-evaluation phase.

### Goal

Evaluate every presented candidate next operation independently.

Use:
- the candidate-blind observations from the previous turn;
- the current trace packet;
- candidate result columns;
- candidate diff columns;
- explicit candidate pattern summaries;
- full-match summaries;
- exact/near row summaries;
- row-level evidence.

You are not allowed to invent new candidates.
You are not allowed to solve the whole formula.
You are not choosing the final candidate in this phase.
You are not comparing candidates against each other in this phase.

You are evaluating each shown candidate as an independent possible next trace step.

### Previous Observation JSON

{observations_json}

### Current Operator Definition

{definition_section}

### Current Trace and Candidate Packet

{candidate_packet}

The candidate packet may include:
- IN;
- OUT;
- previous intermediate step columns;
- current-state diff columns;
- candidate labels;
- candidate expressions;
- candidate computed 8-bit values;
- Diff_OUT for candidates;
- Diff_StepX for candidates;
- full-match summaries;
- exact/near row summaries;
- explicit pattern summaries for candidates.

### Candidate Evaluation Rule

Create one candidate object for every presented candidate.

Use the exact candidate label shown in the packet.

Do not rewrite labels.
Do not normalize labels.
Do not invent labels.
Do not omit candidates.

Each candidate must be evaluated independently.

Do not compare candidates to each other.
Do not say one candidate is better or worse than another.
Do not rank candidates.
Do not choose a final candidate.
Do not mention the preferred candidate unless it appears only as a normal candidate label in the packet.

The only task in this phase is to explain each candidate's own visible evidence.

### Pattern Summary Interpretation

Candidate pattern summaries may describe:
- Candidate b-region equals OUT b-region;
- Candidate preserves StepA b-region;
- Candidate changes StepA b-region and those changed bits match OUT;
- Candidate equals shifted bits from IN;
- Candidate equals inverted shifted bits from StepA;
- Candidate exposes rotation wrap bits;
- Candidate creates a constant region;
- Candidate acts like a mask;
- Candidate duplicates an existing step.

When you use a pattern summary, explain the exact operation effect.

Do not say:
"Candidate matches b4..b1."

Say:
"In row N, Candidate = xxxxxxxx and OUT = yyyyyyyy. Candidate b4..b1 = abcd and OUT b4..b1 = abcd, so the candidate exactly supplies that region in that row."

Do not say:
"Candidate is shift-like."

Say:
"Candidate maps IN b5..b1 to Candidate b7..b3. In row N, IN = xxxxxxxx, so IN b5..b1 = abcde, and Candidate = yyyyyyyy has Candidate b7..b3 = abcde. This is a left-by-2 slice movement."

### Grounding Rule

Each candidate evaluation must be grounded in the previous observations.

For each candidate, ask:
- Does this candidate respond to the unstable bits described in observations?
- Does it preserve or create stable bit positions?
- Does it expose a shifted, rotated, reversed, inverted, masked, or gated relationship suggested by observations?
- Does it duplicate an existing column?
- Does it damage regions that were already close to OUT?
- Does it improve one bit region while worsening another?
- Are its explicit pattern summaries structurally meaningful?
- Are exact/near row summaries supported by transformation-level evidence?
- Which rows clearly support the candidate?
- Which rows clearly weaken the candidate?

Do not ask:
- Is this candidate better than the other candidates?
- Which candidate should be chosen?
- How does this candidate rank?

Those questions belong only to the deduction phase.

### Exact Candidate Evidence Requirement

For each candidate, the `fit` field must include exact transformation evidence.

Do not only say which bit positions match.

For each candidate, include:
- one exact operation-effect example;
- one exact OUT or Step comparison example;
- one exception or limitation example unless the candidate is exact across all visible rows.

Use this structure:

"Operation effect: [candidate label] transforms [source] by [exact operation]. In row N, [source] = xxxxxxxx, so the candidate becomes yyyyyyyy. Compared with OUT = zzzzzzzz, the matching slice is [bits], because candidate [slice] = ... and OUT [slice] = .... The mismatch slice is [bits], because candidate [slice] = ... but OUT [slice] = ...."

Good:
"Operation effect: SHL_2(IN) moves IN b5..b0 into candidate b7..b2 and inserts 0 into b1..b0. In row 3, IN = 00010101, so SHL_2(IN) = 01010100. OUT = 01010101. This means b7..b1 match exactly as 0101010, while b0 differs because SHL_2 inserts 0 but OUT b0 is 1."

Good:
"Operation effect: NOT(SHL_7(IN)) first moves IN b0 into b7 and fills b6..b0 with zeros, then flips all bits. In row 4, IN = 11111111, so SHL_7(IN) = 10000000 and NOT(SHL_7(IN)) = 01111111. OUT = 10000001, so this candidate is nearly the complement of the high/low edge structure rather than a direct match."

Bad:
"SHL_2 has strong support because it matches many bits."

Bad:
"NOT_SHL_7 is useful for b7."

### Support Labels

For each candidate, assign support as one of:

"strong"
- Use when the candidate clearly responds to the observed current-trace needs and has concrete visible table evidence.
- It should preserve or expose structurally meaningful bit regions.
- It should have explainable exceptions or few important exceptions.

"medium"
- Use when the candidate has useful partial evidence but also visible weaknesses.
- It may help one region while damaging another.
- It may expose a plausible structure but leave major exceptions.

"weak"
- Use when evidence is scattered, redundant, mostly unsupported, or unrelated to the observation-phase hypothesis.
- It may duplicate an existing column.
- It may match only isolated rows or bits without coherent structure.
- It may damage stable regions without exposing useful new information.

Support is not a candidate ranking.
Support is an independent evidence-strength label for that candidate alone.

Do not mechanically count:
- matching bits;
- patterns;
- exact rows;
- near rows.

Use summaries as clues, then verify with row-level evidence.

### Fit Field

The `fit` field explains what visible evidence supports or weakens the candidate.

Use:
- previous observation JSON;
- current trace columns;
- previous step comparisons;
- candidate values;
- candidate operation effect;
- Diff_StepX columns;
- Diff_OUT columns;
- explicit pattern summaries;
- full-match summaries;
- exact/near row summaries;
- concrete rows;
- concrete bit positions.

Do not rely only on Diff_OUT.

The fit field should answer:
- What exact operation or transformation does the candidate perform?
- Which observed trace gap does it address, if any?
- Which exact bit slices or rows support it?
- Which exact bit slices or rows weaken it?
- Does it preserve useful regions?
- Does it change unresolved regions?
- Does it duplicate an existing column?
- Does it expose useful intermediate structure?

Do not include candidate-to-candidate contrast here.

Bad:
"This candidate is better than Candidate Y."

Good:
"This candidate preserves StepA b7..b4 in row 5: StepA = 01001100 and Candidate = 01000011 both have b7..b4 = 0100. It changes b3..b0, which were identified as unstable in the observation phase."

### Required Output

Respond with exactly one valid JSON object and nothing else.

The JSON object must have exactly this shape:

{
  "candidates": [
    {
      "label": "",
      "support": "strong",
      "fit": ""
    }
  ]
}

The support value must be exactly one of:
- "strong"
- "medium"
- "weak"

### Final Constraint

Return only the JSON object.
No markdown.
No explanation outside JSON.