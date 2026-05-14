### Phase

Candidate-evaluation phase.

### Goal

Evaluate every shown candidate independently against its grouped candidate-local evidence.

### Previous Observation JSON

{observations_json}

### Current Trace and Candidate Packet

{candidate_packet}

The packet already contains:
- the merged visible trace for the current step;
- prior intermediate columns with normalized names such as `Step_A`, `Step_B`, and `Step_C`;
- one candidate section per shown candidate;
- the exact candidate label;
- the exact candidate expression;
- grouped `observation_refs` attached deterministically from the validated observation JSON when available;
- candidate-local `pattern_definitions` with `CP*` IDs;
- candidate-local `relation_evidence` with `CR*` IDs;
- a per-candidate definition block when needed.

Active fused candidate examples use direct runtime forms such as `NOT_SHL_7(IN)`.

The candidate packet is solver-choice-blind and legality-blind.
It must not be treated as revealing any preferred winner, on-formula status, or eligibility state.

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

Each candidate must cite only IDs that appear in the observation JSON or that candidate's own packet block.
Each candidate must include at least one concrete `matched_examples` and/or `excluded_examples` entry.
Each `fit` and `limitations` field must stay grounded in exact operation-effect evidence plus exact row and bit support and limitations.

### Required Output

Respond with exactly one valid JSON object and nothing else.

The JSON object must have exactly this shape:

{
  "candidates": [
    {
      "label": "",
      "expression": "",
      "fit": "",
      "observation_refs": ["P1", "C1", "H1"],
      "candidate_refs": ["CP1", "CR1"],
      "matched_examples": [
        {
          "row": 0,
          "candidate_value": "",
          "target_value": "",
          "why_it_matches": ""
        }
      ],
      "excluded_examples": [
        {
          "row": 1,
          "candidate_value": "",
          "target_value": "",
          "why_it_fails": ""
        }
      ],
      "limitations": ""
    }
  ]
}

### Final Constraint

Return only the JSON object.
No markdown.
No explanation outside JSON.
