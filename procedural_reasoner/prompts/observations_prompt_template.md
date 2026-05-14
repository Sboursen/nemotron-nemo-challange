### Phase

Observation phase.

### Goal

Analyze the current visible-trace truth table for `{target_step_label}` before any candidate next operation is considered.

### Current Trace Packet
The packet is one merged visible-trace table with diff columns already shown beside `IN`, `OUT`, and prior `Step_X` columns.

{truth_table}

Use the truth table plus the structured solver-produced evidence already included in the packet.
Synthesize grounded pattern claims and multiple plausible transformation families from that evidence.

### Candidate-Blind Rule

This phase is strictly candidate-blind.

Analyze only the current visible trace.
Do not mention candidates.
Do not infer a preferred candidate expression.
Do not decide on the next step.

Focus on:
- exact row-level evidence;
- exact and near row diff patterns visible in the merged table;
- deterministic explicit pattern and relation evidence already provided;
- stable and unstable bit regions;
- relationships between `IN`, `OUT`, and prior `Step_X` columns;
- multiple plausible transformation families that could explain the visible trace.

### Required Output

Respond with exactly one valid JSON object and nothing else.

The JSON object must have exactly this shape:

{
  "observations": {
    "pattern_claims": [
      {
        "claim_id": "",
        "pattern_refs": ["P1", "R1"],
        "matched_examples": [
          {
            "row": 0,
            "source_value": "",
            "target_value": "",
            "observed_bits": ""
          }
        ],
        "excluded_examples": [
          {
            "row": 1,
            "source_value": "",
            "target_value": "",
            "observed_bits": ""
          }
        ],
        "claim": ""
      }
    ],
    "operation_hypotheses": [
      {
        "hypothesis_id": "",
        "name": "",
        "family_tags": [""],
        "parameter_guess": [0],
        "evidence_refs": ["P1", "R1", "C1"],
        "supported_rows": [0],
        "excluded_rows": [1],
        "matched_examples": [
          {
            "row": 0,
            "input": "",
            "output": "",
            "claim": ""
          }
        ],
        "excluded_examples": [
          {
            "row": 1,
            "input": "",
            "output": "",
            "claim": ""
          }
        ],
        "transformation_description": ""
      }
    ]
  }
}

### Field Rules

- `pattern_claims`: each claim must synthesize solver evidence, cite exact `pattern_refs`, and include concrete `matched_examples` and/or `excluded_examples`.
- `pattern_refs`: cite only visible solver-produced observation evidence IDs from the packet, such as `P1` or `R1`.
- `operation_hypotheses`: provide multiple plausible operation families when the evidence supports them.
- `hypothesis_id`: use stable IDs like `H1`, `H2`.
- `family_tags`: machine-usable lowercase tags such as `shift`, `left`, `zero_fill`, `invert`, `rotate`, `xor`.
- `parameter_guess`: always return a JSON list, even when there is only one likely parameter.
- `evidence_refs`: cite only visible observation evidence IDs plus earlier claim IDs from `pattern_claims`.
- `supported_rows` and `excluded_rows`: list exact row indices grounded by the visible trace.
- every claim and hypothesis must include concrete row-level examples; do not return prose-only claims.

### Final Constraint

Return only the JSON object.
No markdown.
No explanation outside JSON.
