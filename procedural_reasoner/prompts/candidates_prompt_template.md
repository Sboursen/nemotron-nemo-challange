### Phase

Candidate-evaluation phase.

### Goal

Evaluate every shown candidate independently against the merged visible-trace evidence.

### Previous Observation JSON

{observations_json}

### Operator Definition Note

{definition_section}

### Active Target Metadata

Target step label: `{target_step_label}`
Target step expression: `{target_expr}`

### Current Trace and Candidate Packet

{candidate_packet}

The packet already contains:
- the merged visible trace for the current step;
- prior intermediate columns with normalized names such as `Step_A`, `Step_B`, and `Step_C`;
- one candidate section per shown candidate;
- the exact candidate label;
- the exact candidate expression;
- candidate values and diff evidence in the merged table;
- explicit candidate pattern summaries;
- a per-candidate definition block when needed.

Active fused candidate examples use direct runtime forms such as `NOT_SHL_7(IN)`.

### Candidate Evaluation Rule

Return one candidate object for every shown candidate.
Use the exact shown `(label, expression)` pairs.
Do not rewrite labels.
Do not rewrite expressions.
Do not omit candidates.

Each candidate must be evaluated independently.
Do not compare candidates to each other.
Do not rank candidates.
Do not choose a final candidate.
Preferred-candidate reasoning belongs only to deduction.

Each `fit` field must be grounded in exact operation-effect evidence plus exact row and bit support and limitations.

### Required Output

Respond with exactly one valid JSON object and nothing else.

The JSON object must have exactly this shape:

{
  "candidates": [
    {
      "label": "",
      "expression": "",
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
