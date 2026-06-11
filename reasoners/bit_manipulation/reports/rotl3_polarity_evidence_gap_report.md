# ROTL_3 Polarity Evidence Gap Report

Date: 2026-06-08

Scope: `references/tonghuikang/reasoners/bit_manipulation/`

## Summary

The manual natural CoT dry-run for fixture `01e395d0` exposed a remaining evidence gap for `Col_2 = ROTL_3(IN)`.

The selected formula path is:

```text
OR(SHR_4(IN), XOR(ROTL_3(IN), NOT_SHL_7(IN)))
```

and the public column plan contains:

```text
Col_2 = ROTL_3(IN)
```

However, the strongest Phase-13-valid Step_1 OUT-facing evidence currently used in the manual CoT for `Col_2` is:

```text
Visible shifted-wrap slice: OUT[b6..b4] follows NOT IN[b3..b1] on every support row.
```

That evidence proves a `+3` wraparound alignment, but its visible polarity is inverted. It does not by itself distinguish `ROTL_3(IN)` from an inverted rotated source such as `NOT_ROTL_3(IN)`.

## Concrete Problem

Current manual wording was:

```md
The checked offset is +3 with wraparound: IN[b3..b1] lands at OUT[b6..b4]. That points to a rotate-left-by-3 source. Since OUT shows the inverted slice, first materialize the rotated source:

Col_2 = `ROTL_3(IN)`
```

This is odd because the evidence table shows:

```text
OUT[b6..b4] = NOT IN[b3..b1]
```

not:

```text
OUT[b6..b4] = IN[b3..b1]
```

So the table supports the alignment cleanly, but it does not directly justify choosing the non-inverted rotated source before `Step_2`.

## Why Step_2 Lookahead Is Not Enough

`Step_2` does disambiguate the polarity once `Col_3 = NOT_SHL_7(IN)` is visible:

```text
when Col_3 = 0, OUT follows Col_2
when Col_3 = 1, OUT follows NOT Col_2
```

This validates:

```text
Col_4 = XOR(Col_2, Col_3)
```

If `Col_2` were `NOT_ROTL_3(IN)`, the Step_2 follow/invert roles would flip. So the full formula path is coherent.

But the public CoT should not introduce `Col_2 = ROTL_3(IN)` by relying on future composition behavior. The Step_1 operation hypothesis should have at least some visible Step_1 evidence that connects to the non-inverted `ROTL_3(IN)` source, or it should explicitly phrase the Step_1 evidence as alignment-only.

## Current Artifact Finding

The exported public artifacts are mixed:

- `rewrite_input.json` and `bit_proof_dto.json` select `Col_2 = ROTL_3(IN)` in `Step_1`.
- `steps/Step_1/visible_pattern_observations.json` and `steps/Step_1/pattern_evidence.json` still contain stale Phase 1-12-style `Target_Explaining_Bundle_*` candidate-self evidence for Step_1 materializations.
- Those candidate-self records must not be used as public CoT evidence under the Phase 13 visible-state contract.
- The manual Phase-13-valid OUT-facing evidence derived so far for `Col_2` gives inverted wraparound support, not non-inverted wraparound support.

## Core Question

Can the private solver or pattern detector be improved so `Step_1` has at least some Phase-13-valid evidence connecting to `ROTL_3(IN)` specifically, rather than only to an inverted wraparound relation that later composes into the selected polarity?

In other words, can we find public visible evidence of the form:

```text
OUT[...] follows IN[...] with +3 wraparound
```

or some other Phase-13-valid visible clue that makes `ROTL_3(IN)` a reasonable Step_1 materialization before `Step_2` composition is introduced?

## Candidate Solver/Pattern Improvements To Investigate

### 1. Polarity-Aware Unary Evidence Packets

For every selected unary Step_1 materialization, generate separate visible evidence packets for:

```text
alignment evidence
polarity evidence
fill-region evidence
```

For `ROTL_3(IN)`, the detector should separately report:

```text
alignment: +3 wraparound source slice found
polarity: direct / inverted / mixed / unresolved from Step_1 visible OUT evidence
```

If polarity is unresolved or inverted, the renderer can avoid overclaiming.

### 2. Search For Direct Same-Offset Positive Slices

When a selected `ROTL_k(IN)` column has only inverted evidence in one OUT slice, search the visible IN/OUT support rows for any lower-support but still meaningful positive same-offset evidence:

```text
OUT[target_slice] = IN[source_slice]
```

with the same `+k` wraparound mapping.

This may produce partial evidence such as `m/n` support rather than a perfect row/slice packet. A partial positive packet may be enough to explain why the non-inverted source is materialized, while the stronger inverted packet can be deferred to Step_2 validation.

### 3. Compare Candidate Polarity Scores

For each unary alignment candidate, score both polarities against Phase-13-visible OUT evidence:

```text
ROTL_k(IN)
NOT_ROTL_k(IN)
```

Record public-safe summary fields:

```text
best_direct_support
best_inverted_support
polarity_status: direct | inverted | mixed | unresolved
```

If `NOT_ROTL_3(IN)` has strictly stronger Step_1 OUT evidence than `ROTL_3(IN)`, the renderer must not imply Step_1 evidence selected `ROTL_3` polarity.

### 4. Allow Alignment-Only Step_1 Introductions

If no direct polarity evidence exists for the selected on-formula column, render the Step_1 introduction honestly:

```md
The table fixes a +3 wraparound alignment, but the visible OUT slice is inverted. I materialize the aligned source Col_2 = ROTL_3(IN); the polarity will be checked once the next visible source is available.
```

This is less ideal than finding direct evidence, but it is more faithful than saying the Step_1 table proves `ROTL_3`.

The concern is that this may still feel like formula lookahead unless the private evidence model explicitly marks `Col_2` as an alignment source whose polarity is unresolved at Step_1.

### 5. Consider Exposing Paired Polarity Hypotheses Internally Only

Internally, the private solver can compare:

```text
aligned source: ROTL_3(IN)
inverted aligned source: NOT_ROTL_3(IN)
```

The public CoT should still avoid rejected/off-formula candidates. But internal polarity comparison could produce a public-safe explanation:

```text
Step_1 fixes the alignment. Step_2 validates the selected polarity through XOR composition.
```

This needs care because the current public contract excludes rejected/off-formula candidate framing.

## Recommended Next Action

Add a reasoner/export task to produce Phase-13-valid unary OUT-facing evidence packets with explicit polarity status.

Minimum useful output per selected Step_1 unary materialization:

```text
column_id
expression
operator
offset / fill behavior
alignment_status
polarity_status
direct_support_rows_or_slices
inverted_support_rows_or_slices
renderer_guidance
```

For `01e395d0`, this would let the renderer choose between:

```text
directly justified ROTL_3 introduction
alignment-only ROTL_3 introduction with deferred polarity validation
```

without pretending the current inverted OUT slice proves the non-inverted `ROTL_3` source.

## Acceptance Criteria For A Fix

- `Col_2 = ROTL_3(IN)` is not introduced as if `OUT[b6..b4] = NOT IN[b3..b1]` directly proves its polarity.
- The private/exported evidence distinguishes alignment support from polarity support for unary shift/rotation columns.
- The renderer can state whether Step_1 evidence is direct, inverted, mixed, or alignment-only.
- Public CoT still avoids `Target_Explaining_Bundle_*`, raw evidence ids, rejected/off-formula candidate framing, and Step_2 lookahead when introducing Step_1 columns.
- If no direct positive `ROTL_3` evidence exists, the rendered CoT says so naturally rather than overclaiming.
