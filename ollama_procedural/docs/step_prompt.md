### Current Truth Table

{truth_table}

### Selected Next Step

label: `{target_step_label}`
expression: `{target_expr}`

{definition_section}

Generate the three required sections from the system prompt.

Constraints for this step:
- Use only the current truth table and the definition above.
- Phase 1: report only the strongest current invariant, in 1–3 sentences.
- Phase 2: include `{target_expr}` as one of 2–3 single-operation candidates.
- Phase 2 candidate format: `EXPR` — support: strong/medium/weak; reason: ...; would test/expose: ...
- Phase 3: explain `{target_step_label}: {target_expr}` in at most 3 sentences.
- Do not enumerate row-by-row calculations unless one exception matters.
- Do not treat the selected step as already proven or inevitable.