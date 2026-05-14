# Phase 02: Shared Evidence Registry And Records

## Goal

Introduce a shared structured evidence registry that normalizes solver-produced facts once and serves both the scheduler and the phase packet builders.

## Scope

1. Rewrite or add targeted tests first.
2. Expand the semantic layer from raw trace snapshots into structured evidence registries.
3. Pull row-match and near-match evidence out of scheduler-private logic into shared records.
4. Keep data modeling separate from packet formatting and final CoT rendering.

## File Targets

1. `evidence.py`
2. `candidates.py`
3. `pattern_engine.py`
4. `step_state.py`
5. `generator_v2.py`
6. New evidence-model module if needed
7. `tests/test_evidence.py`
8. `tests/test_candidates.py`
9. New tests for registry serialization and extraction behavior

## Required Data Shapes

At minimum, define deterministic records for:

1. raw visible trace snapshot,
2. observation `PatternDefinition`,
3. observation `RelationEvidence`,
4. candidate-local `PatternDefinition`,
5. candidate-local `RelationEvidence`,
6. observation evidence bundle,
7. candidate evidence bundle,
8. any shared row-example object types needed by both bundles.

## Evidence Registry Direction

The shared data layer should normalize solver facts into structured records before any renderer sees them.

That means:

1. `pattern_engine.py` should produce factual structured pattern definitions.
2. Row-match and near-match evidence should be promoted from scheduler-private diagnostics into shared `RelationEvidence` records.
3. Packet renderers should consume these records rather than recomputing pattern or diff summaries.
4. The scheduler may still score from these records, but it should not own the only implementation of the evidence.

## Generic RelationEvidence Direction

`RelationEvidence` should be generic enough to represent:

1. visible diff-column evidence in observation phase,
2. candidate-vs-`OUT` comparison evidence in candidate phase,
3. any future visible-column comparisons that reuse the same exact/near/block structure.

Recommended minimum fields:

1. `relation_id`
2. `source_column`
3. `target_column`
4. `comparison`
5. `exact_rows`
6. `near_rows_1`
7. `near_rows_2`
8. `max_zero_blocks`
9. `matched_examples`
10. `excluded_examples`

## Phase-Separated Views

Even though the record shapes are shared, the phase bundles should stay separate.

1. Observation bundle should include only visible-trace facts.
2. Candidate bundle should include candidate-local facts grouped per candidate.
3. Candidate bundle may include references back to observation evidence IDs.
4. Final CoT should not consume either packet bundle directly.

## Implementation Tasks

1. Add targeted tests for structured evidence extraction before implementation changes.
2. Run the narrowest evidence-focused pytest slice and make sure the new tests fail for the current behavior.
3. Move reusable row-comparison extraction into the shared evidence layer.
4. Convert existing diff analysis output into shared structured records instead of renderer-only strings.
5. Replace prompt-only pattern-summary strings inside semantic observation records with structured evidence references or structured pattern records.
6. Keep record serialization stable so `.tmp` artifacts remain readable and diffable.
7. Rerun the narrow slice, then the wider package slice, before updating any docs that describe the new registry behavior.

## Tests To Add Or Rewrite

1. Shared evidence records serialize cleanly.
2. Observation pattern extraction remains deterministic for a fixed trace.
3. Relation evidence extraction remains deterministic for a fixed trace.
4. Candidate-local evidence can reference observation evidence IDs without merging namespaces.
5. Scheduler feature extraction can be derived from shared evidence records rather than from private ad hoc logic.

## Exit Criteria

1. Solver-produced evidence is normalized once before packet rendering.
2. Observation and candidate packet builders can consume structured evidence without recomputing it.
3. Row-match and near-match evidence is no longer trapped inside scheduler-private diagnostics only.

## Recommended Narrow Test Commands

```sh
uv run --frozen python -m pytest procedural_reasoner/tests/test_evidence.py procedural_reasoner/tests/test_candidates.py
```
