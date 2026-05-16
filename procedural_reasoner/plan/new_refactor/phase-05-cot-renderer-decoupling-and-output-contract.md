# Phase 05: CoT Renderer Decoupling And Output Contract

## Goal

Build a dedicated final CoT renderer that consumes semantic step records plus validated compaction sections, and nothing else.

## Scope

1. Rewrite or add targeted tests first.
2. Add a human-facing `cot_renderer.py`.
3. Remove direct prompt-packet injection from final CoT assembly.
4. Implement the locked final CoT structure exactly.
5. Ensure only validated compaction section content enters the CoT body.

## File Targets

1. New `cot_renderer.py`
2. `generator_v2.py`
3. `renderer.py`
4. `llm_renderer.py`
5. `tests/test_generator_v2.py`
6. New tests for final CoT rendering

## Final CoT Requirements

The final CoT should have this exact high-level structure:

1. `### Target Problem`
2. one step block per narrated step
3. `### Target Calculation`
4. final `\boxed{...}` answer

Each step block must contain:

1. `### Step_X`
2. one deterministic table
3. `#### Observations`
4. `#### Candidates`
5. `#### Deduction`
6. `Chosen for Step_X: ...`

Table rules are locked:

1. `Step_A` uses `Row | IN | OUT`.
2. `Step_B` and later steps use `Row | IN | Step_{N-1} | Diff_Step_{N-1}_OUT`.
3. Later-step tables must not replay older step columns beyond `Step_{N-1}`.
4. Later-step tables must use normalized tokens such as `Step_A` and `Diff_Step_A_OUT`.
5. The `target` row keeps `?` in the unresolved output or diff cell until the final target calculation.

Section-body rules are locked:

1. The bodies of `#### Observations`, `#### Candidates`, and `#### Deduction` come from the validated compaction output for that step.
2. The chosen line is rendered from the validated chosen expression for that step.
3. The final renderer owns all outer headings, tables, and step ordering.

The final CoT should not contain:

1. `#### Current Visible Trace`,
2. separate `Current-State Diff Columns` sections,
3. `Explicit Pattern Summaries`,
4. `<definition>` blocks,
5. raw observation JSON fields,
6. copied observation, candidate, or deduction packet tables,
7. compaction-owned outer headings or compaction-owned tables.

## Sequencing Rule

Do not rely on `_trim_step_heading()` or any heading-stripping workaround as part of the final architecture.

This phase should remove packet concatenation itself rather than trying to keep trimming logic in sync with new normalized headings.

## Implementation Tasks

1. Rewrite or add targeted tests first for the locked CoT skeleton and the absence of packet scaffolding.
2. Add `cot_renderer.py`.
3. Move final markdown generation out of `_render_step_cot_section()`.
4. Delete the current behavior where observation and candidate packets are copied into the CoT.
5. Parse and validate compaction output into section fields before final rendering.
6. Add rendering helpers for the locked `Step_A` and later-step table shapes.
7. Render `### Target Calculation` and the final `\boxed{...}` section from semantic records.

## Tests To Add Or Rewrite

1. `result.cot` matches the locked step skeleton with `Observations`, `Candidates`, `Deduction`, and `Chosen for Step_X`,
2. `Step_A` uses `Row | IN | OUT`,
3. later steps use only `Row | IN | Step_{N-1} | Diff_Step_{N-1}_OUT`,
4. `result.cot` contains no observation, candidate, or deduction packet scaffolding,
5. `result.cot` ends with `### Target Calculation` and a boxed answer,
6. normalized `Step_X` headings appear in the final CoT without relying on packet-heading trimming.

## Exit Criteria

1. Final CoT is fully renderable from semantic records plus validated compaction section fields.
2. Observation, candidate, and deduction packet markdown never appears in `result.cot`.
3. The exported CoT matches the locked outer structure exactly.
