# Phase 02: Semantic Step State, Naming Utilities, And Evidence

## Goal

Create a semantic source of truth that both the prompt layer and the final CoT layer can consume without sharing markdown.

## Scope

1. Rewrite or add targeted tests first.
2. Introduce canonical semantic models for trace state, candidates, diffs, and phase outputs.
3. Move table- and evidence-relevant facts into deterministic records.
4. Prepare the generator to store step state independently from renderers.
5. Centralize normalized step and diff naming in one utility layer.
6. Normalize evidence naming around exact/near row diff patterns.
7. Carry operator-definition identity in semantic candidate records so later phases do not need to reverse-parse fused expressions.

## File Targets

1. New semantic model module, for example `step_state.py` or `trace_models.py`
2. New evidence extraction helpers, for example `evidence.py`
3. `generator_v2.py`
4. `renderer.py`
5. `llm_renderer.py`
6. `candidates.py`
7. `dag.py`
8. `evaluator.py`
9. `tests/test_generator_v2.py`
10. `tests/test_candidates.py`
11. `tests/test_evaluator_v2.py`
12. `tests/test_dag.py`
13. `tests/test_evaluator.py`
14. New tests for semantic state and evidence helpers

## Required Semantic Objects

At minimum, define deterministic records for:

1. step ID and display metadata,
2. visible columns,
3. current-state diff columns,
4. source evidence slices,
5. candidate records,
6. observation-phase semantic needs,
7. candidate-evaluation results,
8. deduction result,
9. compaction result including per-step `observations`, `candidates`, `deduction`, and validated chosen-expression fields,
10. full per-step generation record.

Suggested shape:

1. `StepIdentity`
2. `TraceSnapshot`
3. `VisibleColumn`
4. `DiffColumn`
5. `CandidateRecord`
6. `ObservationRecord`
7. `CandidateEvaluationRecord`
8. `DeductionRecord`
9. `CompactionRecord`
10. `GenerationStepRecord`

`CandidateRecord` should carry the definition lookup identity needed by later phases.

At minimum, that means preserving a deterministic `definition_key` or equivalent field for supported runtime candidate shapes, including fused frontier forms such as `NOT_SHL_7(IN)`.

## Evidence Direction

Evidence extraction should become deterministic and reusable.

That includes:

1. normalized current-state diff summaries,
2. exact/near row diff patterns,
3. row-aligned values needed for merged visible-trace tables,
4. exact row sets needed for the locked CoT tables (`Row | IN | OUT` for `Step_A`, then `Row | IN | Step_{N-1} | Diff_Step_{N-1}_OUT`),
5. candidate-to-current-state delta summaries,
6. source columns used by the chosen operation,
7. compact contrast facts that the final CoT can cite,
8. validated compaction section payloads that can be rendered without re-reading raw prompt packets.

The output of evidence extraction should be structured data, not markdown text.

## Definition Identity Direction

Later phases should not need to guess operator-definition identity from rendered expression text.

This phase should therefore make semantic candidate records carry enough information for downstream definition rendering, including:

1. direct unary forms such as `SHL_7(IN)`,
2. direct unary forms over prior steps such as `SHR_2(Step_A)`,
3. fused frontier unary forms such as `NOT_SHL_7(IN)`.

The goal is that packet renderers and deduction prompts can consume semantic definition identity directly instead of reverse-parsing expression strings and hoping the doc surface has a matching section name.

## Naming Rollout Rule

This phase centralizes the normalized naming utility and moves internal state to that contract.

1. semantic records,
2. diff keys,
3. candidate secondary evidence keys,
4. generator state,
5. evaluator and DAG state that acts as semantic state.

Prompt-packet headings and final CoT headings switch later in Phases 04 and 05 after prompt-packet injection is removed.

## Implementation Tasks

1. Rewrite or add the targeted tests first for step naming, post-`Z` behavior, diff keys, and semantic-record serialization.
2. Move step naming logic into the semantic layer and remove ad hoc `chr(64 + step_num)` logic.
3. Add serialization-friendly records so per-step state can be written to `.tmp`.
4. Refactor generator step assembly so it builds semantic records before any prompt rendering.
5. Reduce existing renderer logic to data formatting or low-level helper responsibilities only.
6. Model merged observation-table columns explicitly so diff columns sit beside `IN`, `OUT`, and prior `Step_X` columns instead of living in a separate packet section.
7. Add semantic candidate definition identity such as `definition_key` so direct and fused runtime candidate shapes can resolve operator definitions deterministically later.
8. Update internal naming blast-radius files to use normalized step tokens where they represent semantic state rather than final renderer output.

## Tests To Add Or Rewrite

1. Semantic records serialize cleanly.
2. Step token and display label stay synchronized.
3. Evidence extraction is deterministic for a fixed trace.
4. Post-`Z` step labels continue as `Step_AA`, `Step_AB`, and so on.
5. Exact/near row diff patterns are represented as structured evidence, not free-form secondary-evidence bullets.
6. Candidate semantic records carry deterministic definition identity for direct and fused runtime candidate shapes.
7. The semantic layer contains all fields needed to render prompts and the deterministic CoT frame separately.
8. The compaction record contains exactly the fields needed for `#### Observations`, `#### Candidates`, `#### Deduction`, and the chosen line.

## Exit Criteria

1. The generator can build per-step semantic state without calling a renderer.
2. No ad hoc step-label logic remains in active internal state assembly.
3. Prompt renderers no longer need to recompute core identity rules or reverse-parse definition identity from expression strings.
4. Final CoT renderers have enough data to avoid reading observation/candidate/deduction prompt markdown directly.
