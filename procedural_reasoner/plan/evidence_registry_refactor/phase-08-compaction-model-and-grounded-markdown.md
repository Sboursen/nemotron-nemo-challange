# Phase 08: Compaction Model And Grounded Markdown

## Goal

Finish the refactor by making compaction a dedicated final synthesis phase that runs on `nemotron-3-nano:30b-cloud` and produces explicit markdown grounded in validated observation, candidate, and deduction outputs.

## Scope

1. Rewrite or add targeted tests first.
2. Route compaction through model `nemotron-3-nano:30b-cloud` while reusing the same base URL as the other runtime calls.
3. Replace the current thin merge prompt with a grounded markdown synthesis prompt.
4. Keep compaction output as markdown text, not JSON.
5. Preserve exact chosen-expression validation and final CoT compatibility.

## File Targets

1. `generator_v2.py`
2. `llm_client.py`
3. `prompts.py`
4. `prompts/compacting_prompt.md`
5. `validator.py`
6. `step_state.py`
7. `README.md`
8. `tests/test_generator_v2.py`
9. `tests/test_prompts.py`
10. `tests/test_validator.py`
11. `tests/test_step_state.py`

## Locked Phase Decisions

1. Compaction uses model `nemotron-3-nano:30b-cloud`.
2. Compaction reuses the same base URL as the other phases.
3. Compaction remains a markdown-text phase, not a structured-JSON phase.
4. Compaction must synthesize only from validated upstream phase outputs.
5. Compaction must not invent rows, binary strings, slice mappings, candidate identities, or stronger claims than the upstream responses support.

## Target Compaction Shape

The top-level markdown sections should remain:

1. `#### Observations`
2. `#### Candidates`
3. `#### Deduction`
4. `#### Chosen Candidate`

Inside those sections, the prompt should require explicit narrative structure.

### Observations Section

Observation compaction should:

1. list all observation patterns that appear in the validated observation response,
2. list all observation hypotheses that appear in the validated observation response,
3. restate those facts using concrete row-level examples when the upstream response provides them,
4. include both positive and negative evidence when present.

### Candidates Section

Candidate compaction should:

1. introduce every shown candidate,
2. explain how each candidate matches or fails to match the visible target behavior,
3. preserve exact labels and expressions,
4. ground each candidate summary in concrete examples from the upstream response when present,
5. include limitations and counterexamples, not only supporting evidence.

### Deduction Section

Deduction compaction should:

1. explain why the chosen operator is selected,
2. compare it against the strongest alternatives using only validated upstream facts,
3. mention important limitations or negative evidence,
4. stay faithful to the deduction response instead of re-solving the step.

## Prompt Direction

The compaction prompt should explicitly require:

1. no re-solving,
2. no invented evidence,
3. no invented rows or binary strings,
4. no omission of important negative evidence,
5. no replacement of exact expressions with bare labels,
6. explicit grounding with row examples from the truth table when the validated upstream phase outputs provide them.

The prompt should also tell the model that if an upstream phase does not provide a concrete example for a claim, the compaction output should keep that claim limited instead of fabricating an example.

## Generator Direction

Generator should keep the current orchestration order but treat compaction as its own runtime configuration concern.

Recommended implementation direction:

1. keep the shared base URL,
2. let compaction override the model name only,
3. preserve the current user-only compaction call shape,
4. continue storing `compaction_prompt.md`, `compaction_response.md`, and `compaction_record.json`.

## Validation Direction

Compaction validation should remain markdown-based.

It should continue to enforce:

1. required section headings,
2. exact chosen-expression preservation,
3. chosen expression must be one of the shown candidate expressions.

It may add light structure checks for grounded candidate bullets and required markdown sections, but it should not force JSON or turn compaction into a rigid machine schema.

## Implementation Tasks

1. Add tests first for separate compaction model routing and stronger prompt instructions.
2. Update the runtime so compaction uses `nemotron-3-nano:30b-cloud` while observation, candidate, and deduction continue using the normal configured model.
3. Rewrite `prompts/compacting_prompt.md` to require explicit evidence-grounded markdown.
4. Keep parser and final CoT compatibility with the four existing markdown sections.
5. Update runtime docs to describe compaction as a dedicated Nemotron synthesis phase.

## Tests To Add Or Rewrite

1. Generator routes compaction to `nemotron-3-nano:30b-cloud` without changing the model used by observation, candidate, and deduction.
2. Compaction prompt requires listing observation patterns and hypotheses when present in the validated input.
3. Compaction prompt requires positive and negative evidence rather than one-sided prose.
4. Existing compaction markdown parsing still accepts the new richer text shape.
5. Final CoT rendering remains compatible with the expanded compaction prose.

## Exit Criteria

1. Compaction is a dedicated final synthesis phase using `nemotron-3-nano:30b-cloud`.
2. Compaction output remains markdown text and stays compatible with the final CoT renderer.
3. Compaction prose is explicitly grounded in validated upstream facts and examples rather than generic summary language.
4. Important negative evidence is preserved when present.

## Recommended Narrow Test Commands

```sh
uv run --frozen python -m pytest procedural_reasoner/tests/test_generator_v2.py procedural_reasoner/tests/test_prompts.py procedural_reasoner/tests/test_validator.py procedural_reasoner/tests/test_step_state.py procedural_reasoner/tests/test_cot_renderer.py
```
