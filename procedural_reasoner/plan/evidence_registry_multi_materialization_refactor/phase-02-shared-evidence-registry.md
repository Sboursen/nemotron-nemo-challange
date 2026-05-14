# Phase 02: Shared Evidence Registry

## Goal

Keep one shared structured evidence-registry layer as the solver-owned factual backbone for all later phases.

## Scope

1. Rewrite or add targeted tests first.
2. Normalize solver-produced facts into shared record types.
3. Keep packet renderers and final CoT consumers downstream of those records.
4. Preserve separate observation and candidate evidence views over shared structures.

## Required Records

1. `TraceSnapshot`
2. `VisibleColumnRecord`
3. `PatternDefinition`
4. `RelationEvidence`
5. `ObservationEvidenceBundle`
6. `CandidateEvidenceBundle`

## Direction

1. `TraceSnapshot` should represent the full pre-step visible state.
2. `VisibleColumnRecord` should include whether the column is `input`, `output`, `derived`, or `diff`.
3. `PatternDefinition` should stay solver-produced and claim-free.
4. `RelationEvidence` should stay solver-produced and claim-free.
5. Observation bundles should contain only step-shared visible-trace facts.
6. Candidate bundles should contain only candidate-local facts plus links back to relevant observation ids.

## File Targets

1. `evidence.py`
2. `step_state.py`
3. `renderer.py`
4. `tests/test_evidence.py`
5. `tests/test_renderer.py`

## Implementation Tasks

1. Add tests first for column-based snapshots and diff naming.
2. Replace any lingering `Step_X`-based visible-column assumptions.
3. Preserve rich row-level example records in the shared registry.
4. Ensure evidence ordering uses numeric or creation-order semantics rather than lexicographic string ordering.

## Tests To Add Or Rewrite

1. `TraceSnapshot` uses `Col_N` and `Diff_Col_N_X_OUT` naming.
2. Observation evidence bundles for `Step_1` contain no diff columns.
3. Observation evidence bundles for `Step_2+` contain currently visible diff columns.
4. Candidate bundles can compare a shown candidate against `OUT` and already-visible `Col_N` columns.

## Exit Criteria

1. Shared evidence records are the single factual source for later DTOs and packets.
2. Evidence records are column-based, not step-alias-based.
3. Row-level binary examples are preserved in structured form.
