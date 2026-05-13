### Phase

Observation phase.

### Goal

Analyze the merged visible-trace table before any candidate next operation is considered.

### Operator Definition Note

{definition_section}

### Active Target Metadata

Target step label: `{target_step_label}`
Target step expression: `{target_expr}`

### Current Trace Packet

{truth_table}

The packet is one merged visible-trace table with diff columns already shown beside `IN`, `OUT`, and prior `Step_X` columns.
Use that table plus the explicit pattern summaries already included in the packet.

### Candidate-Blind Rule

This phase is strictly candidate-blind.

Analyze only the current visible trace.
Do not mention candidates.
Do not infer a preferred candidate.
Do not decide on what.

Focus on:
- exact row-level evidence;
- exact and near row diff patterns visible in the merged table;
- deterministic explicit pattern evidence;
- stable and unstable bit regions;
- relationships between `IN`, `OUT`, and prior `Step_X` columns;
- what kind of next operation would be useful.

Use the active hypothesis field name shown in the schema.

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
    "current_operation_hypothesis": ""
  }
}

### Field Rules

- `pattern_definitions`: name only patterns you actually use and define each one exactly. Use numbered pattern naming: `pattern_1`
- `current_trace_patterns`: summarize the strongest visible trace structure with exact row and bit evidence.
- `diff_patterns`: explain stable matches, stable mismatches, and concentrated error regions from the visible diff columns.
- `cross_column_relationships`: describe exact slice mappings or preserved regions across `IN`, `OUT`, and prior `Step_X` columns.
- `row_exceptions`: state the rows that break otherwise plausible patterns.
- `current_operation_hypothesis`: describe what kind of next operation would be useful without naming a specific candidate unless the trace itself forces it.

### Final Constraint

Return only the JSON object.
No markdown.
No explanation outside JSON.
