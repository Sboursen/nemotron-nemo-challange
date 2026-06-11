# Bit Manipulation CoT Planning Current Work Report

Date: 2026-06-08

Scope: `references/tonghuikang/reasoners/bit_manipulation/`

Purpose: reusable memory for the current deterministic fallback CoT rewrite planning session. This report supersedes the old `uncommitted_reasoner_work_report.md` name because the reasoner work has already been committed; the active work is now planning and validating a natural public CoT presentation for Phase-13-correct proof data.

## Executive Summary

The current task is not to redesign the bit-manipulation reasoner. It is to make the deterministic fallback CoT render existing proof data as a natural formula search instead of a report.

The central failure in the current rendered fallback is presentation order. The output starts with support rows and the query row correctly, but then emits a global `## Column plan`, exposing all intermediate columns before any visible observations motivate them. That reads like an execution report rather than logical deduction.

The agreed direction is:

```text
visible trace -> Phase-13-visible observation -> operation hypothesis -> Col_N materialization -> operation-pattern validation -> computed query value
```

The CoT must show evidence, not summarize it. Expanded evidence tables should expose support rows, visible source positions, checked output positions, exact source/derived/expected/forced bit values, exact `OUT` bits, and match status before introducing each `Col_N` expression. Same-position evidence uses `checked bit positions`; unary movement evidence uses separate `source IN positions` and `checked OUT positions`; materialization/root tables use expression-bearing `full value` headers.

## Files Updated This Session

Primary planning files:

```text
references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/natural_substep_proof_plan.md
references/tonghuikang/reasoners/bit_manipulation/plan/nomenclature.md
```

Manual dry-run exemplar:

```text
references/tonghuikang/reasoners/bit_manipulation/.tmp/manual-natural-cot-01e395d0.md
references/tonghuikang/reasoners/bit_manipulation/.tmp/manual-natural-cot-0311b798.md
```

Focused issue report:

```text
references/tonghuikang/reasoners/bit_manipulation/reports/rotl3_polarity_evidence_gap_report.md
```

Current memory report:

```text
references/tonghuikang/reasoners/bit_manipulation/reports/current_cot_planning_work_report.md
```

Root repository note: `references/` is ignored by the root `.gitignore`, so these files may not appear in root `git status` even when they are changed on disk.

## Project History Clarification

Phase 1-12 implemented the native bit-manipulation reasoner, but parts of that implementation diverged from the intended public proof semantics by treating pattern evidence as formula-guided candidate-self evidence.

Phase 13 is authoritative for visible-state evidence semantics:

```text
references/tonghuikang/reasoners/bit_manipulation/plan/phased_implementation/phase_13_visible_pattern_evidence_repair.md
```

Current rewrite planning must render Phase-13-visible observations naturally. It must not revive stale Phase 1-12 evidence such as `Target_Explaining_Bundle_*` candidate-self evidence as public CoT justification.

## Phase 13 Rules To Preserve

For public CoT rendering:

- Step_1 observations may reference visible `IN`, support-row `OUT`, and query-row `query_input` only where no query answer is exposed.
- Step_1 observations must not compare visible `IN` to hidden/current `Col_N`, current `candidate_M`, same-wave result values, or `Target_Explaining_Bundle_*` placeholders.
- Step_2+ observations may reference `IN`, support-row `OUT`, and already materialized prior-step `Col_N` columns.
- Support-row `OUT` is evidence/check data, never an operation source.
- Every introduced `Col_N` needs operation-pattern validation against linked visible observations.
- The root/final column additionally needs root-output validation against support-row `OUT`.
- Formula replay computes the locked final answer from public query-row computed values, never from query-row `OUT`.

## Current Terminology Decisions

Use these terms in new public CoT and planning docs:

- `query_input`, not `target_input`, for the query row input value.
- `## Formula Search`, not `## Reasoning`, for the main evidence/materialization section.
- `## Found formula` before final recomputation.
- `## Formula replay`, not `## Query replay` or `target evaluation`, for the final deterministic recomputation on `query_input`.
- `checked bit positions` when all bit-valued evidence cells in a row share one position scheme.
- `source IN positions` plus `checked OUT positions` for Step_1 shift/rotate movement evidence where source and target positions differ.
- `IN bits`, `NOT IN bits`, `expected OUT bits`, `forced OUT bits`, `NOT Col_N bits`, and `OUT bits`, not bare `derived bits`, `expected bits`, `forced bits`, or `OUT value`.
- Expression-bearing headers such as ``Col_4 = `XOR(Col_2,Col_3)` bits`` for Step_2+ composition evidence.
- Expression-bearing `full value` headers for materialization/root tables, such as ``Col_5 = `OR(Col_1,Col_4)` full value``.
- `operation source` for values allowed as operands: `IN` and previously visible `Col_N` columns.
- `evidence target` for visible values checked against operation-source-derived bits, usually support-row `OUT`.
- `fixed-effect region` for operation-defined fill regions such as `b6..b0` from `NOT_SHL_7(IN)`.

## Rendered Identifier Policy

Keep readable proof handles:

- `Step_N`
- `Col_N`
- `Row_N`

Hide raw trace/evidence ids from final CoT prose:

- `PB_*`
- `CE_*`
- `VPO_*`
- `IO_VPO_*`
- `OI_*`
- `PE_*`
- `VE_*`
- `CMP_*`

Keep `candidate_M` internal by default. Under the current implementation, `candidate_M` is a selected on-formula materialization within `Step_N`, not a rejected alternative or search loser. Still, it is redundant in the final CoT once `Col_N = expression` is shown, so the current plan hides candidate ids from prose and updates validation expectations to check `Col_N` plus expression coverage instead.

## Manual CoT Exemplar

The manual dry-run file is:

```text
references/tonghuikang/reasoners/bit_manipulation/.tmp/manual-natural-cot-01e395d0.md
```

It uses fixture `01e395d0`, whose selected formula is:

```text
OR(SHR_4(IN), XOR(ROTL_3(IN), NOT_SHL_7(IN)))
```

Manual exemplar structure:

```text
# Bit manipulation proof
## Support rows
## Query row
## Formula Search
### Step_1
### Step_2
### Step_3
## Found formula
## Formula replay
## Final answer
```

The final answer remains exactly one boxed answer:

```text
\boxed{01011101}
```

## Evidence Table Rules

General rule: show, do not tell.

Summary-only prose such as "a visible shifted observation points to a wraparound alignment" is insufficient. The CoT must show the evidence packet before the operation hypothesis.

Canonical same-position evidence order, used when every bit-valued evidence cell in a row refers to the same bit positions:

```text
| row | checked bit positions | visible source / condition columns... | expected/forced/derived OUT-facing bits | OUT bits | status |
```

Canonical movement evidence order, used for Step_1 shift/rotate evidence where source and checked output positions differ:

```text
| row | source IN positions | checked OUT positions | IN bits | optional derived bit-value columns | OUT bits | status |
```

Canonical fixed-fill evidence order, used for operation-defined fill regions such as `NOT_SHL_7(IN)` producing ones in `b6..b0`:

```text
| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
```

Materialization and root-validation tables use complete byte values, not evidence positions:

```text
| row | Col_N = `expression` full value |
| row | Col_N = `expression` full value | OUT full value | status |
```

Do not use a bare `slice` header in tables because it is ambiguous. Use `checked bit positions` for same-position evidence and `source IN positions` plus `checked OUT positions` for movement evidence.

For non-contiguous checked positions, preserve group boundaries in all bit cells with `/`. Example:

```md
| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | NOT Col_2 bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_3 | b6..b4, b2..b0 | 111 / 111 | 110 / 100 | 001 / 011 | 001 / 011 | match |
```

The number of bit groups must match the number of position groups.

## Operation Source And OUT Disclaimers

Each step must explicitly state current visible trace and operation sources.

Step_1 style:

```md
The current visible trace has IN, support-row OUT, and query_input.
Operation source: IN. OUT is evidence/check data only, not an operation source.
```

Step_2 style:

```md
The current visible trace has IN, support-row OUT, query_input, Col_1, Col_2, and Col_3.
Operation sources: Col_1, Col_2, Col_3. OUT is evidence/check data only, not an operation source.
```

Step_3 style:

```md
The current visible trace has IN, support-row OUT, query_input, Col_1, Col_2, Col_3, and Col_4.
Operation sources: Col_1, Col_2, Col_3, Col_4. OUT is evidence/check data only, not an operation source.
```

Avoid "Before Step_N..." phrasing. Use "The current visible trace has..." instead.

## Step_1 Exemplar Decisions For `01e395d0`

### Col_1

Visible clue:

```text
OUT[b1] follows IN[b5] on 7 of 8 support rows.
```

Mapping sentence:

```text
The checked offset is -4: IN[b5] lands at OUT[b1]. A right shift by 4 moves IN[b5] into slice b1, so materialize:
```

Then materialize:

```text
Col_1 = SHR_4(IN)
```

### Col_2

Strongest current Phase-13-valid OUT-facing clue found in manual dry-run:

```text
OUT[b6..b4] follows NOT IN[b3..b1] on every support row.
```

This proves `+3` wraparound alignment but not the non-inverted polarity of `ROTL_3(IN)`.

Current wording must avoid overclaiming that Step_1 evidence proves `ROTL_3(IN)` rather than `NOT_ROTL_3(IN)`. This edge case has a dedicated report:

```text
references/tonghuikang/reasoners/bit_manipulation/reports/rotl3_polarity_evidence_gap_report.md
```

The open question is whether the private solver/pattern detector can produce at least some Phase-13-valid Step_1 evidence connecting specifically to the non-inverted `ROTL_3(IN)` source, instead of relying on future Step_2 composition.

### Col_3

Visible evidence combines:

- top-slice inversion: `OUT[b7]` follows `NOT IN[b0]` on 5 of 8 support rows
- fixed-effect region evidence: inverted shift-left-by-7 creates fixed-one region `b6..b0`, with checked visible support-row OUT positions inside that region

Use `fixed-effect region`, not `projection` or `one-fill slice`, because checked OUT positions may be non-contiguous subsets of the operation-defined region.

## Step_2 Exemplar Decisions

Step_2 uses already visible `Col_2 = ROTL_3(IN)` and `Col_3 = NOT_SHL_7(IN)` against support-row `OUT`.

Follow-domain table shape:

```md
condition: Col_3 = `NOT_SHL_7(IN)`. source: Col_2 = `ROTL_3(IN)`. evidence target: support-row OUT.

| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | expected OUT bits | OUT bits | status |
```

Invert-domain table shape:

```md
condition: Col_3 = `NOT_SHL_7(IN)`. source: Col_2 = `ROTL_3(IN)`. evidence target: support-row OUT.

| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | NOT Col_2 bits | OUT bits | status |
```

Mapping sentence:

```text
When Col_3 is 0, OUT follows Col_2. When Col_3 is 1, OUT follows NOT Col_2. That is XOR controlled by Col_3, so materialize:
```

Then materialize:

```text
Col_4 = XOR(Col_2,Col_3)
```

## Step_3 Exemplar Decisions

Step_3 uses already visible `Col_1 = SHR_4(IN)` and `Col_4 = XOR(Col_2,Col_3)` against support-row `OUT`.

Follow-domain table shape:

```md
condition: Col_4 = `XOR(Col_2,Col_3)`. source: Col_1 = `SHR_4(IN)`. evidence target: support-row OUT.

| row | checked bit positions | Col_4 = `XOR(Col_2,Col_3)` bits | Col_1 = `SHR_4(IN)` bits | expected OUT bits | OUT bits | status |
```

Force-one-domain table shape:

```md
condition: Col_4 = `XOR(Col_2,Col_3)`. source: Col_1 = `SHR_4(IN)`. evidence target: support-row OUT.

| row | checked bit positions | Col_4 = `XOR(Col_2,Col_3)` bits | Col_1 = `SHR_4(IN)` bits | forced OUT bits | OUT bits | status |
```

Mapping sentence:

```text
When Col_4 is 0, OUT follows Col_1. When Col_4 is 1, OUT is forced to 1. That is OR with Col_4, so materialize:
```

Then materialize:

```text
Col_5 = OR(Col_1,Col_4)
```

Root validation should compare `Col_5` to support-row `OUT` across every support row.

## Found Formula And Formula Replay

After `## Formula Search`, render `## Found formula`:

```text
Col_1 = SHR_4(IN)
Col_2 = ROTL_3(IN)
Col_3 = NOT_SHL_7(IN)
Col_4 = XOR(Col_2,Col_3)
Col_5 = OR(Col_1,Col_4)

Full formula: OR(SHR_4(IN), XOR(ROTL_3(IN), NOT_SHL_7(IN)))
```

Then render `## Formula replay` on `query_input` with expression-bearing table:

```md
| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `SHR_4(IN)` | `SHR_4(11010100)` | 00001101 |
| Col_2 | `ROTL_3(IN)` | `ROTL_3(11010100)` | 10100110 |
| Col_3 | `NOT_SHL_7(IN)` | `NOT_SHL_7(11010100)` | 11111111 |
| Col_4 | `XOR(Col_2,Col_3)` | `XOR(10100110,11111111)` | 01011001 |
| Col_5 | `OR(Col_1,Col_4)` | `OR(00001101,01011001)` | 01011101 |
```

Then `## Final answer` with exactly one boxed answer.

## ROTL_3 Polarity Evidence Gap

This is the main unresolved semantic issue discovered late in the session.

The current Step_1 evidence for `Col_2` says:

```text
OUT[b6..b4] = NOT IN[b3..b1]
```

That is strong evidence for offset `+3` with wraparound, but visible polarity is inverted. It does not independently prove that the selected Step_1 materialization should be non-inverted `ROTL_3(IN)` rather than `NOT_ROTL_3(IN)`.

Using Step_2 composition to justify Step_1 polarity would be lookahead. The public CoT should not introduce `Col_2 = ROTL_3(IN)` as if the inverted Step_1 clue proves its polarity.

Open investigation recorded in:

```text
references/tonghuikang/reasoners/bit_manipulation/reports/rotl3_polarity_evidence_gap_report.md
```

Proposed solver/export improvement:

```text
For every selected unary Step_1 materialization, emit polarity-aware evidence packets:
- alignment evidence
- polarity evidence
- fill-region evidence
- direct_support_rows_or_slices
- inverted_support_rows_or_slices
- polarity_status: direct | inverted | mixed | unresolved
```

If no direct positive `ROTL_3` evidence exists, renderer should say the Step_1 table fixes alignment but leaves polarity unresolved, instead of overclaiming.

## Evidence Detector Diagnosis From `0311b798`

Manual dry-run file:

```text
references/tonghuikang/reasoners/bit_manipulation/.tmp/manual-natural-cot-0311b798.md
```

Problem formula:

```text
MAJ(SHL_3(IN), SHR_4(IN), ROTL_5(IN))
```

This dry run showed that the reasoner is strong at computing and validating the locked formula, but weak at exporting public OUT-facing evidence that a natural CoT can show before materialization.

Current detector split:

- `pattern_evidence` proves a materialized column matches its own formula. This is formula-internal evidence.
- `visible_pattern_observations` is the public hook that should expose visible support evidence, ideally against support-row `OUT`.
- For Step_1 unary columns, current observations are not support-row OUT-facing. They use synthetic `Target_Explaining_Bundle_*` targets derived from the same `IN` mapping, so they prove candidate-self consistency rather than visible support-output evidence.
- For Step_2+ composition, current visible observations are exported only for binary `XOR`, `OR`, and `AND`. `MAJ` is internally supported as `consensus_pattern`, but no renderer-facing visible observation is emitted.

Observed `0311b798` behavior from a fresh single-id reasoner trace:

```text
Col_1 = SHL_3(IN): pattern bundle direct, visible observations target Target_Explaining_Bundle_1
Col_2 = SHR_4(IN): pattern bundle direct, visible observations target Target_Explaining_Bundle_2
Col_3 = ROTL_5(IN): pattern bundle direct, visible observations target Target_Explaining_Bundle_3
Col_4 = MAJ(Col_1,Col_2,Col_3): consensus_pattern direct, visible observation count 0, root validation true
```

The Step_1 support looks direct because the detector compares computed unary result bits to expected unary result bits derived from `IN`. That is useful mechanical validation, but it is not the public evidence needed for a natural formula search.

The deterministic fallback then makes the evidence weaker by ignoring actual per-bit evidence and hard-coding one probe bit from the shift amount:

```text
SHL_3(IN) currently renders OUT[b4] = IN[b1]
SHR_4(IN) currently renders OUT[b1] = IN[b5]
```

For `0311b798`, scoring the unary mappings against support-row `OUT` shows stronger probes exist:

```text
SHL_3(IN): OUT[b5] <= IN[b2] matches 7/7, but fallback picked OUT[b4] <= IN[b1] at 6/7
SHR_4(IN): OUT[b3] <= IN[b7] matches 7/7, but fallback picked OUT[b1] <= IN[b5] at 5/7
ROTL_5(IN): best visible OUT-facing probes are partial at 6/7
```

This is an evidence-selection problem, not an arithmetic problem. The code needs to score all legal OUT-facing unary probes and select the strongest, least-misleading evidence packet instead of deriving one display bit from the shift amount.

`ROTL_5(IN)` exposed a second renderer gap: `_visible_io_observations()` recognizes `ROTL`/`ROTR`, but `_render_visible_io_observation()` expands only `SHR`/`SHL`. Rotations can be detected but still fall back to one-line summary bullets instead of movement tables.

`MAJ` exposed a composition export gap. `patterns.py` and `validation.py` can evaluate `MAJ` and produce direct `consensus_pattern` / candidate-frontier evidence, but `_visible_pattern_observations()` returns no visible observation because it requires two sources and limits operators to `XOR`, `OR`, and `AND`. Natural CoT needs a same-position `MAJ` table:

```md
| row | checked bit positions | Col_1 = `SHL_3(IN)` bits | Col_2 = `SHR_4(IN)` bits | Col_3 = `ROTL_5(IN)` bits | majority OUT bits | OUT bits | status |
```

Plan implication: `CHOICE` and `MAJ` can no longer remain purely reserved/future in renderer planning. `MAJ` has a concrete current fixture and should be implemented as first-class visible composition evidence once the renderer rewrite starts.

## Reasoner/Export Implementation Implications

Renderer-only changes are not enough for full compliance.

Known code/artifact issues:

- `rewrite_input.py:_render_visible_io_observation()` currently expands some `SHR`/`SHL` observations but not all `ROTL`/inverted shift cases well enough.
- `dto.py` currently sets `visible_target_ref="OUT"` only for root or `Step_2`/`Step_3`, not Step_1, causing Step_1 unary evidence to fall back to stale `Target_Explaining_Bundle_*` records in some artifacts.
- `patterns.py` can emit candidate-self evidence for Step_1 unary materializations when no visible target is passed.
- `_render_visible_io_observation()` hard-codes one unary probe from the shift amount instead of consuming scored detector output. This can select weaker evidence than other available OUT-facing bit positions.
- `_visible_pattern_observations()` currently excludes `MAJ` and `CHOICE` because it requires binary source refs and only handles `XOR`, `OR`, and `AND`.
- `validation.py` can compute `MAJ` candidate-frontier evidence, but that evidence is not yet exposed as renderer-ready visible OUT evidence.

Required implementation direction:

- Add Phase-13-valid unary OUT-facing observation extraction for Step_1.
- Support shifts, rotations, inverted shifts/rotations, and fixed-fill clues where visible against support-row `OUT`.
- Score all legal unary OUT-facing probes by match count, row coverage, polarity clarity, and value diversity; select the strongest non-misleading evidence packet rather than a hard-coded bit.
- Render selected unary evidence from structured detector output, not from expression regex math in the renderer.
- Emit structured row/position evidence packets for selected Step_1 materializations before operation introduction.
- Quarantine `Target_Explaining_Bundle_*` as stale/post-materialization audit data, not public CoT evidence.
- Add visible `MAJ` composition observation export with expression-bearing source columns, `majority OUT bits`, `OUT bits`, and status.
- Keep `CHOICE` schema ready with selector/true-source/false-source columns, but prioritize `MAJ` because `0311b798` exercises it now.
- Update debug export to expose expanded visible evidence packets.
- Update renderer validation to fail summary-only justifications and stale candidate-self evidence.
- Update validation so raw evidence ids may be hidden if natural expanded Phase-13-visible evidence is present.

## Validation Expectations For Future Implementation

Rendered fallback should satisfy:

- starts with support rows and query row
- uses `query_input`, not `target_input`, in new public CoT output
- uses `## Formula Search`, not `## Reasoning`
- does not contain `## Column plan`
- does not expose raw evidence ids (`PB_*`, `CE_*`, `VPO_*`, `IO_VPO_*`, `OI_*`, `PE_*`, `VE_*`, `CMP_*`)
- does not expose `candidate_M` ids unless explicitly allowed for local aliases
- does not use `Target_Explaining_Bundle_*` or candidate-self evidence as public CoT evidence
- shows expanded evidence packets before `Col_N = expression`
- uses `checked bit positions` for same-position evidence and `source IN positions` plus `checked OUT positions` for Step_1 movement evidence
- uses precise bit headers such as `IN bits`, `NOT IN bits`, `expected OUT bits`, `forced OUT bits`, `NOT Col_N bits`, and `OUT bits`
- uses expression-bearing `full value` headers for materialization/root tables
- preserves slash-separated bit grouping for non-contiguous checked positions
- states `OUT is evidence/check data only, not an operation source` in each step
- includes `## Found formula` before `## Formula replay`
- includes `## Formula replay` before `## Final answer`
- has exactly one final boxed answer

## Verification Already Performed During Planning

Manual and planning docs were repeatedly checked for stale terms and table consistency.

Checks performed included:

- markdown table separator/data column counts in manual CoT, rewrite-fix plan, and nomenclature
- manual section order `## Formula Search` -> `## Found formula` -> `## Formula replay` -> `## Final answer`
- exactly one boxed answer in the manual CoT
- no manual `## Column plan`
- no manual `## Query replay`
- no manual `target_input`
- no manual `Target_Explaining_Bundle`
- no manual report/audit labels such as `Support computations:`, `Query_Row computation:`, `Operation-pattern validation result:`, or `Validation: computed=`
- no bare `| row | slice |` table headers
- no confusing projection wording such as `OUT projection`, `projection slice`, or `one-fill slice`

No code tests were run for these documentation/manual dry-run updates.

## Next Work Items

1. Update the implementation contract in `plan/phased_implementation/contracts_rewrite_export_calibration.md` to match the rewrite-fix plan.
2. Add or repair Phase-13-valid Step_1 OUT-facing evidence extraction in DTO/pattern export.
3. Add polarity-aware unary evidence packets for shift/rotation columns.
4. Add unary OUT-facing probe scoring/selection so the renderer does not hard-code weak checked positions.
5. Add visible `MAJ` composition observation export and deterministic fallback rendering.
6. Rewrite `render_deterministic_fallback()` to produce `## Formula Search`, expanded evidence tables, found formula, formula replay, and one boxed answer.
7. Update renderer validation to accept natural expanded evidence and reject stale candidate-self evidence.
8. Update tests currently tied to report-shaped output, especially `test_fallback_render.py` and `test_debug_export.py`.
9. Regenerate fixture artifacts for `01e395d0`, `0311b798`, and the seven-fixture validation set.
10. Verify with relevant pytest/ruff commands from `references/tonghuikang` using `uv run --frozen`.

## Historical Context

The previous `uncommitted_reasoner_work_report.md` documented the completed reasoner implementation and Phase 13 repair. That work is no longer the active memory target. This renamed report intentionally focuses on the current CoT planning session and should be updated as the implementation proceeds.
