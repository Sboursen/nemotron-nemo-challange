## Phase

Candidate-evaluation phase.

## Goal

Evaluate every shown candidate independently against its grouped candidate-local evidence.

## Candidate Phase Input

**Structured candidate input**
{candidate_input_json}

**Rendered candidate packet**
{candidate_packet}

Use the structured candidate input plus the rendered packet.
Treat the DTO as the source of truth and use the packet only as a human-readable rendering of that DTO.

## Field Meanings

- `observation_output`: reusable grounded observations from the prior phase; it does not authorize candidate comparison.
- `candidates`: the solver-provided candidate list to evaluate one by one.
- `candidate_id`: stable candidate identity, for example `Step_1_Cand_1`.
- `label`: exact shown candidate label.
- `expression`: exact shown candidate expression, such as `NOT_SHL_7(IN)`.
- `source_column_ids`: exact visible inputs used by that candidate, such as `IN` or `Col_1`.
- `rows`: the only row-level facts for that candidate's behavior.
- `observation_refs`: links back to specific grounded observations.
- `pattern_definitions`: candidate-local solver-defined pattern concepts.
- `relation_evidence`: candidate-local solver-produced evidence.

## Allowed Use

- `observation_output`: reusable grounded observations may be cited, but they do not authorize candidate comparison.
- Each candidate entry is evaluated independently.
- Candidate `rows` are the only row-level facts for that candidate's behavior.
- `observation_refs` link the candidate back to specific prior grounded observations.
- The packet is solver-choice-blind and legality-blind.

## Must Not Do

Preserve the shown candidate order exactly.
Preserve the exact shown `(candidate_id, label, expression)` triples.
Do not rewrite labels.
Do not rewrite expressions.
Do not omit candidates.
Do not compare candidates.
Do not rank candidates.
Do not select a winner.

## Build The Output

- `summary`: concise grounded candidate behavior.
- `matched_examples`: rows where the candidate behavior matches the visible target behavior.
- `excluded_examples`: rows where the candidate behavior fails against the visible target behavior.
- `exception_analysis`: explain exact grounded limits or mismatches.
- `implication_for_search`: say how this candidate should affect later search without comparing it to other candidates.
- Each candidate must keep the exact shown `candidate_id`, `label`, and `expression`.
- Each candidate must cite only ids visible in `observation_output` or that candidate's own packet block.
- Each candidate must include at least one concrete `matched_examples` and/or `excluded_examples` entry.

## Required Output

Respond with exactly one valid JSON object and nothing else.

The JSON object must have exactly this shape:

{
  "candidates": [
    {
      "candidate_id": "Step_1_Cand_1",
      "label": "",
      "expression": "",
      "summary": "",
      "observation_refs": ["P1", "C1", "H1"],
      "candidate_refs": ["CP1", "CR1"],
      "matched_examples": [
        {
          "row_id": "Row_0",
          "candidate_value": "",
          "target_value": "",
          "why_it_matches": ""
        }
      ],
      "excluded_examples": [
        {
          "row_id": "Row_target",
          "candidate_value": "",
          "target_value": "",
          "why_it_fails": ""
        }
      ],
      "exception_analysis": "",
      "implication_for_search": ""
    }
  ]
}

## Canonical Naming Examples

Use `Step_1_Cand_1`, `Col_1`, `Row_0`, and `Row_target` as canonical naming examples.

## Final Constraint

Return only the JSON object.
No markdown.
No explanation outside JSON.
