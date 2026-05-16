## Phase

Deduction phase.

## Goal

Audit the shown eligible set against the prior grounded observations and candidate evaluations.

## Deduction Phase Input

**Structured deduction input**
{deduction_input_json}

**Rendered deduction packet**
{deduction_packet}

Use the structured deduction input plus the rendered packet.
Treat the DTO as the source of truth and use the packet only as a human-readable rendering of that DTO.

## Field Meanings

- `is_final_step`: whether this step should omit an explicit contrast candidate.
- `candidate_output`: grounded candidate-phase evaluations.
- `candidates`: role-labeled candidates for this phase.
- `eligible_candidate_ids`: the exact eligible ids to audit jointly.
- `non_eligible_contrast_candidate_id`: the visible non-eligible comparator on non-final steps.

## Allowed Use

- Role labels are the only source of truth for eligibility in this phase.
- Eligible candidates are audited jointly.
- The contrast candidate is included only as a visible non-eligible comparator on non-final steps.
- Final steps should have no explicit contrast candidate.
- This is the only phase where candidate-to-candidate comparison is allowed.

## Must Not Do

Deduction is no longer a winner-selection phase.
Do not choose among the shown candidates.
Do not change the shown eligible set.
Do not change eligible order.

## Build The Output

- `summary`: explain why the shown eligible set is grounded together.
- `matched_examples`: rows that support the eligible set.
- `excluded_examples`: rows that reject the contrast candidate or show grounded limits.
- `exception_analysis`: explain exact grounded limits without changing the eligible set.
- `implication_for_search`: explain why the shown eligible set should be materialized next.
- `materialized_candidate_ids`: return the same eligible ids in the same order.
- `materialized_candidate_ids` must exactly equal the shown `eligible_candidate_ids` in the exact shown order.
- Deduction validates the shown eligible set and returns that same materialization set.

## Required Output

Respond with exactly one valid JSON object and nothing else.

The JSON object must have exactly this shape:

{
  "summary": "",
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
  "implication_for_search": "",
  "materialized_candidate_ids": ["Step_1_Cand_1", "Step_1_Cand_2"]
}

## Canonical Naming Examples

Use `Step_1`, `Step_1_Cand_1`, `Col_1`, `Row_0`, and `Row_target` as canonical naming examples.

## Final Constraint

Return only the JSON object.
No markdown.
No explanation outside JSON.
