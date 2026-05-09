### Current Operator Definition
{definition_section}

### Current Step Packet

{truth_table}

### Preferred Candidate

preferred candidate label: `{target_step_label}`
preferred candidate expression: `{target_expr}`

### Task
Respond with exactly one valid JSON object that follows the system-prompt schema and no other text.

Required JSON shape for this step:
- `observations.current_trace_patterns`
- `observations.diff_patterns`
- `observations.cross_column_relationships`
- `observations.row_exceptions`
- `observations.next_operation_hypothesis`
- `candidates[]`
- `candidates[].label`
- `candidates[].support` with one of `strong`, `medium`, `weak`
- `candidates[].fit`
- `candidates[].contrast`
- `deduction`
- `chosen`

Constraints for this step:
- Use the current-state tables for `observations`, and keep that phase candidate-blind.
- In `observations`, do not mention candidates, do not evaluate the preferred candidate, and do not decide the next operation yet.
- The preferred candidate is the solver's top-ranked visible-evidence candidate to audit, not solver authority.
- In `candidates`, evaluate every shown candidate and include `{target_expr}` exactly as labeled in the packet.
- In `candidates`, ground `support`, `fit`, and `contrast` in visible row-level tables, diff columns, full-match summaries, maximal partial-support block summaries, exact/near row summaries, and row-level exceptions.
- `deduction` must justify the preferred candidate using the observation phase and concrete evidence, not solver authority.
- `chosen` must be the exact label of one presented candidate and must exactly match one `candidates[].label` value.
- Use only visible 8-bit binary evidence from the packet. Do not use decimal reasoning.
- Use full-match summaries, maximal partial-support block summaries, and exact/near row summaries as clues, not as mechanical scores.
- Do not wrap the JSON in markdown fences.
