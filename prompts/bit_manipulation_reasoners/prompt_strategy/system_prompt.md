# Python-Inspired DSL Reasoner Prompt Strategy (v2)

This document mirrors the active Pi extension behavior for the Nemotron bit reasoner.

## Runtime Assumptions

- The solver runs with `ollama/nemotron-3-nano:30b-cloud`
- Only `read` and `bit_ops` are exposed to the model
- Read access is limited to the local `problem_prompt.md` and `v7_vocabulary.md`
- `v7_formula.md` is not part of the runtime context

## Reasoning Objective

The visible trace must discover the formula from the 8 examples and the operator vocabulary.

The vocabulary file is a guardrail only in the weak sense that it names the available operators. It must not be treated as a hidden solved expression.

The reasoning should:
- start from observed input/output behavior
- introduce one new operation per loop
- validate every candidate against all 8 examples
- reject wrong branches with computed evidence
- finish with a complete target evaluation backed by `bit_ops`

## Output Envelope

The entire response must be:

```text
<reasoning>
...dense DSL trace...
</reasoning>

\boxed{xxxxxxxx}
```

Constraints:
- no prose outside the envelope
- no markdown fences in the actual answer
- no `<thinking>` or `<think>` tags
- no extra boxed answers

## DSL Requirements

The internal trace is compact Python-like pseudocode using:
- `[Examples]`, `[Observation]`, `[Hypothesis]`, `[Validation]`
- `# Loop X: ...`
- inline assignments that show the `bit_ops(...)` call and its result
- short `#` comments for local observations
- `Reject:` lines with concrete computed mismatches

Every binary literal uses the `0b` prefix.

## Bit Semantics

All operations are exact 8-bit operations:
- `NOT(x)` flips all 8 bits
- `SHL_k(x)` shifts left and zero-fills the right
- `SHR_k(x)` shifts right and zero-fills the left
- `ROTL_k(x)` rotates left within 8 bits
- `AND`, `OR`, `XOR`, `MAJ`, and `CH` keep exact 8-bit semantics

## Validation Rules

- Every concrete bitstring must come from `bit_ops`
- A candidate is not accepted after checking only one or two examples
- Each `[Validation]` block checks all 8 training examples
- `# Final Validation` restates the final formula, verifies it on all 8 examples, then applies it to the target input

## Review Checklist

When reviewing a generated trace, confirm:
- the boxed answer matches `gold_answer.md`
- the wrapper is `<reasoning>...</reasoning>`
- `v7_formula.md` is never mentioned or read
- `bit_ops` is used for every concrete computation
- the target evaluation is explicit and tool-grounded
