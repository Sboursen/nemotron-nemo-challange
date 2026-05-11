### Phase

Observation phase.

### Goal

Analyze the current visible trace state before seeing candidate next operations.

You must extract bit-level patterns from the current trace only.

You are not choosing a next operation yet.
You are not evaluating candidates yet.
You are not trying to solve the whole formula.
You are not allowed to mention any candidate operation.

### Operator Definition Note

{definition_section}

### Current Trace Packet

{truth_table}

The current trace packet may include:
- IN;
- OUT;
- previous intermediate step columns;
- current-state diff columns such as Diff_StepA_OUT;
- full-match summaries;
- exact/near row summaries;
- explicit pattern summaries between non-diff columns.

### Candidate-Blind Rule

This phase is strictly candidate-blind.

Analyze only:
- IN;
- OUT;
- previous intermediate step columns;
- current-state Diff_StepX_OUT columns;
- current trace full-match summaries;
- current trace exact/near row summaries;
- current trace explicit pattern summaries.

Do not mention candidates.
Do not evaluate candidates.
Do not mention the preferred candidate.
Do not infer the preferred candidate.
Do not decide the next operation.

Your job is to describe what the current trace reveals and what kind of information the next operation should expose.

### Pattern Summary Interpretation

The procedural solver may provide explicit pattern summaries such as:
- IN b5..b1 equals OUT b7..b3 in rows 3, 5, and 8;
- NOT(IN b5..b1) equals OUT b7..b3 in rows 2 and 6;
- StepA preserves OUT b7..b5 but misses OUT b2..b0;
- StepB b4..b1 equals StepA b6..b3;
- reverse(IN b4..b0) equals OUT b7..b3;
- OUT b1..b0 is constantly 00;
- StepA b7..b4 is constantly 1111.

When you use a pattern summary, restate the exact transformation.

Do not merely say:
"there is a shift pattern."

Say:
"The pattern says IN b5..b1 maps to OUT b7..b3. This is a left-by-2 slice movement because IN b5 lands at OUT b7, IN b4 lands at OUT b6, IN b3 lands at OUT b5, IN b2 lands at OUT b4, and IN b1 lands at OUT b3."

### What To Analyze

Analyze the table column by column and row by row.

Compare:
- IN against OUT;
- each previous step against OUT;
- previous steps against each other;
- each Diff_StepX_OUT column across rows;
- same-position bit relationships;
- shifted bit relationships;
- rotated bit relationships;
- reversed bit relationships;
- inverted relationships;
- constant regions;
- mask-like regions;
- preserved regions;
- changed regions;
- rows that support a visible pattern;
- rows that break a visible pattern.

Look especially for:
- exact source-slice to target-slice mappings;
- inverted source-slice to target-slice mappings;
- reversed source-slice to target-slice mappings;
- shifted mappings that suggest SHL_k, SHR_k, ROTL_k, or ROTR_k;
- wrap-bit evidence that separates rotation from logical shift;
- zero-fill or one-fill evidence that separates logical shift from inverted logical shift;
- bit positions that consistently match OUT;
- bit positions that partially match OUT;
- bit positions that consistently differ from OUT;
- Diff bits that are consistently 0;
- Diff bits that are consistently 1;
- Diff bits that vary heavily across rows;
- adjacent bit regions that behave similarly;
- whether a previous step already explains part of OUT;
- whether remaining errors suggest the next operation should expose shifted bits, rotated bits, reversed bits, inverted bits, masks, constants, or combinations.

### Exact Observation Evidence Requirement

Every observation field must include exact row-level evidence.

When you describe a pattern, include:
- the row or example number;
- the relevant source column value;
- the relevant target column value;
- the exact bit slice or bit mapping;
- whether the example supports or breaks the pattern.

Use this structure where possible:

"Pattern: [exact relationship]. Evidence: In row N, [source column] = xxxxxxxx and [target column] = yyyyyyyy. The relationship maps [source bits] to [target bits]: [source slice] -> [target slice]. This supports/breaks the pattern because [...]."

Good:
"Pattern: OUT b6..b4 may be related to IN b5..b3. Evidence: in row 1, IN = 01010001, so IN b5..b3 = 101, while OUT = 11011101 has OUT b6..b4 = 101. This supports the shifted-slice relationship for that region. However, row 2 breaks it: IN = 00001001 gives IN b5..b3 = 001, while OUT = 01101101 gives OUT b6..b4 = 110."

Good:
"Pattern: StepA already explains the high bits but not the low bits. Evidence: in row 4, StepA = 10000000 and OUT = 10000001, so b7..b1 match exactly as 1000000, while b0 differs because StepA b0 = 0 and OUT b0 = 1."

Bad:
"StepA mostly matches OUT."

Bad:
"The lower bits are unstable."

### Required Output

Respond with exactly one valid JSON object and nothing else.

The JSON object must have exactly this shape:

{
  "observations": {
    "pattern_definitions": [
      {
        "pattern": "",
        "definition": ""
      }
    ],
    "current_trace_patterns": "",
    "diff_patterns": "",
    "cross_column_relationships": "",
    "row_exceptions": "",
    "next_operation_hypothesis": ""
  }
}

### Field Instructions

#### observations.pattern_definitions

Return a list of the strongest named patterns you are using in the rest of the observation response.

Each item must contain:
- `pattern`: a short exact label for the pattern;
- `definition`: the exact transformation or relationship the label means.

Do not invent vague names.
Do not use labels without definitions.
Do not omit the exact mapping.

Good:
`{"pattern":"left-by-2 slice","definition":"IN b5..b1 maps to OUT b7..b3"}`

Good:
`{"pattern":"constant low bits","definition":"OUT b1..b0 is constantly 00 across all visible rows"}`

Bad:
`{"pattern":"shift pattern","definition":"there is some shift-like behavior"}`

#### observations.current_trace_patterns

Describe the strongest visible patterns in the current trace columns.

Include exact row-level evidence.

Focus on:
- which bits or regions appear stable;
- which bits or regions are already close to OUT;
- which previous step columns appear useful;
- whether parts of OUT are already explained;
- whether the current trace has concentrated errors or scattered errors;
- which explicit pattern summaries are most meaningful.

#### observations.diff_patterns

Analyze the current-state diff columns.

Remember:
- 0 means match;
- 1 means mismatch.

Include exact row-level evidence.

Look for:
- bit positions where Diff_StepX_OUT is consistently 0;
- bit positions where Diff_StepX_OUT is consistently 1;
- bit positions where the diff varies heavily;
- adjacent regions of stable matches or stable mismatches;
- whether errors are concentrated or scattered.

#### observations.cross_column_relationships

Compare non-diff columns to each other.

Include exact transformation-level evidence.

Look for:
- same-position matches;
- shifted relationships;
- rotated relationships;
- reversed relationships;
- inverted relationships;
- constant regions;
- masked or gated regions;
- repeated structures between IN, OUT, and previous steps.

You must state the mapping, not just the bit positions.

Good:
"IN b5..b1 maps to OUT b7..b3 in row 3: IN = 00110110 gives IN b5..b1 = 11011, and OUT = 11011100 gives OUT b7..b3 = 11011. This is a left-by-2 slice relationship."

#### observations.row_exceptions

Mention important rows that break otherwise plausible patterns.

Do not hide exceptions.
Do not call a pattern exact if it only holds partially.

Include exact break evidence.

Good:
"The left-by-2 slice relationship breaks in row 2: IN b5..b1 = 00100 but OUT b7..b3 = 11011, so the shifted slice does not explain that row."

If no clear row exception dominates, say:
"No single row exception dominates the visible pattern; the instability is distributed across several rows and bit positions."

#### observations.next_operation_hypothesis

Describe what kind of next operation would be useful based only on the current trace.

Do not name a specific candidate unless the current trace itself directly forces it.

Focus on characteristics:
- expose shifted information;
- expose rotated information;
- expose reversed information;
- expose inverted information;
- preserve already-stable regions;
- change unresolved regions;
- combine existing columns;
- introduce mask-like constants.

Include exact evidence from the observations.

### Final Constraint

Return only the JSON object.
No markdown.
No explanation outside JSON.
