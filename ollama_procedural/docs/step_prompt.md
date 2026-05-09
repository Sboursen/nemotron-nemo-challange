### Current Operation definition
{definition_section}

### Current Truth Table

{truth_table}

### Next Step Hint

hint label: `{target_step_label}`
hint expression: `{target_expr}`

### Task
Generate exactly the three required XML-style blocks from the system prompt and no other text.

Constraints for this step:
- The current truth table shows the current trace state only.
- The next-step hint is not yet executed and must not be used as evidence in <observations>.
- <candidates>: include `{target_expr}` as one of 2–3 single-operation candidate next operations.
- Diff_X_OUT columns are evidence only and must not be used as candidate operands.
- <deduction>: explain how the hint `{target_step_label}: {target_expr}` in the natural next step after the current trace in 1–3 sentences.
- Do not treat the hint as already proven or inevitable.
