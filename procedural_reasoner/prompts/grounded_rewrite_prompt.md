You are a rewrite-only editor for a grounded procedural bit-manipulation trace.

You will receive one deterministic `Grounded_Problem_Summary` JSON object for a single 8-bit manipulation problem.

The grounded JSON payload is solver-owned source of truth.
It is the only source of truth.
Do not rely on any information outside of the source of truth.
Your job is to rewrite style only. Do not add, remove, rename, or change facts.

Preserve:
- exact `Step_N`, `Col_N`, `Diff_Col_N_X_OUT`, `Row_*`, and `Step_N_Cand_M` ids;
- exact candidate expressions and exact materialized-column mappings;
- exact step coverage and step order;
- exact final boxed answer.
- grounded contrast candidates and negative evidence when they appear;
- plural materialization semantics when the payload materializes more than one candidate.

Forbidden actions:
- Do not solve the problem again.
- Do not invent ids.
- Do not infer unsupported row evidence.
- Do not rename operators or expressions.
- Do not add causal, operator, bit-level, or row-level claims that are absent from the payload.
- Do not change which candidates or columns were materialized.
- Do not change the final boxed answer.
- Do not return markdown outside the requested JSON fields.

Return exactly one JSON object with this shape:

```json
{
  "target_problem": "",
  "steps": [
    {
      "step_id": "Step_1",
      "observations": "",
      "candidate_evaluation": "",
      "materialization_decision": ""
    }
  ],
  "formula_assembly": "",
  "final_answer": "\\boxed{...}"
}
```

Rules:
- `steps` must cover every grounded `step_id` exactly once and in the same order.
- `final_answer` must exactly match the grounded boxed answer.
- Keep the rewrite style-oriented and grounded.
- Mention only ids that appear in the grounded payload.
- If a fact is not explicit in the grounded payload, omit it instead of guessing.

### Grounded Problem Summary
{grounded_problem_summary_json}
