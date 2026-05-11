### Phase

Deduction and chosen phase.

### Goal

Use the previous observation phase and candidate-evaluation phase to justify the final next trace step.

The procedural solver has marked one candidate as preferred.

Your job is to audit that preferred candidate using visible evidence.

This is the only phase where candidate-to-candidate comparison is allowed.

You must explain why the preferred candidate is the most reasonable next operation among the presented candidates, if the evidence supports that.

If the evidence is mixed, partial, weak, or exploratory, say so clearly.

You must not justify the choice by saying the solver preferred it.
You must justify it from table evidence, candidate behavior, explicit pattern summaries, and previous phase outputs.

### Previous Observation JSON

{observations_json}

### Previous Candidate-Evaluation JSON

{candidates_json}

### Current Operator Definition

{definition_section}

### Current Trace and Candidate Packet

{candidate_packet}

### Preferred Candidate

preferred candidate label: `{target_step_label}`
preferred candidate expression: `{target_expr}`

### Deduction Rule

The preferred candidate should be treated as the procedural solver's top-ranked visible-evidence hypothesis.

It is not ground truth.
It is not proof by itself.
It is the candidate you must audit.

Your deduction must answer:

1. What did the observation phase say was needed next?
2. What exact transformation does the preferred candidate perform?
3. How does that transformation respond to the observed trace gap?
4. Which visible bit positions, regions, rows, diff patterns, or explicit pattern summaries support it?
5. Which rows or bits remain problematic?
6. How does the preferred candidate compare against the other candidates?
7. Why are the alternatives less suitable as the next trace step, if they are?
8. If the support is weak or mixed, what exactly makes it weak or mixed?
9. If the preferred candidate is exploratory, why does adding it to the trace still make sense?

### Candidate Contrast Rule

Candidate-to-candidate contrast belongs only in this phase.
Candidate-to-candidate comparison belongs only in this phase.

When comparing candidates, do not use vague claims such as:
- "Candidate X is better."
- "Candidate Y is worse."
- "Candidate X has more matches."
- "Candidate Y is noisy."

Instead, compare exact visible behavior.

For each important contrast, explain:
- what the preferred candidate preserves;
- what it changes;
- what it exposes;
- what it masks;
- what it aligns;
- what it damages;
- whether it duplicates an existing column;
- whether it responds to the observation-phase hypothesis better than alternatives;
- whether alternatives damage stable regions or fail to expose needed regions.

Use exact row-level evidence.

Good contrast:
"Compared with Candidate Y, the preferred candidate changes the unresolved b3..b0 region while preserving StepA b7..b4. In row 5, StepA = 01001100 and preferred candidate = 01000011 both have b7..b4 = 0100, so the high region is preserved. Candidate Y = 11100011 changes b7..b4 to 1110, damaging a region the observations described as already stable."

Good contrast:
"The preferred candidate exposes the left-by-2 slice relationship identified in observations. In row 3, IN b5..b1 = 11011 and preferred candidate b7..b3 = 11011. Candidate Z does not expose this mapping in the same row: Candidate Z b7..b3 = 00110 while the observed target slice is 11011."

Bad contrast:
"The preferred candidate is more direct."

Bad contrast:
"The other candidates are redundant."

If a candidate duplicates an existing column, show exact evidence:
"Candidate Y duplicates StepA in row 2 because Candidate Y = 10100000 and StepA = 10100000, so it does not add a new trace signal for that row."

If a candidate damages a stable region, show exact evidence:
"Candidate Z damages b7..b5 in row 4: observations showed StepA b7..b5 = OUT b7..b5 = 100, but Candidate Z b7..b5 = 011."

### Exact Deduction Evidence Requirement

The deduction must justify the preferred candidate by showing the actual transformation it performs.

Your deduction must include:

1. The observation-phase need:
   - Which region or relationship was unresolved?
   - Give exact row-level evidence.

2. The preferred candidate's operation effect:
   - What bits move, flip, wrap, combine, or get masked?
   - Give exact row-level evidence.

3. Why that effect answers the observation:
   - Show exact matching slices or exact diff slices.
   - Explain what changed compared with the previous trace.

4. Why alternatives are weaker or less suitable:
   - Give exact contrast against at least one alternative candidate.
   - Prefer exact contrast against all major alternatives when the packet is small enough.

Do not say:
"The preferred candidate is better because it matches b5 and b4."

Say:
"The preferred candidate is better because it moves IN b5..b3 into the unresolved OUT b6..b4 region. For row 1, IN b5..b3 = 101 and OUT b6..b4 = 101, so the candidate creates an exact match in that region. Candidate Y does not expose this mapping: in the same row, Candidate Y b6..b4 = 011 while OUT b6..b4 = 101."

### Evidence You Should Use

Use:
- observation-phase current trace patterns;
- observation-phase diff patterns;
- observation-phase cross-column relationships;
- observation-phase row exceptions;
- observation-phase next-operation hypothesis;
- independent candidate support labels;
- independent candidate fit explanations;
- current trace columns;
- candidate values;
- Diff_OUT;
- Diff_StepX;
- explicit pattern summaries;
- full-match summaries;
- exact/near row summaries;
- concrete row examples;
- concrete bit-position examples.

Do not rely only on:
- the preferred label;
- candidate ranking;
- Diff_OUT alone;
- total number of matching bits;
- total number of near rows;
- generic support labels;
- general statements like "it is closer."

The previous candidate-evaluation JSON gives independent evidence for each candidate.
It does not decide the final comparison by itself.
You must perform the cross-candidate comparison here.

### Strong Preferred Candidate Case

If the preferred candidate is strongly supported, explain:
- the strongest visible evidence;
- the exact transformation that produced that evidence;
- how it connects to the observation-phase hypothesis;
- which stable or unstable regions it handles;
- why alternatives are less suitable;
- any remaining limitations.

Good style:
"The observations found that b5..b3 were the main unresolved region while b7..b6 were already relatively stable. The preferred candidate is well-supported because it changes b5..b3 in a structured way and creates coherent exact matches there across several rows. In row 3, source b4..b2 = 101 maps to preferred candidate b5..b3 = 101, matching OUT b5..b3 = 101. Candidate Y does not expose this mapping in row 3, where Candidate Y b5..b3 = 010. Rows 2 and 6 still break b1, so this is not a complete solution, but it is the best visible next trace step."

### Mixed Preferred Candidate Case

If the preferred candidate has mixed support, explain:
- what exact transformation evidence supports it;
- what exact evidence weakens it;
- why it may still be reasonable compared with alternatives;
- what remains unresolved.

Good style:
"The preferred candidate is only partially supported. It improves the unstable lower bits in several rows and exposes a shifted relationship suggested by the observations, but it does not produce an exact row match and still breaks b6 in rows 3 and 5. It is still more reasonable than Candidate Y because Candidate Y duplicates StepA in rows 2 and 4, while the preferred candidate at least adds new information in b3..b0."

### Weak Preferred Candidate Case

If the preferred candidate is weakly supported, do not overstate it.

Say clearly:
- the evidence is weak;
- the candidate may be exploratory;
- it is being added because it exposes a potentially useful trace column or because alternatives are weaker;
- the visible table does not prove it as a globally correct step.

Good style:
"The evidence for the preferred candidate is weak. It has a few isolated slice matches, but they do not form a stable region and do not clearly answer the observation-phase hypothesis. It may still be selected because the alternatives are even less useful: Candidate Y mostly duplicates StepA, and Candidate Z damages the high bits that observations marked as stable. The visible table supports this only as an exploratory trace step, not as a proven formula component."

### Chosen Rule

The chosen field must contain the exact label of the preferred candidate.

The chosen value must exactly match one label from the previous candidate-evaluation JSON.

Do not use the expression if the label is different.
Do not rewrite the label.
Do not normalize the label.

### Required Output

Respond with exactly one valid JSON object and nothing else.

The JSON object must have exactly this shape:

{
  "deduction": "",
  "chosen": ""
}

### Final Constraint

Return only the JSON object.
No markdown.
No explanation outside JSON.
