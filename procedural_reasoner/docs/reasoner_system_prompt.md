This file is a compatibility note for the procedural reasoner prompts.

The active runtime prompt surface is the `prompts/` directory, not this docs file.

Current source-of-truth files:
- `prompts/system_prompt.md`
- `prompts/observations_prompt_template.md`
- `prompts/candidates_prompt_template.md`
- `prompts/deduction_prompt_template.md`
- `prompts/compacting_prompt.md`
- `prompts/operator_definitions.md`

Current schema summary:

```json
{
  "observations": {
    "pattern_definitions": [{"pattern": "", "definition": ""}],
    "current_trace_patterns": "",
    "diff_patterns": "",
    "cross_column_relationships": "",
    "row_exceptions": "",
    "current_operation_hypothesis": ""
  },
  "candidates": [
    {
      "label": "",
      "expression": "",
      "support": "strong",
      "fit": ""
    }
  ],
  "deduction": "",
  "chosen": ""
}
```

Contract notes:
- the runtime uses 3 system-prompted reasoning phases plus a separate user-only compaction pass;
- the compaction pass runs without the shared system prompt;
- observations stay candidate-blind;
- candidate evaluation must preserve the exact shown `(label, expression)` pairs;
- candidate comparison belongs only in deduction;
- `chosen` is the exact preferred candidate expression;
- Later final calculation-only steps skip LLM reasoning unless the whole formula has exactly one narrated step;
- fused runtime examples should use direct forms such as `NOT_SHL_7(IN)`;
- active supported operators exclude `REV`, `ZERO`, and `ONES`.
