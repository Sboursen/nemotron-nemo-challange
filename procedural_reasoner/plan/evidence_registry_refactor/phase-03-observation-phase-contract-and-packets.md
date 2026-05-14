# Phase 03: Observation Phase Contract And Packets

## Goal

Redesign the observation phase so it receives only structured visible-trace facts and returns structured claims and unranked operation hypotheses.

## Scope

1. Rewrite or add targeted tests first.
2. Remove preferred-expression leakage from observation prompts.
3. Remove operator definitions from observation prompts.
4. Replace old prose-bucket output fields with structured outputs.
5. Keep observation packets candidate-blind in both wording and data.
6. Expose machine-usable hypothesis tags for later solver shortlisting.

## File Targets

1. `prompts/system_prompt.md`
2. `prompts/observations_prompt_template.md`
3. `prompts.py`
4. `renderer.py`
5. `generator_v2.py`
6. `validator.py`
7. `step_state.py`
8. `tests/test_prompts.py`
9. `tests/test_renderer.py`
10. `tests/test_validator.py`
11. `tests/test_generator_v2.py`

## Prompt Direction

Observation prompt should:

1. analyze the current visible truth table only,
2. receive structured solver-produced `pattern_definitions`,
3. receive structured observation `RelationEvidence`,
4. allow synthesis of multiple plausible transformation families,
5. avoid any hint about the preferred solver expression.

Observation prompt should not include:

1. `Operator Definition Note`,
2. operator definitions,
3. outer `Active Target Metadata`,
4. packet-level `Active Target Metadata`,
5. target step expression,
6. wording that restricts the model to merely restating visible evidence.

## Output Contract Direction

The target output should move away from the current fields:

1. `pattern_definitions`
2. `current_trace_patterns`
3. `diff_patterns`
4. `cross_column_relationships`
5. `row_exceptions`
6. `current_operation_hypothesis`

Instead, the target contract should center on:

1. `pattern_claims`
2. `operation_hypotheses`

### Pattern Claims

`pattern_claims` should be LLM-produced synthesis on top of solver-produced facts.

Each claim should include at minimum:

1. `claim_id`
2. `pattern_refs`
3. structured `matched_examples`
4. structured `excluded_examples`
5. `claim`

### Operation Hypotheses

`operation_hypotheses` should be unranked and structured.

Each hypothesis should include at minimum:

1. `hypothesis_id`
2. `name`
3. `family_tags`
4. `parameter_guess` as a list
5. `evidence_refs`
6. `supported_rows`
7. `excluded_rows`
8. structured `matched_examples`
9. structured `excluded_examples`
10. `transformation_description`

The contract should not include:

1. a top-level summary field,
2. explicit ranking fields,
3. a single authoritative hypothesis string.

Every claim and hypothesis must be backed by concrete row-level examples. Pure prose without `matched_examples` and/or `excluded_examples` should be treated as invalid.

## Implementation Tasks

1. Add targeted tests that fail on preferred-expression leakage in both the outer observation prompt and the rendered observation packet.
2. Add targeted tests that fail on the old observation prose-bucket schema and pass only for the new structured claims-and-hypotheses contract.
3. Run the narrowest prompt, renderer, validator, and generator pytest slice and confirm the new tests fail before implementation changes.
4. Remove preferred-expression injection from `build_observations_prompt(...)`.
5. Remove preferred-expression injection from `render_observation_packet_from_record(...)`.
6. Update the observation system prompt to support analysis, synthesis, and multiple plausible transformation hypotheses rather than only paraphrase.
7. Replace the old observation output schema in both the prompt template and `validator.py`.
8. Update semantic step storage so structured observation outputs are preserved in `.tmp` artifacts.
9. Add validation rules for machine-usable hypothesis tags, `hypothesis_id`, and structured evidence refs.
10. Keep packet formatting model-first without entangling it with final CoT presentation.
11. Rerun the narrow slice, then the wider package slice, before updating docs or example packets.

## Tests To Add Or Rewrite

1. Observation prompt does not contain operator-definition sections.
2. Observation prompt does not contain target step expression metadata.
3. Observation packet remains candidate-blind.
4. Observation validation accepts structured claims, structured hypotheses with `hypothesis_id`, and machine-usable `family_tags`.
5. Observation validation rejects dangling evidence refs and malformed hypothesis tag arrays.
6. Observation validation rejects old prose-bucket payloads once the cutover happens.
7. Observation validation rejects claims or hypotheses that provide no concrete row-level examples.
8. Stored step artifacts preserve structured observation output.

## Exit Criteria

1. Observation prompt no longer leaks the preferred expression.
2. Observation prompt no longer includes operator definitions.
3. Observation output is structured around claims and hypotheses.
4. Observation packet builder consumes shared evidence records instead of recomputing ad hoc summaries.

## Recommended Narrow Test Commands

```sh
uv run --frozen python -m pytest procedural_reasoner/tests/test_prompts.py procedural_reasoner/tests/test_renderer.py procedural_reasoner/tests/test_validator.py procedural_reasoner/tests/test_generator_v2.py
```
