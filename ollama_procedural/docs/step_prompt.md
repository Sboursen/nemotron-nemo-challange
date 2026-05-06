### Current Truth Table

{truth_table}

### Next Step Hint

hint label: `{target_step_label}`
hint expression: `{target_expr}`

{definition_section}

Generate exactly the three required XML-style blocks from the system prompt and no other text.

Constraints for this step:
- The current truth table shows the current trace state only.
- The next-step hint is not yet executed and must not be used as evidence in <observations>.
- <observations>: report only the top 2 current invariant or pattern, in 2–4 sentences. Make sure to reinforce your observations with examples from the truth table.
- <candidates>: include `{target_expr}` as one of 2–3 single-operation candidate next operations.
- <candidates> candidate format: `EXPR` — support: strong/medium/weak; fit: ...; contrast: ...
- Diff_X_OUT columns are evidence only and must not be used as candidate operands.
- <deduction>: explain how the hint `{target_step_label}: {target_expr}` fits the current trace in 1–3 sentences.
- In <deduction>, describe what the hint would produce or expose, not what it has already produced.
- Do not enumerate row-by-row calculations unless one exception matters.
- Do not treat the hint as already proven or inevitable.
