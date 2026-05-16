# Phase 04: LLM Packet Redesign And Client Wiring

## Goal

Redesign the runtime packets and LLM client wiring so each phase sends exactly the information it needs, and the compaction call becomes genuinely user-only.

## Scope

1. Rewrite or add targeted tests first.
2. Redesign observation packets.
3. Redesign candidate packets.
4. Redesign deduction inputs.
5. Update client and generator wiring so compaction can omit the shared system prompt.
6. Preserve the current terminal-step LLM skip rule exactly.
7. Preserve direct fused-operator definition coverage while the packet surfaces are redesigned.

## File Targets

1. `llm_renderer.py`
2. `renderer.py`
3. `generator_v2.py`
4. `llm_client.py`
5. `prompts.py`
6. `tests/test_llm_renderer.py`
7. `tests/test_renderer.py`
8. `tests/test_llm_client.py`
9. `tests/test_generator_v2.py`
10. `tests/test_prompts.py`

## Observation Packet Direction

Observation packets should be candidate-blind and compact.

They should include:

1. one normalized step heading, recommended as `#### Step_A` inside the packet,
2. one merged visible-trace table containing `IN`, `OUT`, current materialized `Step_X` columns, and normalized `Diff_Step_X_OUT` columns side by side,
3. deterministic explicit pattern evidence derived from the current visible trace,
4. deterministic exact/near row diff patterns derived from the semantic layer.

They should not include:

1. candidate operations,
2. preferred-candidate hints,
3. final CoT formatting assumptions,
4. separate standalone diff-table sections,
5. legacy “secondary evidence” wording.

## Candidate Packet Direction

Candidate evaluation should compare each candidate to the current visible state, not rerun broad global narration for every candidate.

Each candidate packet should emphasize:

1. the exact shown `label`,
2. the exact shown `expression`,
3. the mandatory definition of the added operation, including supported fused frontier forms such as `NOT_SHL_7`,
4. one normalized step heading, recommended as `#### Step_A` inside the packet,
5. one row-aligned candidate value table,
6. deterministic explicit pattern evidence tied to that candidate,
7. deterministic exact/near row diff patterns tied to that candidate,
8. delta facts against the current trace.

Candidate packets should not emit:

1. basis notes,
2. standalone `Diff_OUT` sections,
3. standalone `Diff_StepX` sections,
4. packet structures that assume they will be copied into final CoT unchanged.

## Deduction Packet Direction

Deduction should be the only phase that compares candidates against each other.

Its inputs should be:

1. structured observation output,
2. structured candidate evaluations,
3. deterministic preferred-candidate metadata,
4. compact comparison facts from the semantic layer,
5. direct operator-definition coverage that resolves supported fused runtime candidate shapes without falling back to empty definitions.

## Client-Wiring Direction

The active runtime rule stays:

1. observation, candidate, and deduction calls use the shared system prompt,
2. compaction uses only the compaction user prompt,
3. later final calculation-only steps still skip all LLM calls,
4. single-step formulas still perform one narrated reasoning pass.

This phase must therefore update the client or orchestration surface so a call can be made without a system message.

## Implementation Tasks

1. Rewrite or add targeted tests first for merged observation tables, mandatory candidate definitions, user-only compaction calls, and preserved terminal-step behavior.
2. Rewrite `llm_renderer.py` so it is packet-only.
3. Update observation packets to use one merged visible-trace table and normalized `Step_X` headings.
4. Update candidate packets to show the exact `label` and `expression`, include mandatory operator definitions, and remove basis-note rendering.
5. Keep packet definition lookups aligned with the direct fused sections in `prompts/operator_definitions.md`, and do not reintroduce masked alternate spellings such as `NOT(SHL_7(IN))`.
6. Ensure `render_candidate_packet()` and `build_deduction_prompt()` resolve supported fused runtime candidates such as `NOT_SHL_7(IN)` consistently.
7. Update generator/client wiring so compaction is called without the shared system prompt.
8. Preserve the current `should_run_llm = client is not None and (not is_final_step or step_num == 1)` behavior.
9. Keep prompt wording cleanup and token trimming for Phase 07.

## Tests To Add Or Rewrite

1. observation packets are candidate-blind and use one merged visible-trace table,
2. candidate packets include mandatory operation definitions,
3. candidate packets do not emit basis notes or standalone diff sections,
4. candidate packets include non-empty definitions for supported fused runtime candidates,
5. deduction prompt building includes non-empty definitions for supported fused runtime candidates,
6. compaction calls are made without the shared system prompt,
7. `LLMClient` supports the compaction call shape,
8. later final calculation-only steps still skip LLM work,
9. single-step formulas still perform one narrated reasoning step.

## Exit Criteria

1. Observation and candidate packets match the normalized runtime packet contract.
2. The compaction call is genuinely user-only.
3. The active runtime preserves the existing terminal-step LLM behavior.
4. Supported fused runtime candidates render definitions correctly in candidate packets and deduction inputs.
5. Packet tests are green without relying on final CoT packet injection.
