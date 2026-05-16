# Phase 07: Prompt Alignment And Token Trimming

## Goal

Make the prompt templates and prompt-facing docs match the final runtime packet contract after the semantic, packet, validator, and renderer changes are stable.

## Scope

1. Align observation, candidate, deduction, and compaction prompt wording to the finished runtime packet shape.
2. Keep this phase focused on wording, token trimming, and doc clarity after the earlier runtime changes are already stable.
3. Reduce stale wording that describes packet sections or identities that no longer exist.

## File Targets

1. `prompts.py`
2. `prompts/system_prompt.md`
3. `prompts/observations_prompt_template.md`
4. `prompts/candidates_prompt_template.md`
5. `prompts/deduction_prompt_template.md`
6. `prompts/compacting_prompt.md`
7. `prompts/operator_definitions.md`
8. `docs/reasoner_system_prompt.md`
9. `tests/test_prompts.py`
10. `tests/test_operator_docs_contract.py`

## Locked Prompt Rules

1. The first 3 calls in a narrated step use the shared system prompt.
2. The compaction call uses only the compaction user prompt and no system prompt.
3. Runtime docs must not imply LLM reasoning happens on later final calculation-only steps.
4. Step headings shown in prompts should use normalized `Step_X` naming.
5. Observation prompts must use `current_operation_hypothesis`, never `next_operation_hypothesis`.
6. Observation prompt wording must describe one merged visible-trace table with diff columns beside `IN`, `OUT`, and prior `Step_X` columns.
7. Observation prompt wording should refer to deterministic explicit pattern evidence and exact/near row diff patterns.
8. Candidate prompts must require the exact shown `(label, expression)` pairs and include `expression` in the response schema.
9. Candidate prompts must describe the added operation definition as mandatory.
10. Deduction prompts must require `chosen` to be the exact source-qualified candidate expression.
11. Prompt docs and examples must use the active fused runtime shape such as `NOT_SHL_7(IN)` when referring to supported fused frontier candidates, not alternate spellings such as `NOT(SHL_7(IN))`.
12. Prompt-facing operator references must stay aligned with the direct fused sections now present in `prompts/operator_definitions.md`.
13. Candidate prompts must not describe standalone `Diff_OUT` or `Diff_StepX` tables, basis notes, or separate full-match/exact-near sections that no longer exist.
14. Compaction prompts remain responsible only for step-section prose, not outer CoT headings or tables.

## System Prompt Direction

The shared system prompt should describe the active reasoning flow accurately:

1. observation phase,
2. candidate-evaluation phase,
3. deduction phase,
4. a separate compaction pass that turns the first 3 outputs into concise markdown step prose.

The compaction pass must be described as a runtime pass, not as another system-prompted reasoning turn.

## Implementation Tasks

1. Rewrite or add the targeted prompt tests first.
2. Update observation prompt wording to the merged-table and `current_operation_hypothesis` contract.
3. Update candidate prompt wording to the bare-label plus exact-expression contract and the `expression` response field.
4. Update deduction prompt wording so `chosen` is the exact source-qualified candidate expression.
5. Update prompt docs and examples so supported fused frontier candidates use active runtime shapes such as `NOT_SHL_7(IN)` and align with the direct fused sections in `prompts/operator_definitions.md`.
6. Update compaction prompt wording so it matches the validated section contract and current chosen-expression rules.
7. Update system and prompt docs so they describe 3 system-prompted reasoning phases plus 1 user-only compaction pass.
8. Update prompt-facing contract tests so operator-definition examples use normalized `Step_X` references and active fused runtime shapes.
9. Remove stale references to separate diff-table sections, basis notes, old step naming, and outdated row-summary wording.
10. Trim unnecessary prompt tokens only after the wording is correct.

## Tests To Add Or Rewrite

1. Observation prompt mentions `current_operation_hypothesis` and merged diff columns.
2. Candidate prompt requires exact shown `(label, expression)` pairs and includes `expression` in the response schema.
3. Deduction prompt requires `chosen` to be the exact source-qualified candidate expression.
4. Prompt examples and tests use active fused runtime candidate shapes such as `NOT_SHL_7(IN)`, not masked alternate spellings such as `NOT(SHL_7(IN))`.
5. System prompt describes the 3 reasoning phases plus the separate compaction pass accurately.
6. Prompt docs do not imply LLM reasoning on later final calculation-only steps.
7. Compaction prompt tests reflect that the call is user-only and produces step prose only.
8. `tests/test_operator_docs_contract.py` uses normalized `Step_X` examples and supported fused runtime shapes such as `NOT_SHL_7(IN)` on active contract surfaces.
9. No active prompt test mentions `next_operation_hypothesis`, `Step A`, `deducation`, or stale standalone diff-table sections.

## Exit Criteria

1. Prompt wording matches the final runtime packet contract.
2. Prompt docs and examples match the real runtime candidate shapes, including supported fused frontier forms.
3. Prompt docs no longer describe removed packet sections or ambiguous candidate identities.
4. The shared system prompt is used only where intended.
5. Prompt tests are green against the final runtime behavior.
