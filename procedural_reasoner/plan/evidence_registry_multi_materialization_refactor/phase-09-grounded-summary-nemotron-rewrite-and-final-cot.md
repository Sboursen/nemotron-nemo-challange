# Phase 09: Grounded Summary Nemotron Rewrite And Final COT

## Goal

Replace the old compaction model with a deterministic grounded summary followed by a constrained Nemotron rewrite, then align final CoT rendering with `Step_N -> many Col_N` semantics.

## Scope

1. Rewrite or add targeted tests first.
2. Build deterministic grounded step summaries in code.
3. Aggregate them into one grounded problem summary per `problem_id`.
4. Route the final rewrite through Nemotron.
5. Keep final CoT rendering independent from packet markdown.
6. Reflect plural materialization in final step narratives.
7. Treat Nemotron as rewrite-only and always preserve a deterministic fallback path.

## New Compaction Model

The new compaction pipeline is:

1. deterministic script produces `Grounded_Step_Summary`,
2. deterministic script aggregates them into `Grounded_Problem_Summary`,
3. Nemotron rewrites that one problem-level grounded summary into final CoT phrasing,
4. final CoT renderer consumes validated semantic outputs plus the Nemotron rewrite.

Nemotron should not decide which facts to include. It should only rewrite already-selected grounded facts.

## Rewrite Validation Rules

1. Rewrite input is built only from validated grounded summaries.
2. Rewrite output must preserve exact step coverage.
3. Rewrite output must not introduce unknown `Step_`, `Col_`, `Diff_`, `Row_`, or `Step_*_Cand_*` ids.
4. Rewrite output must not alter the solver-owned boxed final answer.
5. Rewrite output must not add facts absent from the grounded summary.

## Fallback Policy

1. If Nemotron times out, returns invalid JSON, introduces unknown ids, mismatches step coverage, or adds ungrounded facts, ignore the rewrite.
2. Render final CoT directly from deterministic grounded summaries when the rewrite is rejected.
3. Rewrite failure must not fail the solver result.

## Grounded Summary Requirements

1. Preserve exact observations from validated outputs.
2. Preserve exact candidate identities and expressions.
3. Preserve exact deduction result.
4. Preserve exact `Col_N` materialization mapping.
5. Preserve important negative evidence when present.
6. Preserve the richer five-part reasoning structure for every explanation-bearing entry.
7. Dereference all ids into actual grounded content before Nemotron sees the payload.

## Final COT Direction

1. Final CoT headings should use `Step_1`, `Step_2`, ...
2. Each step section narrates one reasoning step once.
3. Each step section lists all `Col_N` produced by that step.
4. `Target_Calculation` should list materialized columns individually.
5. Final CoT must not pretend that one step always means one chosen operator.

Recommended final CoT structure:

1. `### Target_Problem`
2. `### Step_1`, `### Step_2`, ...
3. within each step:
   - `#### Visible_Trace`
   - `#### Observations`
   - `#### Candidate_Evaluation`
   - `#### Materialization_Decision`
   - `#### Materialized_Columns`
4. `### Formula_Assembly`
5. `### Target_Calculation`
6. `### Final_Answer`

## File Targets

1. `generator_v2.py`
2. `prompts/compacting_prompt.md` or replacement rewrite prompt
3. `prompts.py`
4. `cot_renderer.py`
5. `validator.py`
6. `step_state.py`
7. `tests/test_cot_renderer.py`
8. `tests/test_generator_v2.py`
9. `tests/test_prompts.py`
10. `tests/test_validator.py`

## Implementation Tasks

1. Add tests first for deterministic grounded-summary generation.
2. Replace the old singular `Chosen Candidate` compaction assumptions.
3. Add problem-level grounded-summary aggregation.
4. Add Nemotron rewrite input that is explicitly grounded and style-oriented.
5. Update final CoT rendering to show plural materialization per step.
6. Preserve the final boxed answer contract.
7. Persist rewrite validation status and fallback reason in artifacts.

## Tests To Add Or Rewrite

1. Grounded summaries preserve exact materialized columns.
2. Grounded problem summary aggregates all steps for one `problem_id`.
3. Nemotron rewrite prompt forbids adding new facts.
4. Final CoT shows one `Step_N` section with multiple produced columns when appropriate.
5. Final CoT no longer depends on old compaction markdown sections like `Chosen Candidate`.
6. `Target_Calculation` lists `Col_N` outputs in deterministic order.
7. Rejected Nemotron output falls back to deterministic grounded rendering.

## Exit Criteria

1. Compaction is no longer a free-form deciding phase.
2. Nemotron acts as a constrained rewrite stage only.
3. Final CoT reflects the true multi-materialization runtime.
4. The final Nemotron rewrite runs once per problem, over the full grounded problem summary.
