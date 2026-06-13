# Phase 07 - Proof-Line Exactness

Status: ready-for-agent

## Goal

Close remaining strict comparator mismatches that are proof-line formatting/flag exactness rather than evidence selection.

## Scope

- Add `visible_positions_only` in caveat flags when a unary movement table is selected visible evidence rather than standalone full proof.
- Align wrapped movement bit-range formatting with symbolic anchors, including tuple-style source ranges and compact target range where appropriate.
- Emit `validate: support_rows(Col_N,OUT)` where symbolic anchors require root support-row validation after materialization.
- Preserve generalized renderer logic; no fixture-id branches.

## Non-Goals

- Do not solve selected-slice evidence discovery for anchors like `01e395d0`, `0311b798`, `034fb629`, `d6f4e854`, `fa3cd146`, or `ffa4e736`.
- Do not change formula selection, replay values, or manual anchors.
- Do not add compact-natural prose back as the primary output shape.

## Current Mismatch Targets

- `ffce9e31`: strict mismatch is only missing `visible_positions_only` in caveat flags.
- `567e3da4`: strict mismatches include wrapped movement proof-line formatting, target bit formatting, caveat flag exactness, and missing `validate: support_rows(Col_3,OUT)`.

## Acceptance

- Focused Phase 07 tests pass for `ffce9e31` and `567e3da4` proof-line exactness.
- Strict comparator pass count improves if those anchors close.
- Full fallback module only fails unresolved strict comparator anchors.
- Ruff passes.
- Scratch files, if needed, are only under `reasoners/bit_manipulation/.tmp/`.
