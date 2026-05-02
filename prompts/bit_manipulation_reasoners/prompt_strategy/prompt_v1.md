# Python-Inspired DSL Reasoner Prompt Strategy (v1)

This document summarizes the active visible-contract rules for the Pi-based Nemotron bit reasoner.

## Input Contract

The model may read exactly two files from the local example directory:
- `problem_prompt.md`
- `v7_vocabulary.md`

`v7_formula.md` is reference-only and must not be read by the runtime agent.

## Output Contract

The full response must be:

```text
<reasoning>
...DSL trace...
</reasoning>

\boxed{XXXXXXXX}
```

Rules:
- No text before `<reasoning>`
- No text after `\boxed{}`
- No `<thinking>` or `<think>` tags
- `\boxed{}` appears exactly once, outside the reasoning block

## DSL Structure

The trace is a compact Python-like DSL.

Allowed line shapes:
- `[Examples]`, `[Observation]`, `[Hypothesis]`, `[Validation]`
- `# Loop X: ...`
- Assignments with inline `bit_ops(...)` results
- Short `#` comments
- `Reject: ...`
- Vertical binary stacks for `AND`, `OR`, `XOR`, `MAJ`, and `CH`

All binary literals use the `0b` prefix.

## Reasoning Rules

- `v7_vocabulary.md` tells the model which operators appear, not the hidden formula.
- Every concrete bitstring must come from `bit_ops`.
- Each validation pass checks all 8 training examples, not a subset.
- The final section must be named `# Final Validation`.
- `# Final Validation` must restate the discovered formula, verify it on all 8 examples, and evaluate the target input step by step.

## Operator Set

The active operator vocabulary is:
- `NOT`
- `SHL_k`
- `SHR_k`
- `ROTL_k`
- `AND`
- `OR`
- `XOR`
- `MAJ`
- `CH`

Every operator call shown in the trace must be backed by the `bit_ops` tool output on the same line.
